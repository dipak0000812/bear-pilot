#!/usr/bin/env python3
"""Every specification of root score vs dependency weakness, one table -> results/spec_table.md"""
import csv, math, random
from collections import defaultdict
from statistics import median
random.seed(1)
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
by, shared = defaultdict(list), defaultdict(set)
for c in csv.DictReader(open("data/components.csv")):
    d, r = deps.get(c["purl"]), roots_all.get(c["root"])
    if not d or not r: continue
    if d["repo"] and d["repo"].lower() == r["repo"].lower(): continue
    by[c["root"]].append((d, c["indirect"]))
    if d["repo"]: shared[d["repo"].lower()].add(c["root"])
scored = lambda d: d["status"] == "ok" and num(d["score"]) is not None
key = lambda d: d["repo"].lower() or d["module"]
osv = lambda d: int(d["osv_vuln_count"] or 0) > 0
def spec(name, unit, min_scored, keep, metric):
    xs, ys = [], []
    for r in sorted(roots):
        ds = [d for d, i in by[r] if keep(d, i)]
        if unit == "unique repo": ds = list({key(d): d for d in ds}.values())
        sc = [d for d in ds if scored(d)]
        if len(sc) < min_scored: continue
        xs.append(float(roots[r]["score"])); ys.append(metric(ds, sc))
    n, rho = len(xs), sp(xs, ys)
    p = sum(1 for _ in range(10000) if abs(sp(xs, random.sample(ys, n))) >= abs(rho)) / 10000
    return f"| {name} | {unit} | {min_scored} | {n} | {rho:+.2f} | {p:.4f} |"
ALL = lambda d, i: True
lt4 = lambda ds, sc: sum(1 for d in sc if num(d["score"]) < 4) / len(sc)
def m404(weak404):
    def f(ds, sc):
        m = [d for d in ds if d["status"] in ("ok", "no_scorecard")]
        return sum(1 for d in m if (weak404 and d["status"] == "no_scorecard") or (scored(d) and num(d["score"]) < 4)) / len(m)
    return f
share = lambda k: (lambda d, i: len(shared[d["repo"].lower()]) < k)
S = [
 ("share of scored deps with score < 4", "edge", 20, ALL, lt4),
 ("score < 4 or known OSV advisory", "edge", 20, ALL, lambda ds, sc: sum(1 for d in sc if num(d["score"]) < 4 or osv(d)) / len(sc)),
 ("deps with no Scorecard data counted weak", "edge", 20, ALL, m404(True)),
 ("deps with no Scorecard data counted not weak", "edge", 20, ALL, m404(False)),
 ("golang.org/x modules removed", "edge", 20, lambda d, i: not d["module"].startswith("golang.org/x/"), lt4),
 ("one entry per repo", "unique repo", 20, ALL, lt4),
 ("one entry per repo (baseline)", "unique repo", 10, ALL, lt4),
 ("drop repos shared by >= 10 roots", "unique repo", 10, share(10), lt4),
 ("drop repos shared by >= 5 roots", "unique repo", 10, share(5), lt4),
 ("direct dependencies only", "unique repo", 10, lambda d, i: i == "False", lt4),
 ("transitive dependencies only", "unique repo", 10, lambda d, i: i == "True", lt4),
 ("median dependency score (no threshold)", "edge", 20, ALL, lambda ds, sc: median(num(d["score"]) for d in sc)),
 ("share with known OSV advisory (not supported)", "edge", 20, ALL, lambda ds, sc: sum(1 for d in ds if osv(d)) / len(ds)),
]
lines = ["| specification | unit | min scored deps | N roots | Spearman rho | permutation p (10,000) |", "|---|---|---|---|---|---|"] + [spec(*s) for s in S]
open("results/spec_table.md", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
