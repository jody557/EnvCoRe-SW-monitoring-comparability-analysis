from __future__ import annotations

import _bootstrap  # noqa: F401
from envcore_comparability.figures import figure1, figure2, figure3, figure4, figure_s1
from envcore_comparability.io import read_csv


def main() -> None:
    events = read_csv("data/frozen_event_panels.csv.gz")
    labels = read_csv("data/archetype_labels.csv")
    attrition = read_csv("results/tables/monitoring_to_evidence_attrition.csv")
    profiles = read_csv("results/tables/archetype_parameter_profiles.csv")
    correspondence = read_csv("results/tables/archetype_cross_layer_correspondence.csv")
    coverage = read_csv("results/tables/candidate_overall_context_metrics.csv")
    identifiability = read_csv("results/tables/candidate_overall_identifiability.csv")
    pair_summary = read_csv("results/tables/pairwise_ordering_summary.csv")
    sensitivity = read_csv("results/tables/assumption_indexed_sensitivity.csv")
    figure1(events, attrition)
    figure2(profiles, correspondence, labels)
    figure3(coverage)
    figure4(identifiability, pair_summary)
    figure_s1(sensitivity)
    print("PASS: Figures 1-4 and Figure S1 written as PNG, SVG, and PDF")


if __name__ == "__main__":
    main()
