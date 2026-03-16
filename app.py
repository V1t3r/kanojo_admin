from flask import Flask, render_template, request, redirect, url_for, flash
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError, OperationFailure, PyMongoError
import json
from bson.objectid import ObjectId
from flask.json.provider import DefaultJSONProvider
from config import Config
from translations import TRANSLATIONS

class CustomJSONProvider(DefaultJSONProvider):
    def default(self, obj):
        if isinstance(obj, ObjectId):
            return str(obj)
        return super().default(obj)

app = Flask(__name__)
app.json = CustomJSONProvider(app)
app.secret_key = Config.SECRET_KEY

@app.context_processor
def inject_conf_and_t():
    lang = Config.get_lang()
    return dict(
        t=TRANSLATIONS.get(lang, TRANSLATIONS['en']),
        current_lang=lang
    )

@app.route('/set_lang/<lang>')
def set_lang(lang):
    if lang in TRANSLATIONS:
        Config.set_lang(lang)
    return redirect(request.referrer or url_for('index'))

def get_db():
    conn = Config.get_active_connection()
    # Устанавливаем короткий таймаут, чтобы админка не висела долго при ошибке
    client = MongoClient(conn['uri'], serverSelectionTimeoutMS=2000)
    return client[conn['db_name']]

# Маршруты
@app.route('/')
def index():
    try:
        db = get_db()
        # Проверяем соединение и авторизацию
        db.command('ping')
        users = list(db.users.find().limit(100))
        return render_template('index.html', users=users)
    except PyMongoError as e:
        flash(f"{TRANSLATIONS.get(Config.get_lang(), TRANSLATIONS['en'])['db_error']} ({e})")
        return render_template('index.html', users=[], db_error=True)

@app.route('/user/<uid>')
def user_details(uid):
    try:
        db = get_db()
        user = db.users.find_one({"_id": ObjectId(uid)})
        if not user:
            user = db.users.find_one({"id": int(uid) if uid.isdigit() else uid})
        
        if not user:
            flash("Пользователь не найден")
            return redirect(url_for('index'))
        
        return render_template('user.html', user=user)
    except Exception as e:
        flash(f"Ошибка базы данных: {e}")
        return redirect(url_for('index'))
    if not user:
        # Попробуем найти по числовому id, если в базе они такие
        user = db.users.find_one({"id": int(uid) if uid.isdigit() else uid})
    
    if not user:
        flash("Пользователь не найден")
        return redirect(url_for('index'))
    
    return render_template('user.html', user=user)

@app.route('/user/<uid>/update', methods=['POST'])
def update_user(uid):
    try:
        db = get_db()
        money = int(request.form.get('money', 0))
        tickets = int(request.form.get('tickets', 0))
        stamina = int(request.form.get('stamina', 0))
        
        res = db.users.update_one(
            {"_id": ObjectId(uid)} if ObjectId.is_valid(uid) else {"id": int(uid) if uid.isdigit() else uid},
            {"$set": {"money": money, "tickets": tickets, "stamina": stamina}}
        )
        
        if res.modified_count:
            flash("Параметры пользователя обновлены")
        else:
            flash("Ничего не изменено")
    except Exception as e:
        flash(f"Ошибка при обновлении: {e}")
        
    return redirect(url_for('user_details', uid=uid))

@app.route('/user/<uid>/ban', methods=['POST'])
def ban_user(uid):
    try:
        db = get_db()
        user = db.users.find_one({"_id": ObjectId(uid)} if ObjectId.is_valid(uid) else {"id": int(uid) if uid.isdigit() else uid})
        if not user:
            flash("Пользователь не найден")
            return redirect(url_for('index'))
        
        ip = user.get('last_ip')
        if not ip:
            flash("IP пользователя не известен")
            return redirect(url_for('user_details', uid=uid))

        db.settings.update_one(
            {}, 
            {"$addToSet": {"ban_rules": {"ip": ip}}},
            upsert=True
        )
        flash(f"IP {ip} добавлен в бан")
    except Exception as e:
        flash(f"Ошибка при бане: {e}")
    return redirect(url_for('user_details', uid=uid))

@app.route('/posts')
def list_posts():
    try:
        db = get_db()
        posts = list(db.posts.find().sort("_id", -1).limit(100))
        return render_template('posts.html', posts=posts)
    except Exception as e:
        flash(f"Ошибка загрузки постов: {e}")
        return render_template('posts.html', posts=[])

@app.route('/posts/delete/<pid>', methods=['POST'])
def delete_post(pid):
    try:
        db = get_db()
        db.posts.delete_one({"_id": ObjectId(pid)})
        flash("Пост удален")
    except Exception as e:
        flash(f"Ошибка при удалении поста: {e}")
    return redirect(url_for('list_posts'))

@app.route('/user/<uid>/delete', methods=['POST'])
def delete_user(uid):
    try:
        db = get_db()
        res = db.users.delete_one(
            {"_id": ObjectId(uid)} if ObjectId.is_valid(uid) else {"id": int(uid) if uid.isdigit() else uid}
        )
        if res.deleted_count:
            flash("Пользователь удален")
        else:
            flash("Пользователь не найден")
    except Exception as e:
        flash(f"Ошибка при удалении: {e}")
    return redirect(url_for('index'))

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if request.method == 'POST':
        action = request.form.get('action')
        connections = Config.load_connections()
        
        if action == 'add':
            name = request.form.get('name')
            uri = request.form.get('uri')
            db_name = request.form.get('db_name')
            
            # Если это первое подключение, сделаем его активным
            is_active = len(connections) == 0
            
            connections.append({
                "name": name,
                "uri": uri,
                "db_name": db_name,
                "active": is_active
            })
            Config.save_connections(connections)
            flash(f"Подключение '{name}' добавлено")
            
        elif action == 'switch':
            conn_name = request.form.get('conn_name')
            for conn in connections:
                conn['active'] = (conn['name'] == conn_name)
            Config.save_connections(connections)
            flash(f"Переключено на '{conn_name}'")
            
        elif action == 'delete':
            conn_name = request.form.get('conn_name')
            connections = [c for c in connections if c['name'] != conn_name]
            # Если удалили активное, активируем первое попавшееся
            if not any(c.get('active') for c in connections) and connections:
                connections[0]['active'] = True
            Config.save_connections(connections)
            flash(f"Подключение '{conn_name}' удалено")
            
        return redirect(url_for('settings'))

    connections = Config.load_connections()
    return render_template('settings.html', connections=connections)

if __name__ == '__main__':
    app.run(host=Config.HOST, debug=Config.DEBUG, port=Config.PORT)
