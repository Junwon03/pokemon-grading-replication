from capture import OUT
import re,json,datetime
from pathlib import Path
names=['Trading Card Game Bulk','TCG BULK','TCG Bulk','VALUE BULK','Value Bulk','BULK','Bulk','VALUE PLUS','Value Plus','VALUE MAX','Value Max','VALUE','Value','ECONOMY','Economy','REGULAR','Regular','EXPRESS','Express','SUPER EXPRESS','Super Express','WALK-THROUGH','Walk-Through','Walk-through','Priority','Standard','Premier','Premium 1','Premium 2','Premium 3','Premium 5','Premium 10']
norm={x:x.title().replace('Walk-Through','Walk-Through') for x in names};norm.update({'Trading Card Game Bulk':'TCG Bulk','TCG BULK':'TCG Bulk','TCG Bulk':'TCG Bulk'})
for n in [1,2,3,5,10]:
 names.append(f'PREMIUM {n}');norm[f'PREMIUM {n}']=f'Premium {n}'
def getdate(m):
 a=re.search(r'/web/(\d{14})',m['requested_url']);return str(datetime.datetime.strptime(a[1][:8],'%Y%m%d').date()) if a else ''
def extract(t,m):
 lines=t.splitlines();start=next((i for i,l in enumerate(lines) if l in ['Grading Prices','Pricing','Card Authentication & Grading']),None)
 if start is None:return []
 stop=next((i for i,l in enumerate(lines[start+1:],start+1) if l in ['The Benefits of PSA Grading','Benefits of PSA Grading','Card & Autograph Dual Grading Service','Card & Autograph Dual Service','Complete Through Dates','Estimated Turnaround Times']),len(lines))
 inds=[i for i in range(start+1,stop) if lines[i] in names];out=[]
 for j,i in enumerate(inds):
  n=lines[i];end=inds[j+1] if j+1<len(inds) else stop;b='\n'.join(lines[i:end]);price=re.search(r'\$\s*([\d,]+(?:\.\d+)?)\s*(\+?)\s*/[Cc]ard',b)
  if not price:continue
  cap=re.search(r'(?:[Dd]eclared [Vv]alue|Max Insured Value)\s*(?:of|:)?\s*\$([\d,]+)',b)
  if not cap:cap=re.search(r'\$([\d,]+)\s+(?:maximum declared value|or higher declared value)',b,re.I)
  minimum=re.search(r'(\d+)\s*(?:-|–)?\s*[Cc]ard\s+[Mm]inimum',b)
  tt=re.search(r'(?:Estimated Turnaround Time:|Estimated Completion Time:)\s*([^\n]+)',b)
  eligibility=[l for l in lines[i:end] if any(x in l.lower() for x in ['minimum','eligible','only (','era ('])]
  out.append(dict(source_id=m['source_id'],observed_date=getdate(m),service_original=n,service=norm[n],fee_usd=float(price[1].replace(',','')),fee_basis='starting_at' if price[2] else 'per_card',max_value_usd=int(cap[1].replace(',','')) if cap and 'or higher' not in b else None,value_floor_usd=int(cap[1].replace(',','')) if cap and 'or higher' in b else None,value_term='Max Insured Value' if 'Max Insured Value' in b else 'Declared Value',membership='Collectors Club' if re.search('Collectors Club|COLLECTORS CLUB',b) else 'not_stated_in_snapshot',min_cards=int(minimum[1]) if minimum else None,eligibility='; '.join(eligibility) or 'not_stated_in_snapshot',estimated_turnaround=tt[1].replace('Get Started','').replace('Get started','').replace('Learn more','').strip() if tt else '',evidence_text=b))
 return out
all=[]
for d in sorted((OUT/'evidence').glob('A*')):
 f=d/'page_text.txt'
 if not f.exists():continue
 m=json.loads((d/'capture.json').read_text());rows=extract(f.read_text(),m);all+=rows
 print(d.name,getdate(m),'; '.join(f"{r['service']}={r['fee_usd']:g}" for r in rows))
(OUT/'reproducibility/archived_observations_staging.json').write_text(json.dumps(all,ensure_ascii=False,indent=2))
