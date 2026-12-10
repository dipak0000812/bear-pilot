#!/usr/bin/env python3
"""For the 10 most-shared weak modules (x/* excluded): are the repos archived or inactive? Names stay in the CSV."""
import csv, json, time, urllib.request
from collections import Counter
from datetime import datetime, timezone
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
roots = {r["root"]: r for r in csv.DictReader(open("data/roots.csv"))}
deps = {d["purl"]: d for d in csv.DictReader(open("data/deps.csv"))}
cnt, repo_of = Counter(), {}
for c in csv.DictReader(open("data/components.csv")):
    d = deps.get(c["purl"])
    if not d or not d["repo"] or d["module"].startswith("golang.org/x/"): continue
    if d["repo"].lower() == roots[c["root"]]["repo"].lower(): continue
    s = num(d["score"])
    if (d["status"] == "ok" and s is not None and s < 4) or int(d["osv_vuln_count"] or 0) > 0:
        cnt[d["module"]] += 1; repo_of[d["module"]] = d["repo"]
rows, now = [], datetime.now(timezone.utc)
for mod, n in cnt.most_common(10):
    repo = repo_of[mod]
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}", headers={"User-Agent": "bear-pilot"})
        j = json.load(urllib.request.urlopen(req, timeout=30))
        pushed = datetime.fromisoformat(j["pushed_at"].replace("Z", "+00:00"))
        rows.append([mod, repo, n, j["archived"], j["pushed_at"][:10], (now - pushed).days // 30])
    except Exception as e:
        rows.append([mod, repo, n, "error", str(e)[:40], ""])
    time.sleep(1)
with open("results/top_weak_activity.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["module", "repo", "roots", "archived", "last_push", "months_since_push"]); w.writerows(rows)
ok = [r for r in rows if r[3] != "error"]
print(f"{len(ok)} of {len(rows)} looked up; archived: {sum(1 for r in ok if r[3] is True)}; no push in 12+ months: {sum(1 for r in ok if r[5] != '' and r[5] >= 12)}; no push in 24+ months: {sum(1 for r in ok if r[5] != '' and r[5] >= 24)}")
