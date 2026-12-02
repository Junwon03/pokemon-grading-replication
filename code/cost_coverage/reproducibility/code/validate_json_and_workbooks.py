from common import *
import zipfile,xml.etree.ElementTree as ET,re,math
frozen()
monthly=read(OUT/'data/monthly_actual_price_pop.csv',parse_dates=['date'])
chosen=['EN-001','JP-001','EN-050','JP-050','EN-059','JP-059','EN-089','JP-089','EN-100','JP-100']
comparisons=0;pages=0;date_cache={}
for sid in chosen:
 folders=list((SRC/'01_cards').glob('*_'+sid));assert len(folders)==1,sid
 lookup={}
 for f in folders[0].glob('raw/price_page_*.json'):
  j=json.loads(f.read_text());pages+=1
  for q in j.get('ebay_avg',[]):
   g=float(q['psa_grade'])
   if g not in [0.,9.,10.]:continue
   if q['date_sold'] not in date_cache:date_cache[q['date_sold']]=pd.to_datetime(q['date_sold'],utc=True).tz_localize(None)
   date=date_cache[q['date_sold']];key=(date,g);val=q['sold_price']
   if key in lookup:assert lookup[key]==val,(sid,key)
   lookup[key]=val
 for q in monthly[monthly.Sample_ID.eq(sid)].itertuples():
  for grade,col in [(0.,'raw_price'),(9.,'psa_9_price'),(10.,'psa_10_price')]:
   val=getattr(q,col)
   if pd.isna(val):continue
   assert (q.date,grade) in lookup,(sid,q.date,grade)
   assert np.isclose(val,lookup[(q.date,grade)],rtol=1e-12,atol=1e-10),(sid,q.date,grade)
   comparisons+=1
dump('raw_json_price_validation.json',dict(cards=chosen,source_pages=pages,actual_monthly_price_values_compared=comparisons,all_equal=True))
pack=json.loads((OUT/'reproducibility/workbook_data.json').read_text())
ns={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
aud=[]
def colnum(s):
 n=0
 for c in s:n=n*26+ord(c)-64
 return n-1
for kind,file in [('cost','Cost_Coverage_Summary.xlsx'),('regression','Regression_Results.xlsx')]:
 with zipfile.ZipFile(OUT/file) as z:
  ss=[]
  if 'xl/sharedStrings.xml' in z.namelist():
   for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('x:si',ns):ss.append(''.join(si.itertext()))
  rels={q.attrib['Id']:q.attrib['Target'] for q in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
  book=ET.fromstring(z.read('xl/workbook.xml'));sheets=book.find('x:sheets',ns)
  assert len(sheets)==len(pack[kind])
  for sh in sheets:
   name=sh.attrib['name'];p=pack[kind][name];target=rels[sh.attrib['{'+ns['r']+'}id']]
   path=target.lstrip('/') if target.startswith('/') else 'xl/'+target
   root=ET.fromstring(z.read(path));cells={}
   for c in root.findall('.//x:sheetData/x:row/x:c',ns):
    assert c.attrib.get('t')!='e',(file,name,c.attrib)
    ref=c.attrib['r'];match=re.fullmatch(r'([A-Z]+)(\d+)',ref);ri=int(match[2])-6;ci=colnum(match[1])
    if ri<0:continue
    v=c.find('x:v',ns);value=None if v is None else v.text
    if c.attrib.get('t')=='s':value=ss[int(value)] if value is not None else None
    elif c.attrib.get('t')=='inlineStr':value=''.join(c.find('x:is',ns).itertext())
    elif c.attrib.get('t') in ['str','d']:pass
    elif value is not None:value=float(value)
    cells[(ri,ci)]=value
   numeric=dates=identifiers=0
   for i,row in enumerate(p['data']):
    for j,expect in enumerate(row):
     got=cells.get((i,j));key=p['columns'][j]
     if expect is None:assert got in [None,''],(file,name,i,key,got);continue
     if isinstance(expect,(int,float)) and not isinstance(expect,bool):
      assert isinstance(got,(int,float)) and math.isclose(got,expect,rel_tol=1e-12,abs_tol=1e-300),(file,name,i,key,expect,got);numeric+=1
     elif key in ['first_date','last_date','date_first','date_last'] and re.match(r'^\d{4}-\d{2}-\d{2}',str(expect)):
      days=(datetime.date.fromisoformat(str(expect)[:10])-datetime.date(1899,12,30)).days
      if isinstance(got,str):assert datetime.datetime.fromisoformat(got).date().isoformat()==str(expect)[:10],(file,name,key,expect,got)
      else:assert got==days,(file,name,key,expect,got)
      dates+=1
     elif key in ['service','model_id','dollar_model_id','margin_model_id','grade','benchmark','term']:
      assert str(got)==str(expect),(file,name,i,key,expect,got);identifiers+=1
   aud.append(dict(file=file,sheet=name,data_rows=len(p['data']),columns=len(p['columns']),numeric_values_verified=numeric,date_cells_verified=dates,identifier_values_verified=identifiers,no_error_cells=True))
   print('Validated worksheet:',name,len(p['data']),'rows',flush=True)
dump('workbook_cell_validation.json',aud)
# Verify that export packing itself has not rounded rare p-values to zero.
focal=read(OUT/'tables/regression_focal_coefficients.csv')
for sheet,families in [('주결과',['primary']),('보조모형',['secondary','identity_replication_not_independent_test']),('강건성',['robustness'])]:
 payload=pack['regression'][sheet];df=pd.DataFrame(payload['data'],columns=payload['columns'])
 expected=focal[focal.holm_family.isin(families)].set_index(['model_id','term'])
 actual=df.set_index(['model_id','term'])
 for col in ['coefficient','ci95_low','ci95_high','p_value','p_holm','cluster_se']:
  a=actual[col].reindex(expected.index).to_numpy(float);b=expected[col].to_numpy(float)
  assert np.allclose(a,b,rtol=1e-13,atol=1e-300,equal_nan=True),(sheet,col)
dump('workbook_precision_validation.json',dict(all_focal_numeric_values_match_original_regression_tables=True,positive_pvalues_rounded_to_zero=0,scientific_notation_used=True))
print('Raw JSON price comparisons:',comparisons,'Workbook sheets verified:',len(aud),flush=True)
