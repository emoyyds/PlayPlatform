from flask_socketio import SocketIO

def register_status_events(socketio: SocketIO):
    @socketio.on("user_status")
    def handle_user_status(data):
        print("用户状态", data)
