from pathlib import Path
import json,csv,hashlib,zipfile,xml.etree.ElementTree as ET,collections,shutil
from capture import OUT
D=json.loads((OUT/'reproducibility/workbook_data.json').read_text());rows=D['rows'];checks=[]
def check(name,condition):
 checks.append({'check':name,'passed':bool(condition)})
 if not condition:raise AssertionError(name)
def find(sid,service,kind='archived_price_observation'):
 return next(r for r in rows if r['source_id']==sid and r['service']==service and r['record_type']==kind)
check('2022 Regular price and DV',find('A001','Regular')['fee_usd']==100 and find('A001','Regular')['max_value_usd']==1499)
check('2022 Bulk plain-space minimum captured',find('A010','Bulk')['min_cards']==25)
check('2023 Value Bulk price, cap, minimum',all(find('A011','Value Bulk')[k]==v for k,v in {'fee_usd':19,'max_value_usd':499,'min_cards':20}.items()))
check('2024 TCG ordinary rate and cap',find('A030','TCG Bulk')['fee_usd']==14.99 and find('A030','TCG Bulk')['max_value_usd']==200)
check('2026 merged bulk snapshot and minimum',all(find('A044','Value Bulk')[k]==v for k,v in {'fee_usd':24.99,'max_value_usd':500,'min_cards':20}.items()))
pokemon=next(r for r in rows if r['source_id']=='B021' and r['service_original']=='Pokémon Special EXTENDED')
check('Pokemon July special actual conditions',all(pokemon[k]==v for k,v in {'fee_usd':13.99,'max_value_usd':200,'min_cards':15,'effective_end_date':'2024-07-15'}.items()))
pokemon2=next(r for r in rows if r['source_id']=='B025' and r['service_original']=='Pokémon Grading Special')
check('Pokemon November special different minimum',pokemon2['min_cards']==20 and pokemon2['max_value_usd']==200)
check('Same-name special contradictory caps preserved',find('B012','Super Express','archived_promotion_observation')['max_value_usd']==2499 and find('B013','Super Express','archived_promotion_observation')['max_value_usd']==4999)
check('April fee date not TAT date',next(r for r in rows if r['source_id']=='F001')['effective_start_date']=='2025-04-08')
check('September fee implementation explicit',all(r['effective_start_date']=='2025-09-25' and not r['announcement_date'] for r in rows if r['source_id']=='E001'))
check('October reopening not announcement date',next(r for r in rows if r['source_id']=='S005' and r['service']=='Value')['effective_start_date']=='2026-10-29')
check('Paused tiers never expose available fee',all(r['fee_usd'] is None for r in rows if r['availability']=='paused_new_submissions'))
check('Observations never manufacture effective starts',all(not r['effective_start_date'] for r in rows if r['record_type'] in ['archived_price_observation','archived_promotion_observation','secondary_price_observation']))
check('No fee observation after research cutoff',all(not r['observed_date'] or r['observed_date']<='2026-10-31' for r in rows))
check('Current pricing page not backdated',not any(r['source_id']=='S002' for r in rows))
check('Record IDs unique',len({r['record_id'] for r in rows})==len(rows))
check('All explicit end dates ordered',all(not r['effective_start_date'] or not r['effective_end_date'] or r['effective_start_date']<=r['effective_end_date'] for r in rows))
check('Nine dates and 25 service fee events',D['stats']['exact_fee_change_dates']==9 and D['stats']['exact_fee_change_tier_events']==25)
check('Cross-check has no mismatches',D['stats']['crosscheck_matches']==162 and D['stats']['crosscheck_mismatches']==0)
hashes=0
for s in D['sources']:
 if s['sha256']:
  f=OUT/s['local_evidence'];check('Original SHA256 '+s['source_id'],hashlib.sha256(f.read_bytes()).hexdigest()==s['sha256']);hashes+=1

# Inspect exported OOXML without authoring or modifying it.
ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(OUT/'PSA_Historical_Fees.xlsx') as z:
 wb=ET.fromstring(z.read('xl/workbook.xml'));names=[x.attrib['name'] for x in wb.findall('s:sheets/s:sheet',ns)]
 check('Export contains exactly four intended sheets',names==['서비스비교','수수료이력','요금변경','출처'])
 expected=[19,len(rows),len(D['changes']),len(D['sources'])]
 for i,n in enumerate(expected,1):
  t=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
  data_rows=[r for r in t.findall('s:sheetData/s:row',ns) if int(r.attrib['r'])>=6]
  check(f'Export preserves all data rows sheet {i}',len(data_rows)==n)
  check(f'No exported error cells sheet {i}',not any(c.attrib.get('t')=='e' for c in t.findall('.//s:c',ns)))
 # Compared Bulk minimum is linked, numeric 25; missing Economy minimum stays blank.
 t=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
 cells={c.attrib['r']:c for c in t.findall('.//s:c',ns)}
 check('Bulk minimum formula cached at 25',cells['I6'].find('s:f',ns) is not None and float(cells['I6'].find('s:v',ns).text)==25)
 check('Unknown Economy minimum not zero',cells['I7'].attrib.get('t') in ['str','inlineStr'] or cells['I7'].find('s:v',ns) is None or cells['I7'].find('s:v',ns).text in [None,''])

result={'all_passed':True,'checks':len(checks),'original_hashes_verified':hashes,'data_records':len(rows),'xlsx_sheets':names,'details':checks,'limitations':['No native Microsoft Excel application recalculation was performed; artifact-tool recalculation and exported cached cells were checked.','Historical date continuity and unobserved campaigns remain unverified as documented.']}
(OUT/'reproducibility/validation_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
for f in Path(__file__).parent.glob('*.py'):shutil.copy2(f,OUT/'reproducibility'/f.name)
inspect=OUT/'PSA_Historical_Fees.xlsx.inspect.ndjson'
if inspect.exists():shutil.move(str(inspect),str(OUT/'reproducibility/Workbook_Inspection.ndjson'))
manifest=[]
for f in sorted(OUT.rglob('*')):
 if f.is_file() and f.name!='file_manifest_sha256.csv':manifest.append({'relative_path':str(f.relative_to(OUT)),'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
with (OUT/'reproducibility/file_manifest_sha256.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['relative_path','bytes','sha256']);w.writeheader();w.writerows(manifest)
print(json.dumps({k:v for k,v in result.items() if k!='details'},ensure_ascii=False,indent=2))
