# Privacy and disclosure boundary

The repository intentionally starts from frozen, further-de-identified event-level analytical tables. Private source materials remain outside the repository.

Excluded material includes:

- original monitoring reports and attachments;
- real facility and report crosswalks;
- source filenames, paths, page numbers, and file hashes;
- exact sample dates and sampling-point identifiers;
- permits, monitoring plans, and privately verified applicability information;
- manual-review workbooks, reviewer identifiers, and free-text notes;
- the private mapping between manuscript IDs and development IDs.

The package does not modify, replace, or repackage the EnvCoRe-SW public data release. Its purpose is limited to reproducing the analyses in the associated manuscript from the frozen disclosure-safe boundary.

Before release, run `python scripts/08_verify_manuscript_results.py`. The final check scans the repository text boundary for internal paths and identifier patterns in addition to validating numerical results.
