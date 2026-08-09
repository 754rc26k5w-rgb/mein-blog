import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
CONTENT_DIR = ROOT / "content"
ARTICLES_DIR = CONTENT_DIR / "articles"
STATE_PATH = CONTENT_DIR / "state.json"
DIST_DIR = ROOT / "dist"
TEMPLATES_DIR = ROOT / "templates"
STATIC_DIR = ROOT / "static"


def load_config():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_state():
    if not STATE_PATH.exists():
        return {"published": []}
    with open(STATE_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_state(state):
    CONTENT_DIR.mkdir(parents=True, exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def amazon_link(url, tag):
    if not tag or not url:
        return url
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}tag={tag}"
