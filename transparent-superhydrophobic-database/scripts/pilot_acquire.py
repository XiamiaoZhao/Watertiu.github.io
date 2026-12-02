from pathlib import Path
import urllib.request, urllib.error, json, hashlib, datetime

ROOT = Path(__file__).resolve().parents[1]
resources = [
 ('https://www.mdpi.com/1996-1944/18/24/5601', 'literature/fulltext/ma18245601.html'),
 ('https://www.mdpi.com/1996-1944/18/24/5601/pdf', 'literature/fulltext/ma18245601.pdf'),
 ('https://www.mdpi.com/article/10.3390/ma18245601/s1', 'literature/supporting/ma18245601-supplement'),
 ('https://mdpi-res.com/materials/materials-18-05601/article_deploy/html/images/materials-18-05601-g002.png', 'images/original/ma18245601_fig2.png'),
 ('https://mdpi-res.com/materials/materials-18-05601/article_deploy/html/images/materials-18-05601-g003.png', 'images/original/ma18245601_fig3.png'),
 ('https://mdpi-res.com/materials/materials-18-05601/article_deploy/html/images/materials-18-05601-g004.png', 'images/original/ma18245601_fig4.png'),
]
def acquire(pair):
 url, name = pair
 out = ROOT / name
 result = {'doi':'10.3390/ma18245601','url':url,'path':name,'retrieved_at':'2026-12-01','license':'CC BY 4.0','license_source':'https://www.mdpi.com/1996-1944/18/24/5601','attribution':'Xu, L.; Niu, L.; Chen, S.; He, T.; Wu, J.; Ai, J.; Li, Y. Materials 2025,18,5601. doi:10.3390/ma18245601'}
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; MaterialsResearchDatabase/0.1)'})
  with urllib.request.urlopen(req,timeout=25) as response:
   body=response.read(); ctype=response.headers.get('Content-Type','')
   if (name.endswith('.png') and not body.startswith(b'\x89PNG')) or (name.endswith('.pdf') and not body.startswith(b'%PDF')):
    raise ValueError('unexpected content; not saved as the requested binary type')
   out.parent.mkdir(parents=True,exist_ok=True); out.write_bytes(body)
   result.update(status='downloaded',content_type=ctype,bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),resolved_url=response.url)
 except Exception as error:
  result.update(status='failed',error=str(error))
 return result
if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(max_workers=3) as pool: records=list(pool.map(acquire,resources))
 p=ROOT/'literature'/'acquisition_manifest.json'; p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
 for r in records: print(r['path'],r['status'],r.get('bytes',r.get('error')))
