import itertools
import threading
import json
import os

from pathlib import Path
from prompt_toolkit import PromptSession
from prompt_toolkit.patch_stdout import patch_stdout


DEFAULT_SERVER_NAME = "AfterHours Meeting"
MAX_NAME_LENGTH = 48

SETTINGS_DIR = Path(
    os.getenv("LOCALAPPDATA") or Path.home()
) / "AfterHours"

SETTINGS_FILE = SETTINGS_DIR / "settings.json"


class Moderation:
    def __init__(self, socketio, users, room):
        self.socketio = socketio
        self.users = users
        self.room = room

        self.pending = {}
        self.ids = {}

        self.counter = itertools.count(1)
        self.lock = threading.RLock()
        self.locked = True

        self.server_name = self.load_name()

        self.meeting_code = None
        self.server_url = None
        self.server_port = None

    # ==========================
    # SERVER SETTINGS
    # ==========================

    @staticmethod
    def valid_name(name):
        return (
            isinstance(name, str)
            and 1 <= len(name.strip()) <= MAX_NAME_LENGTH
            and name.isprintable()
        )

    def load_name(self):
        try:
            if SETTINGS_FILE.exists():
                with open(
                    SETTINGS_FILE,
                    "r",
                    encoding="utf-8"
                ) as file:
                    settings = json.load(file)

                name = settings.get(
                    "server_name",
                    DEFAULT_SERVER_NAME
                )

                if self.valid_name(name):
                    return name.strip()

        except Exception as error:
            print(f"[WARNING] Could not load settings: {error}")

        return DEFAULT_SERVER_NAME

    def save_name(self):
        try:
            SETTINGS_DIR.mkdir(
                parents=True,
                exist_ok=True
            )

            temporary_file = SETTINGS_FILE.with_suffix(".tmp")

            with open(
                temporary_file,
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(
                    {
                        "server_name": self.server_name
                    },
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            temporary_file.replace(SETTINGS_FILE)

        except Exception as error:
            print(f"[WARNING] Could not save settings: {error}")

    def configure_name(self):
        while True:
            name = input(
                f"Server name [{self.server_name}]: "
            ).strip()

            if not name:
                name = self.server_name

            if not self.valid_name(name):
                print(
                    f"[ERROR] Server name must contain "
                    f"1-{MAX_NAME_LENGTH} printable characters."
                )
                continue

            self.server_name = name

            self.save_name()

            break

    def server_info(self):
        with self.lock:
            return {
                "name": self.server_name,
                "code": self.meeting_code,
                "locked": self.locked,
                "participants": len(self.users)
            }

    def send_server_info(self, sid):
        self.socketio.emit(
            "server_info",
            self.server_info(),
            to=sid
        )

    def broadcast_server_info(self):
        with self.lock:
            info = self.server_info()

            recipients = (
                set(self.users) | set(self.pending)
            )

            for sid in recipients:
                self.socketio.emit(
                    "server_info",
                    info,
                    to=sid
                )

    def rename(self, name):
        name = name.strip()

        if not self.valid_name(name):
            print(
                f"[ERROR] Server name must contain "
                f"1-{MAX_NAME_LENGTH} printable characters."
            )
            return

        with self.lock:
            old_name = self.server_name

            self.server_name = name

            self.save_name()

            self.broadcast_server_info()

        print(
            f"[OK] Server renamed: "
            f"{old_name} -> {name}"
        )

    def show_info(self):
        with self.lock:
            print("=" * 40)
            print(f"Server Name  : {self.server_name}")
            print(f"Meeting Code : {self.meeting_code}")
            print(f"Server URL   : {self.server_url}")
            print(f"Port         : {self.server_port}")
            print(f"Participants : {len(self.users)}")
            print(f"Pending      : {len(self.pending)}")
            print(
                f"Status       : "
                f"{'Locked' if self.locked else 'Unlocked'}"
            )
            print("=" * 40)

    # ==========================
    # JOIN REQUESTS
    # ==========================

    def request_join(self, sid, username):
        with self.lock:
            if sid in self.users or sid in self.pending:
                self.send_server_info(sid)
                return

            if self.locked and len(self.pending) >= 20:
                self.socketio.emit("join_error", {
                    "message": "The waiting room is full."
                }, to=sid)
                return

            uid = next(self.counter)

            self.ids[uid] = sid

            self.pending[sid] = {
                "username": username,
                "muted": True,
                "camera": False
            }

            self.send_server_info(sid)

            if not self.locked:
                self.admit(uid)
                return

            self.socketio.emit("waiting", {
                "message": "Waiting for host approval."
            }, to=sid)

            print(f"\n[REQUEST] #{uid} {username}")
            print(f"Type 'admit {uid}' or 'reject {uid}'")

    # ==========================
    # ADMISSION
    # ==========================

    def admit(self, uid):
        with self.lock:
            sid = self.ids.get(uid)

            if sid not in self.pending:
                print("[ERROR] Request not found.")
                return

            user = self.pending.pop(sid)

            self.users[sid] = user

            self.socketio.server.enter_room(
                sid,
                self.room,
                namespace="/"
            )

            self.socketio.emit("admitted", {
                "message": "You have been admitted."
            }, to=sid)

            self.broadcast_users()

            print(f"[OK] {user['username']} admitted.")

    def reject(self, uid):
        with self.lock:
            sid = self.ids.get(uid)

            if sid not in self.pending:
                print("[ERROR] Request not found.")
                return

            user = self.pending.pop(sid)

            self.ids.pop(uid, None)

            self.socketio.emit("join_error", {
                "message": "The host denied your request."
            }, to=sid)

            self.socketio.server.disconnect(
                sid,
                namespace="/"
            )

            print(f"[OK] {user['username']} rejected.")

    def kick(self, uid):
        with self.lock:
            sid = self.ids.get(uid)

            if sid not in self.users:
                print("[ERROR] Participant not found.")
                return

            user = self.users.pop(sid)

            self.ids.pop(uid, None)

            self.socketio.server.leave_room(
                sid,
                self.room,
                namespace="/"
            )

            self.socketio.emit("kicked", {
                "message": "You were removed by the host."
            }, to=sid)

            self.socketio.server.disconnect(
                sid,
                namespace="/"
            )

            self.broadcast_users()

            print(f"[OK] {user['username']} removed.")

    def disconnect(self, sid):
        with self.lock:
            user = self.users.pop(sid, None)

            self.pending.pop(sid, None)

            for uid, session in list(self.ids.items()):
                if session == sid:
                    self.ids.pop(uid, None)

            if user:
                self.broadcast_users()

                print(f"[LEFT] {user['username']}")

    # ==========================
    # PARTICIPANTS
    # ==========================

    def broadcast_users(self):
        with self.lock:
            self.socketio.emit(
                "update_users",
                self.users,
                to=self.room
            )

            self.broadcast_server_info()

    def show_users(self, pending=False):
        with self.lock:
            source = self.pending if pending else self.users

            print("-" * 40)

            if not source:
                print("No participants.")

            for uid, sid in self.ids.items():
                if sid in source:
                    print(
                        f"#{uid} - "
                        f"{source[sid]['username']}"
                    )

            print("-" * 40)

    # ==========================
    # HOST CONSOLE
    # ==========================

    def console(self):
        print("Type 'help' for host commands.")

        session = PromptSession()

        while True:
            try:
                with patch_stdout():
                    raw_command = session.prompt(
                        "afterhours> "
                    ).strip()

                if not raw_command:
                    continue

                command = raw_command.split()
                action = command[0].lower()

                if action == "help":
                    print("""
help          Show commands
info          Display server information
name          Display server name
rename NAME   Rename the server
list          List participants
pending       List join requests
admit ID      Admit participant
admit all     Admit all requests
reject ID     Reject request
kick ID       Remove participant
lock          Lock meeting
unlock        Unlock meeting
                    """)

                elif action == "name":
                    print(f"Server Name: {self.server_name}")

                elif action == "info":
                    self.show_info()

                elif action == "rename":
                    parts = raw_command.split(maxsplit=1)

                    if len(parts) < 2:
                        print("Usage: rename NAME")
                        continue

                    self.rename(parts[1])

                elif action == "list":
                    self.show_users()

                elif action == "pending":
                    self.show_users(pending=True)

                elif action == "lock":
                    with self.lock:
                        self.locked = True
                        self.broadcast_server_info()

                    print("[OK] Meeting locked.")
                    print("[INFO] Host approval is required.")

                elif action == "unlock":
                    with self.lock:
                        self.locked = False

                        ids = [
                            uid
                            for uid, sid in self.ids.items()
                            if sid in self.pending
                        ]

                        for uid in ids:
                            self.admit(uid)

                        self.broadcast_server_info()

                    print("[OK] Meeting unlocked.")
                    print(
                        "[INFO] Participants will be "
                        "admitted automatically."
                    )

                elif action in ("admit", "reject", "kick"):
                    if len(command) != 2:
                        print(f"Usage: {action} ID")
                        continue

                    if (
                        action == "admit"
                        and command[1].lower() == "all"
                    ):
                        with self.lock:
                            ids = [
                                uid
                                for uid, sid in self.ids.items()
                                if sid in self.pending
                            ]

                            for uid in ids:
                                self.admit(uid)

                        continue

                    uid = int(command[1])

                    if action == "admit":
                        self.admit(uid)

                    elif action == "reject":
                        self.reject(uid)

                    elif action == "kick":
                        self.kick(uid)

                else:
                    print("Unknown command.")

            except ValueError:
                print("[ERROR] Invalid participant ID.")

            except EOFError:
                break

            except KeyboardInterrupt:
                break

            except Exception as error:
                print(f"[ERROR] {error}")

    def start(self):
        threading.Thread(
            target=self.console,
            daemon=True
        ).start()