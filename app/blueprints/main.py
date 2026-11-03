from flask import Blueprint, redirect, url_for
from flask_login import current_user

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    if not current_user.is_authenticated:
        return redirect(url_for('auth.login'))
    
    role_map = {
        'admin': '/admin',
        'shop_owner': '/shop',
        'player': '/player',
        'customer': '/customer',
        'service': '/service'
    }
    return redirect(role_map.get(current_user.role, '/customer'))
