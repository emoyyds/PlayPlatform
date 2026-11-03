from datetime import datetime
import uuid
from ..extensions import db

class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(32), unique=True, nullable=False, default=lambda: uuid.uuid4().hex[:16].upper())
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    player_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    shop_owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    game = db.Column(db.String(50), default='通用陪玩')
    mode = db.Column(db.String(20), default='per_round')  # per_round(局)/per_hour(小时)
    quantity = db.Column(db.Float, default=1)
    unit_price = db.Column(db.Float, default=0)
    total_amount = db.Column(db.Float, default=0)
    tip_amount = db.Column(db.Float, default=0)  # 打赏
    
    status = db.Column(db.String(30), default='pending_accept')
    # 状态枚举: pending_pay(待支付) / pending_accept(待接单) / playing(进行中) 
    #          / pending_confirm(待确认) / completed(已完成) / settled(已结算)
    #          / after_sale(售后中) / refunded(已退款) / cancelled(已取消)
    
    create_time = db.Column(db.DateTime, default=datetime.now)
    accept_time = db.Column(db.DateTime)
    finish_time = db.Column(db.DateTime)
    settle_time = db.Column(db.DateTime)
    
    # 售后与评价
    after_sale_status = db.Column(db.String(20), default='none')
    after_sale_reason = db.Column(db.Text)
    refund_amount = db.Column(db.Float, default=0)
    evaluation_score = db.Column(db.Integer)  # 1-5分
    evaluation_content = db.Column(db.Text)
    evaluation_time = db.Column(db.DateTime)
    
    chat_group = db.relationship('ChatGroup', backref='order', uselist=False, cascade='all, delete-orphan')
    customer = db.relationship('User', foreign_keys=[customer_id], backref='customer_orders')
    player = db.relationship('User', foreign_keys=[player_id], backref='player_orders')
