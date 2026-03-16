# Kanojo Admin Panel

A lightweight administration dashboard for managing **Barcode Kanojo Server** users and content. This tool allows you to monitor user activity, manage player stats, and moderate social interactions.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)
![Flask](https://img.shields.io/badge/flask-2.0%2B-green.svg)

## 🚀 Features

- **User Management**: 
  - Browse user lists with search/filter capabilities.
  - View detailed user profiles.
  - Modify player balances (Gold, Tickets) and energy (Stamina).
  - Delete user accounts when necessary.
- **Moderation**:
  - Global post moderation: view and delete user posts.
  - Security: Ban users by IP (updates `settings.ban_rules`).
- **Connection Management**:
  - Support for multiple MongoDB instances.
  - Switch between production and development databases via the UI.
- **Localization**:
  - Built-in multi-language support (English and Russian).

## 🛠️ Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/V1t3r/kanojo_admin.git
   cd kanojo_admin
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Database**:
   - By default, the app looks for a `connections.json` file.
   - You can also set the MongoDB URI via environment variables:
     ```bash
     export MONGO_URI="mongodb://localhost:27017/"
     ```

4. **Run the application**:
   ```bash
   python app.py
   ```
   The admin panel will be available at `http://127.0.0.1:5000`.

## 📂 Database Structure

The panel expects a MongoDB database (default: `barcode_kanojo`) with the following collections:
- `users`: User profiles and stats.
- `posts`: Social feed entries.
- `settings`: Global application settings, including `ban_rules`.

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

---
*Developed for the Barcode Kanojo Community.*
