"""Keep a headless browser open while painting a long run of Canvas 2D frames."""
from base64 import b64decode
from pathlib import Path
import json
import subprocess
import tempfile
import time

from canvas_characters import CanvasLayer


class CanvasSession:
    def __init__(self, browser, source):
        self.browser = browser
        self.source = source
        self.sequence = 0
        self.session = None

    def __enter__(self):
        from websocket import create_connection

        self.scratch = tempfile.TemporaryDirectory(prefix="motion-lab-canvas-", ignore_cleanup_errors=True)
        profile = Path(self.scratch.name)
        self.browser_process = subprocess.Popen(
            [self.browser, "--headless=new", "--disable-gpu", "--no-first-run",
             "--disable-background-networking", "--remote-debugging-port=0",
             f"--user-data-dir={profile}", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.socket = None
        try:
            address = profile / "DevToolsActivePort"
            for _ in range(150):
                if address.is_file() and address.stat().st_size:
                    break
                if self.browser_process.poll() is not None:
                    raise RuntimeError("The local Canvas 2D browser stopped at startup.")
                time.sleep(.05)
            port, path = address.read_text(encoding="utf-8").splitlines()
            self.socket = create_connection(f"ws://127.0.0.1:{port}{path}", timeout=30, suppress_origin=True)
            target = self.request("Target.createTarget", {"url": "about:blank"})["targetId"]
            self.session = self.request("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
            self.evaluate(self.source.read_text(encoding="utf-8"))
            return self
        except BaseException:
            self.__exit__(None,None,None)
            raise

    def __exit__(self, *_):
        if self.socket:
            self.socket.close()
        self.browser_process.terminate()
        self.browser_process.wait(timeout=10)
        self.scratch.cleanup()

    def request(self, method, params=None):
        self.sequence += 1
        message = {"id": self.sequence, "method": method, "params": params or {}}
        if self.session:
            message["sessionId"] = self.session
        self.socket.send(json.dumps(message))
        while True:
            reply = json.loads(self.socket.recv())
            if reply.get("id") == self.sequence:
                if "error" in reply:
                    raise RuntimeError(reply["error"]["message"])
                return reply["result"]

    def evaluate(self, expression):
        reply = self.request("Runtime.evaluate", {"expression": expression, "returnByValue": True})
        if "exceptionDetails" in reply:
            raise RuntimeError(reply["result"].get("description", "Canvas 2D script failed."))
        return reply["result"].get("value")

    def paint(self, poses, size):
        width, height = size
        data = json.dumps(list(poses), separators=(",", ":"))
        layers = self.evaluate(f"{data}.map(([i,p]) => [i,...renderCharacter({width},{height},1,p)])")
        return {i: CanvasLayer(x,y,b64decode(png),1) for i,x,y,png in layers}
