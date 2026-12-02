from pathlib import Path
from urllib.request import Request,urlopen
from html import unescape
import json,re,hashlib
def clean_html(raw):
 if isinstance(raw,bytes):raw=raw.decode('utf-8','replace')
 raw=re.sub(r'<(script|style|noscript)\b[^>]*>.*?</\1>','',raw,flags=re.S|re.I)
 return '\n'.join(x.strip() for x in unescape(re.sub(r'<[^>]+>','\n',raw)).splitlines() if x.strip())

OUT=Path('@DESKTOP@/Pokemon_Paper_Preparation_2026-11-15/evidence')
rows=[]
def get(url):
 req=Request(url,headers={'User-Agent':'Mozilla/5.0 academic source verification'})
 with urlopen(req,timeout=40) as r:return r.read(),r.status,r.geturl()
pages=[('pokedata/pro','https://www.pokedata.io/pro'),('pokedata/help','https://www.pokedata.io/help'),('pokedata/contact','https://www.pokedata.io/contact'),('literature/dranove_jin_2010','https://www.aeaweb.org/articles?id=10.1257/jel.48.4.935'),('literature/jin_kato_2006','https://onlinelibrary.wiley.com/doi/10.1111/j.1756-2171.2006.tb00067.x'),('literature/kristoufek_2020','https://www.sciencedirect.com/science/article/pii/S0140988319303834'),('literature/marthinsen_gordon_2022','https://www.sciencedirect.com/science/article/pii/S1062976922000473')]
for stem,url in pages:
 try:
  raw,status,final=get(url);t=clean_html(raw);p=OUT/(stem+'.txt');p.write_text(t)
  rows.append(dict(url=url,status=status,final_url=final,evidence=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 except Exception as e:rows.append(dict(url=url,status='unavailable',error=str(e)))
 print(stem,rows[-1]['status'],flush=True)
url='https://documenter.gw.postman.com/api/collections/16115980/2sA3JF9iWW?segregateAuth=true&versionTag=latest'
try:
 raw,status,final=get(url);j=json.loads(raw)
 # Only public definitions/descriptions. Never save authentication, headers, variables or account data.
 text=[]
 def walk(o,path='root'):
  if isinstance(o,dict):
   for k,v in o.items():
    if k.lower() in ['auth','header','headers','variable','variables']:continue
    if k in ['name','description'] and isinstance(v,str):
     if not re.search(r'\b(token|api.?key|bearer|authorization)\b',v,re.I):text.append(path+'/'+k+'\n'+clean_html(v))
    elif isinstance(v,(dict,list)):walk(v,path+'/'+k)
  elif isinstance(o,list):
   for i,v in enumerate(o):walk(v,path+'/'+str(i))
 walk(j)
 p=OUT/'pokedata/official_api_descriptions_sanitized.txt';p.write_text('\n\n'.join(text))
 rows.append(dict(url=url,status=status,evidence=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),note='Public documentation only; authentication and example response bodies not retained'))
 print('Public API definition descriptions',len(text),flush=True)
except Exception as e:rows.append(dict(url=url,status='unavailable',error=str(e)))
(OUT/'retrieval_log.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
