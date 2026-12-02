"""Public browser observations transcribed with an independent transfer checksum.
No cookies, request headers, tokens, seller profiles, or account fields retained.
"""
from prepare import *
from io import StringIO

# grade, overlap and exact-match metrics calculated in the browser from only
# the automatically requested page0 ebay_avg responses. Not complete alt history.
TEXT='''JP-001|0|133|133|0|27.27|2026-03-07|2026-07-17|70f293e6|b1b7854d
JP-001|9|153|153|0|65|2026-02-15|2026-07-17|332e9fd7|386d5716
JP-001|10|90|90|0|377.4900000000001|2026-04-19|2026-07-17|63aa87b8|9fa29b78
JP-002|0|87|87|0|18.223333333333333|2026-04-21|2026-07-16|e88497dd|77dc1bab
JP-002|9|93|93|0|79|2026-04-15|2026-07-16|8e82bad5|41a061f5
JP-002|10|152|152|0|430.005|2026-02-15|2026-07-16|5e448ce9|a50ab996
JP-003|0|106|106|0|50.43416666666666|2026-02-28|2026-06-13|20977dea|703099a6
JP-003|9|43|43|0|60|2026-05-02|2026-06-13|21a24de3|a8a5460f
JP-003|10|112|112|4|321.85|2026-02-22|2026-06-13|441118fe|60fedc62
JP-004|0|128|128|0|178.392|2026-02-23|2026-06-30|c9deccd1|c6e59bf0
JP-004|9|77|77|0|275|2026-04-15|2026-06-30|52ea2e69|736ce896
JP-004|10|130|130|0|3407.1666666666665|2026-02-21|2026-06-30|bfdf83f4|ec5409a0
JP-005|0|146|146|0|29.2025|2025-12-09|2026-05-03|2f0a5fd9|8a8c51e0
JP-005|9|59|59|0|50.44|2026-03-06|2026-05-03|558bf864|bb0256fa
JP-005|10|63|63|11|459.06000000000006|2026-03-02|2026-05-03|76423269|c934d3cb
JP-006|0|0|0|0||||0da6063c|741638a5
JP-006|9|0|0|0||||f72058d1|741638a5
JP-006|10|0|0|0||||87a66ab3|741638a5
JP-007|0|106|106|0|25.12|2026-03-29|2026-07-12|c9daddab|28a2887f
JP-007|9|0|0|0||||d9f9c5c8|741638a5
JP-007|10|41|41|0|300.09|2026-06-02|2026-07-12|6976e18c|3a3d40db
JP-008|0|13|13|1|0.5|2026-04-30|2026-05-12|2b384b4e|dccce689
JP-008|9|0|0|0||||4423da14|741638a5
JP-008|10|163|163|0|400|2025-12-01|2026-05-12|e6cf4bff|5ceb5728
JP-033|0|365|306|0|16.909|2025-09-14|2026-09-13|62565397|54af6fb4
JP-033|9|357|306|0|30.961428571428574|2025-09-22|2026-09-13|5ec8aa4e|7f1ebb66
JP-033|10|365|306|0|29.21|2025-09-14|2026-09-13|a086d8e7|b42f5104'''
TARGET_DATES={
'JP-001':('2025-10-20','2026-10-19'),'JP-002':('2025-10-18','2026-10-17'),
'JP-003':('2025-10-16','2026-10-15'),'JP-004':('2025-10-21','2026-10-20'),
'JP-005':('2025-10-18','2026-10-17'),'JP-006':('2025-10-10','2026-10-09'),
'JP-007':('2025-10-01','2026-09-30'),'JP-008':('2025-09-18','2026-09-17'),
'JP-033':('2025-11-12','2026-11-11')}
# sid,target cardID,alt cardID, alt slug, target UTC, alt UTC, page0 sale rows
PAGES=[
['JP-001',53417,498893,'Chansey+ex+Unlimited+Holofoil+36','21:28:10.384','21:28:32.018',90,11],
['JP-002',53404,498894,'Electabuzz+ex+Unlimited+Holofoil+23','21:28:34.913','21:29:18.186',123,12],
['JP-003',53411,498895,'Hitmonchan+ex+Unlimited+Holofoil+30','21:29:21.489','21:29:24.011',118,10],
['JP-004',53407,498896,'Mewtwo+ex+Unlimited+Holofoil+26','21:29:27.073','21:29:37.761',184,12],
['JP-005',53427,498897,'Sneasel+ex+Unlimited+Holofoil+46','21:29:40.987','21:29:43.309',131,6],
['JP-006',53832,498715,'Aerodactyl+ex+Unlimited+Holofoil+55','21:29:45.864','21:30:19.384',27,0],
['JP-007',52614,498803,'Aggron+ex+Unlimited+Holofoil+46','21:30:22.196','21:30:31.042',68,7],
['JP-008',50596,496369,'Shaymin+EX+Unlimited+Holofoil+5','21:30:33.847','21:31:22.761',17,5],
['JP-033',44890,44828,'Charizard+V+001','21:32:50.196','21:34:05.532',247,30]]
if __name__=='__main__':
 m=pd.read_csv(O/'evidence/Target9_Manifest.csv',dtype=str).set_index('Sample_ID')
 rows=[];fp=[]
 for line in TEXT.splitlines():
  sid,g,an,n,e,d,af,al,tf,av=line.split('|');g=int(g);an=int(an);n=int(n);e=int(e);d=float(d) if d else None
  first,last=TARGET_DATES[sid]
  rows.append(dict(Sample_ID=sid,grade=g,target_n=365,alternate_n=an,overlap_n=n,exact_n=e,max_abs_difference=d,target_first=first,target_last=last,alternate_first=af or None,alternate_last=al or None,target_fnv1a32=tf,alternate_fnv1a32=av,full_overlap_identical=bool(n>0 and n==e),scope='Live naturally-loaded page0 response only; not full alternate history'))
  fp.append([sid,g,365,an,n,e,int(d) if d is not None and d.is_integer() else d,first,last,af or None,al or None,tf,av])
 s=json.dumps(fp,ensure_ascii=False,separators=(',',':'));h=2166136261
 for b in s.encode():h=((h^b)*16777619)&0xffffffff
 fingerprint=dict(rows=len(fp),fnv1a32=f'{h:08x}',utf8_bytes=len(s.encode()))
 assert fingerprint==dict(rows=27,fnv1a32='2309c5ba',utf8_bytes=2847),fingerprint
 save(pd.DataFrame(rows),'evidence/Live_Alternate_Price_Comparison.csv')
 (O/'reproducibility/browser_transfer_verification.json').write_text(json.dumps(dict(browser_fingerprint=fingerprint,local_fingerprint=fingerprint,result='MATCH',no_new_raw_history_exported=True),indent=2))
 pages=[]
 for sid,tid,aid,slug,tat,aat,tn,an in PAGES:
  target=m.loc[sid,'PokeDATA_URL'];alt=target.rsplit('/',1)[0]+'/'+slug
  if sid=='JP-033':alt='https://www.pokedata.io/card/VMAX+Starter+Set+2+(Charizard)/Charizard+V+001'
  release='2003-01-31' if sid in IDS[:5] else {'JP-006':'2003-10-24','JP-007':'2003-04-18','JP-008':'2011-10-16'}.get(sid,'')
  for kind,url,cid,at,n in [('target',target,tid,tat,tn),('alternate',alt,aid,aat,an)]:
   pages.append(dict(Sample_ID=sid,kind=kind,url=url,pokedata_card_id=cid,checked_at_UTC='2026-11-17T'+at+'Z',release_date_from_public_provider_metadata=release,page0_sales_rows=n,request_page=0,page_status='NO_RECENT_SALES_NO_CHART' if sid=='JP-006' and kind=='alternate' else 'OBSERVED',PSA_spec_ID_not_exposed=True))
 save(pd.DataFrame(pages),'evidence/Live_Page_Observations.csv')
 certs=[dict(evidence_id='CERT-ORIGINAL',Sample_ID='JP-033',cert_number='59160793',spec_id='3253982',grade=10,year=2020,card_number='001',official_label='2020 POKEMON JAPANESE SWORD & SHIELD CHARIZARD VMAX STARTER SET #001 CHARIZARD V CHRZRD.VMAX STARTER SET',url='https://www.psacard.com/cert/59160793/psa',spec_url='https://www.psacard.com/spec/psa/3253982',checked_at_UTC='2026-11-17T21:33:00.577Z',status='LIVE_PUBLIC_OFFICIAL_CERT_LABEL_AND_SPEC_LINK',scope='One original-source sale certificate matches designated original; not all curve inputs'),
 dict(evidence_id='CERT-SET2',Sample_ID='JP-033',cert_number='61753863',spec_id='4302255',grade=10,year=2020,card_number='001',official_label='2020 POKEMON JAPANESE SWORD & SHIELD CHARIZARD VMAX STARTER SET 2 #001 CHARIZARD V CHRZRD.VMAX STARTER SET 2',url='https://www.psacard.com/cert/61753863/psa',spec_url='https://www.psacard.com/spec/psa/4302255',checked_at_UTC='2026-11-17T21:36:13.468Z',status='LIVE_PUBLIC_OFFICIAL_CERT_LABEL_AND_SPEC_LINK',scope='Set2 certificate tied to the original-page sale by official similar-item sales row'),
 dict(evidence_id='OFFICIAL-SALE-LINK',Sample_ID='JP-033',cert_number='121431379',spec_id='4302255',grade=10,year=2020,card_number='001',official_label='2020 CHARIZARD VMAX STARTER SET 2; public Sales of Similar Items',url='https://www.psacard.com/cert/121431379/psa',spec_url='https://www.psacard.com/spec/psa/4302255',checked_at_UTC='2026-11-17T21:31:22Z',status='LIVE_PUBLIC_OFFICIAL_SALES_ROW',scope='Sale11/05/26 USD44 PSA10 links cert61753863, lot128165021805; exact date/grade/price/listing matches preserved target transaction')]
 save(pd.DataFrame(certs),'evidence/Official_Transaction_Identity_Evidence.csv')
 print(fingerprint)
