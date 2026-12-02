"""Apply native hyperlinks and saved-file checks without changing scientific values."""
import argparse
import json
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from common import ROOT, dumps

MAIN="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE="http://schemas.openxmlformats.org/package/2006/relationships"

def add_hyperlinks(target,layout):
    with zipfile.ZipFile(target) as archive:
        files={name:archive.read(name) for name in archive.namelist()}
    book=ET.fromstring(files["xl/workbook.xml"])
    rels=ET.fromstring(files["xl/_rels/workbook.xml.rels"])
    book_targets={r.attrib["Id"]:r.attrib["Target"] for r in rels}
    by_sheet={}
    for h in layout["hyperlinkMap"]:
        by_sheet.setdefault(h["sheet"],[]).append(h)
    for sheet in book.find(f"{{{MAIN}}}sheets"):
        name=sheet.attrib["name"]
        if name not in by_sheet:
            continue
        workbook_target=book_targets[sheet.attrib[f"{{{REL}}}id"]]
        worksheet="xl/"+workbook_target.lstrip("/") if not workbook_target.startswith("/") else workbook_target.lstrip("/")
        if worksheet.startswith("xl/xl/"):
            worksheet=worksheet[3:]
        root=ET.fromstring(files[worksheet])
        relationship_path=str(Path(worksheet).parent/"_rels"/(Path(worksheet).name+".rels")).replace("\\","/")
        relationships=ET.fromstring(files[relationship_path]) if relationship_path in files else ET.Element(f"{{{PACKAGE}}}Relationships")
        for old in list(relationships):
            if old.attrib.get("Type", "").endswith("/hyperlink"):
                relationships.remove(old)
        old=root.find(f"{{{MAIN}}}hyperlinks")
        if old is not None:
            root.remove(old)
        hyperlinks=ET.Element(f"{{{MAIN}}}hyperlinks")
        used={r.attrib["Id"] for r in relationships}
        i=0
        for link in by_sheet[name]:
            while f"rIdLink{i}" in used:
                i+=1
            rid=f"rIdLink{i}";used.add(rid);i+=1
            ET.SubElement(hyperlinks,f"{{{MAIN}}}hyperlink",{"ref":link["cell"],f"{{{REL}}}id":rid})
            ET.SubElement(relationships,f"{{{PACKAGE}}}Relationship",{"Id":rid,"Type":REL+"/hyperlink","Target":link["url"],"TargetMode":"External"})
        later={"printOptions","pageMargins","pageSetup","headerFooter","rowBreaks","colBreaks","customProperties","cellWatches","ignoredErrors","smartTags","drawing","legacyDrawing","legacyDrawingHF","picture","oleObjects","controls","webPublishItems","tableParts","extLst"}
        insert_at=next((n for n,child in enumerate(root) if child.tag.rsplit("}",1)[-1] in later),len(root))
        root.insert(insert_at,hyperlinks)
        files[worksheet]=ET.tostring(root,encoding="utf-8",xml_declaration=True)
        files[relationship_path]=ET.tostring(relationships,encoding="utf-8",xml_declaration=True)
    temporary=target.with_suffix(".xlsx.tmp")
    with zipfile.ZipFile(temporary,"w",zipfile.ZIP_DEFLATED) as archive:
        for name,data in files.items():
            archive.writestr(name,data)
    temporary.replace(target)

def check_saved(target,layout,inputs):
    errors=[]
    with zipfile.ZipFile(target) as archive:
        files={name:archive.read(name) for name in archive.namelist()}
    strings=[]
    if "xl/sharedStrings.xml" in files:
        for item in ET.fromstring(files["xl/sharedStrings.xml"]):
            strings.append("".join(t.text or "" for t in item.iter(f"{{{MAIN}}}t")))
    book=ET.fromstring(files["xl/workbook.xml"])
    rels=ET.fromstring(files["xl/_rels/workbook.xml.rels"])
    targets={r.attrib["Id"]:r.attrib["Target"] for r in rels}
    parsed={}
    for sheet in book.find(f"{{{MAIN}}}sheets"):
        raw=targets[sheet.attrib[f"{{{REL}}}id"]]
        worksheet=raw.lstrip("/") if raw.startswith("/") else "xl/"+raw
        if worksheet.startswith("xl/xl/"):worksheet=worksheet[3:]
        root=ET.fromstring(files[worksheet]);cells={}
        for cell in root.iter(f"{{{MAIN}}}c"):
            v=cell.find(f"{{{MAIN}}}v")
            typ=cell.attrib.get("t")
            if typ=="s" and v is not None:value=strings[int(v.text)]
            elif typ=="inlineStr":value="".join(t.text or "" for t in cell.iter(f"{{{MAIN}}}t"))
            elif typ=="b":value=bool(int(v.text)) if v is not None else None
            elif typ=="e":errors.append(f"Excel error {sheet.attrib['name']}!{cell.attrib['r']}: {v.text if v is not None else ''}");value=None
            else:
                try:value=float(v.text) if v is not None and v.text else None
                except ValueError:value=v.text
            cells[cell.attrib["r"]]=value
        parsed[sheet.attrib["name"]]=(root,cells,worksheet)
    checksums={}
    for source in inputs["sources"]:
        name=source["name"];root,cells,_=parsed[name]
        first_column="B"
        actual_ids=[cells.get(f"B{r+6}") for r in range(len(source["rows"]))]
        expected_ids=[row.get(source["columns"][0]) for row in source["rows"]]
        if actual_ids!=expected_ids:errors.append("Saved ID sequence/count mismatch: "+name)
        pane=root.find(f"{{{MAIN}}}sheetViews/{{{MAIN}}}sheetView/{{{MAIN}}}pane")
        if pane is None or float(pane.attrib.get("ySplit",0))!=5:errors.append("Missing frozen field headers: "+name)
        if "value_standard" in source["columns"]:
            n=source["columns"].index("value_standard")+2
            letters=""
            while n: n,r=divmod(n-1,26);letters=chr(65+r)+letters
            actual=sum(v for i in range(len(source["rows"])) if isinstance((v:=cells.get(f"{letters}{i+6}")),(int,float)))
            expected=inputs["source_numeric_checksums"][name]
            checksums[name]={"expected":expected,"saved":actual}
            if abs(actual-expected)>1e-8*max(1,abs(expected)):errors.append("Numeric checksum mismatch: "+name)
    native_link_count=0
    for name,(root,cells,worksheet) in parsed.items():
        href=root.find(f"{{{MAIN}}}hyperlinks")
        if href is None:continue
        relation_path=str(Path(worksheet).parent/"_rels"/(Path(worksheet).name+".rels")).replace("\\","/")
        relations={r.attrib["Id"]:r.attrib["Target"] for r in ET.fromstring(files[relation_path])}
        expected={h["cell"]:h["url"] for h in layout["hyperlinkMap"] if h["sheet"]==name}
        for link in href:
            if relations[link.attrib[f"{{{REL}}}id"]]!=expected.get(link.attrib["ref"]):errors.append("Native hyperlink mismatch: "+name+"!"+link.attrib["ref"])
            native_link_count+=1
    if native_link_count!=len(layout["hyperlinkMap"]):errors.append("Native hyperlink count mismatch")
    # Headline count cells are calculated from saved typed source ranges.
    summary=parsed["Summary"][1]
    expected_summary={"C6":inputs["quality"]["papers"],"C7":inputs["quality"]["samples"],"C8":inputs["quality"]["measurement_records"],"C9":inputs["quality"]["image_index_records"],"C10":inputs["quality"]["local_image_records"],"C11":inputs["quality"]["numeric_spectra"],"C12":0,"C17":inputs["quality"]["numeric_properties"].get("water_contact_angle",0),"C18":inputs["quality"]["numeric_properties"].get("transmittance",0),"C19":inputs["quality"]["numeric_properties"].get("visible_mean_transmittance",0),"C20":inputs["quality"]["numeric_properties"].get("haze",0),"C21":inputs["quality"]["numeric_properties"].get("sliding_angle",0)}
    for cell,value in expected_summary.items():
        if summary.get(cell)!=value:errors.append(f"Summary cache mismatch {cell}: {summary.get(cell)} vs {value}")
    result={"status":"passed" if not errors else "failed","sheets":len(parsed),"native_hyperlinks":native_link_count,"errors":errors,"numeric_checksums":checksums,"summary_counts_verified":expected_summary,"limitations":["Artifact Tool recalculation and saved XLSX XML verified; Microsoft Excel desktop reopening was not available."]}
    (ROOT/"reports/workbook_validation.json").write_text(dumps(result),encoding="utf-8")
    if errors:raise ValueError(dumps(result))
    return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--skill-dir",type=Path,required=True);args=parser.parse_args()
    target=ROOT/"processed_data/transparent_superhydrophobic_database.xlsx"
    work=ROOT.parents[1]/"work/database_workbook"
    layout=json.loads((work/"workbook_layout.json").read_text(encoding="utf-8"))
    inputs=json.loads((work/"workbook_input.json").read_text(encoding="utf-8"))
    add_hyperlinks(target,layout)
    role_args=[]
    style_args=[]
    for sheet in layout["layout"]:
        role_args.extend(["--print-"+sheet["role"],sheet["name"]])
        style_args.extend(["--title",f"{sheet['name']}!B2:{sheet['lastColumn']}2","--gutter",sheet["name"]+"!A"])
    def run(tool,args):
        # The bundled formatter calls POSIX fchmod; Windows lacks that API. No-op
        # only this permission-preservation operation; leave dependency files intact.
        wrapper="import os,runpy,sys; setattr(os,'fchmod',getattr(os,'fchmod',lambda fd,mode:None)); sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')"
        result=subprocess.run([sys.executable,"-c",wrapper,str(args_skill/"container_tools"/tool),str(target),*args],capture_output=True,text=True,encoding="utf-8",errors="replace")
        log_path=work/(tool+".log")
        log_path.write_text(result.stdout+result.stderr,encoding="utf-8")
        print(dumps({"tool":tool,"returncode":result.returncode,"log":str(log_path)}))
        if result.returncode:raise RuntimeError(f"{tool} failed; see {log_path}")
    args_skill=args.skill_dir
    run("set_default_font.py",["--middle",*role_args])
    run("check_style.py",["--middle",*role_args,*style_args])
    run("check_formulas.py",[])
    run("check_worksheet_order.py",[])
    print(dumps(check_saved(target,layout,inputs)))

if __name__=="__main__":main()
