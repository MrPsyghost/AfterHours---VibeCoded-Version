from flask import Flask, request, jsonify
from flask_socketio import SocketIO, emit
from registry import MeetingRegistry
from tunnel import Tunnel
from config import SERVER_PORT
from moderation import Moderation

import logging

logging.getLogger("werkzeug").setLevel(logging.ERROR)

registry = None
tunnel = Tunnel(SERVER_PORT)

MEETING_CODE = None
MEETING_ROOM = "afterhours"

app = Flask(__name__)

socketio = SocketIO(
    app,
    async_mode="threading",
    cors_allowed_origins=[
        "http://localhost:5000",
        "http://127.0.0.1:5000",
        "https://afterhours-mpg.netlify.app"
    ],
    ping_timeout=60,
    ping_interval=25,
    logger=False,
    engineio_logger=False
)

users: dict = {}

moderation = Moderation(
    socketio,
    users,
    MEETING_ROOM
)


@app.route("/")
def home():
    return jsonify({
        "service": "AfterHours Server",
        "status": "online"
    })


@app.route("/health")
def health():
    return jsonify({
        "online": True
    })


@socketio.on("connect")
def handle_connect():
    print(f"Connected: {request.sid}")


@socketio.on("disconnect")
def handle_disconnect():
    moderation.disconnect(request.sid)


@socketio.on("join")
def handle_join(data):
    sid = request.sid

    if not isinstance(data, dict):
        return

    username = str(data.get("username", "")).strip()
    code = str(data.get("code", "")).strip()

    if MEETING_CODE is None or code != MEETING_CODE:
        emit("join_error", {
            "message": "Invalid meeting code."
        })
        return

    if not username or len(username) > 32:
        emit("join_error", {
            "message": "Invalid username."
        })
        return

    moderation.request_join(sid, username)


def forward_signal(event, data, field):
    if not isinstance(data, dict):
        return

    sender = request.sid
    target = data.get("target")

    with moderation.lock:
        if sender not in users:
            return

        if not isinstance(target, str):
            return

        if target not in users or target == sender:
            return

        if field not in data:
            return

        emit(event, {
            "sender": sender,
            field: data[field]
        }, to=target)


@socketio.on("offer")
def handle_offer(data):
    forward_signal("offer", data, "offer")


@socketio.on("answer")
def handle_answer(data):
    forward_signal("answer", data, "answer")


@socketio.on("ice_candidate")
def handle_ice_candidate(data):
    forward_signal("ice_candidate", data, "candidate")


def broadcast_status(sid):
    with moderation.lock:
        if sid not in users:
            return

        emit("user_status", {
            "id": sid,
            "muted": users[sid]["muted"],
            "camera": users[sid]["camera"]
        }, to=MEETING_ROOM)


@socketio.on("mic_status")
def handle_mic_status(data):
    sid = request.sid

    if not isinstance(data, dict):
        return

    if not isinstance(data.get("muted"), bool):
        return

    with moderation.lock:
        if sid not in users:
            return

        users[sid]["muted"] = data["muted"]

        broadcast_status(sid)


@socketio.on("camera_status")
def handle_camera_status(data):
    sid = request.sid

    if not isinstance(data, dict):
        return

    if not isinstance(data.get("camera"), bool):
        return

    with moderation.lock:
        if sid not in users:
            return

        users[sid]["camera"] = data["camera"]

        broadcast_status(sid)


if __name__ == "__main__":
    try:
        print("=" * 40)
        print("          AFTERHOURS SERVER")
        print("            v0.1 BETA")
        print("=" * 40)

        moderation.configure_name()

        print("\nStarting AfterHours...")

        SERVER_URL = tunnel.start()

        registry = MeetingRegistry(SERVER_URL)

        MEETING_CODE = registry.register()

        registry.start()

        moderation.meeting_code = MEETING_CODE
        moderation.server_url = SERVER_URL
        moderation.server_port = SERVER_PORT

        print("=" * 40)
        print(f"Server Name  : {moderation.server_name}")
        print(f"Meeting Code : {MEETING_CODE}")
        print(f"Server URL   : {SERVER_URL}")
        print(f"Port         : {SERVER_PORT}")
        print("=" * 40)

        print("Waiting for participants...")

        moderation.start()

        socketio.run(
            app,
            host="127.0.0.1",
            port=SERVER_PORT,
            debug=False,
            use_reloader=False
        )

    except KeyboardInterrupt:
        print("\nShutting down AfterHours...")

    except Exception as error:
        print(f"[ERROR] {error}")

    finally:
        try:
            if registry is not None:
                registry.stop()
        finally:
            tunnel.stop()