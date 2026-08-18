from __future__ import annotations

import pandas as pd

from envcore_comparability.analyses import identifiability, pairwise_context_ordering
from envcore_comparability.archetypes import panel_set
from envcore_comparability.io import read_csv, validate_manifest


def test_input_manifest() -> None:
    assert validate_manifest().drop(columns="file").all(axis=None)


def test_panel_set_handles_missing_and_duplicates() -> None:
    assert panel_set(None) == frozenset()
    assert panel_set("ph|bod5|ph") == frozenset({"ph", "bod5"})


def test_identifiability_algebra() -> None:
    frame = pd.DataFrame({"known_positive": [1, 0, 0, 0], "known_negative": [0, 1, 0, 0], "unresolved": [0, 0, 1, 1]})
    result = identifiability(frame)
    assert result["p_CC"] == 0.5
    assert result["L_C"] == 0.25
    assert result["U_C"] == 0.75
    assert result["W_C"] == 0.5


def test_frozen_candidate_partition() -> None:
    states = read_csv("data/frozen_candidate_event_states.csv.gz")
    assert len(states) == 58035
    assert states.candidate_id.nunique() == 15
    assert states.event_id.nunique() == 3869
    assert not states.duplicated(["candidate_id", "event_id"]).any()
