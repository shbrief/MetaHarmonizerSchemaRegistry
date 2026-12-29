# Changelog: OmicsMLRepo cBioPortal

All notable changes to the `omicsmlrepo_cbio` schema. Versions follow
[Semantic Versioning](https://semver.org/) with the bump rules in
[docs/target_schema.md](../../docs/target_schema.md#9-versioning). Each version
is tagged `omicsmlrepo_cbio-v<version>`.

Add new entries under a heading `## [x.y.z] - YYYY-MM-DD` matching `meta.yaml`.

## [9.0.0] - 2026-12-29

- `treatment_reason`: all four labels renamed to the NCIt preferred
  names of their unchanged term IDs (verified against NCI EVS):
  `Neoadjuvant` → `Neoadjuvant Therapy` (`NCIT:C15665`), `Adjuvant` →
  `Adjuvant Therapy` (`NCIT:C15675`), `Palliative` →
  `Palliative Therapy` (`NCIT:C15292`) and `Curative` →
  `Curative Therapy` (`NCIT:C185614`). This reverses 3.0.0's deliberate
  bare-intent-word labeling (as in GDC's `treatment_intent_type`) in
  favor of the registry-wide preferred-name convention (6.0.0/7.0.0).
  Major bump: the bare labels stop being allowed values.
- With the full labels the list (72 characters) exceeds the
  60-character criterion and moves to the `@static_values` sidecar
  (now 20 fields, 420 rows).
- LinkML and allowed-values artifacts rebuilt; target_attrs and alias
  dictionary unchanged.

## [8.0.0] - 2026-12-29

- `metastatic_site`: four static allowed values added alongside
  `None or Not Applicable`, for records where the metastatic site is
  absent for an administrative rather than anatomical reason:
  `Not Reported` (`NCIT:C43234`), `Unknown` (`NCIT:C17998`),
  `Not Applicable` (`NCIT:C48660`) and `Not Otherwise Specified`
  (`NCIT:C19594`). All four labels are the NCIt preferred names
  (verified against NCI EVS), matching `ancestry`/`ethnicity`'s use of
  `C19594`. The dynamic anatomy roots and excludes are unchanged.
- `treatment_name`, `treatment_type`: corpus type widened from
  `dynamic_enum` to `dynamic_enum|static_enum`, adding the same four
  values plus `Not Used` (`NCIT:C69062`) for records where treatment
  information was not collected, not released or no treatment was used.
  None of the five sits under the therapy roots
  (`NCIT:C1909`/`NCIT:C25218`), so they cannot be reached dynamically;
  all labels are the NCIt preferred names (verified against NCI EVS).
  Roots and properties are unchanged.
- All three lists exceed the 60-character `allowedvalues` criterion
  (89, 68 and 68 characters) and live in the `@static_values` sidecar
  (now 19 fields, 416 rows). Major bump per the 4.0.0 precedent:
  a consumer reading the raw `metastatic_site` row without resolving
  the sentinel loses the previously inline `None or Not Applicable`.
  **Resolving the sidecar loses nothing**: the 7.0.0 value is that
  list's first entry, and the treatment fields had no inline values.
- Repair: the 7.0.0 commit had silently reverted `patient_id`, `sample_id`
  and `study_id` to their pre-5.0.0 camelCase names (`patientId`,
  `sampleId`, `studyId`) in the table only — no CHANGELOG entry, and the
  committed artifacts (LinkML, target_attrs, alias dictionary) kept the
  snake_case names, leaving the table out of sync with its artifacts.
  The table is restored to the documented 5.0.0 names.
- LinkML and allowed-values artifacts rebuilt; target_attrs and alias
  dictionary unchanged (no field was added, removed or renamed).

## [7.0.0] - 2026-12-23

- Full-label treatment extended to the remaining staging lists, completing
  the 6.0.0 relabeling (per-id lookup against NCI EVS, NCIt 26.11e):
  - `staging_system`: `AJCC` → `American Joint Committee on Cancer`,
    `UICC` → `Union for International Cancer Control`, `FIGO` →
    `Federation of Gynecology and Obstetrics`, `INRG` →
    `International Neuroblastoma Risk Group Staging System`, `Ann Arbor` →
    `Ann Arbor Lymphoma Staging System`. Term IDs unchanged; NCIt has no
    staging-system concepts for AJCC/UICC/FIGO, so the organization
    concepts stand.
  - `ajcc_staging_edition`: `6th Edition` →
    `AJCC Cancer Staging Manual 6th Edition` (likewise 7th and 8th),
    `9th Version` → `AJCC Cancer Staging System Version 9`.
  - `ajcc_clinical_stage_context`: `clinical` → `Clinical Staging`,
    `post_therapy_clinical` → `Posttherapy Clinical TNM Finding`,
    `recurrence_clinical` → `Recurrence Staging`.
  - `ajcc_pathologic_stage_context` (already in the sidecar, missed in
    6.0.0): `pathologic` → `Pathological Staging`,
    `post_therapy_pathologic` → `Post Neoadjuvant Pathological Staging`,
    `recurrence_pathologic` → `Recurrence Staging`, `autopsy` →
    `Autopsy Staging`. `Recurrence Staging` (NCIT:C206300) is NCIt's
    single recurrence-staging concept, shared by the clinical and
    pathologic context fields.
  - `stage_missing_reason` already carries the preferred names
    (`Unstaged` has no NCIt concept) — unchanged.
- With the full labels, `staging_system` (204 characters),
  `ajcc_staging_edition` (153) and `ajcc_clinical_stage_context` (68)
  exceed the 60-character criterion and move to the
  `@static_values` sidecar (now 16 fields, 401 rows).
- Major bump: the old short labels stop being allowed values.
- LinkML and allowed-values artifacts rebuilt; target_attrs and alias
  dictionary unchanged (no field was added, removed or renamed).

## [6.0.0] - 2026-12-22

- Sidecar labels of the four AJCC staging lists replaced with the NCIt
  preferred names of their term IDs (per-id lookup against NCI EVS, NCIt
  26.11e): all 21 T categories in `ajcc_clinical_tnm_t` and
  `ajcc_pathologic_tnm_t` (`TX` → `TX TNM Finding`, …, `Tis` →
  `pTis TNM Finding`), and `Occult` → `Occult Stage` in
  `ajcc_clinical_stage_group` and `ajcc_pathologic_stage_group`; the other
  stage-group labels already were the preferred names. `histology`'s 237
  sidecar labels were verified against the same lookup and already match —
  unchanged. Major bump: the old short labels (`TX`, `T1`, …, `Occult`)
  stop being allowed values.
- Inline lists (`*_tnm_n`, `*_tnm_m`, `staging_system`, contexts, editions,
  `stage_missing_reason`) keep their short labels; only the sidecar was
  renamed.
- N and M category labels replaced with the NCIt preferred names of their
  term IDs, like the T categories: `NX` → `NX TNM Finding`, …,
  `M1d` → `M1d TNM Finding`, in `ajcc_clinical_tnm_n`,
  `ajcc_pathologic_tnm_n`, `ajcc_clinical_tnm_m` and
  `ajcc_pathologic_tnm_m` (per-id names from the same NCI EVS / NCIt 26.11e
  lookups as the T relabeling).
- `@static_values` externalization criterion changed registry-wide from a
  label count (hint at 20+ labels) to cell length (`allowedvalues` over 60
  characters), in `scripts/schema_sidecar.py`, the lint and
  docs/target_schema.md §5. Applied here: `ethnicity`, `sample_type`,
  `smoker`, `ajcc_pathologic_stage_context` and, with their full labels,
  the four `*_tnm_n`/`*_tnm_m` lists moved to the sidecar;
  `ancestry` (55 characters) and `ajcc_clinical_stage_context`
  (50 characters) stay inline. **The externalization changed no value**:
  resolving the sidecar reproduces the same lists as inline cells.
- LinkML and allowed-values artifacts rebuilt; target_attrs and alias
  artifacts are unchanged.

## [5.0.0] - 2026-12-22

- **Tumor staging overhaul**: `tumor_staging_ajcc` (static_enum) and
  `tumor_staging_tnm` (regexp) are **removed**, replaced by 13 atomic AJCC
  staging fields (all `static_enum`, from the TNM staging curation,
  `tnm_staging_schema`): `staging_system`, `ajcc_staging_edition`,
  `ajcc_clinical_stage_context`, `ajcc_clinical_tnm_t`, `ajcc_clinical_tnm_n`,
  `ajcc_clinical_tnm_m`, `ajcc_clinical_stage_group`,
  `ajcc_pathologic_stage_context`, `ajcc_pathologic_tnm_t`,
  `ajcc_pathologic_tnm_n`, `ajcc_pathologic_tnm_m`,
  `ajcc_pathologic_stage_group`, `stage_missing_reason`.
  - NCIt term IDs resolved against NCI EVS (NCIt 26.11e) for every value
    except `stage_missing_reason`'s `Unstaged`, which has no NCIt concept
    (empty slot). T/N/M categories use the generic `* TNM Finding` concepts,
    stage groups the generic `Stage *` concepts; `staging_system` maps AJCC,
    UICC and FIGO to the maintaining organizations (`NCIT:C39315`,
    `NCIT:C39434`, `NCIT:C89808`) and INRG and Ann Arbor to their staging
    systems (`NCIT:C133427`, `NCIT:C54179`).
  - The four long lists (`ajcc_clinical_tnm_t`, `ajcc_clinical_stage_group`,
    `ajcc_pathologic_tnm_t`, `ajcc_pathologic_stage_group`; 21–22 values
    each) live in the `@static_values` sidecar
    (`omicsmlprepo_cbio_static_values.csv`); the rest are inline.
- **Field renames** (snake_case / cBioPortal-neutral naming):
  `body_site` → `primary_site`, `patientId` → `patient_id`,
  `sampleId` → `sample_id`, `studyId` → `study_id`. Descriptions, corpus
  settings and allowed values are unchanged;
  `omicsmlprepo_cbio_value_examples.json` keys renamed to match.
- Major bump: fields removed and renamed.
- All artifacts rebuilt (LinkML, target_attrs, allowed-values JSON).

## [4.0.0] - 2026-12-20

- `histology`: its 237 static allowed values and term IDs moved out of the
  table into the new sidecar `omicsmlprepo_cbio_static_values.csv`
  (`col.name,label,id`, one value per row); the table's `allowedvalues` and
  `static.enum` cells now hold the sentinel `@static_values`
  (docs/target_schema.md §5). **No value changed**: resolving the sidecar
  reproduces the 3.4.0 lists exactly, and the built artifacts (LinkML enum,
  target_attrs, allowed-values JSON) are byte-identical to a 3.4.0 build.
  Major bump because the table's representation changed: a consumer reading
  the raw CSV without resolving the sentinel (MetaHarmonizer before sidecar
  support) would see the literal string `@static_values` as histology's one
  allowed value. The registry's own scripts (lint, builders, validation)
  all resolve it.
- LinkML artifact rebuilt (version/date, and it picks up the 3.4.0-era
  `tumor_staging_tnm` description fix — EFO:0004925 — that had not been
  rebuilt into the committed artifact).

## [3.4.0] - 2026-12-16

- `histology`: 237 static allowed values added (`corpus.type` is now
  `dynamic_enum|static_enum`), pinning the NCIt concepts that ICD-O-3
  morphology codes map to but that NCIt files outside the field's dynamic
  roots `NCIT:C28099`/`NCIT:C4741` — entities NCIt models as diseases under
  *Neoplasm by Site*/*Neoplasm by Special Category* (e.g. Kaposi Sarcoma
  `NCIT:C9087`, Ewing Sarcoma, Angiosarcoma) while ICD-O-3 treats them as
  morphology. Labels and ids come from the NCI EVS
  `ICD-O-3.1-NCIt_Morphology_Mapping.txt` resolution recorded in
  `omicsmlprepo_cbio_icdo_aliases.json`; with them, 915/1065 ICD-O-3
  morphology codes resolve to an in-corpus histology value (the remainder:
  124 codes EVS leaves unmapped, 26 mapping to retired NCIt concepts, which
  are not pinned). The dynamic roots are unchanged.
- `omicsmlprepo_cbio_icdo_aliases.json` regenerated against the widened
  corpus; LinkML and allowed-values artifacts rebuilt; target_attrs and
  alias artifacts are unchanged.

## [3.3.0] - 2026-12-15

- `ethnicity`: static allowed value `Not Available` (`NCIT:C126101`) added,
  matching the same addition to `ancestry` in 3.2.0, for records where
  ethnicity was not collected or not released. The dynamic root
  (`HANCESTRO:0601`, property `descendant`) is unchanged.
- LinkML and allowed-values artifacts rebuilt; target_attrs and alias
  artifacts are unchanged.

## [3.2.0] - 2026-12-15

- `ancestry`: static allowed value `Not Available` (`NCIT:C126101`) added
  alongside `Not Otherwise Specified` and `Response Declined` for records
  where ancestry was not collected or not released. The dynamic root
  (`HANCESTRO:0004`, property `children`) is unchanged.
- LinkML and allowed-values artifacts rebuilt; target_attrs and alias
  artifacts are unchanged.

## [3.1.0] - 2026-12-15

- `treatment_name`: dynamic root `NCIT:C41132` (`None`, property `descendant`)
  added alongside the therapy roots, so "no treatment given" is expressible.
  As with `body_site` (1.2.0), `NCIT:C41132` has no descendants and
  contributes only the root term itself; the corpus builder
  (`include_root=True`) includes it, while the emitted LinkML
  `reachable_from` reaches only descendants. The therapy roots
  (`NCIT:C1909|NCIT:C25218`) and `descendant` property are unchanged.
- LinkML and allowed-values artifacts rebuilt; target_attrs and alias
  artifacts are unchanged.

## [3.0.0] - 2026-12-15

**Breaking.** One field renamed; one free-text field closed to an enum.

- `treatment_reason`: corpus type set to `static_enum` (was free text, no
  `corpus.type`), closing the field to four treatment-intent values:
  `Neoadjuvant` (`NCIT:C15665`, Neoadjuvant Therapy), `Adjuvant`
  (`NCIT:C15675`, Adjuvant Therapy), `Palliative` (`NCIT:C15292`, Palliative
  Therapy) and `Curative` (`NCIT:C185614`, Curative Therapy). Labels are the
  bare intent words, as in GDC's `treatment_intent_type`, not NCIt's
  "... Therapy" preferred names. Breaking because previously any string
  validated; description is unchanged.
- `histological_subtype` renamed to `histology`. With the root widening below,
  the field now holds full morphologic diagnoses, not only qualifiers of one,
  so the `_subtype` name no longer fits; `histology` also matches cBioPortal's
  own attribute naming (`HISTOLOGY`). Alias rows and the
  `_value_examples.json` key follow the rename, and two hand-added alias rows
  (`histological_subtype`, `HISTOLOGICAL_SUBTYPE`) keep columns on the old
  name landing here.
- `histology`: dynamic root `NCIT:C4741` (Neoplasm by Morphology, property
  `descendant`) added alongside `NCIT:C28099` (Disease Morphology Qualifier).
  This partially reverses 0.3.0, which cut the field to C28099 alone and
  assigned C4741's branch to `cancer_type`/`cancer_type_detailed`: real
  histology columns are dominated by morphology-based diagnoses
  ("Adenocarcinoma", "Squamous Cell Carcinoma"), which C28099's 219
  qualifier terms cannot express — of the 205 NCIt IDs on "Histological" rows
  of the curated subtype map, 0.3.0's root covered only 90. The overlap with
  the `cancer_type`/`cancer_type_detailed` corpora (C4741 is a child of their
  root `NCIT:C3262`) is accepted as semantically real: morphology terms
  legitimately belong to both, and attribute-level mapping disambiguates by
  column name, as it already must between `cancer_type` and
  `cancer_type_detailed` themselves.
- `histology`: description filled in (was `NA`) and the field is now
  multi-valued (delimiter `<;>`, matching `cancer_type`) for mixed
  histologies.
- LinkML, target_attrs and allowed-values artifacts rebuilt.

Downstream files still on the old name (update separately): the
`MetaHarmonizer_Test_Data` gold standard and curated dicts; the schema/gold
divergence noted since 1.0.0 now also covers `histological_subtype` queries.

## [2.2.0] - 2026-12-15

- `ethnicity`: static allowed value `Hispanic or Latino` (`NCIT:C17459`)
  added, completing the pair with `Not Hispanic or Latino` (`NCIT:C41222`).
  Like the other statics, the `HANCESTRO:0601` descendant branch carries no
  Hispanic/Latino term. Dynamic root and property are unchanged.
- `body_site`: corpus type widened from `dynamic_enum` to
  `dynamic_enum|static_enum`, adding the static allowed value
  `Circulating Tumor Cell` (`NCIT:C63797`, NCIt's canonical singular label)
  for liquid-biopsy-style records. The term sits under Abnormal Cell →
  Neoplastic Cell, outside every anatomy root, so it cannot be reached
  dynamically. Roots, property and excludes are unchanged.
- LinkML and allowed-values artifacts rebuilt.

## [2.1.0] - 2026-12-15

- New field `ethnicity`, `dynamic_enum|static_enum`: dynamic root
  `HANCESTRO:0601` (`ethnicity label`, property `descendant`; 464 terms in
  HANCESTRO 2025-10-14) plus the static allowed values
  `Not Hispanic or Latino` (`NCIT:C41222`), `Unknown` (`NCIT:C17998`) and
  `Not Otherwise Specified` (`NCIT:C19594`), none of which HANCESTRO's
  ethnicity branch carries as a term. No excludes.
- LinkML and target_attrs artifacts rebuilt (44 fields) and
  `Not Hispanic or Latino` added to the allowed-values JSON. The alias dict
  was not regenerated: the new field has no alias rows yet.

## [2.0.0] - 2026-12-15

- `sample_type`: static enum trimmed from 13 to 9 values. Removed
  `Clinical Relapse` (NCIT:C191345), `First Relapse` (NCIT:C123399),
  `Fourth Relapse` (NCIT:C168815) and `Metastatic Malignant Neoplasm`
  (NCIT:C36263). The remaining values are `Primary Neoplasm`,
  `Metastatic Neoplasm`, `Recurrent Neoplasm`, `Neoplasm`,
  `Benign Neoplasm`, `Locally Recurrent Disease`, `Distant Metastasis`,
  `Localized Neoplasm` and `relapse`, with their term IDs unchanged.
  Removing allowed values is a major bump.
- LinkML, target_attrs and allowed-values artifacts rebuilt.

## [1.2.0] - 2026-12-15

- `smoker`: corpus type widened from `static_enum` to
  `dynamic_enum|static_enum`, adding the dynamic root `NCIT:C17998`
  (`Unknown`, property `descendant`) for records where smoking behavior is
  not recorded. The branch is tiny: `Unknown` itself plus its single NCIt
  descendant (`NCIT:C150003`, Unknown Transformation). The four SNOMED
  static values are unchanged.
- `body_site`: dynamic roots widened with `NCIT:C17998` (`Unknown`) and
  `NCIT:C41132` (`None`). `NCIT:C41132` has no descendants, so it
  contributes only the root term itself. The anatomy roots, `descendant`
  property and excludes (`NCIT:C21599|NCIT:C34070`) are unchanged.
- Note on root reachability: the corpus builder (MetaHarmonizer
  `CombinedCorpusBuilder`, `include_root=True`) includes each dynamic root
  itself, so `Unknown` and `None` are themselves valid values there. The
  LinkML `reachable_from` includes emitted by `build_schema_artifacts.py`
  do not set `include_self`, so a strict LinkML evaluator reaches only the
  roots' descendants.
- `omicsmlprepo_cbio.linkml.yaml` rebuilt; the target_attrs, allowed-values
  and alias artifacts are unchanged (`smoker`'s static labels were already
  in the value dict).

## [1.1.1] - 2026-12-15

- LinkML artifact rebuilt to restore the `dynamic.enum.exclude` -> `minus`
  emission (and the "excluding the branches of" slot comments) for
  `body_site`, `metastatic_site` and `specimen_type`, which
  `build_schema_artifacts.py` had lost in an uncommitted rework. The schema
  table itself is unchanged; the excludes were always declared there.

## [1.1.0] - 2026-12-15

- `metastatic_site`: corpus type widened from `dynamic_enum` to
  `dynamic_enum|static_enum`, adding the static allowed value
  `None or Not Applicable` (`NCIT:C18902`) for records that explicitly state
  no metastatic site exists or the question does not apply. The dynamic
  anatomy roots and excludes are unchanged.

## [1.0.0] - 2026-12-15

**Breaking.** One field removed, one renamed.

- `disease_metastasis` removed. Its curated value map
  (`OmicsMLRepoData/cBioPortalData/maps/cBioPortal_disease_metastasis_map.csv`)
  collapses 68 of 70 original values to the single constant
  `Metastatic (NCIT:C14174)`, so the field carried no real information; its
  semantics are already covered by `sample_type` (sample-level metastatic
  status, e.g. `Metastatic Neoplasm`, `Distant Metastasis`) and
  `metastatic_site` (location). It is never a sole answer in the schema-mapper
  gold standard, so no gold query loses its last correct answer. Its 19
  aliases (`HAS_METASTASIS`, `MET_STATUS`, `METASTASIS_STATUS`,
  `DISTANT_METASTASIS_INDICATOR`, ...) are rerouted to `sample_type` in the
  alias dict so those source columns keep a landing spot.
- `disease_metastatic_site` renamed to `metastatic_site`, dropping the
  legacy `disease_` curation-grouping prefix no sibling field carries.
  Typing is unchanged (dynamic_enum, roots
  `NCIT:C12219|NCIT:C13442|NCIT:C73706`, exclude `NCIT:C21599|NCIT:C34070`,
  delimiter `<;>`). Alias rows and the `_value_examples.json` key follow the
  rename.
- `sample_type`: description fixed. It was a copy-paste duplicate of the
  removed `disease_metastasis` ("Indicates if the sample is derived from a
  metastatic lesion"), wrong for an enum that also carries primary, recurrent,
  localized and benign values; now "Neoplastic status of the sample with
  respect to the disease course: primary, metastatic, recurrent/relapse,
  localized, or benign". Values and term IDs unchanged.
- `ancestry`: corpus type widened from `dynamic_enum` to
  `dynamic_enum|static_enum`, adding the static allowed values
  `Not Otherwise Specified` (`NCIT:C19594`) and `Response Declined`
  (`NCIT:C51024`) for records where ancestry was not specified or the
  subject declined to answer. Neither sits under the dynamic root
  `HANCESTRO:0004` (children), so they cannot be reached dynamically.
  Root and property are unchanged.
- Artifacts rebuilt (43 target fields, down from 44).

Downstream files still on the old names (update separately):
`MetaHarmonizer_Test_Data` gold standard — including the
`METASTATIC_SITE -> body_site` gold row that should now accept
`metastatic_site` — and curated dicts; `OmicsMLRepoData`
`curated_disease_metastasis.csv` and maps; `OmicsMLRepoR`
`cBioPortal_data_dictionary.csv`.

## [0.7.0] - 2026-12-15

- `specimen_type`: corpus type widened from `dynamic_enum` to
  `dynamic_enum|static_enum`, adding the static allowed value
  `Patient Derived Xenograft` (`NCIT:C122936`). PDX sits under NCIt
  Experimental Model (`NCIT:C17456`), not under the dynamic roots
  `NCIT:C19157` (Specimen) / `NCIT:C12219` (Anatomic Structure), so it
  cannot be reached dynamically. Roots and excludes are unchanged.

## [0.6.0] - 2026-12-14

Root and allowed-value additions driven by a coverage audit of the schema
against the curated gold maps in `OmicsMLRepoData/cBioPortalData/maps`
(2,668 unique field-term checks via OLS4).

- `body_site`: roots `NCIT:C13442` (Anatomy Qualifier) and `NCIT:C73706`
  (Spatial Qualifier) added alongside `NCIT:C12219`; the 0.4.0 exclude
  (`NCIT:C21599|NCIT:C34070`) is kept and does not intersect the new roots.
  Covers the laterality/position terms the curated body-site map carries
  ("Left", "Right", "Anterior", "Axillary", ...): 73 of the 111 curated IDs
  that 0.4.0 noted as "qualifiers and findings outside any anatomy root" are
  under the two new roots.
- `disease_metastatic_site`: typed as `dynamic_enum`, mirroring `body_site`
  (roots `NCIT:C12219|NCIT:C13442|NCIT:C73706`, exclude
  `NCIT:C21599|NCIT:C34070`, delimiter `<;>`). It was previously untyped.
  Covers 39 of the 42 curated IDs in
  `cBioPortalData/maps/cBioPortal_disease_metastatic_site_map.csv`.
- `cancer_type`, `cancer_type_detailed`: root `MONDO:0005070` (neoplasm)
  added alongside `NCIT:C3262`, for the 9 curated MONDO terms in the gold
  maps (e.g. upper aerodigestive tract neoplasm, skin appendage carcinoma).
  Narrower than the `MONDO:0000001` root of `disease_type`/`target_condition`:
  only MONDO's neoplasm branch is admitted.
- `sample_type`: five allowed values from the curated specimen maps added:
  `First Relapse|Fourth Relapse|Localized Neoplasm|Metastatic Malignant Neoplasm|relapse`
  (`NCIT:C123399|NCIT:C168815|NCIT:C36037|NCIT:C36263|OGMS:0000105`),
  covering all 13 curated sample-type IDs. OGMS added to the cited
  ontologies.
- `omicsmlprepo_cbio.linkml.yaml` rebuilt.

Remaining gold-map misses are gold-side: 37 obsolete NCIT/MONDO terms and
42 foreign-ontology terms (FMA, CLO, HP, bare SNOMED codes) that need
re-curation in OmicsMLRepoData.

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
