#!/usr/bin/env python3
import csv, random, sys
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
rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else "results/per_root_all.csv")))
x = [float(r["root_score"]) for r in rows]; n = len(x)
for col in ("frac_score_lt4", "frac_with_osv", "median_dep_score"):
    y = [float(r[col]) for r in rows]; rho = sp(x, y)
    p = sum(1 for _ in range(10000) if abs(sp(x, random.sample(y, n))) >= abs(rho)) / 10000
    bs = sorted(v for v in (sp([x[i] for i in idx], [y[i] for i in idx]) for idx in ([random.randrange(n) for _ in range(n)] for _ in range(2000))) if v == v)
    loo = sorted((sp(x[:i] + x[i + 1:], y[:i] + y[i + 1:]), rows[i]["root"]) for i in range(n))
    print(f"{col}: N={n} rho={rho:+.2f} permutation p={p:.4f} bootstrap 95% CI [{bs[int(.025 * len(bs))]:+.2f}, {bs[int(.975 * len(bs))]:+.2f}] leave-one-out range [{loo[0][0]:+.2f} (drop {loo[0][1]}), {loo[-1][0]:+.2f} (drop {loo[-1][1]})]")
