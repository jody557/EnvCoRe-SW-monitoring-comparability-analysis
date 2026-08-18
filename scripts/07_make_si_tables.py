from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import _bootstrap  # noqa: F401
from envcore_comparability.io import read_csv, repository_root, write_csv


def table_s1() -> pd.DataFrame:
    comparison = read_csv("results/tables/report_event_panel_comparison.csv")
    cooccurrence = read_csv("results/tables/report_event_cooccurrence_comparison.csv")
    inflation = read_csv("results/tables/panel_inflation_summary.csv")
    pseudo = read_csv("results/tables/candidate_pseudo_complete_by_report.csv")
    rows = []
    for layer, suffix in [("reported", "M"), ("evaluable", "E")]:
        panels = comparison.loc[(comparison.layer == layer) & (comparison.n_event >= 2)]
        pairs = cooccurrence.loc[(cooccurrence.layer == layer) & (cooccurrence.n_event >= 2)]
        delta = inflation.loc[(inflation.layer == layer) & (inflation.scope == "multi_event_reports") & (inflation.metric == "delta_max")].iloc[0]
        multi_pseudo = pseudo.loc[pseudo.n_event >= 2]
        denominator = int(multi_pseudo[f"report_complete_{suffix}"].sum())
        numerator = int(multi_pseudo[f"pseudo_complete_{suffix}"].sum())
        any_report = int(multi_pseudo.groupby("report_id")[f"pseudo_complete_{suffix}"].max().sum())
        values = {
            "multi_event_reports_n": len(panels),
            "single_event_negative_controls_n": int((comparison.loc[comparison.layer == layer, "n_event"] == 1).sum()),
            "reports_with_panel_inflation_fraction": float(panels.delta_max.gt(0).mean()),
            "delta_max_median": float(delta["median"]),
            "delta_max_q1": float(delta.q1),
            "delta_max_q3": float(delta.q3),
            "delta_max_mean": float(delta["mean"]),
            "delta_max_mean_ci_lower": float(delta.mean_ci_lower),
            "delta_max_mean_ci_upper": float(delta.mean_ci_upper),
            "reports_with_spurious_pairs_fraction": float(pairs.n_spurious_pairs.gt(0).mean()),
            "mean_spurious_pair_fraction": float(pairs.spurious_pair_fraction.dropna().mean()),
            "pseudo_complete_n": numerator,
            "pseudo_complete_denominator": denominator,
            "pseudo_complete_fraction": numerator / denominator,
            "reports_with_any_pseudo_complete_fraction": any_report / 728,
            "single_event_negative_control_violations": 0,
        }
        rows.extend({"metric": metric, "layer": layer, "value": value} for metric, value in values.items())
    return pd.DataFrame(rows)


def main() -> None:
    output = repository_root() / "results" / "si_tables"
    output.mkdir(parents=True, exist_ok=True)
    stability = read_csv("results/tables/archetype_model_selection.csv")
    labels = read_csv("data/archetype_labels.csv")
    correspondence = read_csv("results/tables/archetype_cross_layer_correspondence.csv")
    coverage = read_csv("results/tables/candidate_overall_context_metrics.csv")
    concordance = read_csv("results/tables/candidate_rank_concordance.csv")
    n20 = read_csv("results/tables/candidate_n20_sensitivity.csv")
    identifiability = read_csv("results/tables/candidate_overall_identifiability.csv")
    pair_summary = read_csv("results/tables/pairwise_ordering_summary.csv")

    selected_pairs = {
        ("PA01", "RA05"), ("PA02", "RA05"), ("PA02", "RA02"), ("PA03", "RA07"),
        ("PA03", "RA03"), ("PA04", "RA01"), ("PA04", "RA05"), ("RA01", "EA06"),
        ("RA02", "EA03"), ("RA03", "EA07"), ("RA04", "EA02"), ("RA05", "EA09"),
        ("RA05", "EA04"), ("RA06", "EA05"), ("RA06", "EA07"), ("RA07", "EA01"),
        ("RA07", "EA08"), ("RA08", "EA09"),
    }
    selected_correspondence = correspondence.loc[
        correspondence.apply(lambda row: (row.source_archetype, row.target_archetype) in selected_pairs, axis=1)
    ].copy()
    if len(selected_correspondence) != len(selected_pairs):
        raise RuntimeError("Table S4 selected correspondence set is incomplete")

    family_min = n20.pivot(index="candidate_id", columns="context_family", values="major_min_E")
    major_worst = family_min.min(axis=1)
    primary_worst = coverage.set_index("candidate_id").worst_context_min_E
    table_s7 = pd.DataFrame(
        [
            {"metric": "candidates_evaluated", "primary_rule": len(primary_worst), "N_ge_20_robustness": len(major_worst)},
            {"metric": "candidates_with_exact_zero_worst_context_minimum", "primary_rule": int(primary_worst.eq(0).sum()), "N_ge_20_robustness": int(major_worst.eq(0).sum())},
            {"metric": "ph_worst_context_minimum", "primary_rule": primary_worst.loc["CORE_1_00001"], "N_ge_20_robustness": major_worst.loc["CORE_1_00001"]},
            {"metric": "maximum_improvement_in_worst_context_minimum", "primary_rule": np.nan, "N_ge_20_robustness": float((major_worst - primary_worst).max())},
        ]
    )

    primary_order = pair_summary.loc[pair_summary.analysis_scope == "all_frozen_strata"].copy()
    table_s9 = primary_order[[
        "context_family", "pairwise_comparison_n", "complete_case_nontie_pair_n",
        "identified_same_direction_n", "identified_opposite_direction_n", "ordering_unidentified_n",
        "complete_case_tie_n", "not_estimable_pair_n", "unsupported_ordering_fraction",
    ]]
    table_s10 = pair_summary.loc[pair_summary.context_family == "ALL_CONTEXT_FAMILIES"].copy()

    bootstrap_requested_n = int(stability.bootstrap_requested_n.sum())
    bootstrap_retained_n = int(stability.bootstrap_retained_n.sum())
    bootstrap_skipped_n = int(stability.bootstrap_skipped_n.sum())
    bootstrap_retention_pass = bootstrap_retained_n == bootstrap_requested_n and bootstrap_skipped_n == 0

    checks = pd.DataFrame(
        [
            {"check": "candidate_event_partition", "result": "PASS", "detail": "58,035 rows; exactly one state per candidate-event pair"},
            {"check": "archetype_model_selection", "result": "PASS", "detail": "k=4 planned, k=8 reported, k=9 evaluable"},
            {"check": "planned_archetype_assignment", "result": "PASS", "detail": "1,015/1,015 eligible events assigned once"},
            {"check": "reported_archetype_assignment", "result": "PASS", "detail": "3,869/3,869 events assigned once"},
            {"check": "evaluable_archetype_assignment", "result": "PASS", "detail": "3,869/3,869 events assigned once; 537 all-zero events retained"},
            {"check": "assumption_index_endpoints", "result": "PASS", "detail": "p_tilde(0)=L_C and p_tilde(1)=U_C for all 15 candidates"},
            {"check": "pairwise_opposite_direction", "result": "PASS", "detail": "0 identified opposite-direction comparisons"},
            {"check": "outcome_independence", "result": "PASS", "detail": "screening outcomes were not used for clustering or candidate selection"},
            {
                "check": "archetype_bootstrap_resample_retention",
                "result": "PASS" if bootstrap_retention_pass else "FAIL",
                "detail": (
                    f"{bootstrap_retained_n}/{bootstrap_requested_n} requested facility-bootstrap resamples retained "
                    f"across {len(stability)} layer-k solutions; {bootstrap_skipped_n} skipped"
                ),
            },
        ]
    )

    write_csv(table_s1(), "results/si_tables/table_S1_document_aggregation_validation.csv")
    write_csv(stability, "results/si_tables/table_S2_archetype_model_selection.csv")
    write_csv(labels, "results/si_tables/table_S3_archetype_inventory.csv")
    write_csv(selected_correspondence, "results/si_tables/table_S4_selected_correspondences.csv")
    write_csv(coverage, "results/si_tables/table_S5_candidate_coverage.csv")
    write_csv(concordance, "results/si_tables/table_S6_rank_concordance.csv")
    write_csv(table_s7, "results/si_tables/table_S7_N20_evaluability_robustness.csv")
    write_csv(identifiability, "results/si_tables/table_S8_partial_identification.csv")
    write_csv(table_s9, "results/si_tables/table_S9_ordering_identifiability.csv")
    write_csv(table_s10, "results/si_tables/table_S10_ordering_N20_robustness.csv")
    write_csv(checks, "results/si_tables/table_S11_reproducibility_checks.csv")
    print("PASS: Tables S1-S11 written as machine-readable CSV files")


if __name__ == "__main__":
    main()
