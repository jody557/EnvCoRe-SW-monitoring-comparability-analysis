# Documentary Structure Constrains Comparability across Water-Quality Compliance Monitoring Contexts

This repository contains the manuscript-specific analysis code and disclosure-safe frozen inputs for the associated study. It reproduces the main analytical results from the post-reconstruction event boundary through tables and figures.

This is separate from the EnvCoRe-SW public validation software. The validation repository checks the public data release; this repository reproduces this manuscript's analyses. It does not revise or repackage EnvCoRe-SW.

## Reproducibility boundary

```text
original reports and private source verification
            [not disclosed]
                    ↓
frozen, further-de-identified event-level analytical tables
            [repository starts here]
                    ↓
document aggregation → archetypes → candidate coverage
                    → partial identification → figures/SI tables
```

The included identifiers are repository-specific aliases. Raw reports, private crosswalks, source paths, exact sample dates, sampling-point identifiers, permits, monitoring-plan source documents, and manual-review records are not included. See [PRIVACY_AND_DISCLOSURE.md](PRIVACY_AND_DISCLOSURE.md).

## Analyses reproduced

- planned, reported, and report-internally evaluable panels;
- event-versus-report aggregation and pseudo-completeness;
- Jaccard k-medoids archetypes with `k=2,...,12` model selection, facility bootstrap, and held-out assignment stability;
- overall and cross-context evaluability for 15 prespecified candidate cores;
- complete-case screening fractions and worst-case partial-identification regions;
- cross-context ordering identifiability and the `N≥20` sensitivity analysis;
- Figures 1–4, Figure S1, and machine-readable Tables S1–S11.

## Quick start

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run_all.py
```

The full run validates the frozen input manifest, executes all three layer-specific `k=2,...,12` clustering traces, writes the candidate and partial-identification outputs, produces figures/SI tables, and finishes with numerical and disclosure checks. A successful run ends with:

```text
COMPLETE: manuscript analyses reproduced from the frozen de-identified boundary.
```

The archetype stability analysis is the most computationally intensive step. Runtime depends on CPU and numerical-library versions.

## Configuration

The exact manuscript configuration is in [`config/analysis.yml`](config/analysis.yml). The file uses JSON syntax, which is valid YAML, so it can also be read in minimal Python environments with the standard library.

Core frozen settings include:

- random seed: `20260808`;
- facility-grouped development/validation split: frozen in the input table;
- candidate `k`: 2 through 12 for each layer;
- facility-bootstrap replicates: 20 per layer–k solution;
- minimum development-cluster size: `max(30, ceil(0.03 × Ndev))`;
- major-stratum sensitivity threshold: `N≥20`;
- unresolved-state sensitivity grid: `0, 0.05, 0.10, 0.20, 0.30, 0.50, 1.00`.

## Expected key results

The automated verifier checks, among other values:

- 3,869 events from 1,402 reports; 1,015 events with recoverable event-linked planning evidence;
- retained archetype solutions of 4 planned, 8 reported, and 9 evaluable patterns;
- 14 of 15 candidate cores with an exact-zero context minimum;
- worst-case identification widths from 0.3973 to 0.7273;
- 861 of 862 estimable, non-tied cross-context complete-case orderings unidentified under worst-case bounds;
- 743 of 744 unidentified after restricting both compared strata to `N≥20`.

Machine-readable expected values are stored in [`reference/expected_key_results.json`](reference/expected_key_results.json). The final audit is written to `results/REPRODUCIBILITY_VERIFICATION.md`.

## Output map

See [MANUSCRIPT_OUTPUT_MAP.md](MANUSCRIPT_OUTPUT_MAP.md) for the script-to-figure/table mapping. All generated outputs are written under `results/`; no script writes to the input directory or to the EnvCoRe-SW release.

## Interpretation boundary

Report-internal evaluability is a structural evidence property. It is not an official regulatory-applicability or compliance determination. Partial-identification regions retain unresolved event states; they are not sampling confidence intervals. Cross-layer archetype correspondences are documentary mappings, not temporal or causal environmental transitions.

## Related public resources

- This analysis package: [GitHub](https://github.com/jody557/EnvCoRe-SW-monitoring-comparability-analysis); [archived release DOI](https://doi.org/10.5281/zenodo.21990938)
- EnvCoRe-SW v6: [version DOI](https://doi.org/10.5281/zenodo.21732007); [concept DOI](https://doi.org/10.5281/zenodo.21231125)
- EnvCoRe-SW public validation code: [GitHub](https://github.com/jody557/EnvCoRe-SW-public-validation-code); [archived v2.0.0 DOI](https://doi.org/10.5281/zenodo.21731218)

## License and citation

The software in `src/`, `scripts/`, and `tests/` is released under the [MIT License](LICENSE). The frozen analytical inputs in `data/` and the data-derived outputs in `results/` are released under the [Creative Commons Attribution 4.0 International License](DATA_LICENSE.md), consistent with the EnvCoRe-SW v6 source-data license. These licenses do not alter the privacy and interpretation boundaries described above.

``CITATION.cff` describes software version 1.0.0 and records the public repository, the reserved Zenodo software DOI, and the release date. The associated article DOI will be added when it becomes available.