import os
import json

CONFIG_FILE = 'connections.json'

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "admin_secret_key")
    HOST = os.environ.get("ADMIN_HOST", "127.0.0.1")
    PORT = int(os.environ.get("ADMIN_PORT", 5000))
    DEBUG = os.environ.get("DEBUG", "True") == "True"
    DEFAULT_LANG = os.environ.get("LANG", "ru")

    @staticmethod
    def get_lang():
        if os.path.exists('lang.txt'):
            with open('lang.txt', 'r') as f:
                return f.read().strip()
        return Config.DEFAULT_LANG

    @staticmethod
    def set_lang(lang):
        with open('lang.txt', 'w') as f:
            f.write(lang)

    @staticmethod
    def load_connections():
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []

    @staticmethod
    def save_connections(connections):
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(connections, f, indent=4)

    @staticmethod
    def get_active_connection():
        connections = Config.load_connections()
        for conn in connections:
            if conn.get('active'):
                return conn
        # Дефолтное подключение, если ничего нет
        return {
            "name": "Default Local",
            "uri": "mongodb://localhost:27017/",
            "db_name": "barcode_kanojo",
            "active": True
        }
