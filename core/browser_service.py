import json
import queue
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

COMMANDS = queue.Queue()
PENDING = {}
LOCK = threading.Lock()
HOST = "127.0.0.1"
PORT = 8765

class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "chrome-extension://")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        if self.path != "/next":
            self.send_json({"ok": False, "message": "Not found"}, 404)
            return
        try:
            command = COMMANDS.get_nowait()
        except queue.Empty:
            command = None
        self.send_json({"command": command})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        data = json.loads(self.rfile.read(length).decode("utf-8"))

        if self.path == "/command":
            command_id = uuid.uuid4().hex
            event = threading.Event()
            with LOCK:
                PENDING[command_id] = {"event": event, "result": None}
            COMMANDS.put({
                "id": command_id,
                "action": data.get("action", ""),
                "query": data.get("query", "")
            })

            if not event.wait(45):
                with LOCK:
                    PENDING.pop(command_id, None)
                self.send_json({
                    "ok": False,
                    "message": "Chrome extension did not respond. Check that it is installed and YouTube is open."
                }, 504)
                return

            with LOCK:
                item = PENDING.pop(command_id, None)
            self.send_json(
                item["result"] if item else {
                    "ok": False, "message": "Command result unavailable."
                }
            )
            return

        if self.path == "/result":
            command_id = data.get("id")
            with LOCK:
                item = PENDING.get(command_id)
                if item:
                    item["result"] = {
                        "ok": bool(data.get("ok")),
                        "message": str(data.get("message", "Command completed."))
                    }
                    item["event"].set()
            self.send_json({"ok": bool(item), "message": "Result received."})
            return

        self.send_json({"ok": False, "message": "Not found"}, 404)

    def log_message(self, *args):
        pass

def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("JARVIS X Chrome extension bridge running on", PORT)
    server.serve_forever()

if __name__ == "__main__":
    main()
