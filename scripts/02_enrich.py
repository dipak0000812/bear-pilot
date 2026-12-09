#!/usr/bin/env python3
"""Enrich components with Scorecard (public API) and OSV. Raw responses are cached."""
import csv, json, time, urllib.request, urllib.error
from pathlib import Path

SC = Path("data/raw/scorecard"); SC.mkdir(parents=True, exist_ok=True)
OSV = Path("data/raw/osv"); OSV.mkdir(parents=True, exist_ok=True)

def http(url, data=None, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "bear-pilot", "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, ""
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 ** (i + 1)); continue
            return e.code, ""
        except Exception:
            time.sleep(2 ** (i + 1))
    return None, ""

GOMAP = json.loads(Path("data/raw/gomap.json").read_text()) if Path("data/raw/gomap.json").exists() else {}

def map_repo(mod):
    if GOMAP.get(mod):
        return GOMAP[mod], "go-import"
    p = mod.split("/")
    if p[0] == "github.com" and len(p) >= 3: return f"{p[1]}/{p[2]}", "github"
    if p[0] == "golang.org" and len(p) >= 3 and p[1] == "x": return f"golang/{p[2]}", "golang.org/x"
    if p[0] == "k8s.io" and len(p) >= 2: return f"kubernetes/{p[1]}", "k8s.io"
    if p[0] == "sigs.k8s.io" and len(p) >= 2: return f"kubernetes-sigs/{p[1]}", "sigs.k8s.io"
    return None, "unmapped"

def scorecard(repo):
    f = SC / (repo.replace("/", "__") + ".json")
    if f.exists():
        t = f.read_text()
        return ("no_scorecard", None) if t == "404" else ("ok", json.loads(t))
    st, body = http(f"https://api.securityscorecards.dev/projects/github.com/{repo}")
    time.sleep(0.25)
    if st == 404: f.write_text("404"); return "no_scorecard", None
    if st == 200: f.write_text(body); return "ok", json.loads(body)
    return "error", None

comps = list(csv.DictReader(open("data/components.csv")))
roots = sorted({c["root"] for c in comps})
root_repos = {r: r.replace("__", "/", 1) for r in roots}

# OSV: batch by purl, cache {purl: [ids]}
cache_f = OSV / "all.json"
osv = json.loads(cache_f.read_text()) if cache_f.exists() else {}
purls = sorted({c["purl"] for c in comps} - set(osv))
for i in range(0, len(purls), 500):
    chunk = purls[i:i + 500]
    body = json.dumps({"queries": [{"package": {"purl": p}} for p in chunk]}).encode()
    st, resp = http("https://api.osv.dev/v1/querybatch", data=body)
    if st != 200:
        print("OSV batch failed, status", st); continue
    for p, res in zip(chunk, json.loads(resp)["results"]):
        osv[p] = sorted({v["id"] for v in res.get("vulns", [])})
    cache_f.write_text(json.dumps(osv))
    print(f"osv {min(i + 500, len(purls))}/{len(purls)}")

# Scorecard per unique repo (deps + roots)
dep_repo = {}
for c in comps:
    dep_repo[c["module"]] = map_repo(c["module"])
repos = sorted({r for r, _ in dep_repo.values() if r} | set(root_repos.values()))
sc = {}
for n, r in enumerate(repos, 1):
    sc[r] = scorecard(r)
    if n % 50 == 0: print(f"scorecard {n}/{len(repos)}")

def row_scores(repo):
    st, d = sc.get(repo, ("n/a", None)) if repo else ("unmapped", None)
    if st != "ok": return st, "", {}
    return st, d.get("score", ""), {c["name"]: c["score"] for c in d.get("checks", [])}

all_checks = sorted({c["name"] for st, d in sc.values() if d for c in d.get("checks", [])})
hdr = ["status", "score"] + all_checks

with open("data/deps.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["purl", "module", "version", "repo", "map_rule", "osv_vuln_count"] + hdr)
    seen = set()
    for c in comps:
        if c["purl"] in seen: continue
        seen.add(c["purl"])
        repo, rule = dep_repo[c["module"]]
        st, score, checks = row_scores(repo)
        w.writerow([c["purl"], c["module"], c["version"], repo or "", rule,
                    len(osv.get(c["purl"], []))] + [st, score] + [checks.get(k, "") for k in all_checks])

with open("data/roots.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["root", "repo"] + hdr)
    for r, repo in root_repos.items():
        st, score, checks = row_scores(repo)
        w.writerow([r, repo, st, score] + [checks.get(k, "") for k in all_checks])

u = len(seen); unm = sum(1 for p in seen if True)
rows = list(csv.DictReader(open("data/deps.csv")))
print(f"\nunique purls: {len(rows)}")
print("by status:", {s: sum(1 for r in rows if r['status'] == s) for s in sorted({r['status'] for r in rows})})
print("purls with >=1 OSV vuln:", sum(1 for r in rows if int(r["osv_vuln_count"]) > 0))
print("roots by status:", {s: sum(1 for r in csv.DictReader(open('data/roots.csv')) if r['status'] == s) for s in ("ok", "no_scorecard", "error")})
