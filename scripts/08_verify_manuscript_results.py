from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

import _bootstrap  # noqa: F401
from envcore_comparability.io import load_config, read_csv, repository_root, validate_manifest


ROOT = repository_root()


def close(actual: float, expected: float, tolerance: float = 1e-12) -> bool:
    return bool(np.isclose(actual, expected, atol=tolerance, rtol=0))


def record(rows: list[dict[str, Any]], check: str, actual: Any, expected: Any, passed: bool) -> None:
    rows.append({"check": check, "actual": actual, "expected": expected, "pass": bool(passed)})


def privacy_scan() -> list[str]:
    slash = "\\"
    forbidden = [
        "E:" + slash + "eleven",
        "D:" + slash,
        "C:" + slash + "Users",
        "P047" + "EVT_",
        "R" + "PT_",
        "F" + "AC_",
        "sample_date_" + "authoritative",
        "sampling_point_" + "id",
    ]
    extensions = {".py", ".md", ".yml", ".yaml", ".json", ".csv", ".toml", ".txt", ".cff"}
    violations: list[str] = []
    excluded = {".venv", ".git", ".pytest_cache", "__pycache__"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in extensions or excluded.intersection(path.parts):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for token in forbidden:
            if token in text:
                violations.append(f"{path.relative_to(ROOT).as_posix()}: {token}")
    return violations


def main() -> None:
    config = load_config()
    expected = json.loads((ROOT / "reference" / "expected_key_results.json").read_text(encoding="utf-8"))
    validate_manifest()
    events = read_csv("data/frozen_event_panels.csv.gz")
    candidates = read_csv("data/candidate_cores.csv")
    states = read_csv("data/frozen_candidate_event_states.csv.gz")
    aggregation = read_csv("results/tables/document_aggregation_summary.csv")
    pseudo = read_csv("results/tables/candidate_pseudo_complete_by_report.csv")
    attrition = read_csv("results/tables/monitoring_to_evidence_attrition.csv").set_index("stage")
    stability = read_csv("results/tables/archetype_model_selection.csv")
    coverage = read_csv("results/tables/candidate_overall_context_metrics.csv")
    concordance = read_csv("results/tables/candidate_rank_concordance.csv")
    overall = read_csv("results/tables/candidate_overall_identifiability.csv")
    sensitivity = read_csv("results/tables/assumption_indexed_sensitivity.csv")
    pairs = read_csv("results/tables/pairwise_context_ordering.csv")
    summary = read_csv("results/tables/pairwise_ordering_summary.csv")

    checks: list[dict[str, Any]] = []
    cohort = expected["cohort"]
    record(checks, "event_n", events.event_id.nunique(), cohort["event_n"], events.event_id.nunique() == cohort["event_n"])
    record(checks, "report_n", events.report_id.nunique(), cohort["report_n"], events.report_id.nunique() == cohort["report_n"])
    record(checks, "facility_n", events.facility_id.nunique(), cohort["facility_n"], events.facility_id.nunique() == cohort["facility_n"])
    record(checks, "plan_linked_event_n", int(events.planned_panel_observed.sum()), cohort["plan_linked_event_n"], int(events.planned_panel_observed.sum()) == cohort["plan_linked_event_n"])
    record(checks, "candidate_event_partition", int(states.duplicated(["candidate_id", "event_id"]).sum()), 0, not states.duplicated(["candidate_id", "event_id"]).any())
    record(checks, "candidate_outcome_independence", bool(candidates.screening_outcome_used_for_selection.any()), False, not candidates.screening_outcome_used_for_selection.any())

    aggregation_expected = expected["document_aggregation"]
    for layer, expected_n in [("reported", aggregation_expected["reported_inflated_report_n"]), ("evaluable", aggregation_expected["evaluable_inflated_report_n"])]:
        row = aggregation.loc[(aggregation.layer == layer) & (aggregation.metric == "reports_with_panel_inflation_fraction")].iloc[0]
        record(checks, f"{layer}_inflated_report_n", int(row.numerator), expected_n, int(row.numerator) == expected_n)
    multi = pseudo.loc[pseudo.n_event >= 2]
    for suffix, prefix in [("M", "reported"), ("E", "evaluable")]:
        numerator = int(multi[f"pseudo_complete_{suffix}"].sum())
        denominator = int(multi[f"report_complete_{suffix}"].sum())
        record(checks, f"{prefix}_pseudo_n", numerator, aggregation_expected[f"{prefix}_pseudo_n"], numerator == aggregation_expected[f"{prefix}_pseudo_n"])
        record(checks, f"{prefix}_pseudo_denominator", denominator, aggregation_expected[f"{prefix}_pseudo_denominator"], denominator == aggregation_expected[f"{prefix}_pseudo_denominator"])

    attrition_expected = expected["monitoring_to_evidence"]
    for stage, key in [("required", "required_opportunity_n"), ("reported_given_required", "reported_given_required_n"), ("evaluable_given_required", "evaluable_given_required_n")]:
        actual = int(attrition.loc[stage, "opportunity_n"])
        record(checks, key, actual, attrition_expected[key], actual == attrition_expected[key])
    value = float(attrition.loc["evaluable_given_required", "conditional_fraction"])
    record(checks, "evaluable_given_required_fraction", value, attrition_expected["evaluable_given_required_fraction"], close(value, attrition_expected["evaluable_given_required_fraction"]))

    selected = stability.loc[stability.selected].set_index("layer")
    for layer, values in expected["archetypes"].items():
        record(checks, f"{layer}_selected_k", int(selected.loc[layer, "k"]), values["selected_k"], int(selected.loc[layer, "k"]) == values["selected_k"])
        record(checks, f"{layer}_bootstrap_ari", float(selected.loc[layer, "bootstrap_ari_mean"]), values["bootstrap_ari"], close(float(selected.loc[layer, "bootstrap_ari_mean"]), values["bootstrap_ari"]))
        record(checks, f"{layer}_heldout_ari", float(selected.loc[layer, "heldout_assignment_stability_ari"]), values["heldout_ari"], close(float(selected.loc[layer, "heldout_assignment_stability_ari"]), values["heldout_ari"]))

    bootstrap_replicates = int(config["archetypes"]["bootstrap_replicates"])
    expected_bootstrap_requested_n = int(len(stability) * bootstrap_replicates)
    bootstrap_requested_n = int(stability.bootstrap_requested_n.sum())
    bootstrap_retained_n = int(stability.bootstrap_retained_n.sum())
    bootstrap_skipped_n = int(stability.bootstrap_skipped_n.sum())
    bootstrap_retention_ok = bool(
        stability.bootstrap_requested_n.eq(bootstrap_replicates).all()
        and bootstrap_requested_n == expected_bootstrap_requested_n
        and bootstrap_retained_n == expected_bootstrap_requested_n
        and bootstrap_skipped_n == 0
    )
    record(
        checks,
        "archetype_bootstrap_resample_retention",
        f"{bootstrap_retained_n}/{bootstrap_requested_n}; skipped={bootstrap_skipped_n}",
        f"{expected_bootstrap_requested_n}/{expected_bootstrap_requested_n}; skipped=0",
        bootstrap_retention_ok,
    )

    candidate_expected = expected["candidate_coverage"]
    record(checks, "candidate_n", len(coverage), candidate_expected["candidate_n"], len(coverage) == candidate_expected["candidate_n"])
    record(checks, "zero_min_candidate_n", int(coverage.any_zero_min_context.sum()), candidate_expected["zero_min_candidate_n"], int(coverage.any_zero_min_context.sum()) == candidate_expected["zero_min_candidate_n"])
    record(checks, "overall_E_min", float(coverage.overall_E.min()), candidate_expected["overall_E_min"], close(float(coverage.overall_E.min()), candidate_expected["overall_E_min"]))
    record(checks, "overall_E_max", float(coverage.overall_E.max()), candidate_expected["overall_E_max"], close(float(coverage.overall_E.max()), candidate_expected["overall_E_max"]))
    ph_min = float(coverage.set_index("candidate_id").loc["CORE_1_00001", "worst_context_min_E"])
    record(checks, "ph_worst_context_min_E", ph_min, candidate_expected["ph_worst_context_min_E"], close(ph_min, candidate_expected["ph_worst_context_min_E"]))
    for index, value in enumerate(concordance.spearman_rho):
        record(checks, f"spearman_rho_{index + 1}", float(value), candidate_expected["spearman_rho"][index], close(float(value), candidate_expected["spearman_rho"][index]))

    partial = expected["partial_identification"]
    for name, actual in [("width_min", overall.W_C.min()), ("width_max", overall.W_C.max()), ("width_median", overall.W_C.median())]:
        record(checks, name, float(actual), partial[name], close(float(actual), partial[name]))
    primary = summary.loc[(summary.analysis_scope == "all_frozen_strata") & (summary.context_family == "ALL_CONTEXT_FAMILIES")].iloc[0]
    major = summary.loc[(summary.analysis_scope == "major_strata_N_ge_20") & (summary.context_family == "ALL_CONTEXT_FAMILIES")].iloc[0]
    for name, actual in [("all_pair_n", primary.pairwise_comparison_n), ("estimable_nontie_pair_n", primary.complete_case_nontie_pair_n), ("ordering_unidentified_n", primary.ordering_unidentified_n), ("major_n20_nontie_pair_n", major.complete_case_nontie_pair_n), ("major_n20_unidentified_n", major.ordering_unidentified_n)]:
        record(checks, name, int(actual), partial[name], int(actual) == partial[name])
    opposite = int((pairs.classification == "identified_opposite_direction").sum())
    record(checks, "opposite_direction_n", opposite, partial["opposite_direction_n"], opposite == partial["opposite_direction_n"])
    endpoints = sensitivity.groupby("candidate_id").agg(first_pi=("pi", "min"), last_pi=("pi", "max"))
    endpoint_ok = bool(endpoints.first_pi.eq(0).all() and endpoints.last_pi.eq(1).all())
    record(checks, "sensitivity_endpoints_present", endpoint_ok, True, endpoint_ok)

    violations = privacy_scan()
    record(checks, "privacy_scan", len(violations), 0, not violations)
    frame = pd.DataFrame(checks)
    status = "PASS" if frame["pass"].all() else "FAIL"
    frame.to_csv(ROOT / "results" / "verification_checks.csv", index=False)
    report_lines = [
        "# Reproducibility verification",
        "",
        f"Status: **{status}**",
        "",
        f"Passed checks: **{int(frame['pass'].sum())}/{len(frame)}**",
        "",
        "The verification starts from the frozen de-identified manuscript inputs. It checks the input manifest, cohort accounting, document-aggregation results, archetype selection, candidate coverage, partial-identification algebra, cross-context ordering, outcome independence, and the disclosure boundary.",
        "",
    ]
    if violations:
        report_lines.extend(["## Privacy-scan findings", "", *[f"- {item}" for item in violations], ""])
    report_lines.extend(["## Check table", "", "| Check | Actual | Expected | Pass |", "|---|---:|---:|:---:|"])
    for row in frame.to_dict(orient="records"):
        report_lines.append(f"| {row['check']} | {row['actual']} | {row['expected']} | {'yes' if row['pass'] else 'no'} |")
    report_lines.append("")
    (ROOT / "results" / "REPRODUCIBILITY_VERIFICATION.md").write_text("\n".join(report_lines), encoding="utf-8")
    if status != "PASS":
        raise RuntimeError("Manuscript-result verification failed; inspect results/verification_checks.csv")
    print(f"PASS: {len(frame)}/{len(frame)} manuscript and disclosure checks")


if __name__ == "__main__":
    main()
