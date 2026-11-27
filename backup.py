#!/usr/bin/env python3
"""Back up all Plane project pages to files. Git history is the version history.

Each page is saved as pages/<title>--<short id>.html (the page body exactly as
Plane stores it) so a lost version can be pasted back. Pages that no longer
exist in Plane are removed from pages/ but stay in the git history.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = os.environ.get("PLANE_BASE_URL", "https://api.plane.so").rstrip("/")
SLUG = os.environ.get("PLANE_WORKSPACE", "cartedebucate")
PROJECT = os.environ.get("PLANE_PROJECT", "CDB")
KEY = os.environ.get("PLANE_API_KEY", "")
OUT = Path(__file__).parent / "pages"
FIELDS = "name,description_html,updated_at,created_at,access,archived_at,is_locked"


def get(path, **params):
    url = f"{BASE}/api/v2/workspaces/{SLUG}/projects/{PROJECT}/pages/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"X-Api-Key": KEY, "Accept": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 4:
                time.sleep(int(e.headers.get("Retry-After", "10")))
                continue
            body = e.read().decode("utf-8", "replace")[:500]
            sys.exit(f"Plane API returned {e.code} for {path or 'list'}: {body}")
    sys.exit("Plane API kept rate limiting, giving up")


def filename(page):
    title = re.sub(r"[^\w\[\]\-. ]+", "", page.get("name") or "untitled").strip()[:80]
    return f"{title or 'untitled'}--{page['id'][:8]}.html"


def main():
    if not KEY:
        sys.exit("PLANE_API_KEY is not set")
    pages, offset = [], 0
    while True:
        batch = get("", per_page=200, offset=offset, fields="name").get("data", [])
        pages += batch
        if len(batch) < 200:
            break
        offset += 200

    OUT.mkdir(exist_ok=True)
    wanted, index = set(), []
    for stub in pages:
        page = get(f"{stub['id']}/", fields=FIELDS)
        page = page.get("data", page)
        if "description_html" not in page:
            sys.exit(f"Page {stub['id']} came back without a body; refusing to write an empty backup")
        name = filename(page)
        wanted.add(name)
        (OUT / name).write_text(page["description_html"] or "", encoding="utf-8")
        index.append({k: page.get(k) for k in ("id", "name", "updated_at", "created_at", "access", "archived_at", "is_locked")} | {"file": name})

    for old in OUT.glob("*.html"):
        if old.name not in wanted:
            old.unlink()
    index.sort(key=lambda p: (p["name"] or "", p["id"]))
    (OUT / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Backed up {len(index)} pages")


if __name__ == "__main__":
    main()
