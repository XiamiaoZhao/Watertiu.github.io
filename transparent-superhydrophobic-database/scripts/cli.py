"""Reproducible command line entry point. No experiment data are invented."""
import argparse
import json
import shutil
from pathlib import Path
from common import ROOT, dumps, initialize, log, stable_id

def main():
    parser=argparse.ArgumentParser(description="透明超疏水多模态数据库")
    subs=parser.add_subparsers(dest="command",required=True)
    subs.add_parser("init")
    build=subs.add_parser("build"); build.add_argument("--force",action="store_true")
    subs.add_parser("validate")
    search=subs.add_parser("search");search.add_argument("query");search.add_argument("--rows",type=int,default=30);search.add_argument("--contact")
    fetch=subs.add_parser("fetch-pdf");fetch.add_argument("url");fetch.add_argument("--license-note",required=True);fetch.add_argument("--kind",choices=["fulltext","supporting_information"],default="fulltext")
    pdf=subs.add_parser("import-pdf");pdf.add_argument("path");pdf.add_argument("--source-url");pdf.add_argument("--license-note",required=True)
    candidates=subs.add_parser("candidates");candidates.add_argument("pages_json")
    evidence=subs.add_parser("import-evidence");evidence.add_argument("path")
    digitize=subs.add_parser("digitize");digitize.add_argument("calibration_json");digitize.add_argument("output_csv")
    scale=subs.add_parser("measure-image");scale.add_argument("calibration_json");scale.add_argument("output_csv")
    args=parser.parse_args()
    initialize()
    if args.command=="init":
        from schema import export_schema
        export_schema();result={"status":"initialized","root":str(ROOT)}
    elif args.command=="build":
        from pipeline import build
        result=build(args.force)
    elif args.command=="validate":
        from validate import validate
        result=validate()
    elif args.command=="search":
        from acquisition import crossref_search
        result=crossref_search(args.query,args.rows,args.contact)
    elif args.command=="fetch-pdf":
        from acquisition import fetch_authorized_pdf
        result=fetch_authorized_pdf(args.url,args.license_note,args.kind)
    elif args.command=="import-pdf":
        from acquisition import import_pdf
        result=import_pdf(args.path,args.source_url,args.license_note)
    elif args.command=="candidates":
        from acquisition import extract_candidates
        result=extract_candidates(args.pages_json)
    elif args.command=="import-evidence":
        path=Path(args.path)
        payload=json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(payload,dict) or not isinstance(payload.get("papers"),list):
            raise ValueError("Evidence file needs {papers:[...]}")
        target=ROOT/"raw_data/extractions"/(stable_id("evidence",payload)+".json")
        if path.resolve()!=target.resolve() and not target.exists():
            shutil.copyfile(path,target)
        result={"status":"imported","path":str(target)}
    elif args.command=="digitize":
        from analysis_tools import calibrated_points
        result=calibrated_points(args.calibration_json,args.output_csv)
    else:
        from analysis_tools import image_scale_measurements
        result=image_scale_measurements(args.calibration_json,args.output_csv)
    print(dumps(result))

if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        log("command_failed",error_type=type(exc).__name__,error=str(exc))
        raise
