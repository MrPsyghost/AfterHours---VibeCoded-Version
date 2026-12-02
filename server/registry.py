import secrets
import uuid
import threading
import requests

from config import (
    SUPABASE_URL,
    SUPABASE_KEY,
    HEARTBEAT_INTERVAL
)

class MeetingRegistry:
    def __init__(self, server_url):
        self.server_url = server_url
        self.code = None
        self.token = str(uuid.uuid4())

        self.stop_event = threading.Event()
        self.thread = None

    def rpc(self, function, data):
        url = (
            f"{SUPABASE_URL.rstrip('/')}"
            f"/rest/v1/rpc/{function}"
        )

        headers = {
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json"
        }

        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=10
        )

        response.raise_for_status()

        return response.json()

    def register(self):
        for _ in range(20):
            code = str(
                secrets.randbelow(900000) + 100000
            )

            success = self.rpc(
                "register_meeting",
                {
                    "p_code": code,
                    "p_url": self.server_url,
                    "p_token": self.token
                }
            )

            if success:
                self.code = code

                print("[OK] Meeting registered.")

                return code

        raise RuntimeError(
            "Could not generate a unique meeting code."
        )

    def heartbeat(self):
        while not self.stop_event.wait(
            HEARTBEAT_INTERVAL
        ):
            try:
                success = self.rpc(
                    "refresh_meeting",
                    {
                        "p_code": self.code,
                        "p_token": self.token
                    }
                )

                if not success:
                    print("[ERROR] Meeting registration expired.")
                    break

            except requests.RequestException as error:
                print(f"[WARNING] Heartbeat failed: {error}")

    def start(self):
        self.thread = threading.Thread(
            target=self.heartbeat,
            daemon=True
        )

        self.thread.start()

    def stop(self):
        self.stop_event.set()

        if self.thread:
            self.thread.join(timeout=12)

        if not self.code:
            return

        try:
            self.rpc(
                "remove_meeting",
                {
                    "p_code": self.code,
                    "p_token": self.token
                }
            )

            print("[OK] Meeting removed.")

        except requests.RequestException:
            print("[WARNING] Meeting will expire automatically.")