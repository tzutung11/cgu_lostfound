"""Shared configuration. Run both apps with the SAME DATABASE_URL."""
import os
from pathlib import Path
from flask import Flask
from flask_wtf.csrf import CSRFProtect
from models import db

BASE = Path(__file__).resolve().parent
UPLOAD_DIR = Path(os.environ.get('UPLOAD_DIR', str(BASE / 'uploads'))).resolve()
csrf = CSRFProtect()

def create_app(template_folder, cookie_name):
    secret = os.environ.get('SECRET_KEY')
    if not secret:
        raise RuntimeError('請先設定 SECRET_KEY 環境變數，不可使用預設金鑰。')
    uri = os.environ.get('DATABASE_URL', 'sqlite:///' + str(BASE / 'lostfound.db'))
    if uri.startswith('postgres://'):
        uri = 'postgresql://' + uri[len('postgres://'):]
    app = Flask(__name__, template_folder=template_folder)
    app.config.update(
        SECRET_KEY=secret,
        SQLALCHEMY_DATABASE_URI=uri,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        SESSION_COOKIE_NAME=cookie_name,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE', '0') == '1',
    )
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    csrf.init_app(app)
    with app.app_context():
        db.create_all()  # 僅供課堂原型；正式環境需使用 migration
    return app
