from __future__ import annotations

import pandas as pd

import _bootstrap  # noqa: F401
from envcore_comparability.archetypes import combine_assignments, cross_layer_correspondence, learn_panel_archetypes
from envcore_comparability.io import load_config, read_csv, write_csv


def main() -> None:
    config = load_config()
    settings = config["archetypes"]
    events = read_csv(config["inputs"]["event_panels"])
    common = {
        "k_min": settings["k_min"],
        "k_max": settings["k_max"],
        "bootstrap_replicates": settings["bootstrap_replicates"],
        "silhouette_sample_size": settings["silhouette_sample_size"],
        "minimum_cluster_n": settings["minimum_cluster_n"],
        "minimum_cluster_fraction": settings["minimum_cluster_fraction"],
    }
    results = {}
    for layer, panel_column in [("planned", "planned_panel"), ("reported", "reported_panel"), ("evaluable", "evaluable_panel")]:
        results[layer] = learn_panel_archetypes(
            events,
            layer,
            panel_column,
            seed=config["random_seed"] + settings["layer_seed_offsets"][layer],
            **common,
        )
        write_csv(results[layer].assignments, f"results/tables/{layer}_archetype_assignments.csv")
    stability = pd.concat([result.stability for result in results.values()], ignore_index=True)
    profiles = pd.concat([result.profiles for result in results.values()], ignore_index=True)
    combined = combine_assignments(events, results)
    correspondence = cross_layer_correspondence(combined)
    write_csv(stability, "results/tables/archetype_model_selection.csv")
    write_csv(profiles, "results/tables/archetype_parameter_profiles.csv")
    write_csv(combined, "results/tables/events_with_archetypes.csv")
    write_csv(correspondence, "results/tables/archetype_cross_layer_correspondence.csv")
    selected = stability.loc[stability.selected, ["layer", "k", "bootstrap_ari_mean", "heldout_assignment_stability_ari"]]
    print(selected.to_string(index=False))


if __name__ == "__main__":
    main()
