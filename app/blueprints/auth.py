from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from ..extensions import db
from ..models.user import User
from ..models.finance import Wallet, Deposit

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            if user.status == 'forbidden':
                flash('账号已被封禁', 'danger')
                return render_template('auth/login.html')
            # 先清理旧会话，避免多账号切换污染
            logout_user()
            login_user(user, remember=True)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        else:
            flash('用户名或密码错误', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        role = request.form.get('role', 'customer')
        nickname = request.form.get('nickname', '').strip()

        if not username or not password:
            flash('用户名和密码不能为空', 'warning')
        elif password != confirm:
            flash('两次密码不一致', 'warning')
        elif role not in {'customer', 'player', 'shop_owner', 'service'}:
            flash('注册角色无效', 'warning')
        elif User.query.filter_by(username=username).first():
            flash('用户名已存在', 'warning')
        else:
            # 创建用户
            user = User(username=username, role=role, nickname=nickname or username)
            user.set_password(password)
            db.session.add(user)
            db.session.flush()  # 先获取用户ID

            # 注册自动创建钱包
            wallet = Wallet(user_id=user.id)
            db.session.add(wallet)

            # 打手账号自动创建保证金记录
            if role == 'player':
                deposit = Deposit(player_id=user.id)
                db.session.add(deposit)

            db.session.commit()
            flash('注册成功，请登录', 'success')
            return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('已退出登录', 'info')
    return redirect(url_for('auth.login'))
