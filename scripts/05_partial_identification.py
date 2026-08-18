from __future__ import annotations

import _bootstrap  # noqa: F401
from envcore_comparability.analyses import (
    assumption_indexed_sensitivity,
    context_identifiability,
    overall_identifiability,
    pairwise_context_ordering,
    pairwise_ordering_summary,
)
from envcore_comparability.io import load_config, read_csv, write_csv


def main() -> None:
    config = load_config()
    states = read_csv(config["inputs"]["candidate_event_states"])
    candidates = read_csv(config["inputs"]["candidate_cores"])
    overall = overall_identifiability(states, candidates)
    context = context_identifiability(states, config["candidate_analysis"]["major_stratum_min_n"])
    pairs = pairwise_context_ordering(context, config["partial_identification"]["tolerance"])
    summary = pairwise_ordering_summary(pairs)
    sensitivity = assumption_indexed_sensitivity(overall, config["partial_identification"]["pi_grid"])
    write_csv(overall, "results/tables/candidate_overall_identifiability.csv")
    write_csv(context, "results/tables/candidate_context_identifiability.csv")
    write_csv(pairs, "results/tables/pairwise_context_ordering.csv")
    write_csv(summary, "results/tables/pairwise_ordering_summary.csv")
    write_csv(sensitivity, "results/tables/assumption_indexed_sensitivity.csv")
    row = summary.loc[(summary.analysis_scope == "all_frozen_strata") & (summary.context_family == "ALL_CONTEXT_FAMILIES")].iloc[0]
    print(f"PASS: {int(row.ordering_unidentified_n)}/{int(row.complete_case_nontie_pair_n)} estimable non-tied orderings unidentified")


if __name__ == "__main__":
    main()
