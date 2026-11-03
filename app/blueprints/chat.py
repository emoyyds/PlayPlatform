from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from ..extensions import db
from ..models.chat import ChatGroup, GroupMember, ChatMessage
from ..models.order import Order

chat_bp = Blueprint('chat', __name__)

@chat_bp.route('/group/<int:group_id>')
@login_required
def group_chat(group_id):
    group = ChatGroup.query.get_or_404(group_id)
    # 校验群成员身份
    member = GroupMember.query.filter_by(group_id=group_id, user_id=current_user.id).first()
    # 非管理员必须是群内成员才能进入
    if not member and current_user.role != 'admin':
        flash("你不是该聊天群成员，无权访问", "danger")
        return redirect(url_for("main.index"))

    # 加载历史消息
    messages = ChatMessage.query.filter_by(group_id=group_id, is_blocked=False)\
        .order_by(ChatMessage.send_time.asc()).limit(100).all()

    return render_template('chat/room.html', group=group, messages=messages)


@chat_bp.route('/create_order_group/<int:order_id>')
@login_required
def create_order_group(order_id):
    """创建订单专属群（演示用）"""
    order = Order.query.get_or_404(order_id)
    if order.chat_group:
        return redirect(url_for('chat.group_chat', group_id=order.chat_group.id))

    # 创建群
    group = ChatGroup(group_name=f'订单群-{order.order_no}', order_id=order.id)
    db.session.add(group)
    db.session.flush()

    # 添加成员：客户、打手、店长
    members = [
        GroupMember(group_id=group.id, user_id=order.customer_id),
        GroupMember(group_id=group.id, user_id=order.player_id),
    ]
    if order.shop_owner_id:
        members.append(GroupMember(group_id=group.id, user_id=order.shop_owner_id))

    db.session.add_all(members)
    db.session.commit()
    return redirect(url_for('chat.group_chat', group_id=group.id))
