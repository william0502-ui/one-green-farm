import json
import os
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_FILE = os.path.join(BASE_DIR, "一青來種菜.html")
DATA_FILE = os.path.join(BASE_DIR, "data.json")
DATA_LOCK = threading.Lock()

INITIAL_TASKS = [
    {
        "id": 101,
        "name": "冬季高麗菜採收與裝箱協助",
        "desc": "協助下田採收成熟高麗菜、簡易修整外葉並裝箱搬運至田邊集貨棚，現場提供飲水與手套。",
        "story": "陳阿伯種了三十年的高麗菜今年大豐收，但孩子都在外地工作，希望能徵求熱心民眾週末一起幫忙採收，結束後讓大家現挑最新鮮的高麗菜帶回家！",
        "type": "採收裝箱",
        "location": "彰化縣溪湖鎮湖東里員鹿路一段旁菜園",
        "date": "2026-12-15",
        "timeSlot": "08:00 - 12:00",
        "people": 4,
        "reward": "新鮮蔬菜",
        "photo": "",
        "farmerName": "陳阿伯・湖東友善菜園",
        "farmerPhone": "0912-345-678",
        "farmerLine": "@chenfarm_hudong",
        "farmerHours": "每日 08:30 - 18:30",
        "contactVisibility": "public",
        "createdAt": 1796800000000,
    },
    {
        "id": 102,
        "name": "絲瓜棚除草與老農庭院整理",
        "desc": "協助清理絲瓜棚下雜草、扶正竹架並將落葉集中堆肥，不需農務經驗，現場會教導如何辨識幼苗。",
        "story": "黃阿嬤膝蓋不好彎不下腰，但又捨不得這片種了十幾年的菜圃荒廢。她說有人陪著聊天除草，她還要煮一鍋冰涼冬瓜茶請大家喝。",
        "type": "除草整地",
        "location": "彰化縣溪湖鎮湖東社區活動中心旁巷內",
        "date": "2026-12-18",
        "timeSlot": "14:00 - 17:00",
        "people": 3,
        "reward": "供餐茶水與伴手禮",
        "photo": "",
        "farmerName": "黃阿嬤・阿嬤的百草園",
        "farmerPhone": "0933-876-543",
        "farmerLine": "huang_grandma",
        "farmerHours": "10:00 - 17:00",
        "contactVisibility": "public",
        "createdAt": 1796790000000,
    },
    {
        "id": 103,
        "name": "共耕菜園翻土與冬季作物育苗",
        "desc": "一起整理共耕田區畦面、協助搬運有機堆肥與定植冬季菜苗，適合想體驗農村生活的親子或青年朋友。",
        "story": "李青農返鄉推動湖東共耕示範田，希望讓城市裡的民眾也有機會踩進泥土裡，體驗從育苗到收成的成就感。",
        "type": "農務協助",
        "location": "彰化縣溪湖鎮湖東共耕示範田區",
        "date": "2026-12-20",
        "timeSlot": "09:00 - 12:00",
        "people": 5,
        "reward": "民眾自由選擇",
        "photo": "",
        "farmerName": "李青農・禾風共耕田",
        "farmerPhone": "0978-654-321",
        "farmerLine": "@windfarm_tw",
        "farmerHours": "每日 09:00 - 20:00",
        "contactVisibility": "public",
        "createdAt": 1796780000000,
    },
]

INITIAL_SIGNUPS = [
    {
        "signupId": 9001,
        "taskId": 101,
        "count": 2,
        "volunteerName": "林小青",
        "volunteerRole": "22歲・大三生與同學",
        "phone": "0928-111-222",
        "lineOrEmail": "qing_lin",
        "photo": "",
        "note": "我們有兩個人，有騎機車可準時 08:00 到田邊集合！",
        "done": False,
        "reward": "",
        "createdAt": 1796801000000,
    },
    {
        "signupId": 9002,
        "taskId": 102,
        "count": 2,
        "volunteerName": "張志明一家",
        "volunteerRole": "親子體驗・一般民眾",
        "phone": "0955-234-567",
        "lineOrEmail": "ming_family",
        "photo": "",
        "note": "想帶孩子一起來認識菜園並幫忙阿嬤除草，已自備手套。",
        "done": False,
        "reward": "",
        "createdAt": 1796802000000,
    },
]


def default_data():
    return {
        "tasks": json.loads(json.dumps(INITIAL_TASKS)),
        "signups": json.loads(json.dumps(INITIAL_SIGNUPS)),
    }


def read_data():
    with DATA_LOCK:
        if not os.path.exists(DATA_FILE):
            data = default_data()
            write_data_unlocked(data)
            return data
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data.get("tasks"), list) or not isinstance(data.get("signups"), list):
                raise ValueError("Invalid data structure")
            return data
        except Exception:
            data = default_data()
            write_data_unlocked(data)
            return data


def write_data_unlocked(data):
    tmp_file = f"{DATA_FILE}.tmp.{os.getpid()}"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_file, DATA_FILE)


def get_lan_ips():
    ips = []
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("10.255.255.255", 1))
        ip = sock.getsockname()[0]
        sock.close()
        if ip and not ip.startswith("127."):
            ips.append(ip)
    except Exception:
        pass
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    return ips


class AppHandler(BaseHTTPRequestHandler):
    server_version = "OneGreenServer/1.0"

    def log_message(self, format, *args):
        sys.stdout.write(f"[{time.strftime('%H:%M:%S')}] {self.address_string()} - {format % args}\n")
        sys.stdout.flush()

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0 or length > 15 * 1024 * 1024:
            raise ValueError("Invalid request body size")
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        if path in ("/", "/index.html", "/一青來種菜.html"):
            if not os.path.exists(HTML_FILE):
                self.send_json(404, {"error": "HTML file not found"})
                return
            with open(HTML_FILE, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(content)
            return

        if path == "/api/info":
            port = self.server.server_port
            ips = get_lan_ips()
            self.send_json(200, {
                "ok": True,
                "mode": "server",
                "port": port,
                "lanUrls": [f"http://{ip}:{port}" for ip in ips],
            })
            return

        if path == "/api/data":
            data = read_data()
            self.send_json(200, data)
            return

        self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            if path == "/api/tasks":
                payload = self.read_json_body()
                with DATA_LOCK:
                    data = read_data_unlocked_safe()
                    data["tasks"].insert(0, payload)
                    write_data_unlocked(data)
                self.send_json(201, {"ok": True, "task": payload})
                return

            if path == "/api/signups":
                payload = self.read_json_body()
                with DATA_LOCK:
                    data = read_data_unlocked_safe()
                    data["signups"].append(payload)
                    write_data_unlocked(data)
                self.send_json(201, {"ok": True, "signup": payload})
                return

            if path.startswith("/api/tasks/") and path.endswith("/complete-all"):
                parts = path.strip("/").split("/")
                task_id = int(parts[2])
                with DATA_LOCK:
                    data = read_data_unlocked_safe()
                    task = next((t for t in data["tasks"] if t.get("id") == task_id), None)
                    for s in data["signups"]:
                        if s.get("taskId") == task_id:
                            s["done"] = True
                            if task and task.get("reward") != "民眾自由選擇":
                                s["reward"] = task.get("reward", "")
                    write_data_unlocked(data)
                self.send_json(200, {"ok": True})
                return

            if path == "/api/reset":
                with DATA_LOCK:
                    data = default_data()
                    write_data_unlocked(data)
                self.send_json(200, data)
                return

            if path == "/api/import":
                payload = self.read_json_body()
                if not isinstance(payload.get("tasks"), list) or not isinstance(payload.get("signups"), list):
                    self.send_json(400, {"error": "JSON format invalid"})
                    return
                with DATA_LOCK:
                    data = {"tasks": payload["tasks"], "signups": payload["signups"]}
                    write_data_unlocked(data)
                self.send_json(200, {"ok": True})
                return

            self.send_json(404, {"error": "Not found"})
        except Exception as exc:
            self.send_json(400, {"error": str(exc)})

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/api/tasks/"):
                task_id = int(path.strip("/").split("/")[2])
                payload = self.read_json_body()
                with DATA_LOCK:
                    data = read_data_unlocked_safe()
                    idx = next((i for i, t in enumerate(data["tasks"]) if t.get("id") == task_id), -1)
                    if idx == -1:
                        self.send_json(404, {"error": "Task not found"})
                        return
                    data["tasks"][idx].update(payload)
                    write_data_unlocked(data)
                self.send_json(200, {"ok": True, "task": data["tasks"][idx]})
                return
            self.send_json(404, {"error": "Not found"})
        except Exception as exc:
            self.send_json(400, {"error": str(exc)})

    def do_PATCH(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/api/signups/"):
                signup_id = int(path.strip("/").split("/")[2])
                payload = self.read_json_body()
                with DATA_LOCK:
                    data = read_data_unlocked_safe()
                    s = next((x for x in data["signups"] if x.get("signupId") == signup_id), None)
                    if not s:
                        self.send_json(404, {"error": "Signup not found"})
                        return
                    for key in ("done", "reward"):
                        if key in payload:
                            s[key] = payload[key]
                    write_data_unlocked(data)
                self.send_json(200, {"ok": True, "signup": s})
                return
            self.send_json(404, {"error": "Not found"})
        except Exception as exc:
            self.send_json(400, {"error": str(exc)})

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/api/tasks/"):
                task_id = int(path.strip("/").split("/")[2])
                with DATA_LOCK:
                    data = read_data_unlocked_safe()
                    data["tasks"] = [t for t in data["tasks"] if t.get("id") != task_id]
                    data["signups"] = [s for s in data["signups"] if s.get("taskId") != task_id]
                    write_data_unlocked(data)
                self.send_json(200, {"ok": True})
                return

            if path.startswith("/api/signups/"):
                signup_id = int(path.strip("/").split("/")[2])
                with DATA_LOCK:
                    data = read_data_unlocked_safe()
                    data["signups"] = [s for s in data["signups"] if s.get("signupId") != signup_id]
                    write_data_unlocked(data)
                self.send_json(200, {"ok": True})
                return

            self.send_json(404, {"error": "Not found"})
        except Exception as exc:
            self.send_json(400, {"error": str(exc)})


def read_data_unlocked_safe():
    if not os.path.exists(DATA_FILE):
        data = default_data()
        write_data_unlocked(data)
        return data
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data.get("tasks"), list) or not isinstance(data.get("signups"), list):
            raise ValueError("Invalid")
        return data
    except Exception:
        data = default_data()
        write_data_unlocked(data)
        return data


def start_server(preferred_port=8080):
    read_data()
    for port in range(preferred_port, preferred_port + 11):
        try:
            httpd = ThreadingHTTPServer(("0.0.0.0", port), AppHandler)
            break
        except OSError:
            continue
    else:
        raise RuntimeError(f"Ports {preferred_port}-{preferred_port + 10} are all in use")

    ips = get_lan_ips()
    print("=" * 56)
    print("  一青來種菜｜手機與電腦同步伺服器已啟動！")
    print("=" * 56)
    print(f"  本機電腦開啟： http://localhost:{httpd.server_port}")
    if ips:
        print("  手機瀏覽器開啟（需連同一個 Wi-Fi）：")
        for ip in ips:
            print(f"    -> http://{ip}:{httpd.server_port}")
    else:
        print("  目前未偵測到區網 IP，請確認電腦已連上 Wi-Fi。")
    print("  按 Ctrl + C 可關閉伺服器。")
    print("=" * 56)
    sys.stdout.flush()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n伺服器已關閉。")
        httpd.server_close()


if __name__ == "__main__":
    if "--check" in sys.argv:
        read_data()
        print("SERVER_CHECK_OK", "HTML_EXISTS=" + str(os.path.exists(HTML_FILE)), "LAN_IPS=" + str(get_lan_ips()))
        sys.exit(0)
    port_arg = next((a for a in sys.argv[1:] if a.isdigit()), None)
    port = int(os.environ.get("PORT") or port_arg or 8080)
    start_server(port)
