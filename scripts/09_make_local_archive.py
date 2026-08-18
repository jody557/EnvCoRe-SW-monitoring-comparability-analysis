from __future__ import annotations

import hashlib
from pathlib import Path
import tomllib
import zipfile

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "pyproject.toml").open("rb") as stream:
    VERSION = str(tomllib.load(stream)["project"]["version"])
ARCHIVE = ROOT.parent / f"{ROOT.name}_v{VERSION}.zip"
MANIFEST = ROOT / "results" / "release_file_manifest.csv"
EXCLUDED_PARTS = {".venv", ".git", ".pytest_cache", "__pycache__", "scratch", "tmp"}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def included_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if path.is_file() and not EXCLUDED_PARTS.intersection(path.relative_to(ROOT).parts) and path != MANIFEST:
            files.append(path)
    return sorted(files)


def main() -> None:
    verification = ROOT / "results" / "REPRODUCIBILITY_VERIFICATION.md"
    if not verification.is_file() or "Status: **PASS**" not in verification.read_text(encoding="utf-8"):
        raise RuntimeError("A passing reproducibility verification is required before packaging")
    files = included_files()
    rows = [
        {
            "file": path.relative_to(ROOT).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": digest(path),
        }
        for path in files
    ]
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(MANIFEST, index=False)
    files.append(MANIFEST)
    with zipfile.ZipFile(ARCHIVE, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(files):
            archive.write(path, (Path(ROOT.name) / path.relative_to(ROOT)).as_posix())
    print(f"WROTE {ARCHIVE}")
    print(f"FILES {len(files)}")
    print(f"SHA256 {digest(ARCHIVE)}")


if __name__ == "__main__":
    main()
