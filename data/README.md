# Frozen analytical inputs

This directory is the public reproducibility boundary for the manuscript analysis. The tables begin after private source-report verification and authoritative event reconstruction. They are manuscript-specific analytical inputs, not a revised EnvCoRe-SW release.

All event, report, and facility identifiers were deterministically remapped for this package. The mapping is not included. Original reports, real organization names, source paths, dates, sampling-point identifiers, private crosswalks, manual-review notes, permits, and monitoring-plan source documents are excluded.

## Files

- `frozen_event_panels.csv.gz`: one row per reconstructed event. It contains context variables, the planned/reported/evaluable parameter sets, panel sizes, gap counts, and the frozen facility-grouped development/validation split.
- `frozen_event_parameter_states.csv.gz`: one row per retained event-parameter opportunity. `R_required`, `M_reported`, and `E_evaluable` represent plan requirement, reported measurement, and report-internal structural evaluability.
- `frozen_candidate_event_states.csv.gz`: the complete 15 × 3,869 candidate-event state matrix used for candidate coverage and partial identification.
- `candidate_cores.csv`: the 15 prespecified candidate definitions and frozen interpretive roles. Screening outcomes were not used to select them.
- `archetype_labels.csv`: the 21 expert-frozen descriptive labels used only after unsupervised clustering.
- `input_manifest.csv`: SHA-256, row count, and column count for every frozen input.

`E_evaluable` is a documentary evidence property. It is not an official determination that a standard applies, that a limit was exceeded, or that a facility complied with a regulation. Likewise, `screening_state` is an analytical state and must not be interpreted as an adjudicated compliance outcome.

## License

The files in this directory are licensed under the Creative Commons Attribution 4.0 International License. See [`LICENSE`](LICENSE) and the repository-level [`DATA_LICENSE.md`](../DATA_LICENSE.md) for attribution and scope. The repository's MIT software license does not apply to these data files.
