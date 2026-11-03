from datetime import datetime
from ..extensions import db

class Wallet(db.Model):
    __tablename__ = 'wallets'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    balance = db.Column(db.Float, default=0)  # 可用余额
    frozen_amount = db.Column(db.Float, default=0)  # 冻结金额
    total_income = db.Column(db.Float, default=0)
    total_expend = db.Column(db.Float, default=0)
    update_time = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)


class Deposit(db.Model):
    __tablename__ = 'deposit'
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    amount = db.Column(db.Numeric(10,2), default=0.00, comment="打手保证金")
    level = db.Column(db.String(20), default='low')
    status = db.Column(db.String(20), default='inactive')
    create_time = db.Column(db.DateTime, default=datetime.utcnow)
    refund_time = db.Column(db.DateTime)


class RechargeRecord(db.Model):
    __tablename__ = 'recharge_records'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    pay_method = db.Column(db.String(20), default='balance')
    status = db.Column(db.String(20), default='success')  # pending/success/failed
    create_time = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref='recharge_records')


class WithdrawRecord(db.Model):
    __tablename__ = 'withdraw_records'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    fee = db.Column(db.Float, default=0)
    real_amount = db.Column(db.Float)
    status = db.Column(db.String(20), default='pending')  # pending/success/failed
    account_info = db.Column(db.String(255))  # 提现账号
    create_time = db.Column(db.DateTime, default=datetime.now)
    process_time = db.Column(db.DateTime)

    user = db.relationship('User', backref='withdraw_records')


class Transaction(db.Model):
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type = db.Column(db.String(30), nullable=False)
    # 类型: recharge/withdraw/order_pay/order_income/tip/deposit_pay/deposit_refund/refund
    amount = db.Column(db.Float, nullable=False)
    balance_before = db.Column(db.Float)
    balance_after = db.Column(db.Float)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=True)
    remark = db.Column(db.String(255))
    create_time = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref='transactions')
