from datetime import datetime

from ..extensions import db


class ChatGroup(db.Model):
    __tablename__ = 'chat_groups'

    id = db.Column(db.Integer, primary_key=True)
    group_name = db.Column(db.String(100), nullable=False)
    group_type = db.Column(db.String(20), default='order')
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), unique=True)
    create_time = db.Column(db.DateTime, default=datetime.now)

    members = db.relationship('GroupMember', backref='group', cascade='all, delete-orphan')
    messages = db.relationship('ChatMessage', backref='group', cascade='all, delete-orphan')


class GroupMember(db.Model):
    __tablename__ = 'group_members'

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('chat_groups.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    join_time = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref='chat_group_memberships')


class ChatMessage(db.Model):
    __tablename__ = 'chat_messages'

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('chat_groups.id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    msg_type = db.Column(db.String(20), default='text')
    content = db.Column(db.Text, nullable=False)
    is_blocked = db.Column(db.Boolean, default=False)
    send_time = db.Column(db.DateTime, default=datetime.now)

    sender = db.relationship('User', backref='chat_messages')
