from pathlib import Path
import json,csv,hashlib,datetime,re
import pandas as pd
W=Path('@WORKSPACE@')
R=Path('@RESEARCH@')
S=R/'PokeDATA_200_History_2026-11-13'
O=Path('@DESKTOP@/PokeDATA_Price_Identity_Audit_2026-11-18')
IDS=[f'JP-{i:03d}' for i in range(1,9)]+['JP-033']
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for z in iter(lambda:f.read(4*1024*1024),b''):h.update(z)
 return h.hexdigest()
def save(d,n):d.to_csv(O/n,index=False,encoding='utf-8-sig')
def snapshot():
 roots=[R,W/'outputs',Path('@DESKTOP@/CollectHolo_PokeDATA_Identity_POP_Audit_2026-11-17'),Path('@DESKTOP@/POP_Identity_Sensitivity_2026-11-18')]
 return pd.DataFrame([dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted({f for r in roots for f in r.rglob('*') if f.is_file()})])
if __name__=='__main__':
 if O.exists():raise RuntimeError('Existing output folder; inspect before writing')
 for d in ['evidence','reproducibility']:(O/d).mkdir(parents=True,exist_ok=True)
 save(snapshot(),'reproducibility/input_hashes_before.csv')
 m=pd.read_csv(S/'00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv',dtype=str);m=m[m.Sample_ID.isin(IDS)];assert len(m)==9
 official=pd.read_csv('@DESKTOP@/CollectHolo_PokeDATA_Identity_POP_Audit_2026-11-17/Official_and_Provider_Evidence.csv',dtype={'spec_id_shown':str})
 labels=official[official.kind.eq('O')].drop_duplicates('spec_id_shown').set_index('spec_id_shown')
 m['official_label_prior_audit']=m.PSA_Spec_ID.map(labels.official_label)
 m['official_cert_prior_audit']=m.PSA_Spec_ID.map(labels.url)
 m['release_year_from_official_label']=m.official_label_prior_audit.str.extract(r'^(\d{4})')[0]
 m['designated_edition']=m.Sample_ID.map(lambda x:'2020 Charizard VMAX Starter Set original; NOT Set2/2022 deck' if x=='JP-033' else 'Japanese 1st Edition')
 save(m,'evidence/Target9_Manifest.csv')
 prices=[];sales=[];records=[]
 for row in m.to_dict('records'):
  sid=row['Sample_ID'];folder=next((S/'01_cards').glob('*_'+sid));seen=set()
  for p in sorted((folder/'raw').glob('price_page_*.json')):
   j=json.loads(p.read_text());records.append(dict(Sample_ID=sid,path=str(p),sha256=sha(p),top_keys=','.join(j),array_sizes=json.dumps({k:len(v) for k,v in j.items() if isinstance(v,list)})))
   for v in j.get('ebay_avg',[]):
    if float(v['psa_grade']) not in [0,9,10]:continue
    prices.append(dict(Sample_ID=sid,grade=float(v['psa_grade']),date=v['date_sold'],price=v['sold_price'],source_file=str(p)))
   for k,vv in j.items():
    if not isinstance(vv,list) or k=='ebay_avg':continue
    for v in vv:
     if not isinstance(v,dict) or 'title' not in v:continue
     key=(k,v.get('id'),v.get('ebay_item_id'),v.get('date_sold'))
     if key in seen:continue
     seen.add(key);title=str(v.get('title') or '')
     sr=dict(Sample_ID=sid,array=k,source_file=str(p),record_id=v.get('id'),card_id=v.get('card_id'),grade=v.get('psa_grade'),date_sold=v.get('date_sold'),sold_price=v.get('sold_price'),title=title,listing_id=v.get('ebay_item_id'),listing_url='https://www.ebay.com/itm/'+str(v['ebay_item_id']) if v.get('ebay_item_id') else '',cert_number_candidates=';'.join(re.findall(r'(?<!\d)\d{8,9}(?!\d)',title)),explicit_unlimited_title=bool(re.search(r'unlimited|unlim\b',title,re.I)),explicit_first_title=bool(re.search(r'1st|first.edition',title,re.I)),other_charizard_title=bool(sid=='JP-033' and re.search(r'starter\s*set\s*2|sc2|s[cC]2|rayquaza|001/030|radiant|001/038',title,re.I)))
     sales.append(sr)
 p=pd.DataFrame(prices);p['timestamp']=pd.to_datetime(p.date,utc=True);assert not p.duplicated(['Sample_ID','grade','timestamp']).any()
 save(p,'evidence/Original_Target9_Price_Observations.csv')
 ss=pd.DataFrame(sales);save(ss,'evidence/Original_Target9_Sales_Whitelist.csv');save(pd.DataFrame(records),'evidence/Original_JSON_Index.csv')
 cov=[]
 for (sid,g),z in p.groupby(['Sample_ID','grade']):
  cov.append(dict(Sample_ID=sid,series={0.:'Raw',9.:'PSA9',10.:'PSA10'}[g],n=len(z),first=z.timestamp.min(),last=z.timestamp.max(),unique_prices=z.price.nunique(),minimum=z.price.min(),maximum=z.price.max()))
 save(pd.DataFrame(cov),'evidence/Original_Price_Coverage.csv')
 cand=ss[ss.cert_number_candidates.ne('')|ss.explicit_unlimited_title|ss.other_charizard_title].copy();save(cand,'evidence/Transaction_Review_Candidates.csv')
 print(pd.DataFrame(cov).to_string(index=False))
 for sid,z in ss.groupby('Sample_ID'):
  print(sid,'sales',len(z),'1st',int(z.explicit_first_title.sum()),'Unlimited',int(z.explicit_unlimited_title.sum()),'otherCharizard',int(z.other_charizard_title.sum()))
  cc=z[z.cert_number_candidates.ne('')];print(cc[['date_sold','grade','title','cert_number_candidates']].head(5).to_string(index=False))
