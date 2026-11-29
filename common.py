import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.engine import URL

from models import db


BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env", interpolate=False)

UPLOAD_DIR = Path(
    os.environ.get("UPLOAD_DIR", str(BASE / "uploads"))
).resolve()

csrf = CSRFProtect()


def create_app(template_folder, cookie_name):
    secret = os.environ.get("SECRET_KEY")

    if not secret:
        raise RuntimeError("請先設定 SECRET_KEY 環境變數")

    if os.environ.get("DB_HOST"):
        uri = URL.create(
            drivername="postgresql+psycopg",
            username=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            host=os.environ["DB_HOST"],
            port=int(os.environ.get("DB_PORT", "5432")),
            database=os.environ.get("DB_NAME", "postgres"),
            query={"sslmode": "require"},
        )
    else:
        uri = os.environ.get(
            "DATABASE_URL",
            "sqlite:///" + str(BASE / "lostfound.db"),
        )

        if uri.startswith("postgres://"):
            uri = "postgresql+psycopg://" + uri[len("postgres://"):]
        elif uri.startswith("postgresql://"):
            uri = "postgresql+psycopg://" + uri[len("postgresql://"):]

    app = Flask(__name__, template_folder=template_folder)

    app.config.update(
        SECRET_KEY=secret,
        SQLALCHEMY_DATABASE_URI=uri,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        SESSION_COOKIE_NAME=cookie_name,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
    )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)

    with app.app_context():
        db.create_all()

    return app