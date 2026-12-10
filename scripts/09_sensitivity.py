#!/usr/bin/env python3
"""Sensitivity analyses and sanity audits behind the README numbers. Standard library only."""
import csv, math, glob, os
from collections import Counter, defaultdict
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r
def sp(a, b):
    ra, rb = ranks(a), ranks(b); n = len(a); ma, mb = sum(ra) / n, sum(rb) / n
    c = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra); vb = sum((y - mb) ** 2 for y in rb)
    return c / math.sqrt(va * vb) if va and vb else float("nan")
roots_all = {r["root"]: r for r in csv.DictReader(open("data/roots.csv"))}
roots = {k: r for k, r in roots_all.items() if r["status"] == "ok" and num(r["score"]) is not None}
deps = {d["purl"]: d for d in csv.DictReader(open("data/deps.csv"))}
comps = list(csv.DictReader(open("data/components.csv")))
def edges_for(rootset):
    out = []
    for c in comps:
        if c["root"] not in rootset: continue
        d = deps.get(c["purl"])
        if d and d["repo"].lower() != rootset[c["root"]]["repo"].lower(): out.append((c["root"], d))
    return out
def weak(d, osv=True):
    s = num(d["score"])
    return (d["status"] == "ok" and s is not None and s < 4) or (osv and int(d["osv_vuln_count"] or 0) > 0)
print("A. rho(root score, share of dependencies that are weak); roots need >= 20 usable deps")
E = edges_for(roots); by = defaultdict(list)
for r, d in E: by[r].append(d)
def run(name, usable, flag):
    xs, ys = [], []
    for r in sorted(roots):
        sub = [d for d in by[r] if usable(d)]
        if len(sub) < 20: continue
        xs.append(float(roots[r]["score"])); ys.append(sum(1 for d in sub if flag(d)) / len(sub))
    print(f"  {name:34} N={len(xs)} rho={sp(xs, ys):+.3f}")
scored = lambda d: d["status"] == "ok" and num(d["score"]) is not None
mapped = lambda d: d["status"] in ("ok", "no_scorecard")
run("score<4, no-Scorecard excluded", scored, lambda d: weak(d, False))
run("score<4 or OSV, excluded", scored, weak)
run("no-Scorecard counted weak", mapped, lambda d: weak(d, False) or d["status"] == "no_scorecard")
run("no-Scorecard counted not weak", mapped, lambda d: weak(d, False))
run("golang.org/x modules removed", lambda d: scored(d) and not d["module"].startswith("golang.org/x/"), lambda d: weak(d, False))
print("\nB. Concentration: smallest number of modules covering 50% of (root,module) edges")
def half(cnt):
    tot, acc, k = sum(cnt.values()), 0, 0
    for _, c in cnt.most_common():
        acc += c; k += 1
        if acc >= tot / 2: break
    return k, len(cnt), acc, tot
for label, rs in (("all 30 roots", roots_all), ("23 roots with Scorecard data", roots)):
    E = edges_for(rs)
    for mirrors in (True, False):
        w, a = Counter(), Counter()
        for r, d in E:
            if not mirrors and d["module"].startswith("golang.org/x/"): continue
            a[d["module"]] += 1
            if weak(d): w[d["module"]] += 1
        kw, nw, aw, tw = half(w); ka, na, aa, ta = half(a)
        print(f"  {label}, x/* {'kept' if mirrors else 'removed'}: weak: {kw} of {nw} modules cover {aw}/{tw}; all deps: {ka} of {na} modules cover {aa}/{ta}")
print("\nC. Top 10 most-shared weak modules (x/* excluded; all 30 roots): checks scoring 0 in at least 5 of 10")
E = edges_for(roots_all); cnt, rep = Counter(), {}
for r, d in E:
    if weak(d) and not d["module"].startswith("golang.org/x/"): cnt[d["module"]] += 1; rep[d["module"]] = d
top = [m for m, _ in cnt.most_common(10)]
checks = [c for c in next(iter(deps.values())) if c not in ("purl", "module", "version", "repo", "map_rule", "osv_vuln_count", "status", "score")]
zero = Counter(c for m in top for c in checks if rep[m].get(c) == "0")
print("  " + ", ".join(f"{c} {n}/10" for c, n in zero.most_common() if n >= 5))
print("\nD. Audits")
okrepos = {d["repo"].lower() for d in deps.values() if d["status"] == "ok"}
files = {os.path.basename(p)[:-5].replace("__", "/").lower() for p in glob.glob("data/raw/scorecard/*.json") if os.path.getsize(p) > 3}
rootrepos = {r["repo"].lower() for r in roots_all.values()}
print(f"  Scorecard files with data: {len(files)}; dependency repos with data: {len(okrepos)}; files that are not dependency repos: {len(files - okrepos)} (all of them roots: {(files - okrepos) <= rootrepos})")
def fails(c): return {d["repo"] for d in deps.values() if d["status"] == "ok" and d[c] not in ("", "-1") and float(d[c]) < 5}
s, f = fails("SAST"), fails("Fuzzing")
print(f"  dependency repos failing SAST: {len(s)}, Fuzzing: {len(f)}, both: {len(s & f)}, exactly one: {len(s ^ f)}")
