"""Meaningful integrity checks on generated artifacts and core normalization rules."""
from __future__ import annotations
import json
import sqlite3
from collections import Counter
from common import ROOT, REVIEW, dumps, normalize_doi, normalize_value, stable_id
from schema import PRIMARY_KEYS, TABLES

def validate():
    errors=[]
    warnings=[]
    con=sqlite3.connect(ROOT/"processed_data/database.sqlite")
    con.row_factory=sqlite3.Row
    if con.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
        errors.append("SQLite integrity_check failed")
    fk=con.execute("PRAGMA foreign_key_check").fetchall()
    if fk:
        errors.append(f"Foreign key failures: {len(fk)}")
    tables={name:[dict(row) for row in con.execute(f'SELECT * FROM "{name}"')] for name in TABLES}
    for table,rows in tables.items():
        key=PRIMARY_KEYS[table]
        values=[row[key] for row in rows]
        if len(values)!=len(set(values)):
            errors.append(f"Duplicate IDs: {table}")
        if any(row["review_status"]!=REVIEW for row in rows):
            errors.append(f"Unverified source advertised as reviewed: {table}")
    dois=[row["doi"] for row in tables["papers"] if row["doi"]]
    if len(dois)!=len(set(dois)) or any(d!=normalize_doi(d) for d in dois):
        errors.append("DOI duplicate or normalization error")
    all_measurements=tables["optical_properties"]+tables["wetting_properties"]
    measurement_ids={row["Measurement_ID"] for row in all_measurements}
    for row in all_measurements:
        value=row["value_standard"]
        unit=row["unit_standard"]
        if value is not None and unit is None:
            warnings.append(f"Missing unit: {row['Measurement_ID']}")
        if value is not None and unit=="degree" and not 0<=value<=180:
            warnings.append(f"Out-of-range angle preserved for review: {row['Measurement_ID']}")
        if value is not None and unit=="%" and not 0<=value<=100:
            warnings.append(f"Out-of-range percentage preserved for review: {row['Measurement_ID']}")
        if value is None and not row["missing_reason"] and row["value_original"] is None:
            errors.append(f"Missing value lacks reason: {row['Measurement_ID']}")
    for row in tables["spectra"]:
        if row["Measurement_ID"] and row["Measurement_ID"] not in measurement_ids:
            errors.append(f"Orphan spectrum measurement: {row['Spectrum_ID']}")
    for row in tables["provenance"]:
        target=row["entity_table"]
        if target not in tables or row["entity_id"] not in {r[PRIMARY_KEYS[target]] for r in tables[target]}:
            errors.append(f"Orphan provenance: {row['Provenance_ID']}")
    from common import read_csv
    master=read_csv(ROOT/"processed_data/ml_master.csv")
    if len(master)!=len(tables["samples"]):
        errors.append("ML master is not one row per sample")
    if len({r["Sample_ID"] for r in master})!=len(master):
        errors.append("ML duplicate sample IDs")
    for row in master:
        if row["split_group"]!=row["Paper_ID"] or row["training_ready"] not in {"False","false","0"}:
            errors.append("ML group split or human-review gate violated")
        for key,value in row.items():
            if key.endswith("_Measurement_ID") and value and value not in measurement_ids:
                errors.append(f"ML measurement reference missing: {value}")
    for image in tables["images"]:
        if image["model_input_allowed"] not in {0,"0","False","false"}:
            errors.append("Unreviewed image allowed as input")
        if image["model_role"]=="performance_label" and image["model_input_allowed"] not in {0,"0","False","false"}:
            errors.append("Performance-label image leakage")
        if image["asset_status"]=="local_file" and not (ROOT/image["original_path"]).is_file():
            errors.append(f"Missing local image: {image['Image_ID']}")
        if any(term in str(image["modality"]).lower() for term in ["droplet","photograph","uv_vis","contact","transmission","transmittance","wetting"]):
            if image["model_role"]=="characterization_input":
                errors.append(f"Performance image mislabeled as structural input: {image['Image_ID']}")
    transmittance=read_csv(ROOT/"processed_data/task_subsets/transmittance.csv")
    if any(row["property"] not in {"transmittance","transmittance_550nm","visible_mean_transmittance","total_transmittance","specular_transmittance","diffuse_transmittance"} for row in transmittance):
        errors.append("Relative change/delta leaked into absolute transmittance target subset")
    # Independent contracts: zero remains zero, ranges are not guessed, conversions are exact.
    assert normalize_value(1,"um")[:2]==(1000,"nm")
    assert normalize_value(0,"%")[:2]==(0,"%")
    assert normalize_value(">150","degree")[0] is None
    assert normalize_value("90–95","%")[0] is None
    assert normalize_value(1,"mN")[:2]==(.001,"N")
    assert stable_id("P",normalize_doi("https://doi.org/10.1000/ABC"))==stable_id("P",normalize_doi("DOI:10.1000/abc"))
    result={"status":"passed" if not errors else "failed","errors":errors,"warnings":warnings,"checks":["SQLite integrity and foreign keys","stable primary keys and DOI uniqueness","numeric ranges/units/missing reasons","all evidence remains needs_human_review","one sample per ML row and Paper_ID split groups","image label leakage gate","unit conversions, zero preservation, no inequality/range imputation"],"table_counts":{name:len(rows) for name,rows in tables.items()}}
    con.close()
    (ROOT/"reports/validation.json").write_text(dumps(result),encoding="utf-8")
    if errors:
        raise ValueError(dumps(result))
    return result

if __name__=="__main__":
    print(dumps(validate()))
