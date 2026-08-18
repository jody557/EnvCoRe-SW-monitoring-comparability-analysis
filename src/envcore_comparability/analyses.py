from __future__ import annotations

from collections import Counter
from itertools import combinations
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

from .archetypes import panel_set, panel_text


CONTEXT_FAMILIES = ["year", "facility_type", "monitoring_type"]


def _context_value(series: pd.Series) -> tuple[str, bool]:
    values = sorted({str(value) for value in series.dropna() if str(value).strip()})
    if not values:
        return "unknown", False
    return (values[0], False) if len(values) == 1 else ("mixed:" + "|".join(values), True)


def document_aggregation(events: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    comparison_rows: list[dict[str, Any]] = []
    cooccurrence_rows: list[dict[str, Any]] = []
    pair_counters: dict[str, dict[str, Counter[tuple[str, str]]]] = {
        "reported": {"report": Counter(), "event": Counter(), "spurious": Counter()},
        "evaluable": {"report": Counter(), "event": Counter(), "spurious": Counter()},
    }
    for report_id, group in events.groupby("report_id", sort=True):
        group = group.sort_values("event_id")
        facility_id, _ = _context_value(group["facility_id"])
        year, _ = _context_value(group["year"])
        facility_type, facility_type_mixed = _context_value(group["facility_type"])
        monitoring_type, monitoring_type_mixed = _context_value(group["monitoring_type"])
        event_n = len(group)
        report_class = "single_event" if event_n == 1 else "multi_event"
        for layer, panel_column in [("reported", "reported_panel"), ("evaluable", "evaluable_panel")]:
            event_sets = [set(panel_set(value)) for value in group[panel_column]]
            union = set().union(*event_sets) if event_sets else set()
            sizes = np.asarray([len(values) for values in event_sets], dtype=float)
            maximum = int(sizes.max()) if len(sizes) else 0
            median = float(np.median(sizes)) if len(sizes) else np.nan
            report_pairs = set(combinations(sorted(union), 2))
            event_pairs = set().union(*(set(combinations(sorted(values), 2)) for values in event_sets)) if event_sets else set()
            spurious_pairs = report_pairs - event_pairs
            for pair in report_pairs:
                pair_counters[layer]["report"][pair] += 1
            for pair in event_pairs:
                pair_counters[layer]["event"][pair] += 1
            for pair in spurious_pairs:
                pair_counters[layer]["spurious"][pair] += 1
            common = {
                "report_id": report_id,
                "facility_id": facility_id,
                "year": year,
                "facility_type": facility_type,
                "monitoring_type": monitoring_type,
                "facility_type_mixed_within_report": facility_type_mixed,
                "monitoring_type_mixed_within_report": monitoring_type_mixed,
                "n_event": event_n,
                "report_event_class": report_class,
                "layer": layer,
            }
            comparison_rows.append(
                {
                    **common,
                    "report_union_panel": panel_text(union),
                    "report_panel_size": len(union),
                    "max_event_panel_size": maximum,
                    "median_event_panel_size": median,
                    "delta_max": len(union) - maximum,
                    "delta_median": len(union) - median,
                    "inflation_ratio_max": len(union) / maximum if maximum else np.nan,
                }
            )
            cooccurrence_rows.append(
                {
                    **common,
                    "n_report_pairs": len(report_pairs),
                    "n_event_supported_pairs": len(event_pairs),
                    "n_spurious_pairs": len(spurious_pairs),
                    "spurious_pair_fraction": len(spurious_pairs) / len(report_pairs) if report_pairs else np.nan,
                }
            )
    comparison = pd.DataFrame(comparison_rows)
    cooccurrence = pd.DataFrame(cooccurrence_rows)
    pair_rows: list[dict[str, Any]] = []
    for layer in ["reported", "evaluable"]:
        all_pairs = sorted(set(pair_counters[layer]["report"]) | set(pair_counters[layer]["event"]) | set(pair_counters[layer]["spurious"]))
        for first, second in all_pairs:
            pair = first, second
            report_n = pair_counters[layer]["report"][pair]
            event_n = pair_counters[layer]["event"][pair]
            spurious_n = pair_counters[layer]["spurious"][pair]
            pair_rows.append(
                {
                    "layer": layer,
                    "parameter_j": first,
                    "parameter_k": second,
                    "reports_with_report_level_cooccurrence": report_n,
                    "reports_with_event_supported_cooccurrence": event_n,
                    "reports_with_spurious_cooccurrence": spurious_n,
                    "spurious_fraction": spurious_n / report_n if report_n else np.nan,
                }
            )
    pairs = pd.DataFrame(pair_rows).sort_values(
        ["layer", "reports_with_spurious_cooccurrence", "spurious_fraction", "parameter_j", "parameter_k"],
        ascending=[True, False, False, True, True],
    )
    return comparison, cooccurrence, pairs


def document_aggregation_summary(comparison: pd.DataFrame, cooccurrence: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for layer in ["reported", "evaluable"]:
        panel = comparison.loc[(comparison["layer"] == layer) & (comparison["n_event"] >= 2)]
        pairs = cooccurrence.loc[(cooccurrence["layer"] == layer) & (cooccurrence["n_event"] >= 2)]
        rows.extend(
            [
                {"layer": layer, "metric": "multi_event_report_n", "numerator": len(panel), "denominator": len(panel), "value": 1.0},
                {"layer": layer, "metric": "median_delta_max", "numerator": np.nan, "denominator": len(panel), "value": panel["delta_max"].median()},
                {"layer": layer, "metric": "mean_delta_max", "numerator": np.nan, "denominator": len(panel), "value": panel["delta_max"].mean()},
                {"layer": layer, "metric": "reports_with_panel_inflation_fraction", "numerator": int(panel["delta_max"].gt(0).sum()), "denominator": len(panel), "value": panel["delta_max"].gt(0).mean()},
                {"layer": layer, "metric": "reports_with_spurious_pairs_fraction", "numerator": int(pairs["n_spurious_pairs"].gt(0).sum()), "denominator": len(pairs), "value": pairs["n_spurious_pairs"].gt(0).mean()},
            ]
        )
    return pd.DataFrame(rows)


def _cluster_bootstrap(values: pd.Series, clusters: pd.Series, seed: int, replicates: int) -> dict[str, Any]:
    frame = pd.DataFrame({"value": pd.to_numeric(values, errors="coerce"), "cluster": clusters.astype(str)}).dropna(subset=["value"])
    grouped = [group.value.to_numpy(dtype=float) for _, group in frame.groupby("cluster", sort=True)]
    rng = np.random.default_rng(seed)
    means = np.empty(replicates)
    medians = np.empty(replicates)
    for index in range(replicates):
        sampled = rng.integers(0, len(grouped), size=len(grouped))
        array = np.concatenate([grouped[item] for item in sampled])
        means[index] = array.mean()
        medians[index] = np.median(array)
    return {
        "bootstrap_unit": "facility_id_cluster",
        "bootstrap_cluster_n": len(grouped),
        "mean_ci_lower": float(np.quantile(means, 0.025)),
        "mean_ci_upper": float(np.quantile(means, 0.975)),
        "median_ci_lower": float(np.quantile(medians, 0.025)),
        "median_ci_upper": float(np.quantile(medians, 0.975)),
    }


def panel_inflation_summary(comparison: pd.DataFrame, seed: int = 20260810, replicates: int = 2000) -> pd.DataFrame:
    rows = []
    offset = 0
    metrics = ["report_panel_size", "delta_max", "delta_median", "inflation_ratio_max"]
    for layer in ["reported", "evaluable"]:
        layer_frame = comparison.loc[comparison.layer == layer]
        scopes = [
            ("all_reports", layer_frame),
            ("single_event_reports", layer_frame.loc[layer_frame.n_event == 1]),
            ("multi_event_reports", layer_frame.loc[layer_frame.n_event >= 2]),
        ]
        for scope, scope_frame in scopes:
            for metric in metrics:
                values = pd.to_numeric(scope_frame[metric], errors="coerce").dropna()
                rows.append(
                    {
                        "layer": layer,
                        "scope": scope,
                        "metric": metric,
                        "report_n": len(scope_frame),
                        "nonmissing_n": len(values),
                        "median": float(values.median()),
                        "q1": float(values.quantile(0.25)),
                        "q3": float(values.quantile(0.75)),
                        "iqr": float(values.quantile(0.75) - values.quantile(0.25)),
                        "mean": float(values.mean()),
                        **_cluster_bootstrap(scope_frame[metric], scope_frame.facility_id, seed + offset, replicates),
                        "bootstrap_replicates": replicates,
                    }
                )
                offset += 1
    return pd.DataFrame(rows)


def pseudo_complete_candidates(
    comparison: pd.DataFrame,
    candidate_states: pd.DataFrame,
    candidates: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    union_lookup = {
        (row.report_id, row.layer): set(panel_set(row.report_union_panel))
        for row in comparison.itertuples(index=False)
    }
    report_meta = comparison.loc[comparison["layer"] == "reported", ["report_id", "n_event", "report_event_class"]].copy()
    event_supported = (
        candidate_states.groupby(["candidate_id", "report_id"], observed=True)
        .agg(
            event_supported_complete_M=("complete_measurement", "max"),
            event_supported_complete_E=("complete_evaluable", "max"),
            candidate_event_n=("event_id", "nunique"),
        )
        .reset_index()
    )
    rows: list[dict[str, Any]] = []
    for report in report_meta.itertuples(index=False):
        for candidate in candidates.itertuples(index=False):
            required = set(str(candidate.parameters).split("|"))
            rows.append(
                {
                    "candidate_id": candidate.candidate_id,
                    "report_id": report.report_id,
                    "n_event": report.n_event,
                    "report_event_class": report.report_event_class,
                    "report_complete_M": required.issubset(union_lookup[(report.report_id, "reported")]),
                    "report_complete_E": required.issubset(union_lookup[(report.report_id, "evaluable")]),
                }
            )
    detail = pd.DataFrame(rows).merge(event_supported, on=["candidate_id", "report_id"], how="left", validate="one_to_one")
    detail["pseudo_complete_M"] = detail["report_complete_M"] & ~detail["event_supported_complete_M"].astype(bool)
    detail["pseudo_complete_E"] = detail["report_complete_E"] & ~detail["event_supported_complete_E"].astype(bool)
    summaries: list[dict[str, Any]] = []
    for candidate_id, group in detail.groupby("candidate_id", sort=True):
        row: dict[str, Any] = {"candidate_id": candidate_id}
        for suffix in ["M", "E"]:
            complete = int(group[f"report_complete_{suffix}"].sum())
            event = int(group[f"event_supported_complete_{suffix}"].sum())
            pseudo = int(group[f"pseudo_complete_{suffix}"].sum())
            row.update(
                {
                    f"reports_report_complete_{suffix}": complete,
                    f"reports_event_supported_complete_{suffix}": event,
                    f"reports_pseudo_complete_{suffix}": pseudo,
                    f"pseudo_complete_{suffix}_fraction": pseudo / complete if complete else np.nan,
                    f"pseudo_complete_{suffix}_all_report_fraction": pseudo / len(group),
                }
            )
        summaries.append(row)
    summary = candidates[["candidate_id", "parameters", "panel_size"]].merge(pd.DataFrame(summaries), on="candidate_id", validate="one_to_one")
    return detail, summary


def attrition_summary(parameter_states: pd.DataFrame) -> pd.DataFrame:
    required = parameter_states["R_required"].astype(bool)
    reported = parameter_states["M_reported"].astype(bool)
    evaluable = parameter_states["E_evaluable"].astype(bool)
    rows = [
        {"stage": "required", "opportunity_n": int(required.sum()), "conditional_fraction": 1.0},
        {"stage": "reported_given_required", "opportunity_n": int((required & reported).sum()), "conditional_fraction": float((required & reported).sum() / required.sum())},
        {"stage": "evaluable_given_required", "opportunity_n": int((required & evaluable).sum()), "conditional_fraction": float((required & evaluable).sum() / required.sum())},
        {"stage": "evaluable_given_reported_and_required", "opportunity_n": int((required & reported & evaluable).sum()), "conditional_fraction": float((required & reported & evaluable).sum() / (required & reported).sum())},
    ]
    return pd.DataFrame(rows)


def _label_flags(value: Any) -> dict[str, bool]:
    text = "__MISSING__" if pd.isna(value) or not str(value).strip() else str(value)
    lower = text.lower()
    return {
        "is_missing_label": text == "__MISSING__",
        "is_unknown_or_unspecified_label": "unknown" in lower or "unspecified" in lower,
        "is_mixed_label": "mixed" in lower,
        "is_other_label": "other" in lower,
    }


def candidate_stratum_metrics(candidate_states: pd.DataFrame, major_n: int = 20) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for candidate_id, candidate in candidate_states.groupby("candidate_id", sort=True):
        base = candidate.iloc[0]
        for family in CONTEXT_FAMILIES:
            labels: list[Any] = list(pd.unique(candidate[family].dropna()))
            if candidate[family].isna().any():
                labels.append(np.nan)
            for label in labels:
                flags = _label_flags(label)
                subset = candidate.loc[candidate[family].isna()] if flags["is_missing_label"] else candidate.loc[candidate[family].eq(label)]
                event_n = len(subset)
                rows.append(
                    {
                        "candidate_id": candidate_id,
                        "panel_size": int(base["panel_size"]),
                        "parameters": str(base["parameters"]),
                        "context_family": family,
                        "context_stratum": "__MISSING__" if flags["is_missing_label"] else str(label),
                        "event_n": event_n,
                        "complete_M_n": int(subset["complete_measurement"].sum()),
                        "complete_M_fraction": float(subset["complete_measurement"].mean()),
                        "complete_E_n": int(subset["complete_evaluable"].sum()),
                        "complete_E_fraction": float(subset["complete_evaluable"].mean()),
                        "primary_included": not flags["is_missing_label"],
                        "major_n20_included": bool(not flags["is_missing_label"] and event_n >= major_n),
                        **flags,
                    }
                )
    return pd.DataFrame(rows).sort_values(["candidate_id", "context_family", "context_stratum"]).reset_index(drop=True)


def candidate_coverage_metrics(candidate_states: pd.DataFrame, candidates: pd.DataFrame, strata: pd.DataFrame) -> pd.DataFrame:
    overall = (
        candidate_states.groupby("candidate_id", sort=True)
        .agg(event_n=("event_id", "size"), complete_M_n=("complete_measurement", "sum"), complete_E_n=("complete_evaluable", "sum"))
        .reset_index()
    )
    overall["overall_M"] = overall["complete_M_n"] / overall["event_n"]
    overall["overall_E"] = overall["complete_E_n"] / overall["event_n"]
    metrics = candidates[["candidate_id", "panel_size", "parameters", "interpretive_role", "overall_decision"]].merge(overall, on="candidate_id", validate="one_to_one")
    for family, short in [("year", "year"), ("facility_type", "facility"), ("monitoring_type", "monitoring")]:
        subset = strata.loc[strata["context_family"].eq(family) & strata["primary_included"]]
        summary = (
            subset.groupby("candidate_id", sort=True)
            .agg(
                **{
                    f"min_{short}_E": ("complete_E_fraction", "min"),
                    f"max_{short}_E": ("complete_E_fraction", "max"),
                    f"represented_{short}_strata_n": ("context_stratum", "nunique"),
                    f"nonzero_{short}_strata_n": ("complete_E_n", lambda values: int((values > 0).sum())),
                }
            )
            .reset_index()
        )
        metrics = metrics.merge(summary, on="candidate_id", validate="one_to_one")
    metrics["worst_context_min_E"] = metrics[["min_year_E", "min_facility_E", "min_monitoring_E"]].min(axis=1)
    metrics["worst_context_gap"] = metrics["overall_E"] - metrics["worst_context_min_E"]
    metrics["any_zero_min_context"] = metrics[["min_year_E", "min_facility_E", "min_monitoring_E"]].eq(0).any(axis=1)
    for column in ["overall_M", "overall_E", "min_year_E", "min_facility_E", "min_monitoring_E", "worst_context_min_E"]:
        metrics[f"rank_{column}"] = metrics[column].rank(method="min", ascending=False).astype(int)
    return metrics.sort_values("candidate_id").reset_index(drop=True)


def rank_concordance(metrics: pd.DataFrame) -> pd.DataFrame:
    comparisons = {
        "overall_E_vs_min_year_E": "min_year_E",
        "overall_E_vs_min_facility_E": "min_facility_E",
        "overall_E_vs_min_monitoring_E": "min_monitoring_E",
        "overall_E_vs_worst_context_min_E": "worst_context_min_E",
    }
    rows = []
    for label, target in comparisons.items():
        spearman = spearmanr(metrics["overall_E"], metrics[target])
        kendall = kendalltau(metrics["overall_E"], metrics[target], variant="b")
        overall_rank = metrics["overall_E"].rank(method="min", ascending=False)
        target_rank = metrics[target].rank(method="min", ascending=False)
        rows.append(
            {
                "comparison": label,
                "n_candidates": len(metrics),
                "spearman_rho": float(spearman.statistic),
                "spearman_auxiliary_p_value": float(spearman.pvalue),
                "kendall_tau_b": float(kendall.statistic),
                "kendall_auxiliary_p_value": float(kendall.pvalue),
                "mean_absolute_shared_rank_difference": float((overall_rank - target_rank).abs().mean()),
                "maximum_absolute_shared_rank_difference": int((overall_rank - target_rank).abs().max()),
                "exact_shared_rank_match_n": int(overall_rank.eq(target_rank).sum()),
            }
        )
    return pd.DataFrame(rows)


def identifiability(frame: pd.DataFrame) -> dict[str, Any]:
    positive = int(frame["known_positive"].sum())
    negative = int(frame["known_negative"].sum())
    unresolved = int(frame["unresolved"].sum())
    total = len(frame)
    resolved = positive + negative
    return {
        "N_positive": positive,
        "N_negative": negative,
        "N_unresolved": unresolved,
        "total_n": total,
        "resolved_n": resolved,
        "p_CC": positive / resolved if resolved else np.nan,
        "L_C": positive / total,
        "U_C": (positive + unresolved) / total,
        "W_C": unresolved / total,
        "resolved_fraction": resolved / total,
        "unresolved_fraction": unresolved / total,
        "p_CC_estimable": resolved > 0,
    }


def overall_identifiability(candidate_states: pd.DataFrame, candidates: pd.DataFrame) -> pd.DataFrame:
    rows = []
    role = candidates.set_index("candidate_id")["interpretive_role"]
    for candidate_id, group in candidate_states.groupby("candidate_id", sort=True):
        result = identifiability(group)
        result.update(
            {
                "candidate_id": candidate_id,
                "parameters": group["parameters"].iloc[0],
                "panel_size": int(group["panel_size"].iloc[0]),
                "interpretive_role": role.loc[candidate_id],
            }
        )
        rows.append(result)
    return pd.DataFrame(rows).sort_values("candidate_id").reset_index(drop=True)


def assumption_indexed_sensitivity(overall: pd.DataFrame, pi_grid: list[float]) -> pd.DataFrame:
    rows = []
    for candidate in overall.itertuples(index=False):
        for pi in pi_grid:
            rows.append(
                {
                    "candidate_id": candidate.candidate_id,
                    "parameters": candidate.parameters,
                    "panel_size": candidate.panel_size,
                    "pi": pi,
                    "p_tilde": (candidate.N_positive + pi * candidate.N_unresolved) / candidate.total_n,
                    "L_C": candidate.L_C,
                    "U_C": candidate.U_C,
                }
            )
    return pd.DataFrame(rows)


def context_identifiability(candidate_states: pd.DataFrame, major_n: int = 20) -> pd.DataFrame:
    rows = []
    for candidate_id, candidate in candidate_states.groupby("candidate_id", sort=True):
        base = candidate.iloc[0]
        for family in CONTEXT_FAMILIES:
            labels: list[Any] = list(pd.unique(candidate[family].dropna()))
            if candidate[family].isna().any():
                labels.append(np.nan)
            for label in labels:
                flags = _label_flags(label)
                subset = candidate.loc[candidate[family].isna()] if flags["is_missing_label"] else candidate.loc[candidate[family].eq(label)]
                result = identifiability(subset)
                result.update(
                    {
                        "candidate_id": candidate_id,
                        "parameters": base["parameters"],
                        "panel_size": int(base["panel_size"]),
                        "context_family": family,
                        "context_stratum": "__MISSING__" if flags["is_missing_label"] else str(label),
                        "primary_included": not flags["is_missing_label"],
                        "major_n20_included": bool(not flags["is_missing_label"] and len(subset) >= major_n),
                        **flags,
                    }
                )
                rows.append(result)
    return pd.DataFrame(rows).sort_values(["candidate_id", "context_family", "context_stratum"]).reset_index(drop=True)


def _classify_pair(left: pd.Series, right: pd.Series, tolerance: float) -> dict[str, Any]:
    if not (bool(left["p_CC_estimable"]) and bool(right["p_CC_estimable"])):
        return {"classification": "not_estimable", "complete_case_direction": "not_estimable", "identified_bounds_direction": "not_identified"}
    difference = float(left["p_CC"] - right["p_CC"])
    if abs(difference) <= tolerance:
        return {"classification": "complete_case_tie", "complete_case_direction": "tie", "identified_bounds_direction": "not_identified"}
    complete_direction = "g_higher" if difference > 0 else "h_higher"
    if float(left["L_C"]) > float(right["U_C"]) + tolerance:
        identified = "g_higher"
    elif float(right["L_C"]) > float(left["U_C"]) + tolerance:
        identified = "h_higher"
    else:
        identified = "not_identified"
    if identified == "not_identified":
        classification = "complete_case_difference_but_ordering_unidentified"
    elif identified == complete_direction:
        classification = "identified_same_direction"
    else:
        classification = "identified_opposite_direction"
    return {"classification": classification, "complete_case_direction": complete_direction, "identified_bounds_direction": identified}


def pairwise_context_ordering(context: pd.DataFrame, tolerance: float = 1e-12) -> pd.DataFrame:
    rows = []
    for (candidate_id, family), group in context.groupby(["candidate_id", "context_family"], sort=True):
        group = group.loc[group["primary_included"]].sort_values("context_stratum").reset_index(drop=True)
        for left_index, right_index in combinations(range(len(group)), 2):
            left = group.iloc[left_index]
            right = group.iloc[right_index]
            rows.append(
                {
                    "candidate_id": candidate_id,
                    "parameters": left["parameters"],
                    "panel_size": int(left["panel_size"]),
                    "context_family": family,
                    "stratum_g": left["context_stratum"],
                    "stratum_h": right["context_stratum"],
                    "N_g": int(left["total_n"]),
                    "N_h": int(right["total_n"]),
                    "p_CC_g": left["p_CC"],
                    "p_CC_h": right["p_CC"],
                    "L_g": left["L_C"],
                    "U_g": left["U_C"],
                    "L_h": right["L_C"],
                    "U_h": right["U_C"],
                    "major_n20_pair": bool(left["major_n20_included"] and right["major_n20_included"]),
                    **_classify_pair(left, right, tolerance),
                }
            )
    return pd.DataFrame(rows).sort_values(["candidate_id", "context_family", "stratum_g", "stratum_h"]).reset_index(drop=True)


def _pair_counts(frame: pd.DataFrame) -> dict[str, Any]:
    counts = frame["classification"].value_counts()
    same = int(counts.get("identified_same_direction", 0))
    opposite = int(counts.get("identified_opposite_direction", 0))
    unidentified = int(counts.get("complete_case_difference_but_ordering_unidentified", 0))
    ties = int(counts.get("complete_case_tie", 0))
    not_estimable = int(counts.get("not_estimable", 0))
    non_tied = same + opposite + unidentified
    return {
        "pairwise_comparison_n": len(frame),
        "complete_case_nontie_pair_n": non_tied,
        "identified_same_direction_n": same,
        "identified_opposite_direction_n": opposite,
        "ordering_unidentified_n": unidentified,
        "complete_case_tie_n": ties,
        "not_estimable_pair_n": not_estimable,
        "unsupported_ordering_fraction": unidentified / non_tied if non_tied else np.nan,
    }


def pairwise_ordering_summary(pairs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for scope, subset in [("all_frozen_strata", pairs), ("major_strata_N_ge_20", pairs.loc[pairs["major_n20_pair"]])]:
        for family in [*CONTEXT_FAMILIES, "ALL_CONTEXT_FAMILIES"]:
            selected = subset if family == "ALL_CONTEXT_FAMILIES" else subset.loc[subset["context_family"] == family]
            rows.append({"analysis_scope": scope, "context_family": family, **_pair_counts(selected)})
    return pd.DataFrame(rows)
