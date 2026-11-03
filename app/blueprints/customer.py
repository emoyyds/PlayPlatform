from flask import Blueprint, render_template
from flask_login import login_required, current_user
from ..decorators import customer_required
from ..models.order import Order
from ..models.user import User

customer_bp = Blueprint('customer', __name__)

@customer_bp.route('/')
@login_required
@customer_required
def index():
    # 待办订单统计
    pending_count = Order.query.filter_by(customer_id=current_user.id, status='playing').count()
    confirm_count = Order.query.filter_by(customer_id=current_user.id, status='pending_confirm').count()
    
    # 推荐打手：评分前3的在线打手
    recommend_players = User.query.filter_by(role='player', status='normal', online_status='online')\
        .order_by(User.rating.desc()).limit(3).all()
    
    return render_template('customer/index.html',
                           pending_count=pending_count,
                           confirm_count=confirm_count,
                           recommend_players=recommend_players)
