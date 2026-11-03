from flask_socketio import join_room
from flask_login import current_user
from ..extensions import db

def register_notify_events(sio):
    @sio.on('join_user_room')
    def handle_join_user(data=None):
        """用户加入个人通知房间"""
        if current_user.is_authenticated:
            room = f'{current_user.role}_{current_user.id}'
            join_room(room)
    
    @sio.on('set_online')
    def handle_set_online(data):
        """打手设置在线状态"""
        if not current_user.is_authenticated or current_user.role != 'player':
            return {'success': False}
        if not isinstance(data, dict):
            return {'success': False}

        status = data.get('status')
        if status not in {'online', 'busy', 'offline'}:
            return {'success': False}

        current_user.online_status = status
        db.session.commit()
        sio.emit('player_status_change', {
            'player_id': current_user.id,
            'status': status
        }, room='order_hall')
        return {'success': True}
