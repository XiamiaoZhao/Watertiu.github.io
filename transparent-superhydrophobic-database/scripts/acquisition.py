"""Metadata search, permitted local/remote PDF ingest, and review-only candidates."""
from __future__ import annotations
import hashlib
import json
import re
import shutil
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from common import ROOT, REVIEW, dumps, initialize, log, normalize_doi, normalized_title, stable_id, write_csv

USER_AGENT="TransparentSuperhydrophobicResearchDatabase/0.1 (metadata research; no paywall bypass)"

def request_json(url):
    req=urllib.request.Request(url,headers={"User-Agent":USER_AGENT,"Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=45) as response:
        return json.load(response)

def crossref_search(query,rows=30,contact=None):
    initialize()
    params={"query.bibliographic":query,"rows":min(max(rows,1),1000)}
    if contact:
        params["mailto"]=contact
    url="https://api.crossref.org/works?"+urllib.parse.urlencode(params)
    payload=request_json(url)
    raw=ROOT/"literature"/(stable_id("search",query)+".json")
    raw.write_text(dumps({"query":query,"request_url":url,"response":payload}),encoding="utf-8")
    papers=normalize_crossref(payload.get("message",{}).get("items",[]))
    index=ROOT/"literature/crossref_metadata.json"
    current=json.loads(index.read_text(encoding="utf-8")).get("papers",[]) if index.exists() else []
    merged=deduplicate_papers(current+papers)
    index.write_text(dumps({"papers":merged}),encoding="utf-8")
    write_csv(ROOT/"literature/crossref_metadata.csv",[{**p,"authors":dumps(p.get("authors",[]))} for p in merged])
    log("crossref_search",query=query,retrieved=len(papers),deduplicated_total=len(merged))
    return {"retrieved":len(papers),"deduplicated_total":len(merged),"path":str(index)}

def normalize_crossref(items):
    rows=[]
    for item in items:
        doi=normalize_doi(item.get("DOI"))
        dates=item.get("published",item.get("issued",{})).get("date-parts",[[]])[0]
        rows.append({"doi":doi,"title":next(iter(item.get("title",[])),""),"authors":[" ".join(filter(None,[a.get("given"),a.get("family")])) for a in item.get("author",[])],"year":dates[0] if dates else None,"journal":next(iter(item.get("container-title",[])),None),"url":item.get("URL"),"source_url":f"https://api.crossref.org/works/{urllib.parse.quote(doi,safe='')}" if doi else None,"fulltext_status":"not_checked","si_status":"not_checked","license":item.get("license"),"paper_type":item.get("type"),"screening_status":"metadata_candidate_only","samples":[],"notes":"Crossref metadata; relevance and experimental data not yet verified."})
    return rows

def deduplicate_papers(papers):
    output=[]
    dois=set()
    titles=set()
    for paper in sorted(papers,key=lambda p:not bool(normalize_doi(p.get("doi")))):
        doi=normalize_doi(paper.get("doi"))
        title=normalized_title(paper.get("title"))
        # Distinct nonempty DOIs are never discarded merely because titles resemble one another.
        if doi and doi in dois or not doi and title in titles:
            continue
        if doi:
            dois.add(doi)
        titles.add(title)
        output.append(paper)
    return output

def fetch_authorized_pdf(url,license_note,kind="fulltext"):
    """Only use with a URL the operator is entitled to download; does not solve access walls."""
    initialize()
    target=ROOT/"literature"/(stable_id("PDF",url)+".pdf")
    access={"url":url,"license":license_note,"kind":kind,"status":"pending"}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":USER_AGENT})
        with urllib.request.urlopen(req,timeout=45) as response:
            data=response.read(80*1024*1024+1)
        if len(data)>80*1024*1024:
            raise ValueError("PDF exceeds 80 MB download limit")
        if not data.startswith(b"%PDF"):
            raise ValueError("Response is not a PDF; access/login/HTML response retained only as access status")
        target.write_bytes(data)
        access.update(status="downloaded",path=str(target.relative_to(ROOT)),sha256=hashlib.sha256(data).hexdigest())
    except (OSError,ValueError,urllib.error.HTTPError,urllib.error.URLError) as exc:
        access.update(status="blocked_or_failed",error=str(exc))
    with (ROOT/"literature/access_log.jsonl").open("a",encoding="utf-8") as stream:
        stream.write(dumps(access)+"\n")
    log("pdf_fetch",**access)
    return access

def import_pdf(path,source_url=None,license_note=None):
    initialize()
    path=Path(path)
    data=path.read_bytes()
    if not data.startswith(b"%PDF"):
        raise ValueError("Input is not a PDF")
    digest=hashlib.sha256(data).hexdigest()
    pdf_id="PDF_"+digest[:20]
    stored=ROOT/"literature"/(pdf_id+".pdf")
    if not stored.exists():
        shutil.copyfile(path,stored)
    manifest=ROOT/"raw_data/pdf_text"/(pdf_id+"_manifest.json")
    if manifest.exists():
        return {"status":"unchanged","pdf_id":pdf_id,"manifest":str(manifest)}
    import fitz
    document=fitz.open(stored)
    pages=[]
    images=[]
    table_candidates=[]
    for page_index,page in enumerate(document):
        pages.append({"page":page_index+1,"text":page.get_text(),"source_url":source_url})
        if hasattr(page,"find_tables"):
            try:
                for table_index,table in enumerate(page.find_tables().tables):
                    table_candidates.append({"page":page_index+1,"table_index":table_index+1,"cells":table.extract(),"review_status":REVIEW,"sample_match":None})
            except Exception as exc:
                table_candidates.append({"page":page_index+1,"error":str(exc),"review_status":REVIEW})
        for xref,*_ in page.get_images(full=True):
            asset=document.extract_image(xref)
            relative=f"images/original/{pdf_id}_xref{xref}.{asset['ext']}"
            target=ROOT/relative
            if not target.exists():
                target.write_bytes(asset["image"])
            images.append({"pdf_id":pdf_id,"page":page_index+1,"xref":xref,"width_px":asset["width"],"height_px":asset["height"],"original_path":relative,"source_url":source_url,"license":license_note,"sample_match":None,"review_status":REVIEW,"note":"PDF embedded raster image; may be logo, composite or duplicate; not yet a validated sample figure."})
    text_path=ROOT/"raw_data/pdf_text"/(pdf_id+"_pages.json")
    text_path.write_text(dumps(pages),encoding="utf-8")
    image_path=ROOT/"raw_data/pdf_text"/(pdf_id+"_image_candidates.json")
    image_path.write_text(dumps(images),encoding="utf-8")
    (ROOT/"raw_data/pdf_text"/(pdf_id+"_table_candidates.json")).write_text(dumps(table_candidates),encoding="utf-8")
    metadata={"status":"imported","pdf_id":pdf_id,"sha256":digest,"local_path":str(stored.relative_to(ROOT)),"source_url":source_url,"license":license_note,"pages":len(pages),"embedded_images":len(images),"table_candidates":len(table_candidates),"sample_matching":"candidate_only; manual verification required"}
    manifest.write_text(dumps(metadata),encoding="utf-8")
    log("pdf_import",**metadata)
    return metadata

def extract_candidates(pages_path):
    pages_path=Path(pages_path)
    pages=json.loads(pages_path.read_text(encoding="utf-8"))
    rows=[]
    pattern=re.compile(r".{0,100}(?:contact angle|transmittance|transmission|haze|sliding angle|rolling angle|nanopillar|roughness|fluorin|sample\s+[A-Z0-9-]+).{0,150}",re.I)
    for page in pages:
        text=re.sub(r"\s+"," ",page.get("text",""))
        for match in pattern.finditer(text):
            snippet=match.group(0)
            labels=re.findall(r"\b(?:sample|coating|surface|film)\s+([A-Z][A-Za-z0-9-]{0,25})\b",snippet)
            figures=re.findall(r"\b(?:Fig\.?|Figure)\s*(\d+[a-z]?)",snippet,re.I)
            rows.append({"candidate_id":stable_id("C",str(pages_path),page["page"],match.start()),"page":page["page"],"evidence":snippet,"possible_sample_labels":labels,"possible_figure_labels":figures,"source_url":page.get("source_url"),"review_status":REVIEW,"accepted_into_database":False,"note":"Regex context is a review candidate; no experimental value or figure/sample match is asserted."})
    out=ROOT/"raw_data/candidates"/(pages_path.stem+"_candidates.json")
    out.write_text(dumps(rows),encoding="utf-8")
    log("candidate_extraction",candidates=len(rows),output=str(out))
    return {"candidates":len(rows),"path":str(out)}
