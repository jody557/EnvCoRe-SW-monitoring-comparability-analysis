from __future__ import annotations

import _bootstrap  # noqa: F401
from envcore_comparability.analyses import (
    attrition_summary,
    document_aggregation,
    document_aggregation_summary,
    panel_inflation_summary,
    pseudo_complete_candidates,
)
from envcore_comparability.io import read_csv, write_csv


def main() -> None:
    events = read_csv("data/frozen_event_panels.csv.gz")
    parameters = read_csv("data/frozen_event_parameter_states.csv.gz")
    states = read_csv("data/frozen_candidate_event_states.csv.gz")
    candidates = read_csv("data/candidate_cores.csv")
    comparison, cooccurrence, pair_summary = document_aggregation(events)
    aggregation_summary = document_aggregation_summary(comparison, cooccurrence)
    pseudo_detail, pseudo_summary = pseudo_complete_candidates(comparison, states, candidates)
    write_csv(comparison, "results/tables/report_event_panel_comparison.csv")
    write_csv(cooccurrence, "results/tables/report_event_cooccurrence_comparison.csv")
    write_csv(pair_summary, "results/tables/spurious_parameter_pair_summary.csv")
    write_csv(aggregation_summary, "results/tables/document_aggregation_summary.csv")
    write_csv(panel_inflation_summary(comparison), "results/tables/panel_inflation_summary.csv")
    write_csv(pseudo_detail, "results/tables/candidate_pseudo_complete_by_report.csv")
    write_csv(pseudo_summary, "results/tables/candidate_pseudo_complete_summary.csv")
    write_csv(attrition_summary(parameters), "results/tables/monitoring_to_evidence_attrition.csv")
    print("PASS: document-aggregation and monitoring-to-evidence summaries written")


if __name__ == "__main__":
    main()
