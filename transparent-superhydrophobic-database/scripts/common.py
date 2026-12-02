"""Shared deterministic identifiers, lossless JSON and unit normalization."""
from __future__ import annotations
import csv
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NA = "NA"
REVIEW = "needs_human_review"

def dumps(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)

def stable_id(prefix, *parts):
    return prefix + "_" + hashlib.sha256(dumps(parts).encode("utf-8")).hexdigest()[:20]

def normalize_doi(doi):
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", str(doi or "").strip(), flags=re.I).strip().lower()

def normalized_title(title):
    return re.sub(r"[^\w]+", "", str(title or "").casefold())

def paper_key(paper):
    doi = normalize_doi(paper.get("doi"))
    return doi or normalized_title(paper.get("title"))

def is_missing(value):
    return value is None or value == "" or (isinstance(value, str) and value.strip().upper() in {"NA", "N/A", "NOT REPORTED"})

def number(value):
    if isinstance(value, bool) or is_missing(value):
        return None
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None

def normalize_value(value, unit):
    """Never guess units or parse ranges/inequalities as point estimates."""
    num = number(value)
    raw = str(unit or "").strip()
    u = raw.lower().replace("μ", "u").replace("µ", "u").replace("²", "2").replace("−", "-")
    conversions = {
        "nm": (1, "nm"), "um": (1000, "nm"), "mm": (1e6, "nm"), "cm": (1e7, "nm"), "m": (1e9, "nm"),
        "%": (1, "%"), "percent": (1, "%"), "fraction": (1, "1"), "1": (1, "1"),
        "°": (1, "degree"), "deg": (1, "degree"), "degree": (1, "degree"), "degrees": (1, "degree"),
        "mj/m2": (1, "mJ/m2"), "mn/m": (1, "mJ/m2"), "j/m2": (1000, "mJ/m2"),
        "n": (1, "N"), "mn": (1e-3, "N"), "un": (1e-6, "N"), "nn": (1e-9, "N"),
        "pa": (1, "Pa"), "kpa": (1000, "Pa"), "mpa": (1e6, "Pa"),
        "ul": (1, "uL"), "ml": (1000, "uL"), "nl": (.001, "uL"),
        "s": (1, "s"), "min": (60, "s"), "h": (3600, "s"), "°c": (1, "degC"), "celsius": (1, "degC"),
        "nm2": (1, "nm2"), "um2": (1e6, "nm2"), "mm2": (1e12, "nm2"),
    }
    if u in conversions:
        factor, standard = conversions[u]
        return (num * factor if num is not None else None), standard, "normalized" if num is not None else "non_numeric"
    return num, (raw or None), "unit_missing" if not raw else "unit_not_converted"

def write_csv(path, rows, columns=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = columns or list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="raise")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: NA if is_missing(row.get(k)) else dumps(row[k]) if isinstance(row[k], (dict, list)) else row[k] for k in columns})

def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return [{k: None if v == NA else v for k, v in row.items()} for row in csv.DictReader(stream)]

def log(event, **details):
    (ROOT / "logs").mkdir(exist_ok=True, parents=True)
    with (ROOT / "logs" / "pipeline.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(dumps({"timestamp_utc": datetime.now(timezone.utc).isoformat(), "event": event, **details}) + "\n")

def initialize():
    for directory in ["literature", "raw_data/extractions", "raw_data/pdf_text", "raw_data/candidates", "processed_data/task_subsets", "images/original", "images/processed", "spectra", "scripts", "schemas", "reports", "logs"]:
        (ROOT / directory).mkdir(parents=True, exist_ok=True)
