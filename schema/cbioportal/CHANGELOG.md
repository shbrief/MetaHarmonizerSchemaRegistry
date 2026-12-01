# Changelog: cBioPortal clinical attributes

All notable changes to the `cbioportal` schema. Versions follow
[Semantic Versioning](https://semver.org/) with the bump rules in
[docs/target_schema.md](../../docs/target_schema.md#9-versioning). Each version
is tagged `cbioportal-v<version>`.

Add new entries under a heading `## [x.y.z] - YYYY-MM-DD` matching `meta.yaml`.

## [0.2.0] - 2026-11-24

- Term IDs filled in (NCIt), in both `cbioportal_schema.csv` and
  `cbioportal_schema_clinical_only.csv`:
  - `DFS_STATUS`: `0:DiseaseFree` → `NCIT:C173158` (Disease Free),
    `1:Recurred/Progressed` → `NCIT:C14173` (Recurrent). One ID per label is
    allowed, so progression (`NCIT:C25254`, Progressive) is named in the
    description.
  - `OS_STATUS`: `1:DECEASED` → `NCIT:C28554` (Dead), `0:LIVING` →
    `NCIT:C37987` (Alive).
  - `TREATMENT_TYPE` (`cbioportal_schema.csv`): `Medical Therapy` →
    `NCIT:C15986` (Pharmacotherapy), `Radiation Therapy` → `NCIT:C15313`.
- `STYLE_SHAPE`: `corpus.type` is now `custom_enum`. The shapes are a
  cBioPortal display setting, not ontology terms. Labels are unchanged.
- `cbioportal.linkml.yaml` rebuilt: the enums carry `meaning` IDs.


## [0.1.1] - 2026-11-24

- `cbioportal_schema_internal.csv` is a working list: it stays in this
  directory but is no longer one of the schema's tables, so it is not linted
  or released. The 0.1.0 release still carries it. No values changed.

## [0.1.0] - 2026-11-24

Baseline: the first versioned state, after the switch from the Google Sheet to
this CSV as the source of truth. Versions below 1.0.0 may still change in
breaking ways; 1.0.0 is planned once the table passes `scripts/lint_schema.py`.

- Tables: `cbioportal_schema.csv` (artifacts built as `cbioportal`),
  `cbioportal_schema_clinical_only.csv` and `cbioportal_schema_internal.csv`.
- Written as comma CSV with columns in the canonical order (`d450d35` and this
  release; no values changed).
- LinkML `version` and `last_updated_on` now come from `meta.yaml`.
