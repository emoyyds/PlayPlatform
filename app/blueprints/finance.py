from datetime import datetime
from decimal import Decimal
from math import isfinite
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..extensions import db
from ..decorators import player_required
from ..models.finance import Wallet, Deposit, RechargeRecord, WithdrawRecord, Transaction
from ..models.user import User

finance_bp = Blueprint('finance', __name__)

# ========== 钱包通用 ==========
@finance_bp.route('/wallet')
@login_required
def wallet():
    """钱包首页"""
    wallet = Wallet.query.filter_by(user_id=current_user.id).first()
    if not wallet:
        wallet = Wallet(user_id=current_user.id)
        db.session.add(wallet)
        db.session.commit()
    
    transactions = Transaction.query.filter_by(user_id=current_user.id)\
        .order_by(Transaction.create_time.desc()).limit(20).all()
    return render_template('finance/wallet.html', wallet=wallet, transactions=transactions)

@finance_bp.route('/recharge', methods=['GET', 'POST'])
@login_required
def recharge():
    """模拟充值"""
    if request.method == 'POST':
        amount = request.form.get('amount', type=float, default=0)
        if not isfinite(amount) or amount <= 0:
            flash('充值金额必须大于0', 'warning')
            return redirect(url_for('finance.recharge'))
        
        wallet = current_user.wallet
        if not wallet:
            wallet = Wallet(user_id=current_user.id)
            db.session.add(wallet)
            db.session.flush()
        
        wallet.balance += amount
        wallet.total_income += amount
        
        record = RechargeRecord(user_id=current_user.id, amount=amount, status='success')
        tx = Transaction(
            user_id=current_user.id,
            type='recharge',
            amount=amount,
            balance_before=wallet.balance - amount,
            balance_after=wallet.balance,
            remark='账户充值'
        )
        db.session.add_all([record, tx])
        
        # 累计消费升级会员
        if current_user.role == 'customer':
            current_user.total_spent += amount
            if current_user.total_spent >= 1000:
                current_user.member_level = 'gold'
            elif current_user.total_spent >= 300:
                current_user.member_level = 'silver'
        
        db.session.commit()
        flash(f'充值成功 {amount} 元', 'success')
        return redirect(url_for('finance.wallet'))
    
    return render_template('finance/recharge.html')

# ========== 打手保证金 ==========
@finance_bp.route('/deposit')
@login_required
@player_required
def deposit_info():
    """保证金详情"""
    deposit = Deposit.query.filter_by(player_id=current_user.id).first()
    if not deposit:
        deposit = Deposit(player_id=current_user.id, amount=0, level='low')
        db.session.add(deposit)
        db.session.commit()
    return render_template('finance/deposit.html', deposit=deposit)

@finance_bp.route('/deposit/pay', methods=['POST'])
@login_required
@player_required
def deposit_pay():
    """缴纳保证金"""
    amount = request.form.get('amount', type=float, default=0)
    level = request.form.get('level', 'low')
    
    if not isfinite(amount) or amount <= 0:
        flash('保证金金额必须大于0', 'warning')
        return redirect(url_for('finance.deposit_info'))

    wallet = current_user.wallet
    if not wallet:
        wallet = Wallet(user_id=current_user.id)
        db.session.add(wallet)
        db.session.flush()

    if wallet.balance < amount:
        flash('余额不足', 'danger')
        return redirect(url_for('finance.deposit_info'))
    
    deposit = current_user.deposit
    if not deposit:
        deposit = Deposit(player_id=current_user.id)
        db.session.add(deposit)
    
    wallet.balance -= amount
    deposit.amount = Decimal(str(deposit.amount or 0)) + Decimal(str(amount))
    deposit.level = level
    deposit.status = 'active'
    
    tx = Transaction(
        user_id=current_user.id,
        type='deposit_pay',
        amount=-amount,
        balance_before=wallet.balance + amount,
        balance_after=wallet.balance,
        remark=f'缴纳保证金（{level}档）'
    )
    db.session.add(tx)
    db.session.commit()
    
    flash('保证金缴纳成功', 'success')
    return redirect(url_for('finance.deposit_info'))

@finance_bp.route('/deposit/refund', methods=['POST'])
@login_required
@player_required
def deposit_refund():
    """申请退还保证金"""
    deposit = current_user.deposit
    # 历史数据里可能根本没有保证金记录，必须先判空再取字段
    if not deposit or deposit.status != 'active' or (deposit.amount or 0) <= 0:
        flash('无可退还保证金', 'warning')
        return redirect(url_for('finance.deposit_info'))
    
    amount = float(deposit.amount)
    wallet = current_user.wallet
    if not wallet:
        wallet = Wallet(user_id=current_user.id)
        db.session.add(wallet)
        db.session.flush()
    wallet.balance += amount
    deposit.amount = Decimal('0.00')
    deposit.status = 'refunded'
    deposit.refund_time = datetime.now()
    
    tx = Transaction(
        user_id=current_user.id,
        type='deposit_refund',
        amount=amount,
        balance_before=wallet.balance - amount,
        balance_after=wallet.balance,
        remark='保证金退还'
    )
    db.session.add(tx)
    db.session.commit()
    
    flash('保证金已退还至钱包', 'success')
    return redirect(url_for('finance.deposit_info'))

# ========== 提现 ==========
@finance_bp.route('/withdraw', methods=['GET', 'POST'])
@login_required
def withdraw():
    """提现申请"""
    if request.method == 'POST':
        amount = request.form.get('amount', type=float, default=0)
        account = request.form.get('account', '').strip()

        # 用户可能还没有钱包记录，先补一个，避免 NoneType.balance 报错
        wallet = current_user.wallet
        if not wallet:
            wallet = Wallet(user_id=current_user.id)
            db.session.add(wallet)
            db.session.flush()

        if not isfinite(amount) or amount <= 0:
            flash('提现金额必须大于0', 'warning')
        elif amount > wallet.balance:
            flash('余额不足', 'danger')
        elif amount < 10:
            flash('最低提现10元', 'warning')
        else:
            fee = amount * 0.01 if amount > 100 else 0
            real_amount = amount - fee
            
            wallet.balance -= amount
            wallet.total_expend += amount
            
            record = WithdrawRecord(
                user_id=current_user.id,
                amount=amount,
                fee=fee,
                real_amount=real_amount,
                account_info=account,
                status='pending'
            )
            tx = Transaction(
                user_id=current_user.id,
                type='withdraw',
                amount=-amount,
                balance_before=wallet.balance + amount,
                balance_after=wallet.balance,
                remark='提现申请'
            )
            db.session.add_all([record, tx])
            db.session.commit()
            
            flash('提现申请已提交，T+1工作日到账', 'success')
            return redirect(url_for('finance.wallet'))
    
    records = WithdrawRecord.query.filter_by(user_id=current_user.id)\
        .order_by(WithdrawRecord.create_time.desc()).limit(10).all()
    return render_template('finance/withdraw.html', records=records)
