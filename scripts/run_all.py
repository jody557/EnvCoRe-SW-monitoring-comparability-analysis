from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = [
    "01_validate_inputs.py",
    "02_document_aggregation.py",
    "03_archetype_analysis.py",
    "04_candidate_coverage.py",
    "05_partial_identification.py",
    "06_make_figures.py",
    "07_make_si_tables.py",
    "08_verify_manuscript_results.py",
]


def main() -> None:
    for script in SCRIPTS:
        print(f"\n=== {script} ===", flush=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / script)], cwd=ROOT, check=True)
    print("\nCOMPLETE: manuscript analyses reproduced from the frozen de-identified boundary.")


if __name__ == "__main__":
    main()
