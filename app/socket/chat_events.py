from flask import request
from flask_socketio import join_room
from flask_login import current_user
from ..extensions import db
from ..models.chat import ChatMessage, GroupMember
from ..utils.keyword_filter import filter_keywords

def register_chat_events(sio):
    @sio.on('join_group')
    def handle_join(data):
        if not isinstance(data, dict):
            return
        group_id = data.get('group_id')
        if not current_user.is_authenticated or not group_id:
            return

        member = GroupMember.query.filter_by(group_id=group_id, user_id=current_user.id).first()
        if not member and current_user.role != 'admin':
            return

        join_room(str(group_id))
        sio.emit('system_message', {
            'content': f'{current_user.nickname or current_user.username} 加入了群聊'
        }, room=str(group_id))

    @sio.on('send_message')
    def handle_message(data):
        if not isinstance(data, dict):
            return
        group_id = data.get('group_id')
        content = data.get('content', '')
        if not isinstance(content, str):
            return
        content = content.strip()

        if not current_user.is_authenticated or not group_id or not content:
            return

        member = GroupMember.query.filter_by(group_id=group_id, user_id=current_user.id).first()
        if not member and current_user.role != 'admin':
            return

        # 关键词过滤（防私单）
        filtered_content, is_blocked = filter_keywords(content)

        # 保存消息
        msg = ChatMessage(
            group_id=group_id,
            sender_id=current_user.id,
            content=filtered_content,
            is_blocked=is_blocked
        )
        db.session.add(msg)
        db.session.commit()

        if not is_blocked:
            sio.emit('new_message', {
                'group_id': str(group_id),
                'sender_id': current_user.id,
                'sender_name': current_user.nickname or current_user.username,
                'sender_avatar': current_user.avatar,
                'content': filtered_content,
                'time': msg.send_time.strftime('%H:%M:%S')
            }, room=str(group_id))
        else:
            # 只提示发送者本人，不能广播给其他在线用户
            sio.emit('message_blocked', {'reason': '消息包含违规联系方式，已被拦截'},
                     to=request.sid)

    # 新增：加载历史消息
    @sio.on('load_history')
    def handle_load_history(data):
        if not isinstance(data, dict):
            return
        group_id = data.get('group_id')
        if not current_user.is_authenticated or not group_id:
            return
        # 权限校验：必须是群成员或者admin
        member = GroupMember.query.filter_by(group_id=group_id, user_id=current_user.id).first()
        if not member and current_user.role != 'admin':
            return

        # 查询未屏蔽消息，按时间升序
        msgs = ChatMessage.query.filter_by(group_id=group_id, is_blocked=False)\
            .order_by(ChatMessage.send_time.asc()).all()

        msg_list = []
        for m in msgs:
            msg_list.append({
                "sender_id": m.sender_id,
                "sender_name": m.sender.nickname or m.sender.username,
                "sender_avatar": m.sender.avatar,
                "content": m.content,
                "time": m.send_time.strftime('%H:%M:%S')
            })
        sio.emit("history_msg", msg_list, to=request.sid)
