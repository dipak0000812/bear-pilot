# BEAR pilot: inherited supply chain risk in Go dependency trees

This is a small pilot for the OpenSSF BEAR mentorship project, "Measuring Inherited Supply Chain Risk Across Open Source Ecosystems". I built the pipeline end to end on 30 Go repositories and used it to look at the project's three questions at that scale. The sample is small and the analysis is exploratory. It shows associations in this sample and says nothing about cause.

## Short answers

1. Which Scorecard checks fail most often? Among the 1,294 repositories with Scorecard data, CII-Best-Practices (98.5%), Branch-Protection (87.9%), SAST (84.4%) and Fuzzing (80.8%) fail most often among conclusive runs. This pilot cannot say whether the pattern differs between ecosystems: none of the 33 roots-only comparisons passes the Bonferroni threshold.
2. How often do well-scored projects depend on low-scoring or vulnerable packages? The median root has 32.3% of its scored dependencies below 4 but only 0.7% with a known OSV advisory. Roots with higher scores tend to have a smaller share of low-scoring dependencies (Spearman -0.55 to -0.76), but I find no clear link to known advisories.
3. Do many projects rely on the same few weak packages? Many roots share the same weak packages (up to 26 of 30), and the sharing is about as concentrated as it is for dependencies in general. Half of the weak edges sit in 14.3% of weak modules, and half of all edges sit in 14.0% of all modules.

## What I did

- **Sample.** The 30 most-starred GitHub repositories with a `go.mod` in the root, selected on 2026-12-07 through the GitHub search API (`language:Go`, sorted by stars; the top 60 were checked for a root `go.mod`). I removed `awesome-go` because it is a list of links, not software. The pinned commits are in `roots_pinned.csv`.
- **Dependencies.** For each root I downloaded `go.mod` at the pinned commit and ran Syft 1.57.2 on it. This gives every module listed in the file, including those marked `// indirect`.
- **Scores.** I mapped each module to its GitHub repository (module path rules, then the `go-import` lookup that `go get` uses) and fetched the repository's OpenSSF Scorecard result from the public Scorecard API. I also looked up known advisories for each exact module version in OSV.
- **Size.** 5,227 dependency edges (root and module version) after dropping 56 edges that point back to the root's own repository, over 3,057 distinct module versions. 23 of the 30 roots have Scorecard data.
- I used only advisories that were already public in OSV. I did not look for new vulnerabilities.
- I did not use GUAC or Criticality Score in this pilot.

Terms used below. A *module version* is a Go module at a specific version (a PURL). A check score runs from 0 to 10, or is -1 (*inconclusive*) when Scorecard could not evaluate it. A dependency is *low-scoring* when its repository's overall Scorecard score is below 4, and a root is *well-scored* when its own score is 7 or higher.

## Results

### Common security gaps: Which Scorecard checks fail most often, and does this differ between ecosystems?

In this sample `CII-Best-Practices`, `Branch-Protection`, `SAST` and `Fuzzing` fail most often. This pilot cannot say whether the pattern differs between ecosystems.

**Go roots and their dependencies.** 1,294 repositories have Scorecard data: 1,277 dependency repositories and 17 roots that are not dependencies of other roots. A check counts as failing when its score is below 5. I left inconclusive results out of the denominator, so each rate covers only the repositories Scorecard could evaluate for that check.

| check | failing (score < 5) | conclusive repositories | failure rate | inconclusive |
|---|---|---|---|---|
| CII-Best-Practices | 1,274 | 1,294 | 98.5% | 0 |
| Branch-Protection | 735 | 836 | 87.9% | 458 |
| SAST | 1,045 | 1,238 | 84.4% | 56 |
| Fuzzing | 1,045 | 1,293 | 80.8% | 1 |
| Signed-Releases | 85 | 120 | 70.8% | 1,174 |
| Security-Policy | 907 | 1,294 | 70.1% | 0 |
| Token-Permissions | 638 | 910 | 70.1% | 384 |
| Pinned-Dependencies | 652 | 940 | 69.4% | 354 |

- `CII-Best-Practices` tests for an OpenSSF Best Practices badge, so its rate says how few of these projects hold one.
- `Branch-Protection`, `Signed-Releases`, `Token-Permissions` and `Pinned-Dependencies` are inconclusive for between 354 and 1,174 repositories.
- `SAST` and `Fuzzing` both show 1,045 failing repositories. That is a coincidence. Among the 1,277 dependency repositories, 1,033 fail `SAST` and 1,036 fail `Fuzzing`; 890 fail both and 289 fail exactly one of them.

**Across ecosystems (roots only).** I ran the same Scorecard lookup on the root repositories of the 30 most-starred JavaScript repositories and the 30 most-starred Python repositories (selected 2026-12-09 the same way: top 60 by stars, root manifest required: `package.json` for JavaScript, `pyproject.toml` or `setup.py` for Python). I removed 12 repositories that are not software (curricula, link lists, a textbook, algorithm collections); they are listed with reasons in `exclusions_ecosystems.txt`. Here "ecosystem" only means GitHub primary language plus that manifest, so TypeScript-first npm projects are not included. I did not build dependency trees for JavaScript or Python.

Scorecard has data for 23 of 30 Go roots, 17 of 30 JavaScript roots and 11 of 30 Python roots. The table shows failing roots out of conclusive roots, for the checks with at least 10 conclusive roots in every ecosystem.

| check | Go roots | JavaScript roots | Python roots |
|---|---|---|---|
| Binary-Artifacts | 0 of 23 (0%) | 2 of 17 (12%) | 0 of 11 (0%) |
| CII-Best-Practices | 17 of 23 (74%) | 15 of 17 (88%) | 11 of 11 (100%) |
| Code-Review | 12 of 23 (52%) | 7 of 17 (41%) | 1 of 11 (9%) |
| Dangerous-Workflow | 2 of 22 (9%) | 0 of 15 (0%) | 0 of 11 (0%) |
| Fuzzing | 11 of 23 (48%) | 14 of 17 (82%) | 10 of 11 (91%) |
| License | 0 of 23 (0%) | 0 of 17 (0%) | 0 of 11 (0%) |
| Maintained | 5 of 23 (22%) | 4 of 17 (24%) | 4 of 11 (36%) |
| Pinned-Dependencies | 16 of 23 (70%) | 5 of 15 (33%) | 8 of 10 (80%) |
| SAST | 12 of 19 (63%) | 8 of 16 (50%) | 9 of 10 (90%) |
| Security-Policy | 4 of 23 (17%) | 3 of 17 (18%) | 6 of 11 (55%) |
| Token-Permissions | 16 of 22 (73%) | 4 of 15 (27%) | 7 of 10 (70%) |

I compared the ecosystems pairwise with Fisher's exact test, 33 comparisons in all (`results/q1_ecosystem_tests.txt`). The smallest uncorrected p-value is 0.0084 (`Token-Permissions`: 16 of 22 Go roots fail, 4 of 15 JavaScript roots). With 33 comparisons the Bonferroni threshold for 0.05 is 0.0015, so none of the differences passes. I read the table as a list of hypotheses for a larger sample.

### Hidden dependency risk: How often do well-scored projects depend on low-scoring or vulnerable packages?

Often for low-scoring dependencies, rarely for known advisories (see the medians below). All 7 roots with a Scorecard score of 7 or higher depend on at least one low-scoring repository, but they have 76 to 616 dependencies each, so that alone is not surprising. Across the 21 roots with at least 20 scored dependencies the median share of low-scoring dependencies is 32.3%. Roots with higher scores tend to have a smaller share (Spearman correlation -0.55 to -0.76 across the specifications below).

The median share of dependencies with a known OSV advisory at the pinned version is 0.7%, and 88 of the 3,057 module versions have at least one advisory.

Each row below correlates, across roots, the root's own Scorecard score with a measure of how weak its dependencies are. Rows 1 to 11 use the share of weak dependencies, measured in different ways; row 12 uses the median dependency score and row 13 the share with a known OSV advisory. `unit` says whether dependencies are counted once per (root, module version) edge or once per repository, and `min scored deps` is the number of scored dependencies a root needs to be included. P-values come from 10,000 random permutations (seed 1), so they differ slightly from the values in results/robustness.txt and results/confounds.txt.

| specification | unit | min scored deps | N roots | Spearman rho | permutation p (10,000) |
|---|---|---|---|---|---|
| share of scored deps with score < 4 | edge | 20 | 21 | -0.76 | 0.0001 |
| score < 4 or known OSV advisory | edge | 20 | 21 | -0.73 | 0.0002 |
| deps with no Scorecard data counted weak | edge | 20 | 21 | -0.73 | 0.0005 |
| deps with no Scorecard data counted not weak | edge | 20 | 21 | -0.73 | 0.0001 |
| golang.org/x modules removed | edge | 20 | 21 | -0.74 | 0.0002 |
| one entry per repo | unique repo | 20 | 21 | -0.72 | 0.0003 |
| one entry per repo (baseline) | unique repo | 10 | 22 | -0.66 | 0.0010 |
| drop repos shared by >= 10 roots | unique repo | 10 | 21 | -0.71 | 0.0004 |
| drop repos shared by >= 5 roots | unique repo | 10 | 19 | -0.75 | 0.0002 |
| direct dependencies only | unique repo | 10 | 21 | -0.62 | 0.0030 |
| transitive dependencies only | unique repo | 10 | 21 | -0.55 | 0.0102 |
| median dependency score (no threshold) | edge | 20 | 21 | +0.59 | 0.0059 |
| share with known OSV advisory (not supported) | edge | 20 | 21 | -0.39 | 0.0780 |

- For row 1, the bootstrap 95% interval is -0.92 to -0.41, and leaving out any single root keeps the value between -0.84 and -0.72 (`results/robustness.txt`).
- Whether dependencies without a Scorecard result are dropped, counted as low-scoring or counted as fine moves the correlation only between -0.73 and -0.76 (rows 1, 3, 4). Removing `golang.org/x` modules gives -0.74 (row 5). Dropping repositories shared by 5 or more roots, or 10 or more, gives -0.75 and -0.71 (rows 9, 8). Direct dependencies alone give -0.62 and indirect ones alone -0.55 (rows 10, 11).
- The share of dependencies with a known OSV advisory is also negatively correlated with the root score (-0.39 in the table above and -0.40 in results/robustness.txt, which come from two different scripts), but it is not distinguishable from zero at this sample size (p = 0.07 to 0.08). I do not claim a link between a root's score and known vulnerabilities.

How far I would trust this:

- It is 19 to 22 roots, depending on the row. Small samples give wide intervals.
- Roots share many dependencies, so they are not independent observations and the p-values are probably too small. The shared-dependency rows above check for that but do not fix it.
- Both quantities come from Scorecard, and roots and their dependencies often come from the same communities (several roots are CNCF projects). That could produce the association without any effect of a project's own practices, and I cannot separate the two at this size.
- I looked at whether the root score relates to the number of dependency repositories a root has (+0.31) or to the share of its dependencies with Scorecard data (-0.21). Both are weak, but I did not adjust for them.

### Shared weak points: Do many projects rely on the same few weak packages?

Many roots share the same weak packages, but the sharing is about as concentrated as it is for dependencies in general, so I cannot say that a few packages account for it.

I counted a module as weak when its repository scores below 4 or its module version has a known OSV advisory. Across all 30 roots:

- 629 distinct weak modules account for 1,470 (root, module) edges, and 138 of them are weak dependencies of at least 3 roots. The most widely shared weak modules appear in up to 26 of the 30 roots.
- Half of the weak edges are covered by 90 of the 629 weak modules (14.3%). For comparison, half of all edges are covered by 266 of the 1,902 modules (14.0%). Without `golang.org/x` modules the figures are 99 of 616 (16.1%) and 277 of 1,883 (14.7%).

I also looked at the ten most widely shared weak modules, excluding `golang.org/x`. I report counts only and do not name them (see "Fair reporting" below):

- All ten score 0 on `CII-Best-Practices`, `Fuzzing` and `SAST`; nine score 0 on `Maintained` and `Security-Policy`.
- None of the ten repositories is archived. Six had no push in 12 months or more (five of those in 24 months or more); the other four were pushed within the last 8 months (counted from 10 December 2026).
- This check used the live GitHub API once (`scripts/10_top_weak_activity.py`) and its output file is not published, so this part cannot be reproduced offline.

## Design questions

These are the project's open design questions. For each I say what I did in the pilot and what my current view is; I would settle all of them with the mentors in the first weeks.

**Sampling.** The top 30 by stars on one day, with pinned commits. This is easy to reproduce but biased toward large, well-known, infrastructure-heavy projects (Kubernetes, Moby and Prometheus are roots), and 7 of the 30 roots have no Scorecard data. For the full study I would ask the mentors whether to sample with Criticality Score instead, and how to cover projects that Scorecard has not scanned. My current view is to sample within strata (ecosystem, plus a criticality proxy such as Criticality Score if it proves usable), publish the sampling frame, and treat 'no Scorecard data' as its own stratum that gets a local Scorecard run instead of being dropped. The pilot shows why: Scorecard has data for 23 of 30 Go roots, 17 of 30 JavaScript roots and 11 of 30 Python roots, so dropping projects without data would bias each ecosystem's sample differently. I have not evaluated Criticality Score yet, and I would first check how it relates to star counts.

**Thresholds.** Overall score below 4 for a low-scoring dependency, 7 or above for a well-scored root, and a check score below 5 for a failing check. The final table uses only the cut-off of 4; row 12 (median dependency score) needs no cut-off and points the same way. I did not define weakness from individual checks. With the mentors I would settle on one primary definition and test alternatives, including check-level ones. My current view is to fix one primary threshold before looking at the data, report a range of cut-offs next to it, and also report the median dependency score, which needs no cut-off. The overall score also needs care: it is computed over the checks Scorecard could evaluate, and in my data the number of evaluated checks per repository ranges from 7 to 18 (median 12) out of 18, so two repositories' scores do not always cover the same checks.

**Missing data.** 580 of the 5,227 edges (11%) point to a repository with no Scorecard result, and 151 (3%) could not be mapped to a GitHub repository (the `go-import` lookup found no GitHub repository for 56 modules). I left these out of the denominators and checked the two extreme cases (all counted low-scoring, all counted fine). 7 of the 30 roots have no Scorecard data and are not in the correlation analysis. For incomplete SBOMs, I only compared Syft's output with the `go.mod` file (24 of the 30 roots match exactly). A stronger check, which I did not run, is to compare against the module list that Go itself resolves (`go list -m all`) for a subset of roots.

**Depth.** All modules listed in each root's `go.mod`, including indirect ones, with direct and indirect dependencies reported separately. That is the module requirement list, not a call graph, and only the root `go.mod` is read. My current view is to include all depths and report results by depth, since inherited risk can sit at any level. The pilot separates direct from indirect dependencies but not distance from the root; the association holds for both (-0.62 and -0.55), so that choice did not change the conclusion here, but I have not tested finer depth buckets.

**Fair reporting.** A low Scorecard score describes visible repository practices. It says nothing about code quality or the people maintaining a project. This README does not name any individual dependency as weak. The repository does contain per-package scores in `data/deps.csv`, because the analysis needs them, but results/summary.txt prints the ten most widely shared weak modules by name, because question 3 is about sharing, and I do not rank or discuss them in this README. Two ranked lists of weak modules were committed earlier and I removed them; they remain in the git history. If the project wants to publish names, I would follow the mentors' guidance on how. My current view is to report aggregates by default. If names are published, rank packages by how many projects depend on them (where help would matter most) and not by lowest score, tell the affected maintainers before publication, and separate inactive packages from actively maintained ones: in the pilot, 6 of the 10 most widely shared weak packages had no push in 12 months or more, and four did not.

## How to read the scores

- Scorecard looks at repository practices and does not read the code. Its own README describes the checks as heuristics with false positives and false negatives.
- `Maintained` gives its top score for about one commit a week over the previous 90 days, gives partial credit for issue activity by collaborators, members or owners, and gives archived repositories the lowest score. A finished library that nobody needs to change can score low, which Scorecard's own documentation notes is not necessarily a problem.
- `CII-Best-Practices` is a badge lookup.
- Development of `golang.org/x/*` happens on Gerrit, and the repositories under github.com/golang are mirrors, so checks based on GitHub pull requests may not describe their process. That is why I report the main correlation with and without those modules.

## Limitations

- Only the root `go.mod` of each repository is analysed. Nested modules are ignored, and the dependency list is what the file declares and says nothing about what the code calls.
- OSV matches the exact module version. It does not tell whether the vulnerable code is reachable.
- The sample is the 30 most-starred Go repositories on one day. It leans toward large infrastructure projects and may not describe smaller or less popular ones. One root, JuliusBrussee/caveman, is a skill plus a local proxy for coding agents, so it is partly prompt content. I kept it because it contains a Go proxy. It is the most influential root in my leave-one-out check, and dropping it moves rho from -0.76 to -0.84, so it weakens the association.
- Each correlation uses 19 to 22 roots, and the permutation p-values assume independent roots (see above).
- Syft and the `go.mod` file differ by at most 5 modules in 6 of the 30 roots (24 match exactly). I did not investigate why.
- Scorecard results were fetched from the public API between 2026-12-07 and 2026-12-09. The API returns its own latest scan of each repository, which is not necessarily the commit I pinned: for 12 of the 23 roots with Scorecard data the scanned commit equals the pinned commit, and the scan dates in the responses run from 2022-08-15 to 2026-12-09, so the oldest result in the data comes from a scan in August 2022.
- For JavaScript and Python I looked only at root repositories, not at dependencies. 7 of the 60 JavaScript and Python roots could not be classified as software or not from their GitHub descriptions. I kept them and did not look further.
- I have read only the abstracts of the related work below.

## Related work

- Zahan et al. (2025), *Assumptions to Evidence: Evaluating Security Practices Adoption and Their Impact on Outcomes in the npm Ecosystem*, arXiv:2504.14026. A study of about 145,000 npm packages that relates Scorecard practice adoption to security outcomes, including the number of open vulnerabilities and how quickly vulnerabilities in dependencies are remediated and dependencies updated. It reports that higher adoption is associated with fewer vulnerabilities and faster remediation. My questions are about the practices of a project's dependencies, so I treat this paper as background and do not take it as confirmation.
- Zahan et al. (2022), *OpenSSF Scorecard: On the Path Toward Ecosystem-wide Automated Security Metrics*, arXiv:2208.03412. Compares the security practices that Scorecard measures, and the gaps in them, across npm and PyPI packages. It is the closest to the first question.
- Zahan et al. (2022), *Do Software Security Practices Yield Fewer Vulnerabilities?*, arXiv:2210.14884. Relates Scorecard security practices to the vulnerabilities reported for open source packages. Its abstract reports that vulnerability counts rose, not fell, as the aggregate score rose. That counts vulnerabilities in the package itself, while my analysis looks at the share of weak dependencies, so the two are not directly comparable.

## What I would do next

- Extend the pipeline to npm and PyPI dependency trees and link the SBOM, Scorecard and OSV data in GUAC.
- Sample with Criticality Score, agreed with the mentors, and run Scorecard at pinned commits for repositories the public data does not cover.
- Define weakness at check level as well as by overall score, and compare ecosystems with a sample large enough for the comparison.

## Reproduce

Tested with Python 3.14 and Syft 1.57.2 on Ubuntu under WSL. The scripts use only the Python standard library; the selection commands also need curl, jq and git. Raw API responses are committed under `data/raw/`, so the enrichment scripts reuse them and only call the live APIs for anything not cached.

Selection depends on GitHub at the time you run it, so it will not return the same list. Use the committed `roots_pinned.csv` to reproduce the analysis.

```bash
date -u +%F > selection_date.txt
curl -s "https://api.github.com/search/repositories?q=language:Go&sort=stars&order=desc&per_page=60" | jq -r '.items[].full_name' > candidates.txt
for r in $(cat candidates.txt); do
  [ "$(curl -s -o /dev/null -w '%{http_code}' https://raw.githubusercontent.com/$r/HEAD/go.mod)" = 200 ] && echo "https://github.com/$r"
done > roots_all.txt
grep -v 'awesome-go' roots_all.txt | head -30 > roots.txt
while read -r u; do echo "$u,$(git ls-remote "$u" HEAD | cut -f1)"; done < roots.txt > roots_pinned.csv
```

```bash
python3 scripts/01_sbom.py                                  # go.mod at pinned commits, then Syft -> data/components.csv
python3 scripts/02_enrich.py                                # Scorecard and OSV -> data/deps.csv, data/roots.csv
python3 scripts/02b_resolve.py                              # go-import lookup for unmapped modules -> data/raw/gomap.json
python3 scripts/02_enrich.py                                # rerun with the new mappings
python3 scripts/03_analyze.py                               # Q1 and Q3 tables -> results/
python3 scripts/04_per_root.py                              # per-root shares -> results/per_root_*.csv
python3 scripts/05_robustness.py results/per_root_all.csv   # bootstrap, leave-one-out
python3 scripts/06_confounds.py                             # shared-dependency, direct/indirect, size checks
python3 scripts/09_sensitivity.py                           # missing-data handling, concentration, audits
python3 scripts/11_spec_table.py                            # all specifications -> results/spec_table.md
python3 scripts/07_ecosystems.py | tee results/q1_ecosystems.txt          # roots-only Scorecard comparison (live API for uncached repos)
python3 scripts/08_ecosystem_tests.py | tee results/q1_ecosystem_tests.txt
```

`scripts/10_top_weak_activity.py` calls the live GitHub API and writes a file that is not committed.

## Data and license

`DATA.md` describes the columns of `data/*.csv`. The data combine OpenSSF Scorecard results and OSV advisory data fetched from their public APIs; check their terms before reusing them. The code is licensed under Apache-2.0 (`LICENSE`).
