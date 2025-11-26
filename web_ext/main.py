import json
import os
import socket
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs


HOST = "127.0.0.1"
HTTP_PORT = 3000
SOCKET_PORT = 5000


# ---------------------- SOCKET SERVER (UDP) ----------------------

def socket_server():
    print(f"[Socket] UDP сервер запущено на порту {SOCKET_PORT}")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, SOCKET_PORT))

    # Перевіряємо існування storage/
    os.makedirs("storage", exist_ok=True)

    # Перевіряємо існування data.json
    data_file = "storage/data.json"
    if not os.path.exists(data_file):
        with open(data_file, "w") as f:
            json.dump({}, f)

    while True:
        data, addr = sock.recvfrom(65535)
        decoded = data.decode()
        record = json.loads(decoded)

        timestamp = str(datetime.now())

        # Завантажуємо існуючий JSON
        with open(data_file, "r") as f:
            content = json.load(f)

        # Додаємо новий запис
        content[timestamp] = record

        # Записуємо назад
        with open(data_file, "w") as f:
            json.dump(content, f, indent=2)

        print(f"[Socket] Нове повідомлення збережено: {record}")


# ---------------------- HTTP SERVER ----------------------

class RequestHandler(BaseHTTPRequestHandler):

    def send_html(self, filename, status=200):
        try:
            with open(filename, "rb") as f:
                page = f.read()

            self.send_response(status)
            if filename.endswith(".html"):
                self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(page)

        except FileNotFoundError:
            self.send_error_page()

    def send_error_page(self):
        with open("error.html", "rb") as f:
            page = f.read()

        self.send_response(404)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(page)

    def send_static(self, filepath):
        try:
            with open(filepath, "rb") as f:
                content = f.read()

            self.send_response(200)

            if filepath.endswith(".css"):
                self.send_header("Content-Type", "text/css")
            elif filepath.endswith(".png"):
                self.send_header("Content-Type", "image/png")

            self.end_headers()
            self.wfile.write(content)

        except FileNotFoundError:
            self.send_error_page()

    # ---------------- GET -----------------

    def do_GET(self):
        routes = {
            "/": "index.html",
            "/message": "message.html"
        }

        if self.path in routes:
            self.send_html(routes[self.path])
        elif self.path.startswith("/static/"):
            self.send_static(self.path.lstrip("/"))
        else:
            self.send_error_page()

    # ---------------- POST -----------------

    def do_POST(self):
        if self.path == "/submit":

            length = int(self.headers["Content-Length"])
            data = self.rfile.read(length).decode()
            params = parse_qs(data)

            username = params.get("username", [""])[0]
            message = params.get("message", [""])[0]

            payload = {
                "username": username,
                "message": message
            }

            # Відправляємо на UDP сервер
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.sendto(json.dumps(payload).encode(), (HOST, SOCKET_PORT))

            # Повертаємо користувача на головну
            self.send_html("index.html")

        else:
            self.send_error_page()


# ---------------------- RUN BOTH SERVERS ----------------------

def run_http():
    server = HTTPServer((HOST, HTTP_PORT), RequestHandler)
    print(f"[HTTP] Сервер запущено на http://{HOST}:{HTTP_PORT}")
    server.serve_forever()


if __name__ == "__main__":
    # Потік для socket server
    t1 = threading.Thread(target=socket_server, daemon=True)
    t1.start()

    # HTTP server у головному потоці
    run_http()
