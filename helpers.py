import json
import os
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

CACHE_TTL_SECONDS = int(os.environ.get("GITHUB_CACHE_TTL", "21600"))
CACHE_PATH = BASE_DIR / "github-cache.json"

def read_cache_file(username):
    if not CACHE_PATH.exists():
        return None

    try:
        cache = json.loads(CACHE_PATH.read_text())
        entry = cache.get(username)
        if not entry:
            return None

        fetched_at = datetime.fromisoformat(entry["fetched_at"])
        age = datetime.now(timezone.utc) - fetched_at

        return {
            "data": entry["data"],
            "age_seconds": age.total_seconds(),
        }
    except Exception:
        return None


def write_cache_file(username, data):
    cache = {}
    if CACHE_PATH.exists():
        try:
            cache = json.loads(CACHE_PATH.read_text())
        except Exception:
            cache = {}

    cache[username] = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "data": data,
    }

    CACHE_PATH.write_text(json.dumps(cache, indent=2))


