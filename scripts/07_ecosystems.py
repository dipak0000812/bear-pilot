#!/usr/bin/env python3
"""Q1 ecosystem comparison on ROOT repos only (Scorecard public API); Go roots reuse data/roots.csv."""
import csv, json, time, urllib.request, urllib.error
from pathlib import Path
D = Path("data/raw/ecosystems"); D.mkdir(parents=True, exist_ok=True)
def fetch(repo):
    f = D / (repo.replace("/", "__") + ".json")
    if f.exists():
        t = f.read_text(); return None if t == "404" else json.loads(t)
    for i in range(3):
        try:
            req = urllib.request.Request(f"https://api.securityscorecards.dev/projects/github.com/{repo}", headers={"User-Agent": "bear-pilot"})
            with urllib.request.urlopen(req, timeout=60) as r:
                t = r.read().decode(); f.write_text(t); return json.loads(t)
        except urllib.error.HTTPError as e:
            if e.code == 404: f.write_text("404"); return None
            time.sleep(2 ** (i + 1))
        except Exception:
            time.sleep(2 ** (i + 1))
    return None
go = list(csv.DictReader(open("data/roots.csv")))
checks = [c for c in go[0] if c not in ("root", "repo", "status", "score")]
res = {"Go": [r for r in go if r["status"] == "ok"]}
for lang, fn in (("JavaScript", "roots_js.txt"), ("Python", "roots_py.txt")):
    rows, total = [], 0
    for line in open(fn):
        repo = line.strip()
        if not repo: continue
        total += 1
        d = fetch(repo); time.sleep(0.25)
        if d: rows.append({c["name"]: c["score"] for c in d["checks"]})
    res[lang] = rows
    print(f"{lang}: {len(rows)} of {total} roots have Scorecard data")
print(f"Go: {len(res['Go'])} of {len(go)} roots have Scorecard data")
def stats(rows, chk):
    vals = []
    for r in rows:
        try: v = float(r[chk])
        except (KeyError, ValueError, TypeError): continue
        if v >= 0: vals.append(v)
    return len(vals), sum(1 for v in vals if v < 5)
out = []
print(f"\n{'check (fail = score < 5, conclusive only)':44}" + "".join(f"{l:>20}" for l in res))
for chk in checks:
    cells, row = [], [chk]
    for l in res:
        n, f = stats(res[l], chk)
        cells.append(f"{f}/{n} = {f / n:.0%}" if n else "n/a"); row += [n, f]
    out.append(row)
    print(f"{chk:44}" + "".join(f"{c:>20}" for c in cells))
with open("results/q1_ecosystems.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["check"] + [f"{l}_{k}" for l in res for k in ("n_conclusive", "n_fail_lt5")]); w.writerows(out)
