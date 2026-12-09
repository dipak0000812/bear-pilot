#!/usr/bin/env python3
"""Resolve unmapped Go modules to GitHub repos via the go-import meta tag (same lookup `go get` uses)."""
import csv, json, re, time, urllib.request
from pathlib import Path
out = Path("data/raw/gomap.json")
cache = json.loads(out.read_text()) if out.exists() else {}
mods = sorted({r["module"] for r in csv.DictReader(open("data/deps.csv")) if r["map_rule"] == "unmapped"} - set(cache))
META = re.compile(r'<meta\s+name="go-import"\s+content="([^"]+)"', re.I)
GH = re.compile(r"https?://github\.com/([^/]+)/([^/.]+?)(?:\.git)?/?$")
def lookup(path):
    try:
        req = urllib.request.Request(f"https://{path}?go-get=1", headers={"User-Agent": "bear-pilot"})
        with urllib.request.urlopen(req, timeout=20) as r:
            html = r.read(200000).decode("utf-8", "replace")
    except Exception:
        return None
    for m in META.finditer(html):
        p = m.group(1).split()
        if len(p) == 3 and (path == p[0] or path.startswith(p[0] + "/")):
            return p[2]
    return None
detail = []
for i, mod in enumerate(mods, 1):
    segs, repo, url = mod.split("/"), None, None
    while len(segs) >= 2 and url is None:
        url = lookup("/".join(segs)); segs.pop()
    m = GH.match(url) if url else None
    repo = f"{m.group(1)}/{m.group(2)}" if m else None
    cache[mod] = repo
    detail.append([mod, url or "", repo or ""])
    time.sleep(0.2)
    if i % 25 == 0: print(f"resolved {i}/{len(mods)}"); out.write_text(json.dumps(cache))
out.write_text(json.dumps(cache))
with open("data/raw/gomap_detail.csv", "a", newline="") as f: csv.writer(f).writerows(detail)
print(f"{len(mods)} modules looked up; mapped to GitHub: {sum(1 for r in detail if r[2])}; not GitHub or not found: {sum(1 for r in detail if not r[2])}")
