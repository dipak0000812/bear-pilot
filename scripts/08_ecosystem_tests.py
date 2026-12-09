#!/usr/bin/env python3
import csv
from math import comb
from itertools import combinations
def fisher(a, b, c, d):
    n1, n2, k, N = a + b, c + d, a + c, a + b + c + d
    pr = lambda x: comb(k, x) * comb(N - k, n1 - x) / comb(N, n1)
    p0 = pr(a)
    return sum(pr(x) for x in range(max(0, k - n2), min(k, n1) + 1) if pr(x) <= p0 * (1 + 1e-9))
rows = list(csv.DictReader(open("results/q1_ecosystems.csv")))
langs = ["Go", "JavaScript", "Python"]
res = []
for r in rows:
    for x, y in combinations(langs, 2):
        nx, fx = int(r[f"{x}_n_conclusive"]), int(r[f"{x}_n_fail_lt5"])
        ny, fy = int(r[f"{y}_n_conclusive"]), int(r[f"{y}_n_fail_lt5"])
        if nx < 10 or ny < 10: continue
        res.append((fisher(fx, nx - fx, fy, ny - fy), r["check"], x, f"{fx}/{nx}", y, f"{fy}/{ny}"))
res.sort()
print(f"{len(res)} comparisons (>= 10 conclusive roots in both); Bonferroni threshold for 0.05 = {0.05 / max(len(res), 1):.4f}")
for p, chk, x, sx, y, sy in res[:12]:
    print(f"  p={p:.4f}  {chk:22} {x} {sx}  vs  {y} {sy}")
