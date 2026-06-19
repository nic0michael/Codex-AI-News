import json
import secrets
import threading
import time
from http import cookies
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from news_rules import fetch_and_process_news
from storage import (
    append_client_error,
    delete_expired_files,
    find_news_item,
    load_config,
    load_meta,
    load_news_items,
    load_sources,
    now_iso,
    save_meta,
    save_news_items,
)


ROOT = Path(__file__).parent
STATIC_DIR = ROOT / "static"
HOST = "127.0.0.1"
PORT = 8088
SESSIONS = set()
REFRESH_LOCK = threading.Lock()


def perform_refresh():
    with REFRESH_LOCK:
        config = load_config()
        meta = load_meta()
        try:
            delete_expired_files(int(config.get("retention_days", 30)))
            items, errors = fetch_and_process_news(load_sources(), config)
            if items:
                save_news_items(items)
                meta = load_meta()
            else:
                meta["last_refresh_error"] = "No items were fetched from the configured sources."
                meta["last_refresh_error_at"] = now_iso()
            meta["last_refresh_errors"] = errors
            if errors:
                meta["last_refresh_error"] = f"{len(errors)} source(s) failed during refresh."
                meta["last_refresh_error_at"] = now_iso()
            save_meta(meta)
            return {"items": load_news_items(), "status": status_payload()}
        except Exception as exc:
            meta["last_refresh_error"] = str(exc)
            meta["last_refresh_error_at"] = now_iso()
            save_meta(meta)
            raise


def status_payload():
    meta = load_meta()
    sources = [source for source in load_sources() if source.get("enabled", True)]
    items = load_news_items()
    return {
        "active_sources": len(sources),
        "last_successful_refresh": meta.get("last_successful_refresh"),
        "last_refresh_error": meta.get("last_refresh_error"),
        "last_refresh_error_at": meta.get("last_refresh_error_at"),
        "last_refresh_errors": meta.get("last_refresh_errors", []),
        "item_count": len(items),
        "top_story_count": len([item for item in items if item.get("is_top_story")]),
    }


def background_refresh_loop():
    while True:
        config = load_config()
        interval_hours = int(config.get("refresh_interval_hours", 2))
        time.sleep(max(1, interval_hours) * 60 * 60)
        try:
            perform_refresh()
        except Exception:
            pass


class LatestAiNewsHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self._serve_static("index.html")
            return
        if path.startswith("/article/"):
            self._serve_static("article.html")
            return
        if path in {"/admin", "/admin/"}:
            self._redirect("/admin/dashboard")
            return
        if path == "/admin/login":
            self._serve_static("admin-login.html")
            return
        if path == "/admin/dashboard":
            if not self._is_authenticated():
                self._redirect("/admin/login")
                return
            self._serve_static("admin-dashboard.html")
            return
        if path == "/admin/logout":
            self._logout()
            return
        if path == "/api/status":
            self._json(status_payload())
            return
        if path == "/api/items":
            self._json(load_news_items())
            return
        if path.startswith("/api/articles/"):
            item = find_news_item(path.removeprefix("/api/articles/"))
            self._json(item or {"error": "Article not found"}, status=200 if item else 404)
            return

        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/admin/login":
            self._login()
            return
        if path == "/api/refresh":
            self._refresh()
            return
        if path == "/api/client-errors":
            self._client_error()
            return

        self._json({"error": "Not found"}, status=404)

    def _login(self):
        body = self._form_body()
        config = load_config()
        admin = config.get("admin", {})
        if body.get("user_id") == admin.get("user_id") and body.get("password") == admin.get("password"):
            token = secrets.token_urlsafe(32)
            SESSIONS.add(token)
            self.send_response(303)
            self.send_header("Set-Cookie", f"session={token}; HttpOnly; SameSite=Lax; Path=/")
            self.send_header("Location", "/admin/dashboard")
            self.end_headers()
            return
        self._redirect("/admin/login?error=1")

    def _logout(self):
        token = self._session_token()
        if token:
            SESSIONS.discard(token)
        self.send_response(303)
        self.send_header("Set-Cookie", "session=; Max-Age=0; Path=/")
        self.send_header("Location", "/")
        self.end_headers()

    def _refresh(self):
        try:
            self._json(perform_refresh())
        except Exception as exc:
            self._json({"error": str(exc), "status": status_payload()}, status=500)

    def _client_error(self):
        try:
            payload = self._json_body()
            saved = append_client_error(payload)
            self._json({"saved": True, "logged_at": saved["logged_at"]}, status=201)
        except Exception as exc:
            self._json({"error": str(exc)}, status=400)

    def _form_body(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8") if length else ""
        return {key: values[0] for key, values in parse_qs(raw).items()}

    def _json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def _is_authenticated(self):
        token = self._session_token()
        return bool(token and token in SESSIONS)

    def _session_token(self):
        header = self.headers.get("Cookie", "")
        jar = cookies.SimpleCookie()
        try:
            jar.load(header)
        except cookies.CookieError:
            return None
        morsel = jar.get("session")
        return morsel.value if morsel else None

    def _serve_static(self, file_name):
        path = STATIC_DIR / file_name
        if not path.exists():
            self._json({"error": "File not found"}, status=404)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", self._content_type(file_name))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def _json(self, payload, status=200):
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _content_type(self, file_name):
        if file_name.endswith(".html"):
            return "text/html; charset=utf-8"
        if file_name.endswith(".css"):
            return "text/css; charset=utf-8"
        if file_name.endswith(".js"):
            return "text/javascript; charset=utf-8"
        return "application/octet-stream"


if __name__ == "__main__":
    threading.Thread(target=background_refresh_loop, daemon=True).start()
    print(f"TheLatestAiNews is running at http://localhost:{PORT}")
    ThreadingHTTPServer((HOST, PORT), LatestAiNewsHandler).serve_forever()
