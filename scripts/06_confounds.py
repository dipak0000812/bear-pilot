#!/usr/bin/env python3
import csv, random
from collections import defaultdict
random.seed(1)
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
    return c / (va * vb) ** 0.5 if va and vb else float("nan")
def pval(x, y):
    rho = sp(x, y); n = len(x)
    return sum(1 for _ in range(10000) if abs(sp(x, random.sample(y, n))) >= abs(rho)) / 10000
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
deps = {r["purl"]: r for r in csv.DictReader(open("data/deps.csv"))}
roots = {r["root"]: r for r in csv.DictReader(open("data/roots.csv"))}
by_root = defaultdict(list)
for c in csv.DictReader(open("data/components.csv")):
    d = deps.get(c["purl"])
    if d: by_root[c["root"]].append((d, c["indirect"]))
shared = defaultdict(set)
for root, es in by_root.items():
    for d, _ in es:
        if d["repo"]: shared[d["repo"].lower()].add(root)
def study(name, keep, min_scored=10):
    xs, ys, sizes, covs = [], [], [], []
    for root, r in roots.items():
        s = num(r["score"])
        if r["status"] != "ok" or s is None: continue
        es = [(d, i) for d, i in by_root[root] if d["repo"] and d["repo"].lower() != r["repo"].lower() and keep(d, i)]
        sc = {d["repo"].lower(): num(d["score"]) for d, _ in es if d["status"] == "ok" and num(d["score"]) is not None}
        if len(sc) < min_scored: continue
        xs.append(s); ys.append(sum(1 for v in sc.values() if v < 4) / len(sc))
        sizes.append(len({d["repo"].lower() for d, _ in es})); covs.append(len(sc) / len({d["repo"].lower() for d, _ in es}))
    print(f"{name}: N={len(xs)} rho(root score, share of deps < 4) = {sp(xs, ys):+.2f} p = {pval(xs, ys):.4f}")
    return xs, sizes, covs
xs, sizes, covs = study("baseline, one entry per repo", lambda d, i: True)
print(f"  confound check: rho(root score, number of dependency repos) = {sp(xs, sizes):+.2f}; rho(root score, share of deps with Scorecard data) = {sp(xs, covs):+.2f}")
study("drop deps shared by >= 10 roots", lambda d, i: len(shared[d["repo"].lower()]) < 10)
study("drop deps shared by >= 5 roots", lambda d, i: len(shared[d["repo"].lower()]) < 5)
study("direct deps only", lambda d, i: i == "False")
study("transitive deps only", lambda d, i: i == "True")
