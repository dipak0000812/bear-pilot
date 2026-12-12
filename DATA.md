# Data dictionary

All files are CSV. A Scorecard check score is 0 to 10, or -1 when Scorecard could not evaluate the check; an empty cell means the check was not reported for that repository.

## data/components.csv
One row per (root, module version) found by Syft in the root's `go.mod`.

- `root`: `owner__repo` of the root repository
- `root_sha`: the pinned commit
- `purl`: package URL of the module version
- `module`, `version`: Go module path and version
- `indirect`: `True` if `go.mod` marks it `// indirect`, `False` if not, `unknown` if the module is not in the parsed `require` lines

## data/deps.csv
One row per distinct module version.

- `purl`, `module`, `version`: as above
- `repo`: `owner/repo` on GitHub; empty if the module could not be mapped
- `map_rule`: how the module was mapped (`github`, `golang.org/x`, `k8s.io`, `sigs.k8s.io`, `go-import`, or `unmapped`)
- `osv_vuln_count`: number of distinct OSV advisory IDs for that exact module version
- `status`: `ok` (Scorecard result found), `no_scorecard` (repository mapped, API returned 404), `unmapped`, or `error`
- `score`: overall Scorecard score (0 to 10) for the repository
- one column per Scorecard check (`Binary-Artifacts`, `Branch-Protection`, ...)

## data/roots.csv
One row per root: `root`, `repo`, `status`, `score`, and the check columns.

## data/raw/
Cached raw responses: Syft SBOMs (`sbom/`), Scorecard API responses (`scorecard/`, `ecosystems/`), OSV responses (`osv/`), and the `go-import` mapping (`gomap.json`, `gomap_detail.csv`).

## results/
Generated outputs of the analysis scripts. Ranked lists of individual packages are not published.
