from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from ..extensions import db

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='customer')
    # 角色枚举: admin / shop_owner / player / customer / service
    
    nickname = db.Column(db.String(50))
    avatar = db.Column(db.String(255), default='/static/img/default_avatar.png')
    real_name = db.Column(db.String(50))
    id_card = db.Column(db.String(18))
    is_verified = db.Column(db.Boolean, default=False)
    
    # 打手专属字段
    game_skills = db.Column(db.String(255), default='')  # 擅长游戏，逗号分隔
    unit_price = db.Column(db.Float, default=20)  # 单价/局
    online_status = db.Column(db.String(20), default='offline')  # online/offline/busy
    total_orders = db.Column(db.Integer, default=0)  # 完成订单数
    rating = db.Column(db.Float, default=5.0)  # 综合评分
    
    # 老板专属字段
    member_level = db.Column(db.String(20), default='normal')  # normal/silver/gold/diamond
    total_spent = db.Column(db.Float, default=0)  # 累计消费
    
    # 店长专属字段
    team_name = db.Column(db.String(100), default='默认战队')
    
    status = db.Column(db.String(20), default='normal')
    create_time = db.Column(db.DateTime, default=datetime.now)
    
    # 关联
    wallet = db.relationship('Wallet', backref='user', uselist=False, cascade='all, delete-orphan')
    deposit = db.relationship('Deposit', backref='player', uselist=False, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username} ({self.role})>'
