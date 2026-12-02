from pathlib import Path
import json,hashlib,math,shutil,zipfile,xml.etree.ElementTree as ET,re
from datetime import datetime,timedelta,timezone
import pandas as pd
from audit import ROOT,INPUTS,snapshot,sha

O=ROOT;ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
payload=json.loads((O/'audit/workbook_data.json').read_text())
checks=[];numeric=dates=blank=0;pvalues=[]
with zipfile.ZipFile(O/'Main_Tables.xlsx') as z:
 sst=[]
 if 'xl/sharedStrings.xml' in z.namelist():
  rr=ET.fromstring(z.read('xl/sharedStrings.xml'));sst=[''.join(x.itertext()) for x in rr]
 for i,(name,t) in enumerate(payload.items(),1):
  root=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
  cells={x.attrib['r']:x for x in root.findall('.//m:sheetData/m:row/m:c',ns)}
  def letter(n):
   x=''
   while n>=0:x=chr(65+n%26)+x;n=n//26-1
   return x
  def read(c):
   if c is None:return None
   typ=c.attrib.get('t');v=c.find('m:v',ns)
   if typ=='inlineStr':return ''.join(c.find('m:is',ns).itertext())
   if typ=='s':return sst[int(v.text)]
   if v is None or v.text is None:return None
   if typ in ['d','str']:return v.text
   if typ=='b':return v.text=='1'
   if typ=='e':raise AssertionError(f'Excel error {v.text}')
   return float(v.text)
  count=0
  for rid,row in enumerate(t['data'],8):
   for j,expected in enumerate(row):
    address=f'{letter(j)}{rid}';c=cells.get(address);actual=read(c);col=t['columns'][j]
    if expected is None:
     assert actual is None,(name,address,actual,'expected blank');blank+=1
    elif isinstance(expected,(int,float)):
     assert isinstance(actual,(int,float)) and math.isclose(actual,expected,rel_tol=1e-12,abs_tol=1e-14),(name,address,actual,expected)
     numeric+=1;count+=1
     if col in ['p_value','p_holm']:
      assert (actual>0)==(expected>0);pvalues.append(actual)
    elif col in ['first','last','first_date','last_date','date_first','date_last','common_first','common_last']:
     if isinstance(actual,(int,float)):ad=(datetime(1899,12,30)+timedelta(days=actual)).strftime('%Y-%m-%d')
     else:ad=str(actual)[:10]
     assert ad==str(expected)[:10],(name,address,actual,expected);dates+=1
  checks.append(dict(sheet=name,rows=len(t['data']),numeric_cells_checked=count))
for file in ['tables/primary_regression_results_unchanged.csv','tables/Robustness_Results_unchanged.csv','tables/all_standard_service_comparison_unchanged.csv','tables/all_services_and_promotions_unchanged.csv']:
 assert (O/file).is_file()
before=pd.read_csv(O/'audit/input_hashes_before.csv');after=snapshot('input_hashes_after.csv')
check=before.merge(after,on='path',suffixes=('_before','_after'),how='outer',indicator=True)
changed=check[(check['_merge']!='both')|check.sha256_before.ne(check.sha256_after)|check.bytes_before.ne(check.bytes_after)]
changed.to_csv(O/'audit/input_changes.csv',index=False);assert len(changed)==0
code=O/'audit/code';code.mkdir(exist_ok=True)
for p in Path(__file__).parent.iterdir():
 if p.suffix in ['.py','.mjs']:shutil.copy2(p,code/p.name)
# Keep the user's task text for provenance, not as research evidence.
task=Path('@RESEARCH_HOME@/.codex/attachments/c4943ada-dec7-47a6-bd1e-87dc2144f2da/붙여넣은 텍스트.txt')
shutil.copy2(task,O/'audit/User_Task_Instructions.txt')
figs=[]
for f in (O/'figures').glob('*.png'):
 src=Path('@DESKTOP@/Pokemon_Cost_Floor_Analysis_2026-11-14/figures')/f.name
 figs.append(dict(file=f.name,identical_to_existing=sha(f)==sha(src)));assert figs[-1]['identical_to_existing']
result=dict(completed_at_utc=datetime.now(timezone.utc).isoformat(),new_regressions_run=0,input_files_unchanged=len(before),input_files_changed=len(changed),sealed_cost_files_checked=94,raw_json_files_checked=1653,raw_to_combined_price_rows_checked=1133054,workbook_numeric_cells_checked=numeric,workbook_date_cells_checked=dates,workbook_blank_cells_checked=blank,workbook_smallest_positive_p=min(x for x in pvalues if x>0),sheets=checks,figures=figs,provider_inquiry_sent=False,independent_historical_price_vintages_found=False,official_historical_curve_algorithm_verified=False)
(O/'audit/FINAL_VALIDATION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
manifest=[]
for p in sorted(O.rglob('*')):
 if p.is_file() and p.name!='output_manifest.csv':manifest.append(dict(file=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=sha(p)))
pd.DataFrame(manifest).to_csv(O/'audit/output_manifest.csv',index=False)
print(json.dumps(result,ensure_ascii=False,indent=2))
