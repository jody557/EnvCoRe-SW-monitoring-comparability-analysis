from __future__ import annotations

import _bootstrap  # noqa: F401
from envcore_comparability.analyses import candidate_coverage_metrics, candidate_stratum_metrics, rank_concordance
from envcore_comparability.io import load_config, read_csv, write_csv


def main() -> None:
    config = load_config()
    states = read_csv(config["inputs"]["candidate_event_states"])
    candidates = read_csv(config["inputs"]["candidate_cores"])
    minimum_n = config["candidate_analysis"]["major_stratum_min_n"]
    strata = candidate_stratum_metrics(states, minimum_n)
    metrics = candidate_coverage_metrics(states, candidates, strata)
    concordance = rank_concordance(metrics)
    major = strata.loc[strata.major_n20_included].groupby(["candidate_id", "context_family"], as_index=False).agg(
        major_min_E=("complete_E_fraction", "min"), major_strata_n=("context_stratum", "nunique")
    )
    write_csv(strata, "results/tables/candidate_context_stratum_metrics.csv")
    write_csv(metrics, "results/tables/candidate_overall_context_metrics.csv")
    write_csv(concordance, "results/tables/candidate_rank_concordance.csv")
    write_csv(major, "results/tables/candidate_n20_sensitivity.csv")
    print(f"PASS: {metrics.any_zero_min_context.sum()}/15 candidates have at least one zero context minimum")


if __name__ == "__main__":
    main()
