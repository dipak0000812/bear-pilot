#!/usr/bin/env python3
"""Fetch each root's go.mod at a pinned commit, run Syft, write data/components.csv."""
import csv, json, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else None

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "bear-pilot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()

def parse_gomod(text):
    module, mods, in_req = None, {}, False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("module "):
            module = line.split()[1].strip('"'); continue
        if line.startswith("require ("):
            in_req = True; continue
        if in_req and line == ")":
            in_req = False; continue
        if in_req or line.startswith("require "):
            body = line[len("require "):] if line.startswith("require ") else line
            indirect = "// indirect" in body
            parts = body.split("//")[0].split()
            if len(parts) >= 2:
                mods[parts[0]] = (parts[1], indirect)
    return module, mods

def purl_to_mod(p):
    p = p.split("?")[0].split("#")[0]
    if not p.startswith("pkg:golang/"):
        return None
    body = urllib.parse.unquote(p[len("pkg:golang/"):])
    mod, _, ver = body.rpartition("@")
    return (mod, ver) if mod else (body, "")

rows = list(csv.reader(open("roots_pinned.csv")))
if LIMIT:
    rows = rows[:LIMIT]

out = []
print(f"{'root':38} {'syft':>5} {'gomod':>6} {'both':>5} {'only_syft':>9} {'only_gomod':>10} {'dropped':>7}")
for url, sha in rows:
    owner, repo = url.rstrip("/").split("/")[-2:]
    key = f"{owner}__{repo}"
    d = Path("work") / key
    d.mkdir(parents=True, exist_ok=True)
    gomod = fetch(f"https://raw.githubusercontent.com/{owner}/{repo}/{sha}/go.mod")
    (d / "go.mod").write_text(gomod)
    sbom_path = Path("data/raw/sbom") / f"{key}.json"
    res = subprocess.run(["syft", f"dir:{d}", "-o", "cyclonedx-json", "-q"],
                         capture_output=True, text=True)
    if res.returncode != 0:
        print(f"{key}: syft failed: {res.stderr[:200]}", file=sys.stderr); continue
    sbom_path.write_text(res.stdout)
    sbom = json.loads(res.stdout)
    root_mod, mods = parse_gomod(gomod)
    dropped, seen = 0, set()
    for c in sbom.get("components", []):
        parsed = purl_to_mod(c.get("purl", "")) if c.get("type") == "library" else None
        if not parsed or parsed[0] in ("stdlib", root_mod):
            dropped += 1; continue
        mod, ver = parsed
        seen.add(mod)
        indirect = mods[mod][1] if mod in mods else "unknown"
        out.append([key, sha, c["purl"], mod, ver, indirect])
    gm = set(mods)
    print(f"{key:38} {len(seen):>5} {len(gm):>6} {len(seen & gm):>5} {len(seen - gm):>9} {len(gm - seen):>10} {dropped:>7}")

with open("data/components.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["root", "root_sha", "purl", "module", "version", "indirect"])
    w.writerows(out)
print(f"\nwrote {len(out)} rows to data/components.csv")
