from pathlib import Path
from datetime import datetime,timedelta,timezone
import zipfile,xml.etree.ElementTree as ET,json,math,hashlib,shutil,platform
import pandas as pd
from prepare import O,sha,dump,save

ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
data=json.loads((O/'reproducibility/workbook_data.json').read_text());numbers=dates=blanks=ids=0
with zipfile.ZipFile(O/'Replication_Results.xlsx') as z:
 strings=[]
 if 'xl/sharedStrings.xml' in z.namelist():strings=[''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml'))]
 for i,(name,t) in enumerate(data.items(),1):
  cells={c.attrib['r']:c for c in ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('.//m:sheetData/m:row/m:c',ns)}
  def col(n):
   s=''
   while n>=0:s=chr(65+n%26)+s;n=n//26-1
   return s
  def val(c):
   if c is None:return None
   v=c.find('m:v',ns);typ=c.attrib.get('t')
   if typ=='inlineStr':return ''.join(c.find('m:is',ns).itertext())
   if v is None or v.text is None:return None
   if typ=='s':return strings[int(v.text)]
   if typ in ['str','d']:return v.text
   if typ=='e':raise AssertionError(('Excel error',v.text))
   return float(v.text)
  for rownum,row in enumerate(t['data'],8):
   for j,x in enumerate(row):
    addr=f'{col(j)}{rownum}';actual=val(cells.get(addr));field=t['columns'][j]
    if x is None:assert actual is None,(name,addr,actual);blanks+=1
    elif isinstance(x,(int,float)):
     assert isinstance(actual,(int,float)) and math.isclose(x,actual,rel_tol=1e-12,abs_tol=1e-14),(name,addr,x,actual)
     if field.startswith('p_'):assert (x>0)==(actual>0)
     numbers+=1
    elif field in ['first','last','date_first','date_last','ch_first','ch_last']:
     ad=(datetime(1899,12,30)+timedelta(days=actual)).strftime('%Y-%m-%d') if isinstance(actual,(int,float)) else str(actual)[:10]
     assert ad==str(x)[:10],(name,addr,x,actual);dates+=1
    elif field in ['Sample_ID','PSA_Spec_ID','Card_Number','ch_number']:
     assert isinstance(actual,str) and actual==x,(name,addr,x,actual);ids+=1
v=json.loads((O/'reproducibility/VALIDATION.json').read_text());v.update(workbook_numeric_cells_checked=numbers,workbook_date_cells_checked=dates,workbook_blank_cells_checked=blanks,workbook_identifier_cells_checked=ids,workbook_sheets=len(data),verified_at_utc=datetime.now(timezone.utc).isoformat(),provider_contact_sent=False)
dump(v,'FINAL_VALIDATION.json')
code=O/'reproducibility/code';code.mkdir(exist_ok=True)
for f in Path(__file__).parent.iterdir():
 if f.suffix in ['.py','.mjs','.md']:shutil.copy2(f,code/f.name)
# Confirm all input content hashes still match after rendering and reporting, without altering inputs.
before=pd.read_csv(O/'reproducibility/input_hashes_before.csv');changed=[]
for r in before.to_dict('records'):
 p=Path(r['path'])
 if not p.exists() or sha(p)!=r['sha256']:changed.append(r['path'])
assert not changed,changed
dump(dict(python=platform.python_version(),platform=platform.platform(),numpy=__import__('numpy').__version__,pandas=pd.__version__),'software_environment.json')
manifest=[]
for p in sorted(O.rglob('*')):
 if p.is_file() and p.name!='output_manifest.csv':manifest.append(dict(file=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=sha(p)))
save(pd.DataFrame(manifest),'output_manifest.csv','reproducibility')
print(json.dumps(v,ensure_ascii=False,indent=2));print('Files sealed',len(manifest))
