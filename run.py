from app import create_app
from app.extensions import socketio
import os

app = create_app()

if __name__ == "__main__":
    # 优先读环境变量（F5调试会自动给），没有就固定5000
    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, debug=True, host="127.0.0.1", port=port)
