# Pre-release checklist

Local analytical and disclosure checks are complete. Before creating the public GitHub/Zenodo release:

- confirm the final repository name and public URL, then add `repository-code` to `CITATION.cff`;
- add the accepted-article DOI when available;
- create a tagged GitHub release and archive that exact tag with Zenodo;
- add the version-specific software DOI to `CITATION.cff` and the manuscript Data Availability statement;
- retain the explicit license boundary: MIT for software, CC BY 4.0 for `data/` and data-derived `results/`;
- run `python scripts/run_all.py` from a fresh clone or clean export;
- require `results/REPRODUCIBILITY_VERIFICATION.md` to show `PASS` before publication;
- inspect the generated PNG/PDF figures at final manuscript dimensions;
- ensure `.venv`, Python caches, editor settings, and local scratch files are absent from the release archive.

For a disclosure-safe local export after all checks pass, run `python scripts/09_make_local_archive.py`. This creates a pre-release ZIP in the parent directory and excludes virtual environments, caches, Git metadata, and scratch directories. It does not publish anything.

No GitHub repository, release tag, or Zenodo record was created during local package construction.
