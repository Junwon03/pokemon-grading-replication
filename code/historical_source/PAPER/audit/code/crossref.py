from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import quote
import json
import pandas as pd
O=Path('@DESKTOP@/Pokemon_Paper_Preparation_2026-11-15')
s=pd.read_csv(O/'evidence/Literature_Sources.csv');results=[]
for r in s.to_dict('records'):
 url='https://api.crossref.org/works/'+quote(r['doi'],safe='')
 try:
  with urlopen(Request(url,headers={'User-Agent':'Academic bibliographic verification'}),timeout=20) as f:j=json.load(f)['message']
  result={k:j.get(k) for k in ['DOI','title','author','container-title','volume','issue','page','article-number','type','published','published-print','published-online','publisher','URL']}
  result['source_id']=r['source_id'];result['metadata_url']=url;results.append(result)
  print(r['source_id'],result['type'],result['volume'],result['issue'],result['page'],flush=True)
 except Exception as e:results.append(dict(source_id=r['source_id'],url=url,error=str(e)))
(O/'evidence/literature/publisher_deposited_crossref_metadata.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
