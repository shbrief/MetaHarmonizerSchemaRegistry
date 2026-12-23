#!/usr/bin/env python3
"""Shared handling of the ``@static_values`` sidecar (docs/target_schema.md §5).

A long closed value list makes its ``allowedvalues`` / ``static.enum`` cells
unreadable (cbio's ``histology`` carries 237 label|CURIE pairs). Such a field
may move its list to a sidecar table next to the schema table,

    <stem>_static_values.csv        # stem = table name minus "_schema.csv"

with one value per row::

    col.name,label,id
    histology,"Adenocarcinoma, NOS",NCIT:C2852

and put the sentinel ``@static_values`` in its ``allowedvalues`` cell (and in
``static.enum`` when the labels carry term IDs; a ``custom_enum`` list leaves
``static.enum`` ``NA`` and the sidecar's ``id`` column empty). Resolving the
sentinel joins the sidecar rows back into the usual ``|`` lists, in file
order, so every consumer downstream of the resolution sees the table exactly
as if the lists were inline.

Every script that reads a schema table resolves the sentinel through this
module; the resolved table is what MetaHarmonizer must see too (its
``read_schema_table()`` accepts a DataFrame, see ``resolve_for_metaharmonizer``).
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

SENTINEL = "@static_values"
SIDECAR_COLUMNS = ["col.name", "label", "id"]
# Inline allowedvalues cells longer than this many characters get a lint hint
# to externalize.
EXTERNALIZE_HINT_CHARS = 60


def sidecar_path(schema_path) -> Path:
    """``schema/x/foo_schema.csv`` -> ``schema/x/foo_static_values.csv``."""
    p = Path(schema_path)
    return p.parent / re.sub(r"(_schema)?\.csv$", "_static_values.csv", p.name)


def _is_sentinel(v) -> bool:
    return isinstance(v, str) and v.strip() == SENTINEL


def load_static_values(schema_path):
    """Read the sidecar of ``schema_path``.

    Returns ``(values, errors)``: ``values`` maps each field to its
    ``[(label, id), ...]`` in file order (``id`` is ``""`` when absent), and
    ``errors`` lists the sidecar's own problems (missing/extra columns, empty
    cells, duplicate labels). A missing sidecar is not an error here — it only
    becomes one when the table carries the sentinel (the resolvers report it).
    """
    path = sidecar_path(schema_path)
    values: dict[str, list[tuple[str, str]]] = {}
    errors: list[str] = []
    if not path.exists():
        return values, errors
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = list(reader.fieldnames or [])
        if cols != SIDECAR_COLUMNS:
            errors.append(f"{path.name}: columns must be exactly "
                          f"{','.join(SIDECAR_COLUMNS)} (found {','.join(cols)})")
            return values, errors
        for n, r in enumerate(reader, start=2):
            field = (r.get("col.name") or "").strip()
            label = (r.get("label") or "").strip()
            id_ = (r.get("id") or "").strip()
            if id_ == "NA":
                id_ = ""
            if not field or not label:
                errors.append(f"{path.name} line {n}: empty "
                              + ("col.name" if not field else "label"))
                continue
            values.setdefault(field, []).append((label, id_))
    for field, pairs in values.items():
        seen: set[str] = set()
        for label, _ in pairs:
            if label in seen:
                errors.append(f"{path.name}: duplicate label {label!r} for {field!r}")
            seen.add(label)
    return values, errors


def joined_cells(pairs) -> tuple[str, str]:
    """Sidecar rows -> the inline ``(allowedvalues, static.enum)`` cell pair.

    An absent id becomes an ``NA`` slot; a list with no ids at all becomes a
    whole-cell ``NA`` (the ``custom_enum`` shape).
    """
    labels = "|".join(label for label, _ in pairs)
    if all(not id_ for _, id_ in pairs):
        return labels, "NA"
    return labels, "|".join(id_ or "NA" for _, id_ in pairs)


def resolve_rows(rows, schema_path):
    """Resolve the sentinel in ``csv.DictReader`` rows, in place.

    Returns ``(resolved, errors)``: the set of field names whose cells were
    substituted, and ``(where, message)`` problem pairs for the caller to
    report (used by lint_schema.py, which wants them itemized, not raised).
    """
    values, file_errors = load_static_values(schema_path)
    name = sidecar_path(schema_path).name
    errors: list[tuple[str, str]] = [("static_values", e) for e in file_errors]
    resolved: set[str] = set()
    for r in rows:
        av_s = _is_sentinel(r.get("allowedvalues"))
        se_s = _is_sentinel(r.get("static.enum"))
        if not (av_s or se_s):
            continue
        field = (r.get("col.name") or "").strip()
        if se_s and not av_s:
            errors.append((field, f"static.enum is {SENTINEL} but allowedvalues "
                                  "is not — the sentinel goes in allowedvalues "
                                  "(and in static.enum when the labels have IDs)"))
        pairs = values.get(field)
        if not pairs:
            missing = ("" if sidecar_path(schema_path).exists()
                       else " (the file does not exist)")
            errors.append((field, f"marked {SENTINEL} but {name} has no rows "
                                  f"for it{missing}"))
            continue
        resolved.add(field)
        labels, ids = joined_cells(pairs)
        if av_s:
            r["allowedvalues"] = labels
        if se_s:
            r["static.enum"] = ids
    for field in sorted(set(values) - resolved):
        errors.append((field, f"{name} has rows for it but the table's cells "
                              f"are not {SENTINEL} (orphan rows)"))
    return resolved, errors


def resolve_dataframe(df, schema_path):
    """Resolve the sentinel in a pandas DataFrame, in place; raise on problems.

    For the builders, which read the table with ``na_values=["NA"]`` (empty
    cells are NaN). Raises ``ValueError`` listing every problem, so a build
    never runs on a half-resolved table.
    """
    values, file_errors = load_static_values(schema_path)
    name = sidecar_path(schema_path).name
    errors = list(file_errors)
    resolved: set[str] = set()
    for idx, row in df.iterrows():
        av_s = _is_sentinel(row.get("allowedvalues"))
        se_s = _is_sentinel(row.get("static.enum"))
        if not (av_s or se_s):
            continue
        field = str(row.get("col.name")).strip()
        if se_s and not av_s:
            errors.append(f"{field}: static.enum is {SENTINEL} but allowedvalues is not")
        pairs = values.get(field)
        if not pairs:
            missing = ("" if sidecar_path(schema_path).exists()
                       else " (the file does not exist)")
            errors.append(f"{field}: marked {SENTINEL} but {name} has no rows "
                          f"for it{missing}")
            continue
        resolved.add(field)
        labels, ids = joined_cells(pairs)
        if av_s:
            df.at[idx, "allowedvalues"] = labels
        if se_s:
            df.at[idx, "static.enum"] = ids
    for field in sorted(set(values) - resolved):
        errors.append(f"{field}: {name} has rows for it but the table's cells "
                      f"are not {SENTINEL} (orphan rows)")
    if errors:
        raise ValueError(f"{name}: " + "; ".join(errors))
    return df


def resolve_for_metaharmonizer(schema_path):
    """The table as MetaHarmonizer's ``read_schema_table()`` must see it.

    Returns the resolved table as a DataFrame mirroring MetaHarmonizer's own
    read (``dtype=str, keep_default_na=False``), or the path unchanged when
    there is nothing to resolve (no sidecar, no sentinel) or the file is not
    a comma CSV. Raises ``ValueError`` on an unresolvable sentinel.
    """
    path = Path(schema_path)
    with open(path, encoding="utf-8", newline="") as fh:
        header = fh.readline()
        if not re.match(r'^\s*"?[^",]*"?\s*,', header):
            return schema_path  # legacy write.table() layout: nothing to do
        fh.seek(0)
        reader = csv.DictReader(fh)
        rows = list(reader)
        cols = list(reader.fieldnames or [])
    if not sidecar_path(path).exists() and not any(
            _is_sentinel(r.get("allowedvalues")) or _is_sentinel(r.get("static.enum"))
            for r in rows):
        return schema_path
    resolved, errors = resolve_rows(rows, path)
    if errors:
        raise ValueError("; ".join(f"{w}: {m}" for w, m in errors))
    import pandas as pd
    df = pd.DataFrame(rows, columns=cols)
    return df.fillna("")
