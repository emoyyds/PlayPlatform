from datetime import datetime
from math import isfinite
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from ..extensions import db, socketio
from ..decorators import customer_required, player_required, service_required
from ..models.order import Order
from ..models.user import User
from ..models.chat import ChatGroup, GroupMember
from ..models.finance import Wallet, Transaction

order_bp = Blueprint('order', __name__)

# ========== 老板端 ==========
@order_bp.route('/create', methods=['GET', 'POST'])
@login_required
@customer_required
def create_order():
    """老板下单页面"""
    # 前置：确保钱包存在
    if not current_user.wallet:
        wallet = Wallet(user_id=current_user.id)
        db.session.add(wallet)
        db.session.commit()
    
    if request.method == 'POST':
        player_id = request.form.get('player_id', type=int)
        game = request.form.get('game', '').strip()
        mode = request.form.get('mode', 'per_round')
        quantity = request.form.get('quantity', type=float, default=1)
        if (not game or mode not in {'per_round', 'per_hour'} or
                not isfinite(quantity) or quantity <= 0):
            flash('订单信息无效，请检查游戏、计费模式和数量', 'warning')
            return redirect(url_for('order.create_order', player_id=player_id or ''))
        
        player = User.query.get_or_404(player_id)
        if player.role != 'player' or player.status != 'normal':
            flash('打手不存在或不可用', 'danger')
            return redirect(url_for('order.player_list'))
        if (player.unit_price is None or not isfinite(player.unit_price) or
                player.unit_price < 0):
            flash('打手单价无效，暂时无法下单', 'danger')
            return redirect(url_for('order.player_list'))
        
        total_amount = round(player.unit_price * quantity, 2)
        
        # 余额校验
        if current_user.wallet.balance < total_amount:
            flash('余额不足，请先充值', 'warning')
            return redirect(url_for('finance.recharge'))
        
        try:
            # 创建订单
            order = Order(
                customer_id=current_user.id,
                player_id=player_id,
                shop_owner_id=None,  # 取消硬编码，允许为空
                game=game,
                mode=mode,
                quantity=quantity,
                unit_price=player.unit_price,
                total_amount=total_amount,
                status='pending_accept'
            )
            db.session.add(order)
            db.session.flush()
            
            # 冻结老板余额
            wallet = current_user.wallet
            wallet.balance -= total_amount
            wallet.frozen_amount += total_amount
            
            # 流水记录
            tx = Transaction(
                user_id=current_user.id,
                type='order_pay',
                amount=-total_amount,
                balance_before=wallet.balance + total_amount,
                balance_after=wallet.balance,
                order_id=order.id,
                remark=f'下单冻结：{game} {quantity}局'
            )
            db.session.add(tx)
            
            # 创建订单群（幂等：有就不重复创建）
            if not order.chat_group:
                group = ChatGroup(group_name=f'订单群-{order.order_no}', order_id=order.id)
                db.session.add(group)
                db.session.flush()
                
                members = [
                    GroupMember(group_id=group.id, user_id=current_user.id),
                    GroupMember(group_id=group.id, user_id=player_id),
                ]
                # 客服默认入群（取第一个客服账号）
                service_user = User.query.filter_by(role='service').first()
                if service_user:
                    members.append(GroupMember(group_id=group.id, user_id=service_user.id))
                
                db.session.add_all(members)
            
            db.session.commit()
            
            # 推送新订单通知
            socketio.emit('new_order', {
                'order_no': order.order_no,
                'game': game,
                'amount': total_amount,
                'message': '您有新的订单待接单'
            }, room=f'player_{player_id}')
            
            flash('订单已创建，等待打手接单', 'success')
            return redirect(url_for('order.detail', order_id=order.id))
        
        except Exception as e:
            db.session.rollback()
            flash(f'下单失败：{str(e)}', 'danger')
            return redirect(url_for('order.player_list'))
    
    # GET：加载可接单打手
    players = User.query.filter_by(role='player', status='normal', online_status='online').all()
    selected_player_id = request.args.get('player_id', type=int, default=0)
    return render_template('customer/create_order.html', players=players, selected_player_id=selected_player_id)

@order_bp.route('/player/list')
@login_required
@customer_required
def player_list():
    """打手列表（支持筛选）"""
    query = User.query.filter_by(role='player', status='normal')
    
    # 获取筛选参数
    keyword = request.args.get('keyword', '').strip()
    game = request.args.get('game', '').strip()
    price = request.args.get('price', '')
    rating = request.args.get('rating', '')
    online_only = bool(request.args.get('online_only'))
    
    # 关键词搜索
    if keyword:
        query = query.filter(User.nickname.like(f'%{keyword}%'))
    
    # 游戏筛选
    if game:
        query = query.filter(User.game_skills.like(f'%{game}%'))
    
    # 价格筛选
    if price == '0-20':
        query = query.filter(User.unit_price < 20)
    elif price == '20-50':
        query = query.filter(User.unit_price.between(20, 50))
    elif price == '50-100':
        query = query.filter(User.unit_price.between(50, 100))
    elif price == '100+':
        query = query.filter(User.unit_price > 100)
    
    # 评分筛选
    if rating:
        query = query.filter(User.rating >= float(rating))
    
    # 只看在线
    if online_only:
        query = query.filter_by(online_status='online')
    
    players = query.order_by(User.rating.desc()).all()
    
    # ========== 后端预计算所有选中状态，模板不做比较 ==========
    game_options = [
        {'value': '', 'label': '全部游戏', 'selected': game == ''},
        {'value': '王者荣耀', 'label': '王者荣耀', 'selected': game == '王者荣耀'},
        {'value': '和平精英', 'label': '和平精英', 'selected': game == '和平精英'},
        {'value': '英雄联盟', 'label': '英雄联盟', 'selected': game == '英雄联盟'},
    ]
    price_options = [
        {'value': '', 'label': '不限', 'selected': price == ''},
        {'value': '0-20', 'label': '20元以下', 'selected': price == '0-20'},
        {'value': '20-50', 'label': '20-50元', 'selected': price == '20-50'},
        {'value': '50-100', 'label': '50-100元', 'selected': price == '50-100'},
        {'value': '100+', 'label': '100元以上', 'selected': price == '100+'},
    ]
    rating_options = [
        {'value': '', 'label': '不限', 'selected': rating == ''},
        {'value': '4.5', 'label': '4.5分以上', 'selected': rating == '4.5'},
        {'value': '4.0', 'label': '4.0分以上', 'selected': rating == '4.0'},
    ]
    
    return render_template('customer/player_list.html',
                           players=players,
                           keyword=keyword,
                           game_options=game_options,
                           price_options=price_options,
                           rating_options=rating_options,
                           online_only=online_only)

@order_bp.route('/my')
@login_required
def my_orders():
    """我的订单（通用）"""
    if current_user.role == 'customer':
        query = Order.query.filter_by(customer_id=current_user.id)
    elif current_user.role == 'player':
        query = Order.query.filter_by(player_id=current_user.id)
    else:
        query = Order.query

    status = request.args.get('status', '').strip()
    order_no = request.args.get('order_no', '').strip()
    if status:
        query = query.filter_by(status=status)
    if order_no:
        query = query.filter(Order.order_no.like(f'%{order_no}%'))

    orders = query.order_by(Order.create_time.desc()).all()
    return render_template('order/list.html', orders=orders)

@order_bp.route('/<int:order_id>')
@login_required
def detail(order_id):
    """订单详情"""
    order = Order.query.get_or_404(order_id)
    # 权限校验
    if current_user.role not in ['admin', 'service']:
        if current_user.id != order.customer_id and current_user.id != order.player_id:
            return '无权访问', 403
    return render_template('order/detail.html', order=order)

# ========== 打手端 ==========
@order_bp.route('/hall')
@login_required
@player_required
def order_hall():
    """接单大厅"""
    orders = Order.query.filter_by(status='pending_accept').order_by(Order.create_time.desc()).all()
    return render_template('player/order_hall.html', orders=orders)

@order_bp.route('/<int:order_id>/accept')
@login_required
@player_required
def accept_order(order_id):
    """接单"""
    order = Order.query.get_or_404(order_id)
    if order.status != 'pending_accept':
        flash('订单状态异常', 'danger')
        return redirect(url_for('order.order_hall'))
    if order.player_id != current_user.id:
        flash('不是分配给您的订单', 'danger')
        return redirect(url_for('order.order_hall'))
    
    order.status = 'playing'
    order.accept_time = datetime.now()
    current_user.online_status = 'busy'
    db.session.commit()
    
    # 通知老板
    socketio.emit('order_accepted', {
        'order_no': order.order_no,
        'player_name': current_user.nickname,
        'message': '打手已接单'
    }, room=f'customer_{order.customer_id}')
    
    flash('接单成功，请进入订单群开始服务', 'success')
    return redirect(url_for('player.order_detail', order_id=order.id, open_chat=1))

@order_bp.route('/<int:order_id>/finish')
@login_required
@player_required
def finish_order(order_id):
    """提交完成"""
    order = Order.query.get_or_404(order_id)
    if order.status != 'playing' or order.player_id != current_user.id:
        flash('订单状态异常', 'danger')
        return redirect(url_for('order.my_orders'))
    
    order.status = 'pending_confirm'
    order.finish_time = datetime.now()
    current_user.online_status = 'online'
    db.session.commit()
    
    # 通知老板确认
    socketio.emit('order_finished', {
        'order_no': order.order_no,
        'message': '打手已提交完成，请确认'
    }, room=f'customer_{order.customer_id}')
    
    flash('已提交完成，等待老板确认', 'success')
    return redirect(url_for('order.detail', order_id=order.id))

# ========== 老板确认与评价 ==========
@order_bp.route('/<int:order_id>/confirm')
@login_required
@customer_required
def confirm_order(order_id):
    """确认完成并结算"""
    order = Order.query.get_or_404(order_id)
    if order.status != 'pending_confirm' or order.customer_id != current_user.id:
        flash('订单状态异常', 'danger')
        return redirect(url_for('order.my_orders'))
    
    order.status = 'completed'
    order.settle_time = datetime.now()
    
    # 解冻老板金额，结算给打手
    customer_wallet = current_user.wallet
    customer_wallet.frozen_amount -= order.total_amount
    
    player_wallet = User.query.get(order.player_id).wallet
    # 平台抽成20%
    platform_fee = order.total_amount * 0.2
    player_income = order.total_amount - platform_fee
    player_wallet.balance += player_income
    player_wallet.total_income += player_income
    
    # 流水
    tx_player = Transaction(
        user_id=order.player_id,
        type='order_income',
        amount=player_income,
        balance_before=player_wallet.balance - player_income,
        balance_after=player_wallet.balance,
        order_id=order.id,
        remark=f'订单结算：{order.game}'
    )
    db.session.add(tx_player)
    
    # 打手数据统计
    player = User.query.get(order.player_id)
    player.total_orders += 1
    
    db.session.commit()
    flash('订单已确认，款项已结算给打手', 'success')
    return redirect(url_for('order.evaluate', order_id=order.id))

@order_bp.route('/<int:order_id>/evaluate', methods=['GET', 'POST'])
@login_required
@customer_required
def evaluate(order_id):
    """评价打手"""
    order = Order.query.get_or_404(order_id)
    # 只有订单所属老板才能评价，否则任何老板都能给别人的订单打分
    if order.customer_id != current_user.id:
        flash('无权评价该订单', 'danger')
        return redirect(url_for('order.my_orders'))

    if request.method == 'POST':
        score = request.form.get('score', type=int, default=5)
        score = min(5, max(1, score))
        content = request.form.get('content', '').strip()
        
        order.evaluation_score = score
        order.evaluation_content = content
        order.evaluation_time = datetime.now()
        
        # 更新打手平均分：只统计“已评价”的订单，
        # 未评价订单若按 5 分计入会把评分虚高
        player = User.query.get(order.player_id)
        rated_orders = Order.query.filter(
            Order.player_id == player.id,
            Order.evaluation_score.isnot(None)
        ).all()
        if rated_orders:
            total_score = sum(o.evaluation_score for o in rated_orders)
            player.rating = round(total_score / len(rated_orders), 1)
        
        db.session.commit()
        flash('评价成功', 'success')
        return redirect(url_for('order.detail', order_id=order.id))
    
    return render_template('order/evaluate.html', order=order)

# ========== 售后 ==========
@order_bp.route('/<int:order_id>/after_sale', methods=['GET', 'POST'])
@login_required
def after_sale(order_id):
    """申请售后"""
    order = Order.query.get_or_404(order_id)
    if current_user.id != order.customer_id and current_user.role not in ['service', 'admin']:
        return '无权访问', 403
    
    if request.method == 'POST':
        reason = request.form.get('reason', '').strip()
        refund_amount = request.form.get('refund_amount', type=float)
        if (not reason or refund_amount is None or not isfinite(refund_amount) or
                refund_amount < 0 or refund_amount > (order.total_amount or 0)):
            flash('请填写售后原因和有效的退款金额', 'warning')
            return redirect(url_for('order.after_sale', order_id=order.id))
        
        order.after_sale_status = 'applying'
        order.after_sale_reason = reason
        order.refund_amount = refund_amount
        order.status = 'after_sale'
        db.session.commit()
        
        flash('售后申请已提交，客服将尽快处理', 'info')
        return redirect(url_for('order.detail', order_id=order.id))
    
    return render_template('order/after_sale.html', order=order)
