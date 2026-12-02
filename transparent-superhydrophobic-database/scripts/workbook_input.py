"""Prepare typed workbook input from SQLite/CSV; externalize Excel-overlong JSON."""
import csv
import json
import sqlite3
from pathlib import Path
from common import ROOT, dumps, number
from schema import FLOAT_COLUMNS, INTEGER_COLUMNS, TABLES

def prepare():
    con=sqlite3.connect(ROOT/"processed_data/database.sqlite")
    con.row_factory=sqlite3.Row
    sources=[]
    externalized=[]
    long_values=[]
    for table,columns in TABLES.items():
        rows=[dict(row) for row in con.execute(f'SELECT * FROM "{table}" ORDER BY "{columns[0]}"')]
        for row in rows:
            if "value_original" in row and row.get("extra_json"):
                original=json.loads(row["extra_json"]).get("value")
                if isinstance(original,(int,float)) and not isinstance(original,bool):
                    row["value_original"]=original
        sources.append({"name":table,"title":table,"columns":columns,"rows":rows,"role":"input"})
    con.close()
    for path,name,title in [("processed_data/ml_master.csv","ML_master","样品级候选主表"),("schemas/data_dictionary.csv","Dictionary","完整数据字典"),("reports/manual_review.csv","Human_review","人工审核清单"),("reports/missingness.csv","Missingness","字段缺失率"),("reports/category_distribution.csv","Distribution","材料与结构分布")]:
        with (ROOT/path).open(encoding="utf-8-sig",newline="") as stream:
            reader=csv.DictReader(stream)
            columns=reader.fieldnames
            rows=[{k:None if v=="NA" else v for k,v in row.items()} for row in reader]
        numeric=FLOAT_COLUMNS|INTEGER_COLUMNS|{"rows","missing_count","missing_rate","count","water_contact_angle","transmittance_550nm","visible_mean_transmittance","haze"}
        for row in rows:
            for key,value in row.items():
                if key in numeric and value is not None and number(value) is not None:
                    row[key]=number(value)
        sources.append({"name":name,"title":title,"columns":columns,"rows":rows,"role":"support" if name in {"Human_review","Missingness","Dictionary","Distribution"} else "input"})
    for source in sources:
        for row in source["rows"]:
            for key,value in list(row.items()):
                if key in {"fluorinated","model_input_allowed","training_ready"} and value in {"0","1","False","True","false","true",0,1}:
                    row[key]=value in {"1","True","true",1}
                if isinstance(value,str) and (len(value)>4000 or key=="extra_json"):
                    identifier=str(row[source["columns"][0]])
                    long_values.append({"table":source["name"],"record_id":identifier,"field":key,"value":value})
                    relative=f"raw_data/workbook_long_fields.jsonl#L{len(long_values)}"
                    row[key]="完整长字段见 "+relative
                    externalized.append({"sheet":source["name"],"record_id":identifier,"column":key,"characters":len(value),"path":relative})
    payload={"sources":sources,"quality":json.loads((ROOT/"reports/quality_summary.json").read_text(encoding="utf-8")),"externalized":externalized,"source_numeric_checksums":{s["name"]:sum(float(r.get("value_standard") or 0) for r in s["rows"]) for s in sources if "value_standard" in s["columns"]}}
    work=ROOT.parents[1]/"work/database_workbook"
    work.mkdir(parents=True,exist_ok=True)
    target=work/"workbook_input.json"
    target.write_text(dumps(payload),encoding="utf-8")
    (ROOT/"raw_data/workbook_long_fields.jsonl").write_text("\n".join(dumps(row) for row in long_values)+"\n",encoding="utf-8")
    (ROOT/"reports/excel_long_fields.json").write_text(dumps(externalized),encoding="utf-8")
    return {"sheets":len(sources)+1,"externalized_long_fields":len(externalized),"path":str(target)}

if __name__=="__main__":
    print(dumps(prepare()))
