from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np
import pandas as pd
import seaborn as sns

from .io import repository_root


BLUE = "#164c9c"
LIGHT_BLUE = "#dce9f6"
GREEN = "#24734a"
LIGHT_GREEN = "#deeee5"
PURPLE = "#6b3ba5"
ORANGE = "#c76f1a"
GRAY = "#5f6873"


def _save(fig: plt.Figure, stem: str) -> None:
    output = repository_root() / "results" / "figures"
    output.mkdir(parents=True, exist_ok=True)
    fig.savefig(output / f"{stem}.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(output / f"{stem}.svg", bbox_inches="tight", facecolor="white")
    fig.savefig(output / f"{stem}.pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _label(parameter: str) -> str:
    replacements = {
        "bod5": r"BOD$_5$",
        "cod": "COD",
        "ph": "pH",
        "ammonia_nitrogen": "Ammonia N",
        "total_nitrogen": "Total N",
        "total_phosphorus": "Total P",
        "fecal_coliform": "Fecal coliform",
        "hexavalent_chromium": "Cr(VI)",
        "suspended_solids": "Suspended solids",
        "anionic_surfactants": "Anionic surfactants",
        "animal_vegetable_oil": "Animal/vegetable oil",
        "petroleum": "Petroleum",
    }
    return replacements.get(parameter, parameter.replace("_", " ").title())


def figure1(events: pd.DataFrame, attrition: pd.DataFrame) -> None:
    figure, axis = plt.subplots(figsize=(14.5, 8.2), dpi=200)
    axis.set_xlim(0, 14.5)
    axis.set_ylim(0, 8.2)
    axis.axis("off")

    def box(x: float, y: float, width: float, height: float, title: str, body: str, color: str) -> None:
        axis.add_patch(FancyBboxPatch((x, y), width, height, boxstyle="round,pad=0.04,rounding_size=0.08", ec=color, fc="white", lw=1.5))
        axis.add_patch(FancyBboxPatch((x, y + height - 0.55), width, 0.55, boxstyle="round,pad=0.04,rounding_size=0.08", ec=color, fc=color, lw=1.0))
        axis.text(x + 0.16, y + height - 0.28, title, color="white", weight="bold", va="center", fontsize=11)
        axis.text(x + width / 2, y + (height - 0.55) / 2, body, ha="center", va="center", fontsize=10, linespacing=1.35)

    def arrow(x1: float, y1: float, x2: float, y2: float, color: str = GRAY) -> None:
        axis.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, lw=1.4, color=color))

    box(0.3, 5.2, 2.45, 1.65, "Document archive", "1,402 reports\nheterogeneous tables\nand layouts", GRAY)
    box(3.25, 5.2, 2.7, 1.65, "Event reconstruction", "3,869 events\nsource-supported temporal\nand structural evidence", BLUE)
    box(6.45, 5.2, 2.35, 1.65, "Frozen event layer", "de-identified IDs\nfacility-grouped split\nanalysis boundary", GREEN)
    arrow(2.75, 6.0, 3.25, 6.0)
    arrow(5.95, 6.0, 6.45, 6.0)

    required = int(attrition.loc[attrition.stage == "required", "opportunity_n"].iloc[0])
    reported = int(attrition.loc[attrition.stage == "reported_given_required", "opportunity_n"].iloc[0])
    evaluable = int(attrition.loc[attrition.stage == "evaluable_given_required", "opportunity_n"].iloc[0])
    box(1.0, 2.25, 3.15, 1.65, "Planned layer (R)", f"event-linked requirements\n1,015 events with recoverable plans\n{required:,} parameter opportunities", BLUE)
    box(5.0, 2.25, 3.15, 1.65, "Reported layer (M)", f"parameters actually reported\n{reported:,} of planned opportunities\nP(M=1 | R=1) = {reported/required:.3f}", ORANGE)
    box(9.0, 2.25, 3.55, 1.65, "Evaluable layer (E)", f"report-internally evaluable evidence\n{evaluable:,} of planned opportunities\nP(E=1 | R=1) = {evaluable/required:.3f}", GREEN)
    arrow(4.15, 3.08, 5.0, 3.08, ORANGE)
    arrow(8.15, 3.08, 9.0, 3.08, GREEN)
    arrow(7.62, 5.2, 2.6, 3.9, BLUE)
    arrow(7.62, 5.2, 6.6, 3.9, BLUE)
    arrow(7.62, 5.2, 10.8, 3.9, BLUE)

    axis.text(7.25, 1.35, "Primary analyses", ha="center", weight="bold", fontsize=11, color="#20252b")
    items = [
        "document-level aggregation baseline",
        "layer-specific panel archetypes",
        "15 prespecified candidate cores",
        "partial identification with unresolved states retained",
    ]
    axis.text(7.25, 0.75, "  •  ".join(items), ha="center", va="center", fontsize=9.6, color="#30363d")
    axis.text(
        7.25,
        0.20,
        "Report-internal evaluability is an evidence property; it is not an official regulatory-compliance determination.",
        ha="center",
        va="center",
        fontsize=9.4,
        color="#5b2630",
        weight="bold",
    )
    _save(figure, "figure_1")


def figure2(profiles: pd.DataFrame, correspondence: pd.DataFrame, labels: pd.DataFrame) -> None:
    order = labels.archetype_id.tolist()
    maximum = profiles.groupby("parameter_code")["parameter_prevalence"].max()
    medoid = profiles.groupby("parameter_code")["medoid_contains_parameter"].max()
    parameters = sorted(maximum.index[(maximum >= 0.20) | medoid], key=lambda item: (-maximum[item], item))
    matrix = profiles.pivot(index="archetype_id", columns="parameter_code", values="parameter_prevalence").reindex(index=order, columns=parameters).fillna(0)
    row_labels = [f"{row.archetype_id}  (n={row.event_n:,})" for row in labels.itertuples(index=False)]

    figure = plt.figure(figsize=(17, 9.2), dpi=200)
    grid = figure.add_gridspec(1, 2, width_ratios=[3.6, 1.4], wspace=0.12)
    axis = figure.add_subplot(grid[0, 0])
    sns.heatmap(matrix, ax=axis, cmap="Blues", vmin=0, vmax=1, linewidths=0.25, linecolor="white", cbar_kws={"label": "Parameter prevalence"})
    axis.set_yticklabels(row_labels, rotation=0, fontsize=8.2)
    axis.set_xticklabels([_label(value) for value in parameters], rotation=55, ha="right", fontsize=8)
    axis.set_xlabel("")
    axis.set_ylabel("")
    for boundary in [4, 12]:
        axis.axhline(boundary, color="#222222", lw=1.6)
    axis.text(-0.08, 1.02, "A", transform=axis.transAxes, fontsize=14, weight="bold", color="white", bbox=dict(boxstyle="round,pad=0.25", fc=BLUE, ec=BLUE))
    axis.text(0.0, 1.02, "Layer-specific archetype parameter profiles", transform=axis.transAxes, fontsize=12, weight="bold", color=BLUE)
    axis.text(-0.065, 0.91, "Planned", transform=axis.transAxes, rotation=90, va="center", weight="bold", color=BLUE)
    axis.text(-0.065, 0.62, "Reported", transform=axis.transAxes, rotation=90, va="center", weight="bold", color=ORANGE)
    axis.text(-0.065, 0.21, "Evaluable", transform=axis.transAxes, rotation=90, va="center", weight="bold", color=GREEN)

    right = figure.add_subplot(grid[0, 1])
    right.axis("off")
    right.text(0.0, 1.02, "B", transform=right.transAxes, fontsize=14, weight="bold", color="white", bbox=dict(boxstyle="round,pad=0.25", fc=GREEN, ec=GREEN))
    right.text(0.11, 1.02, "Selected cross-layer correspondences", transform=right.transAxes, fontsize=11.5, weight="bold", color=GREEN)
    selected_pairs = [
        ("PA01", "RA05"), ("PA02", "RA02"), ("PA03", "RA07"), ("PA04", "RA05"),
        ("RA01", "EA06"), ("RA02", "EA03"), ("RA03", "EA07"), ("RA04", "EA02"),
        ("RA05", "EA09"), ("RA05", "EA04"), ("RA06", "EA07"), ("RA08", "EA09"),
    ]
    selected = correspondence.set_index(["source_archetype", "target_archetype"])
    y = 0.93
    for source, target in selected_pairs:
        if (source, target) not in selected.index:
            continue
        row = selected.loc[(source, target)]
        right.text(0.02, y, source, fontsize=9.5, weight="bold", va="center")
        right.add_patch(FancyArrowPatch((0.20, y), (0.56, y), arrowstyle="-|>", mutation_scale=11, lw=1.2, color="#728197", transform=right.transAxes))
        right.text(0.60, y, target, fontsize=9.5, weight="bold", va="center")
        right.text(0.98, y, f"{int(row.event_n):,}  ({row.source_conditional_proportion:.1%})", fontsize=9, ha="right", va="center")
        y -= 0.066
    right.text(0.02, 0.09, "Percentages are conditional on the source archetype.", fontsize=8.5, color=GRAY)
    right.text(0.02, 0.05, "Correspondences are documentary mappings, not temporal or causal transitions.", fontsize=8.5, color=GRAY, wrap=True)
    _save(figure, "figure_2")


def _candidate_name(parameters: str) -> str:
    return " + ".join(_label(item) for item in parameters.split("|"))


def figure3(metrics: pd.DataFrame) -> None:
    ordered = metrics.sort_values(["panel_size", "candidate_id"]).reset_index(drop=True)
    display = [_candidate_name(value) for value in ordered.parameters]
    heat_columns = ["overall_E", "min_year_E", "min_facility_E", "min_monitoring_E"]
    heat_labels = ["Overall E", "Minimum E\nby year", "Minimum E\nby facility type", "Minimum E\nby monitoring type"]
    figure, (left, right) = plt.subplots(1, 2, figsize=(15.5, 8.5), dpi=200, gridspec_kw={"width_ratios": [1.2, 1.0]}, constrained_layout=True)
    sns.heatmap(ordered[heat_columns], cmap="YlGnBu", vmin=0, vmax=0.65, annot=True, fmt=".3f", linewidths=0.6, linecolor="white", yticklabels=display, xticklabels=heat_labels, cbar_kws={"label": "Complete evaluability fraction"}, ax=left)
    left.set_ylabel("")
    left.tick_params(axis="y", labelsize=8.5)
    left.tick_params(axis="x", labelsize=9, rotation=0)
    left.text(-0.10, 1.02, "A", transform=left.transAxes, fontsize=14, weight="bold", color="white", bbox=dict(boxstyle="round,pad=0.25", fc=BLUE, ec=BLUE))
    left.text(0.0, 1.02, "Overall and context-minimum evaluability", transform=left.transAxes, fontsize=12, weight="bold", color=BLUE)

    y = np.arange(len(ordered))[::-1]
    right.hlines(y, ordered.worst_context_min_E, ordered.overall_E, color="#a9b8ca", lw=2)
    right.scatter(ordered.overall_E, y, s=45, color=BLUE, label="Overall E", zorder=3)
    right.scatter(ordered.worst_context_min_E, y, s=45, color=ORANGE, marker="D", label="Worst context minimum E", zorder=3)
    for index, row in ordered.iterrows():
        if row.worst_context_min_E == 0:
            right.text(0.012, y[index], "0", va="center", fontsize=8, color=ORANGE)
    right.set_yticks(y, [f"{index + 1}" for index in range(len(ordered))])
    right.set_xlabel("Complete evaluability fraction")
    right.set_xlim(-0.02, 0.65)
    right.grid(axis="x", color="#d8dee8", linestyle="--", lw=0.7)
    right.spines[["top", "right", "left"]].set_visible(False)
    right.legend(frameon=False, loc="lower right")
    right.text(-0.08, 1.02, "B", transform=right.transAxes, fontsize=14, weight="bold", color="white", bbox=dict(boxstyle="round,pad=0.25", fc=GREEN, ec=GREEN))
    right.text(0.04, 1.02, "Aggregate support versus worst-context support", transform=right.transAxes, fontsize=12, weight="bold", color=GREEN)
    _save(figure, "figure_3")


def figure4(overall: pd.DataFrame, pair_summary: pd.DataFrame) -> None:
    ordered = overall.sort_values(["panel_size", "candidate_id"]).reset_index(drop=True)
    figure = plt.figure(figsize=(16.5, 8.7), dpi=200)
    grid = figure.add_gridspec(1, 2, width_ratios=[1.12, 0.88], wspace=0.12)
    left = figure.add_subplot(grid[0, 0])
    y = np.arange(len(ordered))[::-1]
    for index, row in ordered.iterrows():
        left.hlines(y[index], row.L_C, row.U_C, color=PURPLE, lw=2)
        left.hlines(y[index], row.L_C, row.p_CC, color=BLUE, lw=2.2)
        left.scatter(row.L_C, y[index], color=BLUE, s=20, zorder=3)
        left.scatter(row.U_C, y[index], color=PURPLE, s=20, zorder=3)
        left.scatter(row.p_CC, y[index], color="black", s=32, zorder=4)
        left.text(row.L_C, y[index] + 0.24, f"{row.L_C:.3f}", ha="center", fontsize=7, color=BLUE)
        left.text(row.U_C, y[index] + 0.24, f"{row.U_C:.3f}", ha="center", fontsize=7, color=PURPLE)
    left.set_yticks(y, [_candidate_name(value) for value in ordered.parameters], fontsize=8.2)
    left.set_xlim(0, 0.82)
    left.set_xlabel("Screening fraction")
    left.grid(axis="x", color="#d8dee8", linestyle="--", lw=0.7)
    left.spines[["top", "right", "left"]].set_visible(False)
    left.text(-0.14, 1.02, "A", transform=left.transAxes, fontsize=14, weight="bold", color="white", bbox=dict(boxstyle="round,pad=0.25", fc=BLUE, ec=BLUE))
    left.text(0.0, 1.02, "Complete-case estimates and worst-case identification regions", transform=left.transAxes, fontsize=11.5, weight="bold", color=BLUE)
    left.legend(
        handles=[
            Line2D([0], [0], color=BLUE, lw=2, label=r"Lower bound $L_C$"),
            Line2D([0], [0], marker="o", color="black", lw=0, label=r"Complete-case $p_{CC}$"),
            Line2D([0], [0], color=PURPLE, lw=2, label=r"Upper bound $U_C$"),
        ],
        frameon=False,
        ncol=3,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.035),
        fontsize=8.5,
    )

    right = figure.add_subplot(grid[0, 1])
    right.axis("off")
    right.text(-0.03, 1.02, "B", transform=right.transAxes, fontsize=14, weight="bold", color="white", bbox=dict(boxstyle="round,pad=0.25", fc=GREEN, ec=GREEN))
    right.text(0.08, 1.02, "Cross-context ordering under worst-case bounds", transform=right.transAxes, fontsize=11.5, weight="bold", color=GREEN)
    families = ["year", "facility_type", "monitoring_type", "ALL_CONTEXT_FAMILIES"]
    labels = ["Year", "Facility type", "Monitoring type", "All context families"]
    primary = pair_summary.loc[pair_summary.analysis_scope == "all_frozen_strata"].set_index("context_family")
    y_positions = [0.78, 0.61, 0.44, 0.24]
    for family, label, yy in zip(families, labels, y_positions):
        row = primary.loc[family]
        non_tied = int(row.complete_case_nontie_pair_n)
        identified = int(row.identified_same_direction_n + row.identified_opposite_direction_n)
        unidentified = int(row.ordering_unidentified_n)
        fraction = unidentified / non_tied if non_tied else 0
        right.text(0.02, yy + 0.055, label, weight="bold", fontsize=10)
        right.text(0.02, yy - 0.005, f"{non_tied:,} estimable, non-tied comparisons", fontsize=8.6, color=GRAY)
        right.add_patch(FancyBboxPatch((0.43, yy - 0.025), 0.52, 0.095, boxstyle="round,pad=0.01", ec="#cbd3dd", fc="#eef2f7", transform=right.transAxes))
        identified_width = max(0.004, 0.52 * identified / non_tied) if identified else 0
        if identified_width:
            right.add_patch(FancyBboxPatch((0.43, yy - 0.025), identified_width, 0.095, boxstyle="square,pad=0", ec="none", fc=GREEN, transform=right.transAxes))
        right.add_patch(FancyBboxPatch((0.43 + identified_width, yy - 0.025), 0.52 - identified_width, 0.095, boxstyle="square,pad=0", ec="none", fc=BLUE, transform=right.transAxes))
        right.text(0.69, yy + 0.022, f"{unidentified:,} ({fraction:.2%}) not identified", color="white", ha="center", va="center", fontsize=8.8, weight="bold")
    major = pair_summary.loc[(pair_summary.analysis_scope == "major_strata_N_ge_20") & (pair_summary.context_family == "ALL_CONTEXT_FAMILIES")].iloc[0]
    right.text(0.02, 0.08, rf"Sensitivity ($N\geq20$ in both strata): {int(major.ordering_unidentified_n):,}/{int(major.complete_case_nontie_pair_n):,} ({major.unsupported_ordering_fraction:.2%}) not identified.", fontsize=9.2, weight="bold", color="#2c3d52")
    right.text(0.02, 0.02, "Strictly nonoverlapping bounds are required to identify an ordering; touching intervals remain unidentified.", fontsize=8.4, color=GRAY)
    _save(figure, "figure_4")


def figure_s1(sensitivity: pd.DataFrame) -> None:
    figure, axis = plt.subplots(figsize=(10.5, 7), dpi=200)
    highlights = {"CORE_1_00001": (BLUE, "pH"), "CORE_2_00017": (ORANGE, r"BOD$_5$ + pH")}
    for candidate_id, group in sensitivity.groupby("candidate_id", sort=True):
        if candidate_id in highlights:
            color, label = highlights[candidate_id]
            axis.plot(group.pi, group.p_tilde, color=color, lw=2.6, marker="o", ms=4.5, label=label, zorder=3)
        else:
            axis.plot(group.pi, group.p_tilde, color="#aeb7c2", lw=1.1, alpha=0.75, zorder=1)
    axis.set_xlabel(r"Assumption index for unresolved-event positivity ($\pi$)")
    axis.set_ylabel(r"Assumption-indexed screening fraction ($\tilde{p}_C(\pi)$)")
    axis.set_xlim(0, 1)
    axis.set_ylim(0, 1)
    axis.grid(color="#dfe4ea", linestyle="--", lw=0.7)
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False, loc="upper left")
    axis.text(0.02, 0.03, "Gray lines: remaining 13 prespecified candidate cores", transform=axis.transAxes, fontsize=9, color=GRAY)
    _save(figure, "Figure_S1_assumption_indexed_sensitivity")
