# Changelog: OmicsMLRepo cBioPortal

All notable changes to the `omicsmlrepo_cbio` schema. Versions follow
[Semantic Versioning](https://semver.org/) with the bump rules in
[docs/target_schema.md](../../docs/target_schema.md#9-versioning). Each version
is tagged `omicsmlrepo_cbio-v<version>`.

Add new entries under a heading `## [x.y.z] - YYYY-MM-DD` matching `meta.yaml`.

## [0.6.0] - 2026-12-01

Five fields that the OmicsMLRepo cBioPortal merging schema maps source columns
to had no allowed values or roots. Each gets one here; no field is added or
removed. Labels and IDs were checked against NCIt 26.10d. Coverage figures
count the curated values in OmicsMLRepoData
`inst/extdata/cBioPortal_curated_metadata_release.csv`; they were a check on
each choice, not a source of values. **Breaking for validation:** these fields
previously accepted any value.

- `disease_metastatic_site`: `dynamic_enum`, root `NCIT:C12219` with the same
  `dynamic.enum.exclude` as `body_site` (`NCIT:C21599|NCIT:C34070`); now
  multi-valued with delimiter `<;>`, as the curated data already is; description
  added. Covers 34 of 42 distinct curated values (1,189 of 1,216 rows). The
  misses are laterality or position words (Left, Right, Upper, Axillary) and
  terms curated outside anatomy (Skin/Subcutaneous Tissue is a tissue sample,
  Pleural Effusion a finding, Anterior Chest an FMA ID).
- `disease_metastasis`: `static_enum` `Metastatic|Nonmetastatic`
  (`NCIT:C14174|NCIT:C14148`). `NCIT:C27992` (Disease Qualifier, 593 terms) was
  not used: it sits under `NCIT:C41009` (Qualifier).
- `treatment_status`: `dynamic_enum`, root `NCIT:C21514` (Temporal Qualifier,
  1,565 descendants). Covers Prior, Current, Post and Most Recent. The other
  curated values are scattered across General Qualifier, Activity and a CPTAC
  question, and no narrower common parent exists.
- `treatment_reason`: `static_enum` of seven therapy-intent concepts:
  First-Line Therapy, Second-Line Therapy, Adjuvant Therapy, Neoadjuvant
  Therapy, Induction Therapy, Consolidation Therapy and Prior Therapy
  (`NCIT:C45792|NCIT:C54350|NCIT:C15675|NCIT:C15665|NCIT:C158876|NCIT:C15679|NCIT:C16124`).
  A closed list rather than a root because every NCIt therapy-intent concept
  lies under `treatment_type`'s root `NCIT:C25218`, so any root here would be
  a subset of `treatment_type`'s vocabulary.
- `location`: `dynamic_enum`, roots `NCIT:C87194|NCIT:C25632|NCIT:C25160`
  (State, Province, City; 138 descendants). Covers 14 of 20 distinct curated
  values (111 of 153 rows); the rest are curated with GAZ IDs. `NCIT:C16632`
  (Geographic Area) was not used: it contains `country`'s whole vocabulary
  (`NCIT:C25464`) and 3,236 US counties.
- `omicsmlprepo_cbio.linkml.yaml` and
  `omicsmlprepo_cbio_target_attrs_allowed_values.json` rebuilt.

## [0.5.0] - 2026-12-01

- `specimen_type`: roots `NCIT:C19157|NCIT:C12219` kept, with the same
  `dynamic.enum.exclude` as `body_site` (`NCIT:C21599|NCIT:C34070`,
  Microanatomic Structure and Cell Part). The value list shrinks from 8,226 to
  5,015 terms in NCIt 26.10d and loses all 2,067 genomic coordinates and
  cytobands. **Breaking.** All 11 of the 19 curated NCIt IDs that the old
  roots covered (OmicsMLRepoData
  `cBioPortalData/maps/cBioPortal_disease_specimen_type_map.csv`) are still
  covered.
- `molecular_subtype`: root `NCIT:C3367` (Finding) replaced by `NCIT:C77140`
  (Clinical Test Result); `NCIT:C2950`, `NCIT:C97926` and `NCIT:C16612` stay.
  **Breaking.** Finding is mostly CTCAE grades and TNM findings: the value list
  shrinks from 46,422 to 22,386 terms and its CTCAE/TNM/grade-like terms from
  14,588 to 7. Of the 51 NCIt IDs on "Molecular" rows of the curated subtype
  map (`cBioPortalData/maps/cBioPortal_disease_cancer_subtype_map.csv`), the
  old roots covered 42 and the new ones cover the same 42: the 14 reached only
  through Finding (receptor status such as "Estrogen Receptor Positive",
  "HER2/Neu Negative", "Microsatellite Stable", "Philadelphia Chromosome
  Positive", "Human Papillomavirus Positive") are all under C77140.
- `omicsmlprepo_cbio.linkml.yaml` rebuilt.

## [0.4.0] - 2026-12-01

- New optional column `dynamic.enum.exclude`: a `|` list of CURIEs whose
  branches (the term and all its descendants) are removed from the
  `dynamic.enum` roots. See
  [docs/target_schema.md](../../docs/target_schema.md#4-ontology-backed-fields-dynamicenum).
- `body_site`: root `NCIT:C12219` (Anatomic Structure, System, or Substance)
  kept, with `NCIT:C21599` (Microanatomic Structure) and `NCIT:C34070` (Cell
  Part) excluded. The value list shrinks from 7,717 to 4,506 terms in NCIt
  26.10d. **Breaking:** values in those branches no longer validate.
  - The excluded branches held 998 genomic coordinates ("12: 54646826-54652835",
    under C64389 Genomic Feature Physical Location), 1,069 cytobands ("5p13.1",
    "15q11-q13"), about 500 cells and about 300 macromolecular structures:
    none of them is a body site.
  - Of the 525 NCIt IDs in the curated cBioPortal body-site map (OmicsMLRepoData
    `cBioPortalData/maps/cBioPortal_body_site_map.csv`), the old root covered
    414 and the new one covers 413; only `NCIT:C12474` (B-Lymphocyte) drops out.
    The other 111 are qualifiers and findings ("Lower", "Distal", "Nodule",
    "Pleural Effusion") outside any anatomy root.
- `disease_type`, `target_condition`: `dynamic.enum` roots narrowed from
  `NCIT:C7057|MONDO:0000001` to
  `NCIT:C2991|NCIT:C100104|NCIT:C36278|MONDO:0000001`, as in `cmd` 0.4.0.
  **Breaking.** `NCIT:C7057` (Disease, Disorder or Finding) includes
  `NCIT:C3367` (Finding), mostly CTCAE grades and TNM findings (about 14,600
  terms that are not diseases); only its Sign or Symptom (`NCIT:C100104`) and
  Finding by Site or System (`NCIT:C36278`) branches are kept. The NCIt part
  shrinks from 50,833 to 27,040 terms. Of the 13 NCIt IDs in the curated
  cBioPortal disease-type map (OmicsMLRepoData
  `cBioPortalData/maps/cBioPortal_disease_disease_type_map.csv`), the old roots
  covered 10 and the new ones cover 9 ("Epstein-Barr Virus Early RNA Positive"
  drops out).
- `omicsmlprepo_cbio.linkml.yaml` rebuilt: `body_site_enum` carries a `minus`
  block for the excluded branches.

## [0.3.0] - 2026-12-01

- `histological_subtype`: `dynamic.enum` roots narrowed from
  `NCIT:C41009|NCIT:C7057|NCIT:C21599` to `NCIT:C28099` (Disease Morphology
  Qualifier, 219 descendants in NCIt 26.10d; was about 56,500). **Breaking:**
  values outside the C28099 branch no longer validate.
  - `NCIT:C7057` (Disease, Disorder or Finding) and `NCIT:C21599` (Microanatomic
    Structure) repeated the whole vocabulary of other fields: C7057 is the
    `disease_type` root, and C21599 sits under `NCIT:C12219`, the `body_site`
    and `specimen_type` root. Morphology terms under `NCIT:C4741` (Neoplasm by
    Morphology) belong to `cancer_type` and `cancer_type_detailed`
    (`NCIT:C3262`).
  - `NCIT:C41009` (Qualifier) contained general, anatomy and stage qualifiers
    ("Primary", "Localized", "Occult Stage") as well as the morphology ones.
  - Of the 205 NCIt IDs on "Histological" rows of the curated cBioPortal
    subtype map (OmicsMLRepoData
    `cBioPortalData/maps/cBioPortal_disease_cancer_subtype_map.csv`), 90 are
    under C28099; the previous roots covered 167. Most of the rest are
    neoplasm or anatomy names, which are values of `cancer_type` or
    `body_site`.
- `omicsmlprepo_cbio.linkml.yaml` rebuilt.
- The heading instruction above, broken by the 0.2.0 entry, is restored.

## [0.2.0] - 2026-11-24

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
