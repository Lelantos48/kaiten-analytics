# superset/superset_config.py
import os
from datetime import timedelta

# --- Безопасность ---
SECRET_KEY = os.environ.get('SUPERSET_SECRET_KEY', 'your-secret-key-change-this')

# --- Подключение к базе данных метаданных Superset ---
SQLALCHEMY_DATABASE_URI = f"postgresql://{os.environ['DATABASE_USER']}:{os.environ['DATABASE_PASSWORD']}@{os.environ['DATABASE_HOST']}:{os.environ['DATABASE_PORT']}/{os.environ['DATABASE_DB']}"

# --- Настройки сессии (чтобы не вылетало через короткое время) ---
# Увеличиваем время жизни сессии до 24 часов
PERMANENT_SESSION_LIFETIME = timedelta(hours=24)

# Делаем сессию "постоянной", чтобы применялся таймаут выше
def FLASK_APP_MUTATOR(app):
    from flask import session
    @app.before_request
    def make_session_permanent():
        session.permanent = True