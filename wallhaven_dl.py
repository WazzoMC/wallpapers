#!/usr/bin/env python3
"""
Download every wallhaven wallpaper listed in urls.txt into ./wallpapers/
and write sources.md crediting each one back to its wallhaven page.

Usage:
    python3 wallhaven_dl.py              # reads urls.txt
    python3 wallhaven_dl.py mylinks.txt  # or any other file
    WALLHAVEN_KEY=yourkey python3 wallhaven_dl.py   # only needed for NSFW

Re-running is safe: files already downloaded are skipped.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

URL_FILE = sys.argv[1] if len(sys.argv) > 1 else "urls.txt"
OUT_DIR = "wallpapers"
API = "https://wallhaven.cc/api/v1/w/{}"
API_KEY = os.environ.get("WALLHAVEN_KEY")
DELAY = 1.5  # seconds between API calls; wallhaven allows 45 calls/minute
HEADERS = {"User-Agent": "wallhaven-repo-builder/1.0"}

# matches wallhaven.cc/w/abc123 and whvn.cc/abc123 short links
ID_RE = re.compile(r"(?:wallhaven\.cc/w/|whvn\.cc/)([a-z0-9]+)", re.I)


def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    with open(URL_FILE, encoding="utf-8") as f:
        ids = list(dict.fromkeys(ID_RE.findall(f.read())))  # dedupe, keep order
    if not ids:
        sys.exit(f"No wallhaven links found in {URL_FILE}")
    print(f"Found {len(ids)} unique wallpapers")
    os.makedirs(OUT_DIR, exist_ok=True)

    sources, failed = [], []
    for i, wid in enumerate(ids, 1):
        existing = [n for n in os.listdir(OUT_DIR) if n.startswith(f"wallhaven-{wid}.")]
        if existing:
            print(f"[{i}/{len(ids)}] {wid} already downloaded, skipping")
            sources.append((existing[0], wid, "?"))
            continue

        api_url = API.format(wid) + (f"?apikey={API_KEY}" if API_KEY else "")
        try:
            data = json.loads(get(api_url))["data"]
            img_url = data["path"]
            name = os.path.basename(img_url)
            with open(os.path.join(OUT_DIR, name), "wb") as out:
                out.write(get(img_url))
            sources.append((name, wid, data.get("resolution", "?")))
            print(f"[{i}/{len(ids)}] {name} ({data.get('resolution')})")
        except urllib.error.HTTPError as e:
            hint = {401: "NSFW, needs WALLHAVEN_KEY", 404: "deleted", 429: "rate limited"}.get(e.code, "")
            print(f"[{i}/{len(ids)}] {wid} FAILED: HTTP {e.code} {hint}")
            failed.append(wid)
            if e.code == 429:
                time.sleep(60)
        except Exception as e:  # network hiccup etc.
            print(f"[{i}/{len(ids)}] {wid} FAILED: {e}")
            failed.append(wid)
        time.sleep(DELAY)

    with open("sources.md", "w", encoding="utf-8") as f:
        f.write("# Sources\n\nAll wallpapers come from [wallhaven.cc](https://wallhaven.cc).\n\n")
        f.write("| File | Resolution | Source |\n|---|---|---|\n")
        for name, wid, res in sources:
            f.write(f"| {name} | {res} | https://wallhaven.cc/w/{wid} |\n")

    print(f"\nDone: {len(sources)} saved, {len(failed)} failed")
    if failed:
        print("Failed IDs (re-run to retry):", " ".join(failed))


if __name__ == "__main__":
    main()
