from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd

try:
    import yaml
except ModuleNotFoundError:  # pragma: no cover - exercised only in minimal runtimes
    yaml = None


def repository_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    config_path = Path(path) if path else repository_root() / "config" / "analysis.yml"
    text = config_path.read_text(encoding="utf-8")
    return yaml.safe_load(text) if yaml is not None else json.loads(text)


def resolve(path: str | Path) -> Path:
    value = Path(path)
    return value if value.is_absolute() else repository_root() / value


def read_csv(path: str | Path, **kwargs: Any) -> pd.DataFrame:
    return pd.read_csv(resolve(path), **kwargs)


def write_csv(frame: pd.DataFrame, path: str | Path) -> Path:
    output = resolve(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    return output


def sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with resolve(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_manifest(path: str | Path = "data/input_manifest.csv") -> pd.DataFrame:
    manifest = read_csv(path)
    rows: list[dict[str, Any]] = []
    for item in manifest.itertuples(index=False):
        source = resolve(item.file)
        frame = pd.read_csv(source)
        rows.append(
            {
                "file": item.file,
                "exists": source.is_file(),
                "sha256_matches": sha256(source) == item.sha256,
                "rows_match": len(frame) == int(item.rows),
                "columns_match": len(frame.columns) == int(item.columns),
            }
        )
    result = pd.DataFrame(rows)
    if not result.drop(columns="file").all(axis=None):
        raise RuntimeError("Frozen input manifest validation failed")
    return result
