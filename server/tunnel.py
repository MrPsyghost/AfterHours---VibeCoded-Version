from pathlib import Path
import subprocess
import threading
import queue
import re
import time
import sys


def get_cloudflared_path():
    if getattr(sys, "frozen", False):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent

    executable = base / "cloudflared.exe"

    if not executable.exists():
        raise FileNotFoundError(
            "cloudflared.exe was not found."
        )

    return str(executable)

class Tunnel:
    def __init__(self, port=5001):
        self.port = port
        self.process = None
        self.url = None
        self.output = queue.Queue()

    def read_output(self):
        for line in self.process.stdout:
            self.output.put(line.strip())

    def start(self, timeout=60):
        print("[...] Establishing public tunnel...")

        self.process = subprocess.Popen(
            [
                get_cloudflared_path(),
                "tunnel",
                "--url",
                f"http://127.0.0.1:{self.port}",
                "--no-autoupdate"
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1
        )

        threading.Thread(
            target=self.read_output,
            daemon=True
        ).start()

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                self.stop()
                raise RuntimeError(
                    "Cloudflare tunnel exited unexpectedly."
                )

            try:
                line = self.output.get(timeout=1)
            except queue.Empty:
                continue

            match = re.search(
                r"https://[a-zA-Z0-9-]+\.trycloudflare\.com",
                line
            )

            if match:
                self.url = match.group(0)

                print("[OK] Public tunnel established.")
                print(f"URL: {self.url}")

                threading.Thread(
                    target=self.drain_output,
                    daemon=True
                ).start()

                return self.url

        self.stop()

        raise TimeoutError(
            "Failed to establish public tunnel."
        )

    def drain_output(self):
        while self.process and self.process.poll() is None:
            try:
                self.output.get(timeout=1)
            except queue.Empty:
                pass

    def stop(self):
        if self.process is None:
            return

        if self.process.poll() is None:
            self.process.terminate()

            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()

        print("[OK] Tunnel closed.")