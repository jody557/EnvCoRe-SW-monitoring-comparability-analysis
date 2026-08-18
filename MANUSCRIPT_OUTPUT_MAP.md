# Manuscript output map

| Manuscript item | Generator | Principal source table | Reproduced file |
|---|---|---|---|
| Figure 1 | `scripts/06_make_figures.py` | frozen event panels; monitoring-to-evidence attrition | `results/figures/figure_1.*` |
| Figure 2 | `scripts/03_archetype_analysis.py`, then `scripts/06_make_figures.py` | archetype profiles and cross-layer correspondence | `results/figures/figure_2.*` |
| Figure 3 | `scripts/04_candidate_coverage.py`, then `scripts/06_make_figures.py` | candidate overall/context metrics | `results/figures/figure_3.*` |
| Figure 4 | `scripts/05_partial_identification.py`, then `scripts/06_make_figures.py` | candidate identification regions and pairwise ordering summary | `results/figures/figure_4.*` |
| Figure S1 | `scripts/05_partial_identification.py`, then `scripts/06_make_figures.py` | assumption-indexed sensitivity | `results/figures/Figure_S1_assumption_indexed_sensitivity.*` |
| Table S1 | `scripts/02_document_aggregation.py`, then `scripts/07_make_si_tables.py` | report/event aggregation and pseudo-completeness | `results/si_tables/table_S1_document_aggregation_validation.csv` |
| Table S2 | `scripts/03_archetype_analysis.py`, then `scripts/07_make_si_tables.py` | complete k=2–12 selection trace | `results/si_tables/table_S2_archetype_model_selection.csv` |
| Table S3 | `scripts/07_make_si_tables.py` | frozen descriptive labels | `results/si_tables/table_S3_archetype_inventory.csv` |
| Table S4 | `scripts/03_archetype_analysis.py`, then `scripts/07_make_si_tables.py` | selected cross-layer correspondences | `results/si_tables/table_S4_selected_correspondences.csv` |
| Tables S5–S7 | `scripts/04_candidate_coverage.py`, then `scripts/07_make_si_tables.py` | coverage, rank concordance, N≥20 sensitivity | `results/si_tables/table_S5_*` to `table_S7_*` |
| Table S8 | `scripts/05_partial_identification.py`, then `scripts/07_make_si_tables.py` | overall identification regions | `results/si_tables/table_S8_partial_identification.csv` |
| Tables S9–S10 | `scripts/05_partial_identification.py`, then `scripts/07_make_si_tables.py` | cross-context ordering identifiability | `results/si_tables/table_S9_*`, `table_S10_*` |
| Table S11 | `scripts/07_make_si_tables.py`, verified by `scripts/08_verify_manuscript_results.py` | internal consistency checks | `results/si_tables/table_S11_reproducibility_checks.csv` |

PNG files are intended for manuscript assembly, SVG files for editable vector output, and PDF files for archival/vector use.
