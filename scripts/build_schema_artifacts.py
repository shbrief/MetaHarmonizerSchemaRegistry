#!/usr/bin/env python3
# =============================================================================
# build_schema_artifacts.py
#
# Python counterpart of build_schema_artifacts.R. Turns a MetaHarmonizer schema
# table (e.g. schema/cbioportal/cbioportal_schema.csv) into the downstream
# artifacts consumed by the rest of the ecosystem:
#
#   1. <prefix>.linkml.yaml                       -> LinkML schema
#                                                    (validation + metacurator)
#   2. <prefix>_target_attrs.csv                  -> field_name,is_numeric_field
#                                                    (SchemaMapper target schema)
#   3. <prefix>_target_attrs_allowed_values.json  -> {field: [allowed values]}
#                                                    (SchemaMapper value dict)
#   4. <prefix>_target_attrs_alias_haiku.csv      -> field_name,source,is_numeric_field
#      (+ .meta.json provenance)                     (SchemaMapper alias dict;
#                                                     LLM-generated, needs API key)
#
# The LinkML conversion is a direct port of OmicsMLRepoCuration::tableToLinkmlSchema
# (R has no Python build of that package); the alias step delegates to
# metaharmonizer.models.schema_mapper.generate_alias_dict.
#
# Usage:
#   python scripts/build_schema_artifacts.py \
#       --input schema/cbioportal/cbioportal_schema.csv \
#       --outdir schema/cbioportal \
#       --prefix cbioportal \
#       [--model claude-haiku-4-5-20251001] \
#       [--no-alias]        # skip the LLM step (no API key / offline)
#       [--release-data cBioPortal_curated_metadata_release.csv [--top-n 50]]
#
# The alias step reads ANTHROPIC_API_KEY from the environment. Without it (or
# with --no-alias) the first three artifacts are still produced.
#
# --release-data regenerates <prefix>_value_examples.json (next to --input):
# the top-N curated values of each dynamic_enum field. Every build merges that
# committed file into the value dict (artifact 3), so a build without
# --release-data (CI included) reproduces it.
#
# --icdo-mapping regenerates <prefix>_icdo_aliases.json (next to --input) from
# an NCI EVS "ICD-O-3 <-> NCIt" mapping TSV (path or URL): for each --icdo-fields
# field (default: histology) it keeps the ICD-O codes whose NCIt target falls
# inside the field's dynamic.enum branch (resolved live via NCI EVSREST — needs
# network) and emits {alias: preferred NCIt label} entries for the ICD-O code
# ("8140/3"), its preferred string and its synonyms. Codes whose target is
# outside the branch, retired in NCIt, or unmapped are reported in the artifact
# instead of silently dropped. The committed file is merged into the field's
# synonym_lookup by build_ontology_artifacts.py.
# =============================================================================
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import yaml

# Corpus types whose `allowedvalues` is an explicit value set (vs a regex).
ENUM_CORPUS_TYPES = {"static_enum", "custom_enum", "binary"}
NUMERIC_COL_CLASSES = {"integer", "double", "numeric"}

# R type class -> LinkML range.
TYPE_MAPPING = {
    "character": "string",
    "integer": "integer",
    "numeric": "float",
    "double": "float",
}


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _isna(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or v == "" or v == "NA"


def _truthy(v) -> bool:
    return str(v).strip().upper() in {"TRUE", "T", "1"}


def _is_enum_corpus_type(ct) -> bool:
    """True if any ``|``-token of corpus.type is an enum type.

    Handles compound types like ``dynamic_enum|static_enum`` so their explicit
    ``allowedvalues`` (the static half) are still emitted as an enum value set.
    """
    if _isna(ct):
        return False
    return any(tok.strip() in ENUM_CORPUS_TYPES for tok in str(ct).split("|"))


def read_schema(path: str) -> pd.DataFrame:
    """Read a registry schema table, resolving its ``@static_values`` sidecar.

    Schema tables are comma-separated CSV (R ``write.csv()``). Files in the
    legacy ``write.table()`` layout (space-separated, quoted) are still read,
    so an un-migrated copy keeps working.
    """
    from schema_sidecar import resolve_dataframe

    with open(path, encoding="utf-8") as fh:
        header = fh.readline()
    sep = "," if re.match(r'^\s*"?[^",]*"?\s*,', header) else " "
    df = pd.read_csv(
        path,
        sep=sep,
        quotechar='"',
        skipinitialspace=True,
        keep_default_na=True,
        na_values=["NA"],
    )
    return resolve_dataframe(df, path)


# --------------------------------------------------------------------------- #
# 1. LinkML schema  (port of OmicsMLRepoCuration::tableToLinkmlSchema)
# --------------------------------------------------------------------------- #
def table_to_linkml_schema(
    df: pd.DataFrame,
    schema_id: str | None = None,
    schema_name: str | None = None,
    schema_version: str = "1.0.0",
    schema_description: str | None = None,
    class_name: str = "MetadataRecord",
    output_file: str | None = None,
    last_updated_on: str | None = None,
) -> dict:
    schema: dict = {}
    if schema_id is not None:
        schema["id"] = schema_id
    if schema_name is not None:
        schema["name"] = schema_name
    schema["version"] = schema_version
    schema["last_updated_on"] = last_updated_on or datetime.now().strftime("%Y-%m-%d")
    if schema_description is not None:
        schema["description"] = schema_description
    schema["prefixes"] = {
        "linkml": "https://w3id.org/linkml/",
        "NCIT": "http://purl.obolibrary.org/obo/NCIT_",
        "EFO": "http://www.ebi.ac.uk/efo/EFO_",
        "HANCESTRO": "http://purl.obolibrary.org/obo/HANCESTRO_",
        "UBERON": "http://purl.obolibrary.org/obo/UBERON_",
        "MRO": "http://purl.obolibrary.org/obo/MRO_",
        "SNOMED": "http://purl.bioontology.org/ontology/SNOMEDCT/",
    }
    if schema_name is not None:
        schema["default_prefix"] = schema_name
    schema["imports"] = ["linkml:types"]

    slots: dict = {}
    enums: dict = {}
    slot_names: list[str] = []

    for _, row in df.iterrows():
        field_name = row["col.name"]
        slot_names.append(field_name)

        linkml_type = TYPE_MAPPING.get(row.get("col.class"), "string")
        slot_def: dict = {"description": row.get("description"), "range": linkml_type}

        required = str(row.get("required", "")).strip().lower() == "required"
        if required:
            slot_def["required"] = True

        if not _isna(row.get("multiplevalues")) and _truthy(row.get("multiplevalues")):
            slot_def["multivalued"] = True

        if str(row.get("unique", "non-unique")).strip() == "unique":
            slot_def["identifier"] = True

        allowed = row.get("allowedvalues")
        if not _isna(allowed):
            allowed = str(allowed)
            # Same discrimination the R function uses: regex metacharacters ->
            # pattern; a bare pipe-list -> enum. An enum corpus.type also forces
            # the enum branch, so a single-value static list (no pipe) is kept.
            if re.search(r"^\^|\$$|\[|\]|\{|\}|\+", allowed):
                slot_def["pattern"] = allowed
            elif "|" in allowed or _is_enum_corpus_type(row.get("corpus.type")):
                enum_name = f"{field_name}_enum"
                slot_def["range"] = enum_name
                vals = [v.strip() for v in allowed.split("|")]

                # Positional ontology ids from static.enum give each value its
                # `meaning`; a blank id leaves that value's meaning null.
                meanings: list[str | None] = [None] * len(vals)
                se = row.get("static.enum")
                if not _isna(se):
                    ids = [x.strip() for x in str(se).split("|")]
                    for k in range(min(len(ids), len(vals))):
                        if ids[k] not in ("", "NA"):
                            meanings[k] = ids[k]

                permissible = {}
                for k, v in enumerate(vals):
                    permissible[v] = {"meaning": meanings[k]} if meanings[k] else None
                enums[enum_name] = {"permissible_values": permissible}

        # Dynamic (ontology-branch) enums -> LinkML reachable_from. cBioPortal
        # has none, but kept for parity with the R implementation.
        de = row.get("dynamic.enum")
        if not _isna(de):
            roots = [r.strip() for r in str(de).split("|") if r.strip() not in ("", "NA")]
            prop = row.get("dynamic.enum.property")
            prop = str(prop) if not _isna(prop) else "descendant"
            is_direct = prop == "children"
            includes = [
                {
                    "reachable_from": {
                        "source_ontology": f"obo:{root.split(':')[0].lower()}",
                        "source_nodes": [root],
                        "relationship_types": ["rdfs:subClassOf"],
                        "is_direct": is_direct,
                    }
                }
                for root in roots
            ]
            # dynamic.enum.exclude: branches (term and descendants) removed
            # from the roots -> LinkML `minus`.
            ex = row.get("dynamic.enum.exclude")
            excludes = ([] if _isna(ex) else
                        [x.strip() for x in str(ex).split("|") if x.strip() not in ("", "NA")])
            enum_name = f"{field_name}_enum"
            enum_def: dict = {"include": includes}
            if excludes:
                enum_def["minus"] = [
                    {
                        "reachable_from": {
                            "source_ontology": f"obo:{x.split(':')[0].lower()}",
                            "source_nodes": [x],
                            "relationship_types": ["rdfs:subClassOf"],
                            "is_direct": False,
                            "include_self": True,
                        }
                    }
                    for x in excludes
                ]
            if enum_name in enums and "permissible_values" in enums[enum_name]:
                enum_def["permissible_values"] = enums[enum_name]["permissible_values"]
            enums[enum_name] = enum_def
            slot_def["range"] = enum_name
            slot_def["comments"] = [
                "Values should be "
                + ("direct children" if is_direct else "descendants")
                + " of: "
                + ", ".join(roots)
                + (", excluding the branches of: " + ", ".join(excludes) if excludes else "")
            ]

        # Curation-behaviour annotations carried through from the schema table.
        # `scope` says whether a value describes the study or an individual sample;
        # `unit.of` marks a slot that carries another slot's unit, `value.of` one
        # that carries another slot's values (parallel lists, paired by
        # position), and `separator` the key:value token inside each item. Downstream
        # consumers (MetaExtractor's make_clean_schema.py) read these instead of
        # keeping their own hardcoded copies.
        annotations: dict = {}
        scope = row.get("scope")
        if not _isna(scope) and str(scope).strip():
            annotations["scope"] = str(scope).strip()
        if _truthy(row.get("propagate.study.value")):
            annotations["propagate_study_value"] = True
        unit_of = row.get("unit.of")
        if not _isna(unit_of) and str(unit_of).strip():
            token = str(unit_of).strip()
            if token.upper() in ("TRUE", "FALSE"):
                # Boolean form: the column only marks *that* a slot is a unit, not
                # which slot it is the unit of, so it cannot name a target field.
                if token.upper() == "TRUE":
                    annotations["is_unit"] = True
            else:
                annotations["unit_of"] = token
        value_of = row.get("value.of")
        if not _isna(value_of) and str(value_of).strip():
            annotations["value_of"] = str(value_of).strip()
        separator = row.get("separator")
        if not _isna(separator) and str(separator).strip():
            annotations["separator"] = str(separator).strip()
        if annotations:
            slot_def["annotations"] = annotations

        slots[field_name] = slot_def

    schema["classes"] = {
        class_name: {
            "description": f"Main data class for "
            f"{class_name if schema_name is None else schema_name}",
            "slots": slot_names,
        }
    }
    schema["slots"] = slots
    if enums:
        schema["enums"] = enums

    if output_file:
        with open(output_file, "w") as fh:
            yaml.safe_dump(schema, fh, sort_keys=False, default_flow_style=False,
                           allow_unicode=True)
    return schema


def read_meta(schema_dir: Path) -> dict:
    """The schema's ``meta.yaml`` (version, date, ...), or ``{}`` if there is none.

    Its ``version`` and ``date`` become the LinkML ``version`` and
    ``last_updated_on``, so a rebuild of an unchanged schema is byte-identical.
    """
    path = schema_dir / "meta.yaml"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def write_linkml(df: pd.DataFrame, outdir: Path, prefix: str,
                 meta: dict | None = None) -> Path:
    meta = meta or {}
    out = outdir / f"{prefix}.linkml.yaml"
    class_name = f"{prefix[:1].upper()}{prefix[1:]}Record"
    table_to_linkml_schema(
        df,
        schema_id=f"https://w3id.org/omicsmlrepo/{prefix}",
        schema_name=prefix,
        schema_version=str(meta.get("version", "1.0.0")),
        last_updated_on=str(meta["date"]) if meta.get("date") else None,
        schema_description=f"{prefix} schema for the MetaHarmonizer ecosystem",
        class_name=class_name,
        output_file=str(out),
    )
    print(f"[1/4] LinkML schema         -> {out}", file=sys.stderr)
    return out


# --------------------------------------------------------------------------- #
# 2. target attrs (field_name, is_numeric_field)
# --------------------------------------------------------------------------- #
def write_target_attrs(df: pd.DataFrame, outdir: Path, prefix: str) -> pd.DataFrame:
    out = outdir / f"{prefix}_target_attrs.csv"
    ta = pd.DataFrame(
        {
            "field_name": df["col.name"],
            "is_numeric_field": [
                "yes" if c in NUMERIC_COL_CLASSES else "no" for c in df["col.class"]
            ],
        }
    )
    ta.to_csv(out, index=False)
    print(f"[2/4] Target attrs          -> {out} ({len(ta)} fields)", file=sys.stderr)
    return ta


# --------------------------------------------------------------------------- #
# 3. allowed-values JSON (SchemaMapper value dict)
# --------------------------------------------------------------------------- #
def _is_dynamic_corpus_type(ct) -> bool:
    if _isna(ct):
        return False
    return any(tok.strip() == "dynamic_enum" for tok in str(ct).split("|"))


def examples_path(schema_dir: Path, prefix: str) -> Path:
    """``<prefix>_value_examples.json``: committed next to the schema table."""
    return schema_dir / f"{prefix}_value_examples.json"


def write_value_examples(df: pd.DataFrame, release_data: str, path: Path,
                         top_n: int) -> Path:
    """Most frequent curated values of each ``dynamic_enum`` field.

    An ontology-backed field has no ``allowedvalues``, so without these it
    contributes nothing to the SchemaMapper value dict. Values come from the
    curated release table: multi-valued cells are split on the field's
    ``delimiter``, ``NA`` items are dropped, and ties are broken by the value
    itself so the output is reproducible. The file is committed, so a normal
    build (and CI) does not need the release table.
    """
    data = pd.read_csv(release_data, dtype=str, keep_default_na=False,
                       na_values=["", "NA"])
    values: dict[str, list[str]] = {}
    for _, row in df.iterrows():
        field = row["col.name"]
        if not _is_dynamic_corpus_type(row.get("corpus.type")) or field not in data:
            continue
        delim = row.get("delimiter")
        split = _truthy(row.get("multiplevalues")) and not _isna(delim)
        counts: dict[str, int] = {}
        for cell in data[field].dropna():
            for v in (cell.split(str(delim)) if split else [cell]):
                v = v.strip()
                if v and v != "NA":
                    counts[v] = counts.get(v, 0) + 1
        if counts:
            ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
            values[field] = [v for v, _ in ranked[:top_n]]
    payload = {"source": Path(release_data).name, "top_n": top_n, "values": values}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"      Value examples        -> {path} ({len(values)} dynamic_enum fields, "
          f"top {top_n} from {Path(release_data).name})", file=sys.stderr)
    return path


def read_value_examples(path: Path) -> dict[str, list[str]]:
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("values", {})


def write_allowed_values(df: pd.DataFrame, outdir: Path, prefix: str,
                         examples: dict[str, list[str]] | None = None) -> Path:
    """Value dict: each enum field's labels, then, for a ``dynamic_enum``
    field, its curated value examples (``write_value_examples``)."""
    out = outdir / f"{prefix}_target_attrs_allowed_values.json"
    examples = examples or {}
    values: dict[str, list[str]] = {}
    n_examples = 0
    for _, row in df.iterrows():
        field = row["col.name"]
        ct = row.get("corpus.type")
        av = row.get("allowedvalues")
        vals: list[str] = []
        if _is_enum_corpus_type(ct) and not _isna(av):
            vals = [v.strip() for v in str(av).split("|")]
        if _is_dynamic_corpus_type(ct) and examples.get(field):
            n_examples += 1
            vals += [v for v in examples[field] if v not in vals]
        if vals:
            values[field] = vals
    with open(out, "w") as fh:
        json.dump(values, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(
        f"[3/4] Allowed values JSON   -> {out} ({len(values)} fields, "
        f"{n_examples} with curated examples)",
        file=sys.stderr,
    )
    return out


# --------------------------------------------------------------------------- #
# ICD-O-3 alias layer (NCI EVS ICD-O-3 <-> NCIt mapping; network: NCI EVSREST)
# --------------------------------------------------------------------------- #
EVS_API = "https://api-evsrest.nci.nih.gov/api/v1"

# EVS mapping rows used as aliases: preferred terms and synonyms. Related (RT),
# obsolete (ORT/OP) and the remaining bookkeeping term types are not synonymous
# with the target concept and are skipped.
ICDO_ALIAS_TERM_TYPES = {"PT", "SY"}


def icdo_aliases_path(schema_dir: Path, prefix: str) -> Path:
    """``<prefix>_icdo_aliases.json``: committed next to the schema table."""
    return schema_dir / f"{prefix}_icdo_aliases.json"


def _evs_json(path: str, timeout: int = 120):
    """GET ``EVS_API + path`` as JSON, with one retry."""
    import urllib.request

    url = f"{EVS_API}{path}"
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                return json.load(resp)
        except Exception:
            if attempt == 2:
                raise


def _fetch_ncit_branch(roots: list[str], excludes: list[str]) -> dict[str, str]:
    """``{NCIt code: current preferred name}`` for the branch the enum spans.

    Each NCIT root contributes itself plus all transitive descendants (the
    corpus `include_root` semantics); each exclude removes itself plus its
    descendants (the LinkML ``minus`` / ``include_self`` semantics). Non-NCIT
    roots are skipped with a warning — the ICD-O layer is NCIt-only.
    """
    branch: dict[str, str] = {}
    for root in roots:
        prefix, _, local = root.partition(":")
        if prefix.upper() != "NCIT":
            print(f"      [icdo] non-NCIt root {root} skipped", file=sys.stderr)
            continue
        concept = _evs_json(f"/concept/ncit/{local}?include=minimal")
        branch[local] = concept["name"]
        for d in _evs_json(f"/concept/ncit/{local}/descendants?maxLevel=100"):
            branch[d["code"]] = d["name"]
    for ex in excludes:
        prefix, _, local = ex.partition(":")
        if prefix.upper() != "NCIT" or local not in branch:
            continue
        branch.pop(local, None)
        for d in _evs_json(f"/concept/ncit/{local}/descendants?maxLevel=100"):
            branch.pop(d["code"], None)
    return branch


def _fetch_concept_status(codes: list[str]) -> dict[str, dict]:
    """Batch-resolve NCIt codes -> ``{code: {"name", "active"}}`` via EVSREST."""
    out: dict[str, dict] = {}
    for i in range(0, len(codes), 100):
        chunk = codes[i:i + 100]
        for c in _evs_json(f"/concept/ncit?list={','.join(chunk)}&include=minimal"):
            out[c["code"]] = {"name": c.get("name", ""),
                              "active": bool(c.get("active", True))}
    return out


def read_icdo_mapping(path_or_url: str) -> list[dict]:
    """Parse an NCI EVS ICD-O-3 <-> NCIt mapping TSV (path or https URL).

    Keeps PT/SY rows of real ICD-O codes (``xxxx/x`` morphology, ``Cxx.x``
    topography) and returns
    ``[{icdo_code, term_type, icdo_string, ncit_code}]`` in file order.
    """
    import csv as _csv

    if re.match(r"^https?://", path_or_url):
        import urllib.request
        with urllib.request.urlopen(path_or_url, timeout=120) as resp:
            text = resp.read().decode("utf-8-sig")
    else:
        text = Path(path_or_url).read_text(encoding="utf-8-sig")

    rows: list[dict] = []
    for row in _csv.DictReader(text.splitlines(), delimiter="\t"):
        code = (row.get("ICD-O Code") or "").strip()
        tt = (row.get("Term Type") or "").strip()
        # Hierarchical/axis rows have bare numeric codes; real ICD-O codes are
        # xxxx/x (morphology) or Cxx.x (topography).
        if tt not in ICDO_ALIAS_TERM_TYPES or not re.search(r"[/.]", code):
            continue
        rows.append({
            "icdo_code": code,
            "term_type": tt,
            "icdo_string": (row.get("ICD-O string") or "").strip(),
            "ncit_code": (row.get("NCIt Code (if present)") or "").strip(),
        })
    return rows


def build_icdo_aliases(df: pd.DataFrame, mapping: str, fields: list[str],
                       out_path: Path) -> Path:
    """Write ``<prefix>_icdo_aliases.json``: per field, ``{alias: label}``.

    An alias resolves to the *current* NCIt preferred name (from EVSREST, which
    also serves the corpus labels, so alias targets and corpus labels agree).
    Aliases are claimed first-come (PT rows by ICD-O code, then SY rows), never
    overwritten, and an alias identical to its own target is dropped. ICD-O
    codes whose NCIt target is outside the enum branch (``out_of_corpus``),
    retired in NCIt (``retired``), or absent from the mapping (``unmapped``)
    are reported per field so coverage stays visible.

    The field's corpus is the ``dynamic.enum`` branch *plus* its pinned
    ``static.enum`` terms. A pinned term keeps its positional ``allowedvalues``
    label (the label the committed schema validates against); a pinned term
    with no positional label falls back to its current EVSREST name.
    """
    rows = read_icdo_mapping(mapping)
    by_field: dict[str, dict] = {}

    for field in fields:
        match = df[df["col.name"] == field]
        if match.empty:
            raise SystemExit(f"--icdo-fields: '{field}' is not in the schema")
        row = match.iloc[0]
        roots = [r.strip() for r in str(row.get("dynamic.enum") or "").split("|")
                 if r.strip() not in ("", "NA", "nan")]
        if not roots:
            raise SystemExit(f"--icdo-fields: '{field}' has no dynamic.enum roots")
        ex = row.get("dynamic.enum.exclude")
        excludes = ([] if _isna(ex) else
                    [x.strip() for x in str(ex).split("|") if x.strip() not in ("", "NA")])

        print(f"      [icdo] {field}: fetching NCIt branch "
              f"{' + '.join(roots)}", file=sys.stderr)
        branch = _fetch_ncit_branch(roots, excludes)

        # Pinned static.enum terms are part of the corpus too. Pair each id
        # with its positional allowedvalues label (the schema's own label);
        # ids past the label list get their current EVSREST name.
        se = row.get("static.enum")
        static_ids = ([] if _isna(se) else
                      [x.strip() for x in str(se).split("|")])
        av = row.get("allowedvalues")
        static_labels = ([] if _isna(av) else
                         [x.strip() for x in str(av).split("|")])
        unlabeled: list[str] = []
        for i, sid in enumerate(static_ids):
            if sid in ("", "NA") or not sid.upper().startswith("NCIT"):
                continue
            code = sid.partition(":")[2] or sid
            if i < len(static_labels) and static_labels[i]:
                branch.setdefault(code, static_labels[i])
            else:
                unlabeled.append(code)
        if unlabeled:
            for code, info in _fetch_concept_status(unlabeled).items():
                branch.setdefault(code, info["name"])
        if static_ids:
            print(f"      [icdo] {field}: + {len(static_ids)} pinned "
                  f"static.enum terms", file=sys.stderr)

        pt_rows = sorted((r for r in rows if r["term_type"] == "PT"),
                         key=lambda r: r["icdo_code"])
        sy_rows = sorted((r for r in rows if r["term_type"] == "SY"),
                         key=lambda r: (r["icdo_code"], r["icdo_string"]))

        aliases: dict[str, str] = {}
        unmapped: list[str] = []
        outside: dict[str, str] = {}  # icdo_code -> ncit code (not in branch)

        def _claim(alias: str, label: str) -> None:
            if alias and alias.lower() != label.lower() and alias not in aliases:
                aliases[alias] = label

        for r in pt_rows:
            if not r["ncit_code"]:
                unmapped.append(r["icdo_code"])
            elif r["ncit_code"] in branch:
                label = branch[r["ncit_code"]]
                _claim(r["icdo_code"], label)
                _claim(r["icdo_string"], label)
            else:
                outside[r["icdo_code"]] = r["ncit_code"]
        for r in sy_rows:
            if r["ncit_code"] in branch:
                _claim(r["icdo_string"], branch[r["ncit_code"]])

        status = _fetch_concept_status(sorted(set(outside.values())))
        out_of_corpus: dict[str, dict] = {}
        retired: dict[str, dict] = {}
        for icdo_code, ncit in outside.items():
            info = status.get(ncit, {"name": "", "active": True})
            entry = {"ncit": ncit, "label": info["name"]}
            (out_of_corpus if info["active"] else retired)[icdo_code] = entry

        n_codes = len(pt_rows)
        by_field[field] = {
            "roots": roots,
            "excludes": excludes,
            "n_icdo_codes": n_codes,
            "n_in_corpus": n_codes - len(unmapped) - len(outside),
            "aliases": aliases,
            "out_of_corpus": out_of_corpus,
            "retired": retired,
            "unmapped": unmapped,
        }
        print(f"      [icdo] {field}: {by_field[field]['n_in_corpus']}/{n_codes} "
              f"ICD-O codes in corpus -> {len(aliases)} aliases "
              f"({len(out_of_corpus)} out-of-corpus, {len(retired)} retired, "
              f"{len(unmapped)} unmapped)", file=sys.stderr)

    payload = {
        "source": Path(mapping).name if not re.match(r"^https?://", mapping)
        else mapping.rsplit("/", 1)[-1],
        "term_types": sorted(ICDO_ALIAS_TERM_TYPES),
        "fields": by_field,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"      ICD-O aliases         -> {out_path}", file=sys.stderr)
    return out_path


# --------------------------------------------------------------------------- #
# 4. LLM alias dictionary (needs API key)
# --------------------------------------------------------------------------- #
def write_alias_dict(
    target_df: pd.DataFrame, outdir: Path, prefix: str, model: str, schema_domain: str
) -> Path | None:
    out = outdir / f"{prefix}_target_attrs_alias_haiku.csv"
    meta_out = outdir / f"{prefix}_target_attrs_alias_haiku.meta.json"

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("[4/4] Alias dict            -> SKIPPED (ANTHROPIC_API_KEY not set).",
              file=sys.stderr)
        return None
    try:
        from metaharmonizer.models.schema_mapper.generate_alias_dict import (
            generate_alias_dict,
        )
    except ImportError as e:
        print(f"[4/4] Alias dict            -> SKIPPED (metaharmonizer not importable: {e}).",
              file=sys.stderr)
        return None

    started = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    aliases = generate_alias_dict(
        target_fields=target_df,          # carries field_name + is_numeric_field
        model=model,
        schema_domain=schema_domain,
    )
    finished = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    if aliases.empty:
        print("[4/4] Alias dict            -> ERROR (no alias rows produced).",
              file=sys.stderr)
        return None

    aliases.to_csv(out, index=False)
    meta = {
        "script": "build_schema_artifacts.py",
        "model": model,
        "prompt_version": schema_domain,
        "source_schema": f"{prefix}_target_attrs.csv",
        "n_target_fields": int(len(target_df)),
        "n_alias_rows": int(len(aliases)),
        "n_unique_sources": int(aliases["source"].nunique()),
        "started_at": started,
        "finished_at": finished,
    }
    with open(meta_out, "w") as fh:
        json.dump(meta, fh, indent=2)
        fh.write("\n")
    print(f"[4/4] Alias dict            -> {out} ({len(aliases)} rows)", file=sys.stderr)
    print(f"      Alias provenance      -> {meta_out}", file=sys.stderr)
    return out


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", default="schema/cbioportal/cbioportal_schema.csv")
    p.add_argument("--outdir", default=None, help="Defaults to dirname(--input).")
    p.add_argument("--prefix", default=None,
                   help="Defaults to basename(--input) minus _schema.csv.")
    p.add_argument("--model", default="claude-haiku-4-5-20251001")
    p.add_argument("--schema-domain", default="cancer_genomics")
    p.add_argument("--no-alias", action="store_true",
                   help="Skip the LLM alias step (offline / no API key).")
    p.add_argument("--release-data", default=None,
                   help="Curated release table (CSV). Regenerates "
                        "<prefix>_value_examples.json next to --input from it "
                        "before building.")
    p.add_argument("--top-n", type=int, default=50,
                   help="Curated values kept per dynamic_enum field (default 50).")
    p.add_argument("--icdo-mapping", default=None,
                   help="NCI EVS ICD-O-3 <-> NCIt mapping TSV (path or URL). "
                        "Regenerates <prefix>_icdo_aliases.json next to --input "
                        "(network: NCI EVSREST).")
    p.add_argument("--icdo-fields", default="histology",
                   help="Comma-separated dynamic_enum fields the ICD-O aliases "
                        "target (default: histology).")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    outdir = Path(args.outdir) if args.outdir else Path(args.input).parent
    prefix = args.prefix or re.sub(r"(_schema)?\.csv$", "", Path(args.input).name)
    outdir.mkdir(parents=True, exist_ok=True)

    print(f"Reading schema: {args.input}", file=sys.stderr)
    df = read_schema(args.input)
    meta = read_meta(Path(args.input).parent)
    if meta:
        print(f"Schema version: {meta.get('version')} ({meta.get('date')})", file=sys.stderr)

    ex_path = examples_path(Path(args.input).parent, prefix)
    if args.release_data:
        write_value_examples(df, args.release_data, ex_path, args.top_n)

    if args.icdo_mapping:
        fields = [f.strip() for f in args.icdo_fields.split(",") if f.strip()]
        build_icdo_aliases(df, args.icdo_mapping, fields,
                           icdo_aliases_path(Path(args.input).parent, prefix))

    write_linkml(df, outdir, prefix, meta)
    ta = write_target_attrs(df, outdir, prefix)
    write_allowed_values(df, outdir, prefix, read_value_examples(ex_path))
    if args.no_alias:
        print("[4/4] Alias dict            -> SKIPPED (--no-alias).", file=sys.stderr)
    else:
        write_alias_dict(ta, outdir, prefix, args.model, args.schema_domain)
    print("Done.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
