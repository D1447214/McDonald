from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import json
import re
import sqlite3

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
DB_PATH = ROOT / "burger_rankings.sqlite3"
ALLOWED_ART = {
    "top-bun", "bottom-bun", "beef", "chicken", "bacon", "cheese",
    "lettuce", "tomato", "onion", "pickle", "egg", "ketchup", "mayo", "bbq", "custom",
    "fish", "hashbrown", "mushroom", "avocado", "jalapeno", "cabbage", "ham", "mustard", "honey-mustard", "chili",
}


def connect_db():
    return sqlite3.connect(DB_PATH, timeout=10)


def init_db():
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS burgers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                creator TEXT NOT NULL,
                ingredients TEXT NOT NULL,
                likes INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS votes (
                burger_id INTEGER NOT NULL REFERENCES burgers(id) ON DELETE CASCADE,
                voter_id TEXT NOT NULL,
                PRIMARY KEY (burger_id, voter_id)
            )
        """)


class AppHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length < 1 or length > 32768:
            raise ValueError("資料長度不正確")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/burgers":
            with connect_db() as db:
                rows = db.execute(
                    "SELECT id, name, creator, ingredients, likes, created_at "
                    "FROM burgers ORDER BY likes DESC, created_at ASC, id ASC"
                ).fetchall()
            burgers = [
                {"id": row[0], "name": row[1], "creator": row[2],
                 "ingredients": json.loads(row[3]), "likes": row[4], "created_at": row[5]}
                for row in rows
            ]
            return self.send_json(200, {"burgers": burgers})
        if path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/burgers":
            try:
                data = self.read_json()
                name = str(data.get("name", "")).strip()
                creator = str(data.get("creator", "")).strip() or "匿名漢堡師"
                items = data.get("ingredients", [])
                if not name or len(name) > 40:
                    return self.send_json(400, {"error": "漢堡名稱請填 1 到 40 個字"})
                if len(creator) > 24:
                    return self.send_json(400, {"error": "投稿者名稱最多 24 個字"})
                if not isinstance(items, list) or not items or len(items) > 20:
                    return self.send_json(400, {"error": "請加入 1 到 20 種食材再投稿"})
                cleaned = []
                for item in items:
                    ingredient_name = str(item.get("name", "")).strip()[:60]
                    if ingredient_name:
                        art = str(item.get("art", "custom"))
                        cleaned.append({"name": ingredient_name, "art": art if art in ALLOWED_ART else "custom"})
                if not cleaned:
                    return self.send_json(400, {"error": "請加入至少一種食材再投稿"})
                with connect_db() as db:
                    cursor = db.execute(
                        "INSERT INTO burgers (name, creator, ingredients) VALUES (?, ?, ?)",
                        (name, creator, json.dumps(cleaned, ensure_ascii=False)),
                    )
                    burger_id = cursor.lastrowid
                return self.send_json(201, {"id": burger_id, "message": "投稿成功"})
            except (ValueError, json.JSONDecodeError, AttributeError, TypeError):
                return self.send_json(400, {"error": "投稿資料格式不正確"})

        match = re.fullmatch(r"/api/burgers/(\d+)/like", path)
        if match:
            try:
                data = self.read_json()
                voter_id = str(data.get("voter_id", ""))
                if not voter_id or len(voter_id) > 64:
                    return self.send_json(400, {"error": "投票識別資料不正確"})
                burger_id = int(match.group(1))
                with connect_db() as db:
                    cursor = db.execute(
                        "INSERT OR IGNORE INTO votes (burger_id, voter_id) VALUES (?, ?)",
                        (burger_id, voter_id),
                    )
                    if cursor.rowcount:
                        db.execute("UPDATE burgers SET likes = likes + 1 WHERE id = ?", (burger_id,))
                    row = db.execute("SELECT likes FROM burgers WHERE id = ?", (burger_id,)).fetchone()
                if row is None:
                    return self.send_json(404, {"error": "找不到這份漢堡投稿"})
                return self.send_json(200, {"likes": row[0], "liked": cursor.rowcount == 1})
            except (ValueError, json.JSONDecodeError, AttributeError, TypeError):
                return self.send_json(400, {"error": "按讚資料格式不正確"})
        return self.send_json(404, {"error": "找不到這個 API"})


if __name__ == "__main__":
    init_db()
    address = ("127.0.0.1", 8000)
    print(f"漢堡自訂器已啟動：http://{address[0]}:{address[1]}")
    ThreadingHTTPServer(address, AppHandler).serve_forever()
