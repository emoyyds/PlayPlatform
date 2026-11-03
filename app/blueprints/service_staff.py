from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from ..decorators import service_required
from ..extensions import db
from ..models.order import Order

service_bp = Blueprint('service', __name__)

@service_bp.route('/')
@login_required
@service_required
def index():
    return render_template('service/index.html')

@service_bp.route('/after_sale')
@login_required
@service_required
def after_sale_list():
    """售后列表"""
    orders = Order.query.filter(Order.after_sale_status != 'none')\
        .order_by(Order.create_time.desc()).all()
    return render_template('service/after_sale_list.html', orders=orders)

@service_bp.route('/after_sale/<int:order_id>/process', methods=['POST'])
@login_required
@service_required
def process_after_sale(order_id):
    """处理售后"""
    order = Order.query.get_or_404(order_id)
    action = request.form.get('action', '')
    remark = request.form.get('remark', '')
    
    if action == 'agree':
        # 同意退款
        refund = order.refund_amount
        order.customer.wallet.balance += refund
        order.status = 'refunded'
        order.after_sale_status = 'closed'
        flash('已同意退款', 'success')
    elif action == 'reject':
        order.after_sale_status = 'closed'
        order.status = 'completed'
        flash('已驳回售后申请', 'info')
    
    db.session.commit()
    return redirect(url_for('service.after_sale_list'))
@service_bp.route('/contact')
def contact():
    """联系客服页面"""
    return render_template('service/contact.html')
