import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
CONTENT_DIR = DATA_DIR / "content"
CONFIG_PATH = ROOT / "config.yaml"
SOURCES_PATH = ROOT / "sources.json"
BLACKLIST_PATH = ROOT / "blackList.json"
META_PATH = DATA_DIR / "meta.json"
CLIENT_ERRORS_PATH = DATA_DIR / "client-errors.jsonl"

DATA_DIR.mkdir(exist_ok=True)
CONTENT_DIR.mkdir(exist_ok=True)


def now_utc():
    return datetime.now(timezone.utc)


def now_iso():
    return now_utc().isoformat()


def parse_iso(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def load_json(path, default):
    path = Path(path)
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, payload):
    path = Path(path)
    path.parent.mkdir(exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    with temp_path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2, ensure_ascii=False)
    temp_path.replace(path)


def load_config():
    config = {
        "admin": {"user_id": "admin", "password": "admin"},
        "refresh_interval_hours": 2,
        "retention_days": 30,
        "latest_hours": 24,
        "top_story_days": 7,
    }
    if not CONFIG_PATH.exists():
        return config

    current_section = None
    for raw_line in CONFIG_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith(":") and not line.startswith("-"):
            current_section = line[:-1]
            config.setdefault(current_section, {})
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        parsed = _parse_scalar(value)
        if current_section:
            config.setdefault(current_section, {})[key] = parsed
        else:
            config[key] = parsed
    return config


def _parse_scalar(value):
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    try:
        return int(value)
    except ValueError:
        return value


def load_sources():
    return load_json(SOURCES_PATH, [])


def load_blacklist():
    payload = load_json(BLACKLIST_PATH, {"sources": [], "domains": [], "keywords": [], "urls": []})
    return {
        "sources": set(payload.get("sources", [])),
        "domains": set(payload.get("domains", [])),
        "keywords": [item.lower() for item in payload.get("keywords", [])],
        "urls": set(payload.get("urls", [])),
    }


def load_meta():
    return load_json(
        META_PATH,
        {
            "last_successful_refresh": None,
            "last_refresh_error": None,
            "last_refresh_error_at": None,
            "last_refresh_errors": [],
            "next_sequence": 1,
        },
    )


def save_meta(meta):
    save_json(META_PATH, meta)


def load_news_items():
    items = []
    for path in sorted(CONTENT_DIR.glob("*.json")):
        try:
            item = load_json(path, {})
        except json.JSONDecodeError:
            continue
        if item:
            item["file_name"] = path.name
            items.append(item)
    return sorted(items, key=lambda item: item.get("rank_score", 0), reverse=True)


def save_news_items(items):
    meta = load_meta()
    existing = sorted(CONTENT_DIR.glob("*.json"))
    for path in existing:
        path.unlink()

    sequence = int(meta.get("next_sequence", 1))
    for item in items:
        file_name = f"{sequence:06d}.json"
        item["id"] = item.get("id") or file_name.removesuffix(".json")
        item["file_name"] = file_name
        save_json(CONTENT_DIR / file_name, item)
        sequence += 1

    meta["next_sequence"] = sequence
    meta["last_successful_refresh"] = now_iso()
    meta["last_refresh_error"] = None
    meta["last_refresh_error_at"] = None
    save_meta(meta)


def delete_expired_files(retention_days):
    cutoff = now_utc() - timedelta(days=retention_days)
    for path in CONTENT_DIR.glob("*.json"):
        item = load_json(path, {})
        published = parse_iso(item.get("published_at")) or parse_iso(item.get("collected_at"))
        if published and published < cutoff:
            path.unlink()


def find_news_item(item_id):
    for item in load_news_items():
        if item.get("id") == item_id or item.get("file_name") == item_id:
            return item
    return None


def append_client_error(payload):
    entry = {
        "logged_at": now_iso(),
        "level": payload.get("level", "error"),
        "message": payload.get("message", "Unknown frontend error"),
        "source": payload.get("source", "browser"),
        "page": payload.get("page", ""),
        "stack": payload.get("stack", ""),
        "details": payload.get("details", {}),
    }
    DATA_DIR.mkdir(exist_ok=True)
    with CLIENT_ERRORS_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
