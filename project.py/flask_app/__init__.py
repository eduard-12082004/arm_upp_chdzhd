from flask import Flask
from flask_session import Session
from datetime import timedelta
from ._config import SECRET_KEY, SESSION_DIR, SESSION_LIFETIME, HOST, PORT
from .database import Database

db = Database()

from .routes.main import main_bp
from .routes.auth import auth_bp
from .routes.profile import profile_bp
from .routes.admin import admin_bp
from .routes.structure import structure_bp
from .routes.students import students_bp
# from .routes.journal import journal_bp



def run_flask():
    app = Flask(__name__)
    app.secret_key = SECRET_KEY
    
    # Настройки сессии
    app.config['SESSION_PERMANENT'] = True
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(
        days = SESSION_LIFETIME['days'], 
        hours = SESSION_LIFETIME['hours'], 
        minutes = SESSION_LIFETIME['minutes'], 
        seconds = SESSION_LIFETIME['seconds']
    )
    app.config['SESSION_REFRESH_EACH_REQUEST'] = True  
    app.config['SESSION_FILE_DIR'] = SESSION_DIR

    # Настройки безопасности
    app.config['SESSION_COOKIE_SECURE'] = False                         # Для разработки (False). Для продакшена установить True (для HTTPS)
    app.config['SESSION_COOKIE_HTTPONLY'] = True                        # Защита от XSS-атак
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'                       # Защита от CSRF-атак
    
    Session(app)

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(structure_bp)
    app.register_blueprint(students_bp)
    # app.register_blueprint(journal_bp)

    app.run(host=HOST, port=PORT, debug=True)
    

    