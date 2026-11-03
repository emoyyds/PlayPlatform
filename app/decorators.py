from functools import wraps
from flask import flash, redirect, url_for
from flask_login import current_user

def role_required(allow_roles):
    """
    支持单个角色或者多个角色传入
    @role_required("player")
    @role_required(["admin","player"])
    """
    if isinstance(allow_roles, str):
        allow_roles = [allow_roles]

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 1. 判断是否登录
            if not current_user.is_authenticated:
                flash('请先登录', 'warning')
                return redirect(url_for('auth.login'))

            # 2. 角色字段校验
            if not hasattr(current_user, 'role') or not current_user.role:
                flash('用户角色异常，请重新登录', 'danger')
                return redirect(url_for('auth.login'))

            # 3. 判断当前用户角色是否在允许列表
            if current_user.role not in allow_roles:
                flash('权限不足，无法访问该页面', 'danger')
                # 自动跳转到【该用户自己的首页】
                role_map = {
                    'player': 'player.index',
                    'customer': 'customer.index',
                    'admin': 'admin.index',
                    'shop_owner': 'shop_owner.index',
                    'service': 'service.index',
                }
                target_endpoint = role_map.get(current_user.role, "main.index")
                return redirect(url_for(target_endpoint))

            # 校验通过，正常访问
            return f(*args, **kwargs)
        return decorated_function
    return decorator


# 快捷装饰器
player_required = role_required("player")
customer_required = role_required("customer")
admin_required = role_required("admin")
shop_owner_required = role_required("shop_owner")
service_required = role_required("service")
