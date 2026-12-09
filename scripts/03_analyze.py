#!/usr/bin/env python3
"""Compute the pilot's three results from data/*.csv. Standard library only."""
import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

Path("results").mkdir(exist_ok=True)
META = {"purl", "module", "version", "repo", "map_rule", "osv_vuln_count", "status", "score"}

def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None

def write(name, header, rows):
    with open(f"results/{name}", "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

deps = {r["purl"]: r for r in csv.DictReader(open("data/deps.csv"))}
roots = {r["root"]: r for r in csv.DictReader(open("data/roots.csv"))}
comps = list(csv.DictReader(open("data/components.csv")))
CHECKS = [c for c in next(iter(deps.values())) if c not in META]

def weak_flags(d, lo):
    s = num(d["score"])
    by_score = d["status"] == "ok" and s is not None and s < lo
    by_osv = int(d["osv_vuln_count"] or 0) > 0
    return by_score, by_osv

def run(excl, tag):
    print(f"\n===== variant: {tag} =====")
    rs = {k: v for k, v in roots.items() if k not in excl}
    edges, self_ex = [], 0
    for c in comps:
        if c["root"] not in rs: continue
        d = deps.get(c["purl"])
        if d is None: continue
        if d["repo"] and d["repo"].lower() == rs[c["root"]]["repo"].lower():
            self_ex += 1; continue
        edges.append((c["root"], d, c["indirect"]))
    st = Counter(d["status"] for _, d, _ in edges)
    print(f"roots {len(rs)}; dependency edges {len(edges)} (self-repo edges excluded: {self_ex}); edge status: {dict(st)}")
    print(f"roots with Scorecard data: {sum(1 for r in rs.values() if r['status'] == 'ok')}")

    # Q1: per-check failure rate over unique repos with data (roots + dependencies)
    repo_rows = {r["repo"].lower(): r for r in rs.values() if r["status"] == "ok"}
    for _, d, _ in edges:
        if d["status"] == "ok": repo_rows.setdefault(d["repo"].lower(), d)
    q1 = []
    for chk in CHECKS:
        vals = [num(r[chk]) for r in repo_rows.values()]
        concl = [v for v in vals if v is not None and v >= 0]
        fail = sum(1 for v in concl if v < 5)
        q1.append((chk, len(concl), fail, round(fail / len(concl), 3) if concl else 0,
                   sum(1 for v in vals if v is None or v < 0)))
    q1.sort(key=lambda t: -t[3])
    write(f"q1_checks_{tag}.csv", ["check", "n_conclusive", "n_fail_lt5", "fail_rate", "n_inconclusive"], q1)
    print(f"\nQ1: {len(repo_rows)} unique repos with data. Top 8 checks by failure rate (score < 5, conclusive only):")
    for t in q1[:8]: print(f"  {t[0]:24} fail {t[2]}/{t[1]} = {t[3]:.1%}  inconclusive {t[4]}")

    # Q2: well-scored roots with weak dependencies
    by_root = defaultdict(list)
    for root, d, ind in edges: by_root[root].append((d, ind))
    print("\nQ2:")
    for hi, lo in [(7, 4), (8, 5)]:
        well = [k for k, r in rs.items() if r["status"] == "ok" and (num(r["score"]) or -1) >= hi]
        rows, cnt, wa_counts = [], Counter(), []
        for k in well:
            es = by_root[k]
            ws = {i for i, (d, _) in enumerate(es) if weak_flags(d, lo)[0]}
            wo = {i for i, (d, _) in enumerate(es) if weak_flags(d, lo)[1]}
            wa = ws | wo
            wd = sum(1 for i in wa if es[i][1] == "False")
            wt = sum(1 for i in wa if es[i][1] == "True")
            cnt["score"] += bool(ws); cnt["osv"] += bool(wo); cnt["any"] += bool(wa)
            cnt["direct"] += wd > 0; cnt["trans"] += wt > 0
            wa_counts.append(len(wa))
            rows.append([k, rs[k]["score"], len(es), sum(1 for d, _ in es if d["status"] == "ok"),
                         len(ws), len(wo), len(wa), wd, wt])
        write(f"q2_{tag}_{hi}_{lo}.csv", ["root", "root_score", "deps_total", "deps_scored", "weak_score", "weak_osv", "weak_any", "weak_direct", "weak_transitive"], rows)
        n = len(well)
        if n:
            print(f"  well-scored >= {hi}, weak = score < {lo} or known OSV vuln: N={n} roots; "
                  f">=1 weak by score {cnt['score']}/{n}, by OSV {cnt['osv']}/{n}, either {cnt['any']}/{n}; "
                  f"direct {cnt['direct']}/{n}, transitive {cnt['trans']}/{n}; median weak deps per root {median(wa_counts)}")
        else:
            print(f"  no roots with score >= {hi}")

    # Q3: concentration of weak modules across roots (weak = score < 4 or OSV vuln at the root's pinned version)
    mod = defaultdict(lambda: {"any": set(), "score": set(), "repo": "", "s": ""})
    for root, d, _ in edges:
        bs, bo = weak_flags(d, 4)
        if bs or bo:
            m = mod[d["module"]]; m["any"].add(root); m["repo"] = d["repo"]; m["s"] = d["score"]
        if bs: mod[d["module"]]["score"].add(root)
    print("\nQ3:")
    for label, key in [("score < 4 or OSV", "any"), ("score < 4 only", "score")]:
        sets = {m: v[key] for m, v in mod.items() if v[key]}
        ranked = sorted(sets.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        total = sum(len(s) for s in sets.values())
        top10 = sum(len(s) for _, s in ranked[:10])
        multi = sum(1 for s in sets.values() if len(s) >= 3)
        print(f"  weak = {label}: {len(sets)} distinct weak modules, {total} (root,module) edges; "
              f"top 10 cover {top10}/{total}; weak in >=3 roots: {multi}")
        if key == "any":
            write(f"q3_weak_modules_{tag}.csv", ["module", "repo", "repo_score", "roots_where_weak"],
                  [[m, mod[m]["repo"], mod[m]["s"], len(s)] for m, s in ranked])
            for m, s in ranked[:10]: print(f"    {len(s):3} roots  {m}  (repo score {mod[m]['s'] or 'n/a'})")

run(set(), "all")
run({"kubernetes__kubernetes"}, "no_kubernetes")
