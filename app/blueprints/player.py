from datetime import datetime
from math import isfinite
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from ..decorators import player_required
from ..models.order import Order
from ..models.user import User
from ..models.finance import Deposit
from ..extensions import db, socketio

player_bp = Blueprint('player', __name__, url_prefix='/player')


@player_bp.route('/')
@login_required
@player_required
def index():
    # 统计数据
    wait_accept_count = Order.query.filter_by(player_id=current_user.id, status='pending_accept').count()
    running_count = Order.query.filter_by(player_id=current_user.id, status='playing').count()
    finish_count = Order.query.filter_by(player_id=current_user.id, status='completed').count()
    
    deposit = Deposit.query.filter_by(player_id=current_user.id).first()
    withdraw_balance = deposit.amount if deposit else 0

    wait_orders = Order.query.filter_by(player_id=current_user.id, status='pending_accept').order_by(Order.create_time.desc()).limit(5).all()
    return render_template('player/index.html',
                           wait_accept_count=wait_accept_count,
                           running_count=running_count,
                           finish_count=finish_count,
                           withdraw_balance=withdraw_balance,
                           wait_orders=wait_orders)

@player_bp.route('/online')
@login_required
@player_required
def online():
    return render_template('player/online.html')

@player_bp.route('/order/list')
@login_required
@player_required
def order_list():
    order_no = request.args.get('order_no','').strip()
    status = request.args.get('status','')

    query = Order.query.filter_by(player_id=current_user.id)
    if order_no:
        query = query.filter(Order.order_no.like(f'%{order_no}%'))
    if status:
        query = query.filter_by(status=status)

    status_options = [
        {'value':'','label':'全部状态','selected':status==''},
        {'value':'pending_accept','label':'待接单','selected':status=='pending_accept'},
        {'value':'playing','label':'进行中','selected':status=='playing'},
        {'value':'completed','label':'已完成','selected':status=='completed'},
        {'value':'cancelled','label':'已取消','selected':status=='cancelled'},
    ]
    orders = query.order_by(Order.create_time.desc()).all()
    return render_template('player/order_list.html', orders=orders, status_options=status_options, order_no=order_no)


@player_bp.route('/order/<int:order_id>')
@login_required
@player_required
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    if order.player_id != current_user.id:
        flash('无权查看该订单','danger')
        return redirect(url_for('player.order_list'))
    return render_template('player/order_detail.html', order=order)


@player_bp.route('/order/<int:order_id>/accept', methods=['POST'])
@login_required
@player_required
def order_accept(order_id):
    order = Order.query.get_or_404(order_id)
    if order.player_id != current_user.id:
        flash('无权操作','danger')
        return redirect(url_for('player.order_list'))
    if order.status != 'pending_accept':
        flash('订单状态不允许接单','warning')
        return redirect(url_for('player.order_detail', order_id=order.id))
    
    order.status = 'playing'
    order.accept_time = datetime.now()
    current_user.online_status = 'busy'
    db.session.commit()
    socketio.emit('order_accepted', {
        'order_no': order.order_no,
        'player_name': current_user.nickname,
        'message': '打手已接单'
    }, room=f'customer_{order.customer_id}')
    flash('接单成功！','success')
    # 参数名要和 player/order_detail.html 里的 open_chat 判断保持一致
    return redirect(url_for('player.order_detail', order_id=order.id, open_chat=1))



@player_bp.route('/order/<int:order_id>/finish', methods=['POST'])
@login_required
@player_required
def order_finish(order_id):
    order = Order.query.get_or_404(order_id)
    if order.player_id != current_user.id:
        flash('无权操作','danger')
        return redirect(url_for('player.order_list'))
    if order.status != 'playing':
        flash('订单状态不允许完成','warning')
        return redirect(url_for('player.order_detail', order_id=order.id))
    
    order.status = 'pending_confirm'
    order.finish_time = datetime.now()
    current_user.online_status = 'online'
    db.session.commit()
    socketio.emit('order_finished', {
        'order_no': order.order_no,
        'message': '打手已提交完成，请确认'
    }, room=f'customer_{order.customer_id}')
    flash('订单已提交完成，等待老板确认','success')
    return redirect(url_for('player.order_detail', order_id=order.id))


@player_bp.route('/profile', methods=['GET','POST'])
@login_required
@player_required
def profile():
    if request.method == 'POST':
        unit_price = request.form.get('unit_price', type=float)
        online_status = request.form.get('online_status', 'offline')
        if unit_price is None or not isfinite(unit_price) or unit_price < 0:
            flash('单价必须是大于或等于0的有效数字', 'warning')
            return redirect(url_for('player.profile'))
        if online_status not in {'online', 'offline'}:
            flash('在线状态无效', 'warning')
            return redirect(url_for('player.profile'))

        current_user.nickname = request.form.get('nickname','').strip()
        current_user.game_skills = request.form.get('game_skills','').strip()
        current_user.unit_price = unit_price
        current_user.online_status = online_status
        db.session.commit()
        flash('资料保存成功','success')
        return redirect(url_for('player.profile'))
    return render_template('player/profile.html')
