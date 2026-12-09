#!/usr/bin/env python3
import csv
from pathlib import Path
Path("results").mkdir(exist_ok=True)
MIRROR = {"golang.org/x", "k8s.io", "sigs.k8s.io"}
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
def spearman(a, b):
    ra, rb = ranks(a), ranks(b); n = len(a); ma, mb = sum(ra) / n, sum(rb) / n
    c = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra); vb = sum((y - mb) ** 2 for y in rb)
    return c / (va * vb) ** 0.5 if va and vb else float("nan")
deps = {r["purl"]: r for r in csv.DictReader(open("data/deps.csv"))}
roots = {r["root"]: r for r in csv.DictReader(open("data/roots.csv"))}
comps = list(csv.DictReader(open("data/components.csv")))
def med(v):
    v = sorted(v); n = len(v); return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
for tag, skip, uniq in [("all", set(), False), ("no_mirror_repos", MIRROR, False), ("unique_repo", set(), True)]:
    rows = []
    for root, r in roots.items():
        s = num(r["score"])
        if r["status"] != "ok" or s is None: continue
        es = [deps[c["purl"]] for c in comps if c["root"] == root and c["purl"] in deps]
        es = [d for d in es if d["repo"].lower() != r["repo"].lower() and d["map_rule"] not in skip]
        scored = [d for d in es if d["status"] == "ok" and num(d["score"]) is not None]
        if uniq:
            scored = list({d["repo"].lower(): d for d in scored}.values())
        if len(scored) < 20: continue
        fw = sum(1 for d in scored if num(d["score"]) < 4) / len(scored)
        fv = sum(1 for d in es if int(d["osv_vuln_count"] or 0) > 0) / len(es)
        rows.append([root, s, len(es), len(scored), round(fw, 3), round(fv, 3), round(med([num(d["score"]) for d in scored]), 2)])
    with open(f"results/per_root_{tag}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["root", "root_score", "deps", "deps_scored", "frac_score_lt4", "frac_with_osv", "median_dep_score"]); w.writerows(rows)
    sc = [r[1] for r in rows]
    print(f"\n== {tag}: N={len(rows)} roots (>=20 scored deps) ==")
    print(f"  median frac of scored deps with score<4: {med([r[4] for r in rows]):.1%}; median frac of deps with OSV vuln: {med([r[5] for r in rows]):.1%}")
    print(f"  Spearman(root score, frac<4) = {spearman(sc, [r[4] for r in rows]):+.2f}")
    print(f"  Spearman(root score, frac OSV) = {spearman(sc, [r[5] for r in rows]):+.2f}")
    print(f"  Spearman(root score, median dep score) = {spearman(sc, [r[6] for r in rows]):+.2f}")
    print("  (with N around 20-25, |rho| under ~0.4 is not distinguishable from noise)")
