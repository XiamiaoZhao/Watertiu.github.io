"""Build lossless relational data and conservative task exports from evidence JSON."""
from __future__ import annotations
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from common import ROOT, REVIEW, dumps, initialize, is_missing, log, normalize_doi, normalized_title, normalize_value, number, paper_key, stable_id, write_csv
from schema import FLOAT_COLUMNS, INTEGER_COLUMNS, PRIMARY_KEYS, TABLES, VOCABULARY, export_schema

ALIASES = {
    "wca":"water_contact_angle", "contact_angle":"water_contact_angle", "water_static_contact_angle":"water_contact_angle", "static_water_contact_angle":"water_contact_angle", "water_adhesion_force":"adhesion_force", "水静态接触角":"water_contact_angle", "水接触角":"water_contact_angle",
    "visible_transmittance":"visible_mean_transmittance", "visible_average_transmittance":"visible_mean_transmittance", "可见光平均透过率":"visible_mean_transmittance", "平均透过率":"visible_mean_transmittance", "transmittance_550_nm":"transmittance_550nm", "透过率":"transmittance", "雾度":"haze", "haze_percent":"haze", "总透过率":"total_transmittance", "镜面透过率":"specular_transmittance", "滑动角":"sliding_angle", "滚动角":"rolling_angle", "ra":"Ra", "rq":"Rq", "sa":"Sa", "sq":"Sq",
}
OPTICAL_HINTS = ("transmitt", "reflect", "haze", "scatter", "absorp", "optical", "透", "雾", "反射")
LABEL_MODALITIES = ("contact", "performance", "transmission", "transmittance", "wetting", "droplet", "uv_vis", "photograph", "透射", "接触角", "液滴")

def property_name(name):
    key = str(name or "unknown").strip().lower().replace(" ", "_").replace("-", "_")
    return ALIASES.get(key, key)

def conditions(measurement):
    keys = ["wavelength_nm","band_nm","definition","liquid","droplet_volume_ul","substrate_thickness_nm","bare_substrate_normalized","substrate_normalized","method","condition","condition_details","conditions","temperature","humidity","test_conditions","durability_conditions","replicate_unit","replicate_count_qualifier"]
    return {key:measurement[key] for key in keys if key in measurement}

def load_inputs():
    papers, manifest = [], {}
    for path in sorted((ROOT/"raw_data/extractions").glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
        entries = payload.get("papers", []) if isinstance(payload,dict) else payload
        if not isinstance(entries,list):
            raise ValueError(f"{path}: papers must be an array")
        relative = str(path.relative_to(ROOT)).replace("\\", "/")
        manifest[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        for paper in entries:
            if not isinstance(paper,dict) or not paper.get("title") or not paper_key(paper):
                raise ValueError(f"{path}: each paper needs a non-empty title and DOI/title key")
            papers.append((relative,paper))
    return papers, manifest

def build(force=False):
    initialize()
    export_schema()
    inputs, manifest = load_inputs()
    manifest_path = ROOT/"logs/build_manifest.json"
    # Rebuild derived tables when inputs change; raw files remain immutable evidence.
    implementation_hash = hashlib.sha256(b"".join((ROOT/"scripts"/name).read_bytes() for name in ["common.py","schema.py","pipeline.py"])).hexdigest()
    signature = {"inputs":manifest,"implementation_sha256":implementation_hash}
    if not force and manifest_path.exists() and json.loads(manifest_path.read_text(encoding="utf-8")) == signature and (ROOT/"processed_data/database.sqlite").exists():
        log("build_skipped_unchanged", input_files=len(manifest))
        return {"status":"unchanged","input_files":len(manifest)}
    tables = {name:[] for name in TABLES}
    issues=[]
    seen = {name:set() for name in TABLES}
    paper_by_doi, paper_by_title = {}, {}
    sample_raw = {}

    def issue(severity, code, paper_id=None, sample_id=None, entity_id=None, detail=""):
        issues.append({"issue_id":stable_id("Q",code,paper_id,sample_id,entity_id,detail),"severity":severity,"code":code,"Paper_ID":paper_id,"Sample_ID":sample_id,"entity_id":entity_id,"detail":detail,"review_status":REVIEW})

    def append(table,row):
        identity=row[TABLES[table][0]]
        if identity not in seen[table]:
            tables[table].append({col:row.get(col) for col in TABLES[table]})
            seen[table].add(identity)
        return identity

    def provenance(table,entity_id,raw,pid,sid,raw_file):
        for field,value in raw.items():
            if field in {"samples","measurements","structures","figures","spectra","chemistry","fabrication"}:
                continue
            standard,standard_unit,_=normalize_value(value,raw.get("unit")) if field == "value" else (value,None,None)
            append("provenance",{"Provenance_ID":stable_id("PV",table,entity_id,field,dumps(value),raw_file),"Paper_ID":pid,"Sample_ID":sid,"entity_table":table,"entity_id":entity_id,"field_name":field,"value_original_json":dumps(value),"value_standard_json":dumps(standard),"unit_original":raw.get("unit"),"unit_standard":standard_unit,"source_type":raw.get("source_type","A"),"source_url":raw.get("source_url"),"source_locator":raw.get("source_locator"),"evidence":raw.get("evidence"),"extraction_method":raw.get("extraction_method","manual_evidence_import"),"model_version":raw.get("model_version"),"extraction_rules":raw.get("extraction_rules"),"uncertainty":raw.get("uncertainty"),"standard_deviation":raw.get("standard_deviation"),"replicates":raw.get("replicates"),"confidence":raw.get("confidence"),"review_status":REVIEW,"missing_reason":raw.get("missing_reason") if is_missing(value) else None,"raw_file":raw_file})

    def common_parameter(table,prefix,raw,pid,sid,raw_file,default_source):
        if not isinstance(raw,dict):
            raise ValueError(f"{raw_file}: {table} row must be an object")
        value=raw.get("value")
        standard,unit,status=normalize_value(value,raw.get("unit"))
        entity_id=stable_id(prefix,sid,raw)
        row={**raw, TABLES[table][0]:entity_id,"Paper_ID":pid,"Sample_ID":sid,"parameter":raw.get("parameter","description"),"value_original":value,"unit_original":raw.get("unit"),"value_standard":standard,"unit_standard":unit,"source_type":raw.get("source_type","A"),"source_url":raw.get("source_url",default_source),"review_status":REVIEW,"missing_reason":raw.get("missing_reason","not_reported_in_accessible_source") if is_missing(value) else None,"normalization_status":status,"extra_json":dumps(raw)}
        append(table,row)
        provenance(table,entity_id,raw,pid,sid,raw_file)
        if raw.get("source_type","A") not in VOCABULARY["source_type"]:
            issue("warning","invalid_source_type",pid,sid,entity_id,str(raw.get("source_type")))
        return row

    # DOI entries take precedence over title-only duplicates. Different DOIs never merge by title alone.
    inputs.sort(key=lambda pair: (not bool(normalize_doi(pair[1].get("doi"))),pair[0],paper_key(pair[1])))
    for raw_file,paper in inputs:
        doi=normalize_doi(paper.get("doi"))
        title_key=normalized_title(paper.get("title"))
        pid=paper_by_doi.get(doi) if doi else paper_by_title.get(title_key)
        if not pid:
            pid=stable_id("P",doi or title_key)
        if doi:
            paper_by_doi[doi]=pid
        paper_by_title.setdefault(title_key,pid)
        previous=next((p for p in tables["papers"] if p["Paper_ID"] == pid),None)
        if previous:
            issue("info","paper_duplicate_merged",pid,detail=raw_file)
        row={**paper,"Paper_ID":pid,"doi":doi or None,"authors_json":dumps(paper.get("authors",[])),"review_status":REVIEW,"raw_file":raw_file,"extra_json":dumps(paper)}
        append("papers",row)
        provenance("papers",pid,paper,pid,None,raw_file)
        for sample in paper.get("samples",[]):
            if not sample.get("sample_label"):
                raise ValueError(f"{raw_file}: sample_label is required; never synthesize an experimental sample")
            sid=stable_id("S",pid,str(sample["sample_label"]).strip().casefold())
            if sid in sample_raw and dumps(sample_raw[sid]) != dumps(sample):
                issue("warning","sample_label_conflict",pid,sid,detail="Same DOI/sample label occurs with differing data; retained raw evidence and independent measurements; resolve sample identity manually.")
            sample_raw.setdefault(sid,sample)
            sample_row={**sample,"Sample_ID":sid,"Paper_ID":pid,"structure_tags_json":dumps(sample.get("structure_tags",[])),"source_url":sample.get("source_url",paper.get("source_url") or paper.get("url")),"review_status":REVIEW,"missing_reason":sample.get("missing_reason","not_reported_in_accessible_source"),"extra_json":dumps(sample)}
            append("samples",sample_row)
            provenance("samples",sid,sample,pid,sid,raw_file)
            default_source=sample_row["source_url"]
            for structure in sample.get("structures",[]):
                rec=common_parameter("structures","ST",structure,pid,sid,raw_file,default_source)
                if not structure.get("scale"):
                    issue("warning","structure_scale_missing",pid,sid,rec["Structure_ID"],"Scale must be micro/nano/multi/unknown; cannot infer scale solely from a size.")
            for table,prefix in [("chemistry","CH"),("fabrication","FA")]:
                params=sample.get(table,[])
                if isinstance(params,dict):
                    params=[{"parameter":k,"value":v} for k,v in params.items()]
                # Description plus explicit scalar fields remain separate entries.
                descriptions=([{"parameter":"composition","value":sample["chemistry_description"]}] if table=="chemistry" and sample.get("chemistry_description") else [])
                if table=="chemistry":
                    descriptions += [{"parameter":k,"value":sample[k]} for k in VOCABULARY["chemistry_parameters"] if k in sample]
                elif sample.get("fabrication_description"):
                    descriptions=[{"parameter":"description","value":sample["fabrication_description"]}]
                for param in params+descriptions:
                    common_parameter(table,prefix,param,pid,sid,raw_file,default_source)
            for measurement in sample.get("measurements",[]):
                prop=property_name(measurement.get("property"))
                table="optical_properties" if prop in VOCABULARY["optical_properties"] or any(hint in prop for hint in OPTICAL_HINTS) else "wetting_properties"
                mid=stable_id("M",sid,measurement)
                original=measurement.get("value")
                standard,unit,status=normalize_value(original,measurement.get("unit"))
                rec={**measurement,"Measurement_ID":mid,"Paper_ID":pid,"Sample_ID":sid,"property":prop,"value_original":original,"unit_original":measurement.get("unit"),"value_standard":standard,"unit_standard":unit,"replicates":measurement.get("replicates",measurement.get("replicate_count")),"bare_substrate_normalized":measurement.get("bare_substrate_normalized",measurement.get("substrate_normalized")),"conditions_json":dumps(conditions(measurement)),"source_type":measurement.get("source_type","A"),"source_url":measurement.get("source_url",default_source),"extraction_method":measurement.get("extraction_method","manual_evidence_import"),"review_status":REVIEW,"missing_reason":measurement.get("missing_reason","not_reported_in_accessible_source") if is_missing(original) else None,"normalization_status":status,"extra_json":dumps(measurement)}
                append(table,rec)
                provenance(table,mid,measurement,pid,sid,raw_file)
                if not measurement.get("source_locator") or not measurement.get("evidence"):
                    issue("warning","measurement_evidence_incomplete",pid,sid,mid,"Locator and evidence are required for human verification.")
                if measurement.get("source_type","A") not in VOCABULARY["source_type"]:
                    issue("warning","invalid_source_type",pid,sid,mid,str(measurement.get("source_type")))
                if original is not None and standard is None and number(original) is None:
                    issue("info","non_point_measurement",pid,sid,mid,"Original text/range preserved; no exact numeric point inferred.")
                if unit is None and standard is not None:
                    issue("warning","measurement_unit_missing",pid,sid,mid,prop)
                if table=="optical_properties" and "transmitt" in prop and not measurement.get("definition"):
                    issue("warning","optical_definition_missing",pid,sid,mid,"Cannot collapse total/specular/diffuse or normalized/absolute transmittance.")
                if prop in {"water_contact_angle","sliding_angle","rolling_angle"} and not measurement.get("liquid"):
                    issue("warning","liquid_missing",pid,sid,mid,"Wetting liquid not explicitly provided in extraction.")
                if prop=="wetting_state" and not measurement.get("wetting_state_evidence_type"):
                    issue("warning","wetting_state_evidence_missing",pid,sid,mid,"Do not infer Cassie/Wenzel solely from static angle.")
                if standard is not None:
                    if unit=="degree" and (standard<0 or standard>180):
                        issue("error","angle_out_of_range",pid,sid,mid,str(standard))
                    if unit=="%" and (standard<0 or standard>100):
                        issue("error","percentage_out_of_range",pid,sid,mid,str(standard))
            for fig in sample.get("figures",[]):
                fid=stable_id("F",pid,fig.get("figure_label"),fig.get("source_url"))
                iid=stable_id("I",fid,sid,fig.get("subpanel"),fig.get("modality"),fig.get("condition"),fig.get("original_sample_label"))
                modality=str(fig.get("modality", "other"))
                role="performance_label" if fig.get("role")=="target_performance" or any(hint in modality.lower() for hint in LABEL_MODALITIES) else "characterization_input"
                if fig.get("role") and fig["role"] not in {"target_performance","model_input_morphology","characterization_input","performance_label"}:
                    role=fig["role"]
                local=fig.get("original_path")
                local_exists=bool(local and (ROOT/local).is_file())
                rec={**fig,"Image_ID":iid,"Figure_ID":fid,"Paper_ID":pid,"Sample_ID":sid,"model_role":role,"model_input_allowed":False,"asset_status":"local_file" if local_exists else "reference_only","review_status":REVIEW,"extra_json":dumps(fig)}
                append("images",rec)
                provenance("images",iid,fig,pid,sid,raw_file)
                if not local_exists:
                    issue("info","image_not_downloaded",pid,sid,iid,"Index/source reference only; no image pixels claimed.")
                if not fig.get("sample_match"):
                    issue("warning","image_sample_match_unverified",pid,sid,iid,"Human panel/sample mapping required.")
                if not fig.get("license"):
                    issue("warning","image_license_unknown",pid,sid,iid,"Access does not imply redistribution or training permission.")
            for spectrum in sample.get("spectra",[]):
                spid=stable_id("SP",sid,spectrum)
                points=spectrum.get("points")
                points_path=spectrum.get("points_path",spectrum.get("path"))
                count=None
                if isinstance(points,list) and points:
                    if not all(isinstance(point,(list,tuple)) and len(point)==2 and all(number(v) is not None for v in point) for point in points):
                        raise ValueError(f"{raw_file}: spectrum points must be numeric [x,y] pairs")
                    points_path=f"spectra/{spid}.csv"
                    write_csv(ROOT/points_path,[{"x":point[0],"y":point[1]} for point in points],["x","y"])
                    count=len(points)
                elif points_path and (ROOT/points_path).is_file():
                    from common import read_csv
                    count=len(read_csv(ROOT/points_path))
                append("spectra",{**spectrum,"Spectrum_ID":spid,"Paper_ID":pid,"Sample_ID":sid,"spectrum_type":spectrum.get("spectrum_type",spectrum.get("property")),"points_path":points_path,"point_count":count,"review_status":REVIEW,"missing_reason":None if count else "numeric_spectrum_not_available","extra_json":dumps(spectrum)})
                provenance("spectra",spid,spectrum,pid,sid,raw_file)
    for table,rows in tables.items():
        rows.sort(key=lambda row:row[PRIMARY_KEYS[table]])
        write_csv(ROOT/f"processed_data/{table}.csv",rows,TABLES[table])
    save_sqlite(tables)
    ml=export_ml(tables,issues)
    report=export_reports(tables,issues,ml)
    manifest_path.write_text(dumps(signature),encoding="utf-8")
    log("build_complete",**report)
    return report

def save_sqlite(tables):
    target=ROOT/"processed_data/database.sqlite"
    temporary=target.with_suffix(".sqlite.tmp")
    temporary.unlink(missing_ok=True)
    con=sqlite3.connect(temporary)
    con.execute("PRAGMA foreign_keys=ON")
    for table,columns in TABLES.items():
        definitions=[]
        for col in columns:
            typ="REAL" if col in FLOAT_COLUMNS else "INTEGER" if col in INTEGER_COLUMNS else "TEXT"
            definitions.append(f'"{col}" {typ}'+(" PRIMARY KEY" if col==PRIMARY_KEYS[table] else ""))
        if table != "papers":
            definitions.append('FOREIGN KEY("Paper_ID") REFERENCES papers("Paper_ID")')
        if table not in {"papers","samples"}:
            definitions.append('FOREIGN KEY("Sample_ID") REFERENCES samples("Sample_ID")')
        con.execute(f'CREATE TABLE "{table}" ({",".join(definitions)})')
        if tables[table]:
            names=",".join(f'"{col}"' for col in columns)
            placeholders=",".join("?" for _ in columns)
            values=[]
            for row in tables[table]:
                values.append([None if is_missing(row.get(c)) else dumps(row[c]) if isinstance(row[c],(dict,list)) else row[c] for c in columns])
            con.executemany(f'INSERT INTO "{table}" ({names}) VALUES ({placeholders})',values)
    failures=con.execute("PRAGMA foreign_key_check").fetchall()
    if failures:
        raise ValueError(f"Foreign key integrity failed: {failures}")
    con.commit()
    con.close()
    temporary.replace(target)

def export_ml(tables,issues):
    measurements=tables["optical_properties"]+tables["wetting_properties"]
    by_sample=defaultdict(list)
    for row in measurements:
        by_sample[row["Sample_ID"]].append(row)
    rows=[]
    targets=["water_contact_angle","transmittance_550nm","visible_mean_transmittance","haze"]
    columns=["Sample_ID","Paper_ID","split_group","sample_label","sample_entity_type","physical_specimen_count","dependence_group","origin","substrate","structure_tags_json","chemistry_description","fluorinated","review_status","training_ready","eligibility_reason"]
    for target in targets:
        columns += [target,target+"_Measurement_ID",target+"_condition_json"]
    for sample in tables["samples"]:
        row={k:sample.get(k) for k in columns}
        row.update({"split_group":sample["Paper_ID"],"review_status":REVIEW,"training_ready":False,"eligibility_reason":"not_human_verified; task conditions must be harmonized before training"})
        for target in targets:
            candidates=[]
            for m in by_sample[sample["Sample_ID"]]:
                if m["property"]!=target or m["value_standard"] is None or not m.get("condition") or (m.get("qualifier") and str(m["qualifier"]).lower() not in {"=","exact","reported"}):
                    continue
                if target=="water_contact_angle" and (m["unit_standard"]!="degree" or str(m.get("liquid") or "").lower() not in {"water","h2o","deionized_water","deionized water","水","去离子水"}):
                    continue
                if target!="water_contact_angle" and m["unit_standard"]!="%":
                    continue
                if target=="transmittance_550nm" and number(m.get("wavelength_nm"))!=550:
                    continue
                candidates.append(m)
            # Even identical values with separate conditions are not averaged or selected arbitrarily.
            if len(candidates)==1:
                m=candidates[0]
                row[target]=m["value_standard"]
                row[target+"_Measurement_ID"]=m["Measurement_ID"]
                row[target+"_condition_json"]=m["conditions_json"]
            elif len(candidates)>1:
                issues.append({"issue_id":stable_id("Q",sample["Sample_ID"],target,"ambiguous_ml_target"),"severity":"warning","code":"ambiguous_ml_target","Paper_ID":sample["Paper_ID"],"Sample_ID":sample["Sample_ID"],"entity_id":None,"detail":f"{target}: {len(candidates)} independent records retained in long table; ML master target left NA.","review_status":REVIEW})
        rows.append(row)
    write_csv(ROOT/"processed_data/ml_master.csv",rows,columns)
    subset_columns=["Sample_ID","Paper_ID","split_group","Measurement_ID","property","value_standard","unit_standard","conditions_json","review_status","training_ready","eligibility_reason"]
    subsets={"transmittance":[],"haze":[],"contact_angle":[],"multiobjective":[],"multimodal":[]}
    for m in measurements:
        if m["value_standard"] is None:
            continue
        absolute_transmittance={"transmittance","transmittance_550nm","visible_mean_transmittance","total_transmittance","specular_transmittance","diffuse_transmittance"}
        task="transmittance" if m["property"] in absolute_transmittance else "haze" if m["property"]=="haze" else "contact_angle" if m["property"]=="water_contact_angle" else None
        if task:
            subsets[task].append({**m,"split_group":m["Paper_ID"],"training_ready":False,"eligibility_reason":"not_human_verified; independent measurement with original conditions"})
    for task in ["transmittance","haze","contact_angle"]:
        write_csv(ROOT/f"processed_data/task_subsets/{task}.csv",subsets[task],subset_columns)
    measurement_lookup={row["Measurement_ID"]:row for row in measurements}
    for row in rows:
        if row.get("water_contact_angle") is not None and (row.get("transmittance_550nm") is not None or row.get("visible_mean_transmittance") is not None):
            relevant=[measurement_lookup[row[target+"_Measurement_ID"]] for target in targets if row.get(target+"_Measurement_ID")]
            if len({dumps(m.get("condition")) for m in relevant})==1:
                subsets["multiobjective"].append(row)
    write_csv(ROOT/"processed_data/task_subsets/multiobjective.csv",subsets["multiobjective"],columns)
    image_cols=["Sample_ID","Paper_ID","split_group","Image_ID","modality","original_path","asset_status","model_role","model_input_allowed","review_status","training_ready","eligibility_reason"]
    for image in tables["images"]:
        if image["model_role"]=="characterization_input":
            subsets["multimodal"].append({**image,"split_group":image["Paper_ID"],"training_ready":False,"eligibility_reason":"not_human_verified; confirm panel mapping, local pixels and licensing before training"})
    write_csv(ROOT/"processed_data/task_subsets/multimodal.csv",subsets["multimodal"],image_cols)
    return {"master":rows,"subsets":subsets}

def export_reports(tables,issues,ml):
    issue_columns=["issue_id","severity","code","Paper_ID","Sample_ID","entity_id","detail","review_status"]
    unique={row["issue_id"]:row for row in issues}
    write_csv(ROOT/"reports/manual_review.csv",list(unique.values()),issue_columns)
    missing=[]
    for table,columns in TABLES.items():
        count=len(tables[table])
        for field in columns:
            n=sum(is_missing(row.get(field)) for row in tables[table])
            missing.append({"table":table,"field":field,"rows":count,"missing_count":n,"missing_rate":n/count if count else None,"missing_reason":"not_reported_in_accessible_source_or_not_applicable; resolve using raw evidence"})
    write_csv(ROOT/"reports/missingness.csv",missing)
    measurements=tables["optical_properties"]+tables["wetting_properties"]
    counts=Counter(m["property"] for m in measurements if m["value_standard"] is not None)
    subset_counts={key:len(value) for key,value in ml["subsets"].items()}
    original_files={row["original_path"] for row in tables["images"] if row["original_path"] and (ROOT/row["original_path"]).is_file()}
    processed_files={row["processed_path"] for row in tables["images"] if row["processed_path"] and (ROOT/row["processed_path"]).is_file()}
    stats={"status":"built","papers":len(tables["papers"]),"samples":len(tables["samples"]),"image_index_records":len(tables["images"]),"local_image_records":sum(row["asset_status"]=="local_file" for row in tables["images"]),"local_image_files":len(original_files|processed_files),"local_original_image_files":len(original_files),"local_processed_image_files":len(processed_files),"spectrum_index_records":len(tables["spectra"]),"numeric_spectra":sum(bool(row["point_count"]) for row in tables["spectra"]),"measurement_records":len(measurements),"numeric_measurements":sum(m["value_standard"] is not None for m in measurements),"human_verified_records":0,"training_ready_records":0,"quality_issues":len(unique),"numeric_properties":dict(counts),"task_subsets":subset_counts,"table_counts":{t:len(rows) for t,rows in tables.items()}}
    (ROOT/"reports/quality_summary.json").write_text(dumps(stats),encoding="utf-8")
    distributions=[]
    for field in ["origin","substrate","structure_tags_json"]:
        for value,count in Counter(str(row.get(field) or "NA") for row in tables["samples"]).items():
            distributions.append({"category":field,"value":value,"count":count})
    write_csv(ROOT/"reports/category_distribution.csv",distributions,["category","value","count"])
    text=f"""# 数据质量与训练准备报告\n\n本报告由真实输入JSON计算生成。所有记录均待人工审核，尚未进行正式模型训练。\n\n- 论文：{stats['papers']}；样品/材料配方记录：{stats['samples']}（不是已知独立物理试件数）。\n- 独立性能测量记录：{stats['measurement_records']}；可解析数值测量：{stats['numeric_measurements']}。\n- 图像索引：{stats['image_index_records']}；关联本地文件的索引：{stats['local_image_records']}；不同本地图像文件：{stats['local_image_files']}（原图{stats['local_original_image_files']}、处理图{stats['local_processed_image_files']}）。索引数量不等于独立原图文件数量。\n- 光谱索引：{stats['spectrum_index_records']}；真实数值光谱：{stats['numeric_spectra']}。\n- 人工验证：0；可直接用于正式训练：0。\n\n## 指标有效记录数（未经人工验证）\n\n"""
    text += "\n".join(f"- {name}: {count}" for name,count in sorted(counts.items())) or "- 尚无数值性能。"
    text += "\n\n## 任务子集与使用限制\n\n"+"\n".join(f"- {task}: {count} 条候选记录。" for task,count in subset_counts.items())
    text += "\n\n所有子集保留Paper_ID作为split_group，后续必须按论文分组切分。主表只接受同一样品/目标唯一的测量，不平均不同波长、液体、体积或测试条件；多重候选留NA。宽表中的候选目标仍需按condition_json与定义筛选，不能直接混用。性能图像标记performance_label，不能作为结构预测输入。\n\n## 需要补充的证据\n\n优先补充可合法获得全文及SI、包含对照样品、裸基底光学对照、明确透过率定义/波段/归一化、液体/液滴体积、结构尺度与图像样品映射的原始研究。天然透明生物表面与性能较差样品应继续扩充。当前试运行不是完整文献综述，也不代表100篇扩展阶段已经完成。\n\n## 缺失、审核与分布\n\n字段缺失率见missingness.csv；样品/测量歧义与访问问题见manual_review.csv及papers访问状态；材料/结构类别分布见category_distribution.csv。空表缺失率为NA，不伪报0%。未知、未报告与不适用目前以保守原因记录，下一轮人工审核应细分。\n\n## 可行性评估\n\n已建立可追溯关联结构及任务导出。当前规模、人工验证状态、条件异质性和图像许可/匹配问题不足以支撑可靠的神经网络或逆向设计结论。先逐篇审核，补齐每篇全部有效样品与对照，再按论文分组评估；本阶段不报告虚构模型精度。\n"
    (ROOT/"reports/data_quality_report.md").write_text(text,encoding="utf-8")
    return stats
