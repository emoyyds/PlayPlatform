import os

from flask import Flask
from .config import Config
from .extensions import db, login_manager, socketio, csrf, migrate
from .models.user import User

# 项目根目录下的 migrations 目录（与本文件同级 app/ 的上一级）
MIGRATIONS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'migrations'
)


def _sync_database(app):
    """让数据库结构与模型保持一致。

    ``db.create_all()`` 只会“建表”，不会修改已存在的表：模型里后来新增的
    字段永远不会出现在旧数据库里，查询时就会报
    ``no such column: orders.after_sale_reason``。Alembic 迁移才是结构变更
    的唯一来源，所以这里统一按迁移脚本升级：
      * 已有 alembic_version 表的数据库 —— 执行 upgrade 到 head；
      * 刚由 create_all 建好的新库 —— stamp 到 head 打基线。
    """
    from alembic import command
    from alembic.config import Config as AlembicConfig
    from sqlalchemy import inspect as sa_inspect

    with app.app_context():
        db.create_all()

        alembic_ini = os.path.join(MIGRATIONS_DIR, 'alembic.ini')
        if not os.path.isfile(alembic_ini):
            app.logger.warning('未找到 Alembic 配置，跳过数据库结构同步：%s', alembic_ini)
            return

        cfg = AlembicConfig(alembic_ini)
        cfg.set_main_option('script_location', MIGRATIONS_DIR)

        tables = sa_inspect(db.engine).get_table_names()
        try:
            if 'alembic_version' in tables:
                command.upgrade(cfg, 'head')
            else:
                command.stamp(cfg, 'head')
        except Exception:
            app.logger.exception('数据库结构同步失败，请手动执行 flask db upgrade')
            raise


def _seed_default_data(app):
    """首次启动时补齐内置账号。"""
    with app.app_context():
        if not User.query.filter_by(username='service').first():
            svc = User(username='service', role='service', nickname='官方客服')
            svc.set_password('123456')
            db.session.add(svc)
            db.session.commit()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 初始化所有扩展
    db.init_app(app)
    login_manager.init_app(app)
    # 增加 manage_session=True ！！SocketIO读取flask-login登录状态
    socketio.init_app(app, cors_allowed_origins="*", manage_session=True)
    csrf.init_app(app)
    migrate.init_app(app, db)

    # 登录用户加载
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # =========模板过滤器【移到外面，不在before_request里面】=========
    @app.template_filter('money')
    def money_format(value):
        if value is None:
            return "0.00"
        return f'{value:.2f}'

    # 注册所有蓝图
    from .blueprints.admin import admin_bp
    from .blueprints.auth import auth_bp
    from .blueprints.main import main_bp
    from .blueprints.chat import chat_bp
    from .blueprints.order import order_bp
    from .blueprints.finance import finance_bp
    from .blueprints.forum import forum_bp
    from .blueprints.player import player_bp
    from .blueprints.customer import customer_bp
    from .blueprints.shop_owner import shop_owner_bp
    from .blueprints.service_staff import service_bp

    app.register_blueprint(admin_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(chat_bp, url_prefix='/chat')
    app.register_blueprint(order_bp, url_prefix='/order')
    app.register_blueprint(finance_bp, url_prefix='/finance')
    app.register_blueprint(forum_bp, url_prefix='/forum')
    app.register_blueprint(player_bp, url_prefix='/player')
    app.register_blueprint(customer_bp, url_prefix='/customer')
    app.register_blueprint(shop_owner_bp, url_prefix='/shop')
    app.register_blueprint(service_bp, url_prefix='/service')

    # 注册SocketIO事件
    from .socket.chat_events import register_chat_events
    from .socket.notify_events import register_notify_events
    register_chat_events(socketio)
    register_notify_events(socketio)

    # 数据库初始化：启动时同步表结构并补齐内置账号（不再放在请求钩子里）
    if not app.config.get('SKIP_DB_BOOTSTRAP'):
        _sync_database(app)
        _seed_default_data(app)

    return app
