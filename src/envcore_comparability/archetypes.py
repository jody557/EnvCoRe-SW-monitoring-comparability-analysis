from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score, silhouette_score


def panel_set(value: object) -> frozenset[str]:
    if value is None or pd.isna(value) or not str(value).strip():
        return frozenset()
    return frozenset(item for item in str(value).split("|") if item)


def panel_text(values: Iterable[str]) -> str:
    return "|".join(sorted(set(values)))


def binary_panel_matrix(panel_series: pd.Series, universe: Sequence[str]) -> np.ndarray:
    index = {parameter: j for j, parameter in enumerate(universe)}
    matrix = np.zeros((len(panel_series), len(universe)), dtype=np.uint8)
    for i, raw in enumerate(panel_series):
        for parameter in panel_set(raw):
            if parameter in index:
                matrix[i, index[parameter]] = 1
    return matrix


def jaccard_distance_matrix(matrix: np.ndarray) -> np.ndarray:
    integer = matrix.astype(np.int16)
    intersection = integer @ integer.T
    size = integer.sum(axis=1, dtype=np.int32)
    union = size[:, None] + size[None, :] - intersection
    distance = np.ones_like(intersection, dtype=np.float32)
    np.divide(intersection, union, out=distance, where=union > 0)
    distance = 1.0 - distance
    distance[union == 0] = 0.0
    np.fill_diagonal(distance, 0.0)
    return distance


def _initial_medoids(distance: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    n = len(distance)
    medoids = [int(rng.integers(n))]
    closest = distance[:, medoids[0]].copy()
    while len(medoids) < k:
        weights = np.maximum(closest, 0) ** 2
        weights[np.asarray(medoids)] = 0
        if weights.sum() <= 0:
            candidates = np.setdiff1d(np.arange(n), np.asarray(medoids), assume_unique=False)
            medoids.append(int(rng.choice(candidates)))
        else:
            medoids.append(int(rng.choice(n, p=weights / weights.sum())))
        closest = np.minimum(closest, distance[:, medoids[-1]])
    return np.asarray(medoids, dtype=int)


def kmedoids(
    distance: np.ndarray,
    k: int,
    seed: int,
    n_init: int = 3,
    max_iter: int = 30,
    candidate_cap: int = 250,
) -> tuple[np.ndarray, np.ndarray, float]:
    if k >= len(distance):
        raise ValueError("k must be smaller than the number of observations")
    best: tuple[np.ndarray, np.ndarray, float] | None = None
    for initialization in range(n_init):
        rng = np.random.default_rng(seed + initialization * 1009)
        medoids = _initial_medoids(distance, k, rng)
        labels = np.argmin(distance[:, medoids], axis=1)
        for _ in range(max_iter):
            new_medoids = medoids.copy()
            for cluster in range(k):
                members = np.flatnonzero(labels == cluster)
                if len(members) == 0:
                    available = np.setdiff1d(np.arange(len(distance)), new_medoids, assume_unique=False)
                    new_medoids[cluster] = int(available[np.argmax(distance[available][:, new_medoids].min(axis=1))])
                    continue
                candidates = members
                if len(candidates) > candidate_cap:
                    candidates = rng.choice(candidates, size=candidate_cap, replace=False)
                costs = distance[np.ix_(candidates, members)].sum(axis=1)
                new_medoids[cluster] = int(candidates[np.argmin(costs)])
            if np.array_equal(new_medoids, medoids):
                break
            medoids = new_medoids
            labels = np.argmin(distance[:, medoids], axis=1)
        objective = float(distance[np.arange(len(distance)), medoids[labels]].sum())
        if best is None or objective < best[2]:
            best = medoids.copy(), labels.copy(), objective
    assert best is not None
    return best


def _normalized_rank(values: pd.Series) -> pd.Series:
    return values.rank(pct=True, method="average")


@dataclass
class ArchetypeResult:
    assignments: pd.DataFrame
    stability: pd.DataFrame
    profiles: pd.DataFrame
    selected_k: int


def learn_panel_archetypes(
    events: pd.DataFrame,
    layer: str,
    panel_column: str,
    *,
    k_min: int,
    k_max: int,
    bootstrap_replicates: int,
    silhouette_sample_size: int,
    minimum_cluster_n: int,
    minimum_cluster_fraction: float,
    seed: int,
) -> ArchetypeResult:
    eligible = events.copy()
    if layer == "planned":
        eligible = eligible.loc[eligible["planned_panel_observed"]].copy()
    eligible = eligible.reset_index(drop=False).rename(columns={"index": "event_frame_index"})
    universe = sorted(set().union(*(panel_set(value) for value in eligible[panel_column])))
    all_matrix = binary_panel_matrix(eligible[panel_column], universe)
    development_mask = eligible["split"].eq("development").to_numpy()
    development_positions = np.flatnonzero(development_mask)
    validation_positions = np.flatnonzero(~development_mask)
    development_matrix = all_matrix[development_positions]
    development_distance = jaccard_distance_matrix(development_matrix)

    if len(validation_positions):
        validation_integer = all_matrix[validation_positions].astype(np.int16)
        development_integer = development_matrix.astype(np.int16)
        intersection = validation_integer @ development_integer.T
        union = validation_integer.sum(axis=1)[:, None] + development_integer.sum(axis=1)[None, :] - intersection
        cross_distance = np.ones_like(intersection, dtype=np.float32)
        np.divide(intersection, union, out=cross_distance, where=union > 0)
        cross_distance = 1.0 - cross_distance
        cross_distance[union == 0] = 0.0
    else:
        cross_distance = np.empty((0, len(development_positions)), dtype=np.float32)

    development_facilities = eligible.loc[development_positions, "facility_id"].astype(str).to_numpy()
    rng = np.random.default_rng(seed + sum(map(ord, layer)))
    rows: list[dict[str, object]] = []
    base_by_k: dict[int, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    max_k = min(k_max, max(k_min, len(development_positions) - 1))
    for k in range(k_min, max_k + 1):
        medoids, labels, objective = kmedoids(development_distance, k, seed + k * 97)
        validation_labels = np.argmin(cross_distance[:, medoids], axis=1) if len(validation_positions) else np.array([], dtype=int)
        base_by_k[k] = medoids, labels, validation_labels
        counts = np.bincount(labels, minlength=k)
        silhouette = np.nan
        if len(np.unique(labels)) > 1:
            sample_n = min(silhouette_sample_size, len(labels))
            sample_positions = rng.choice(len(labels), size=sample_n, replace=False) if sample_n < len(labels) else np.arange(len(labels))
            silhouette = float(
                silhouette_score(
                    development_distance[np.ix_(sample_positions, sample_positions)],
                    labels[sample_positions],
                    metric="precomputed",
                )
            )
        within = float(np.mean(development_distance[np.arange(len(labels)), medoids[labels]]))
        between = float(np.mean(development_distance[np.ix_(medoids, medoids)][np.triu_indices(k, 1)]))
        development_ari: list[float] = []
        validation_ari: list[float] = []
        unique_facilities = np.unique(development_facilities)
        for bootstrap in range(bootstrap_replicates):
            sampled = rng.choice(unique_facilities, size=len(unique_facilities), replace=True)
            indices = np.concatenate([np.flatnonzero(development_facilities == facility) for facility in sampled])
            if len(np.unique(indices)) <= k:
                continue
            bootstrap_distance = development_distance[np.ix_(indices, indices)]
            bootstrap_medoids, _, _ = kmedoids(
                bootstrap_distance,
                k,
                seed + k * 1000 + bootstrap,
                n_init=1,
                max_iter=15,
                candidate_cap=150,
            )
            original_medoids = indices[bootstrap_medoids]
            development_ari.append(adjusted_rand_score(labels, np.argmin(development_distance[:, original_medoids], axis=1)))
            if len(validation_positions):
                validation_ari.append(adjusted_rand_score(validation_labels, np.argmin(cross_distance[:, original_medoids], axis=1)))
        bootstrap_requested_n = int(bootstrap_replicates)
        bootstrap_retained_n = len(development_ari)
        bootstrap_skipped_n = bootstrap_requested_n - bootstrap_retained_n
        minimum_required = max(minimum_cluster_n, int(math.ceil(minimum_cluster_fraction * len(labels))))
        rows.append(
            {
                "layer": layer,
                "k": k,
                "development_event_n": len(labels),
                "validation_event_n": len(validation_positions),
                "objective": objective,
                "jaccard_silhouette": silhouette,
                "bootstrap_requested_n": bootstrap_requested_n,
                "bootstrap_retained_n": bootstrap_retained_n,
                "bootstrap_skipped_n": bootstrap_skipped_n,
                "bootstrap_ari_mean": float(np.mean(development_ari)),
                "bootstrap_ari_sd": float(np.std(development_ari, ddof=1)),
                "heldout_assignment_stability_ari": float(np.mean(validation_ari)),
                "minimum_cluster_size": int(counts.min()),
                "minimum_cluster_fraction": float(counts.min() / len(labels)),
                "within_medoid_distance": within,
                "between_medoid_distance": between,
                "within_between_separation": between - within,
                "medoid_representativeness": 1.0 - within,
                "minimum_size_rule": minimum_required,
                "minimum_size_pass": bool(counts.min() >= minimum_required),
            }
        )

    stability = pd.DataFrame(rows)
    score_columns = [
        "jaccard_silhouette", "bootstrap_ari_mean", "heldout_assignment_stability_ari",
        "within_between_separation", "medoid_representativeness",
    ]
    for column in score_columns:
        stability[f"rank_{column}"] = _normalized_rank(stability[column].fillna(stability[column].min()))
    stability["selection_score"] = stability.filter(like="rank_").mean(axis=1) - 0.005 * (stability["k"] - k_min)
    eligible_k = stability.loc[stability["minimum_size_pass"]]
    if eligible_k.empty:
        eligible_k = stability
    selected_k = int(eligible_k.sort_values(["selection_score", "k"], ascending=[False, True]).iloc[0]["k"])
    stability["selected"] = stability["k"].eq(selected_k)
    stability["selection_rule"] = (
        "highest mean rank across bootstrap ARI, Jaccard silhouette, held-out ARI, separation, "
        "and medoid representativeness among k satisfying minimum size; small complexity penalty"
    )

    medoids, development_labels, validation_labels = base_by_k[selected_k]
    all_labels = np.empty(len(eligible), dtype=int)
    all_labels[development_positions] = development_labels
    all_labels[validation_positions] = validation_labels
    medoid_event_positions = development_positions[medoids]
    medoid_panels = [str(eligible.iloc[position][panel_column]) if pd.notna(eligible.iloc[position][panel_column]) else "" for position in medoid_event_positions]
    distance_to_medoid = np.zeros(len(eligible), dtype=float)
    distance_to_medoid[development_positions] = development_distance[np.arange(len(development_positions)), medoids[development_labels]]
    if len(validation_positions):
        distance_to_medoid[validation_positions] = cross_distance[np.arange(len(validation_positions)), medoids[validation_labels]]
    assignments = eligible[["event_frame_index", "event_id", "report_id", "facility_id", "year", "facility_type", "monitoring_type", "split", panel_column]].copy()
    assignments["layer"] = layer
    assignments["archetype_id"] = [f"{layer[0].upper()}A{label + 1:02d}" for label in all_labels]
    assignments["selected_k"] = selected_k
    assignments["panel_size"] = assignments[panel_column].map(lambda value: len(panel_set(value)))
    assignments["medoid_panel"] = [medoid_panels[label] for label in all_labels]
    assignments["distance_to_medoid"] = distance_to_medoid
    assignments["is_development_medoid"] = False
    for position in medoid_event_positions:
        assignments.loc[assignments.index[position], "is_development_medoid"] = True

    profile_rows: list[dict[str, object]] = []
    for cluster in range(selected_k):
        mask = all_labels == cluster
        cluster_matrix = all_matrix[mask]
        for index, parameter in enumerate(universe):
            profile_rows.append(
                {
                    "layer": layer,
                    "archetype_id": f"{layer[0].upper()}A{cluster + 1:02d}",
                    "parameter_code": parameter,
                    "parameter_prevalence": float(cluster_matrix[:, index].mean()),
                    "archetype_event_n": int(mask.sum()),
                    "medoid_contains_parameter": bool(all_matrix[medoid_event_positions[cluster], index]),
                }
            )
    return ArchetypeResult(assignments, stability, pd.DataFrame(profile_rows), selected_k)


def combine_assignments(events: pd.DataFrame, results: dict[str, ArchetypeResult]) -> pd.DataFrame:
    output = events.copy()
    for layer, result in results.items():
        columns = result.assignments[["event_id", "archetype_id", "distance_to_medoid", "medoid_panel"]].rename(
            columns={
                "archetype_id": f"{layer}_archetype",
                "distance_to_medoid": f"{layer}_distance_to_medoid",
                "medoid_panel": f"{layer}_medoid_panel",
            }
        )
        output = output.merge(columns, on="event_id", how="left", validate="one_to_one")
    output["planned_archetype"] = output["planned_archetype"].fillna("P_UNKNOWN")
    return output


def cross_layer_correspondence(events: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    transitions = [
        ("planned", "planned_archetype", "reported", "reported_archetype", events["planned_panel_observed"]),
        ("reported", "reported_archetype", "evaluable", "evaluable_archetype", pd.Series(True, index=events.index)),
    ]
    for source_layer, source_column, target_layer, target_column, mask in transitions:
        data = events.loc[mask]
        totals = data.groupby(source_column, observed=True).size()
        for (source, target), group in data.groupby([source_column, target_column], observed=True):
            rows.append(
                {
                    "source_layer": source_layer,
                    "source_archetype": source,
                    "target_layer": target_layer,
                    "target_archetype": target,
                    "event_n": len(group),
                    "source_conditional_proportion": len(group) / totals.loc[source],
                }
            )
    return pd.DataFrame(rows).sort_values(["source_layer", "source_archetype", "target_archetype"]).reset_index(drop=True)
