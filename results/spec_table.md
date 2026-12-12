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
