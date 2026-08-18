# v1.0.0 release checklist

Local analytical and disclosure checks are complete. The public GitHub repository and reserved Zenodo DOI are recorded in `CITATION.cff`. To publish v1.0.0:

- add the accepted-article DOI when available;
- create a tagged GitHub release and archive that exact tag with Zenodo;
- verify that the published Zenodo record resolves at `https://doi.org/10.5281/zenodo.21990938`;
- add the actual `date-released` to `CITATION.cff` after publication, if desired;
- cite the version-specific software DOI in the manuscript Data Availability statement;
- retain the explicit license boundary: MIT for software, CC BY 4.0 for `data/` and data-derived `results/`;
- run `python scripts/run_all.py` from a fresh clone or clean export;
- require `results/REPRODUCIBILITY_VERIFICATION.md` to show `PASS` before publication;
- inspect the generated PNG/PDF figures at final manuscript dimensions;
- ensure `.venv`, Python caches, editor settings, and local scratch files are absent from the release archive.

For a disclosure-safe versioned export after all checks pass, run `python scripts/09_make_local_archive.py`. This creates a `v1.0.0` ZIP in the parent directory and excludes virtual environments, caches, Git metadata, and scratch directories. It does not push to GitHub or publish the reserved Zenodo record.

The local packaging step does not create a GitHub release tag or publish the Zenodo record.
