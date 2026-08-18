from __future__ import annotations

import json

import _bootstrap  # noqa: F401
from envcore_comparability.io import read_csv, repository_root, validate_manifest, write_csv


def main() -> None:
    validation = validate_manifest()
    events = read_csv("data/frozen_event_panels.csv.gz")
    parameters = read_csv("data/frozen_event_parameter_states.csv.gz")
    states = read_csv("data/frozen_candidate_event_states.csv.gz")
    candidates = read_csv("data/candidate_cores.csv")
    labels = read_csv("data/archetype_labels.csv")

    checks = {
        "event_rows": len(events),
        "unique_events": int(events.event_id.nunique()),
        "unique_reports": int(events.report_id.nunique()),
        "unique_facilities": int(events.facility_id.nunique()),
        "plan_linked_events": int(events.planned_panel_observed.sum()),
        "parameter_state_rows": len(parameters),
        "candidate_event_rows": len(states),
        "candidate_count": int(candidates.candidate_id.nunique()),
        "archetype_label_count": len(labels),
        "duplicate_candidate_events": int(states.duplicated(["candidate_id", "event_id"]).sum()),
    }
    expected = {
        "event_rows": 3869,
        "unique_events": 3869,
        "unique_reports": 1402,
        "plan_linked_events": 1015,
        "parameter_state_rows": 33149,
        "candidate_event_rows": 58035,
        "candidate_count": 15,
        "archetype_label_count": 21,
        "duplicate_candidate_events": 0,
    }
    failures = {key: (checks[key], value) for key, value in expected.items() if checks[key] != value}
    if failures:
        raise RuntimeError(f"Frozen analytical boundary failed: {failures}")
    write_csv(validation, "results/tables/input_manifest_validation.csv")
    output = repository_root() / "results" / "input_validation.json"
    output.write_text(json.dumps({"status": "PASS", **checks}, indent=2), encoding="utf-8")
    print(f"PASS: {checks['unique_events']} events, {checks['unique_reports']} reports, {checks['candidate_count']} candidates")


if __name__ == "__main__":
    main()
