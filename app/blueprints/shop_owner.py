from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from ..decorators import shop_owner_required
from ..extensions import db
from ..models.finance import Deposit, Wallet
from ..models.user import User

shop_owner_bp = Blueprint('shop_owner', __name__)

@shop_owner_bp.route('/')
@login_required
@shop_owner_required
def index():
    return render_template('shop_owner/index.html')

@shop_owner_bp.route('/players')
@login_required
@shop_owner_required
def player_manage():
    """打手管理"""
    players = User.query.filter_by(role='player').all()
    return render_template('shop_owner/player_manage.html', players=players)

@shop_owner_bp.route('/player/add', methods=['POST'])
@login_required
@shop_owner_required
def add_player():
    """添加打手"""
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '123456')
    nickname = request.form.get('nickname', '').strip()
    unit_price = request.form.get('unit_price', type=float, default=20)
    
    if not username:
        flash('用户名不能为空', 'warning')
    elif User.query.filter_by(username=username).first():
        flash('用户名已存在', 'danger')
    else:
        player = User(
            username=username,
            role='player',
            nickname=nickname or username,
            unit_price=unit_price
        )
        player.set_password(password)
        db.session.add(player)
        db.session.flush()
        db.session.add_all([
            Wallet(user_id=player.id),
            Deposit(player_id=player.id),
        ])
        db.session.commit()
        flash('打手添加成功', 'success')
    
    return redirect(url_for('shop_owner.player_manage'))
