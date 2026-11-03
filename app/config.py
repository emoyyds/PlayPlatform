import os
from datetime import timedelta

from dotenv import load_dotenv

# 让 python run.py 也读取项目根目录下的 .env
# （load_dotenv 会从本文件所在目录逐级向上查找 .env）
load_dotenv()


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-play-platform-2026'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///play_platform.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    SOCKETIO_ASYNC_MODE = 'threading'  # 开发模式用线程
    UPLOAD_FOLDER = 'app/static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB上传限制
