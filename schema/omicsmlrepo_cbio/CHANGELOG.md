# Changelog: OmicsMLRepo cBioPortal

All notable changes to the `omicsmlrepo_cbio` schema. Versions follow
[Semantic Versioning](https://semver.org/) with the bump rules in
[docs/target_schema.md](../../docs/target_schema.md#9-versioning). Each version
is tagged `omicsmlrepo_cbio-v<version>`.

Add new entries under a heading `## [0.2.0] - 2026-11-24

- `sample_type`, `sex`, `vital_status`: `corpus.type` is now `static_enum`
  (it was `NA`). `allowedvalues` are now split with `|` instead of `;`, and NCIt
  IDs are filled in. The LinkML schema now validates these three fields against
  their label lists; they were free strings before.
  - `sample_type`: `NCIT:C8509|NCIT:C3261|NCIT:C4798|NCIT:C3262|NCIT:C3677|NCIT:C176551|NCIT:C191345|NCIT:C18206`.
  - `sex`: `NCIT:C16576|NCIT:C20197` (the same IDs as cmd).
  - `vital_status`: `NCIT:C28554|NCIT:C37987|NCIT:C17998`.
- `sample_type`: the label `Benigh Neoplasm` is corrected to
  `Benign Neoplasm`. **Breaking:** curated values spelled `Benigh Neoplasm` no
  longer match the list.
- `tumor_staging_ajcc`: IDs for `0`, `I`, `II`, `III`, `IV` (generic NCIt
  stage terms `NCIT:C28051`, `C27966`, `C28054`, `C27970`, `C27971`). The
  range `III/IV` has no term and keeps an empty slot.
- `omicsmlprepo_cbio.linkml.yaml` and
  `omicsmlprepo_cbio_target_attrs_allowed_values.json` rebuilt.

## [x.y.z] - YYYY-MM-DD` matching `meta.yaml`.

## [0.1.0] - 2026-11-24

Baseline: the first versioned state, after the switch from the Google Sheet to
this CSV as the source of truth. Versions below 1.0.0 may still change in
breaking ways; 1.0.0 is planned once the table passes `scripts/lint_schema.py`.

- Starts from the OmicsMLRepo cBioPortal data dictionary (44 fields), frozen in
  `waldronlab/OmicsMLRepoData` on 2026-11-24.
- Changes brought over from OmicsMLRepoData before the freeze (`f9eb62f`):
  narrower `dynamic.enum` roots, `EFO:0000408` (obsolete) replaced by
  `MONDO:0000001`, no root on `age_at_death`, and `disease_metastasic_site`
  renamed to `disease_metastatic_site`.
- Written as comma CSV with columns in the canonical order (`d450d35` and this
  release; no values changed).
- LinkML `version` and `last_updated_on` now come from `meta.yaml`.
