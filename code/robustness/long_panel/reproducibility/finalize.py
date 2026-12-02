from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,shutil,zipfile,xml.etree.ElementTree as ET
import numpy as np
import pandas as pd

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir())
OUT=ROOT/'outputs/pokemon_robustness_2026-11-14'
R=pd.read_csv(OUT/'tables/regression_all_coefficients.csv');M=pd.read_csv(OUT/'tables/model_samples.csv')
F=pd.read_csv(OUT/'tables/comparison_all_49_models.csv');P=pd.read_csv(OUT/'tables/model_card_participation.csv')
A=json.loads((OUT/'reproducibility/preparation_audit.json').read_text());V=json.loads((OUT/'reproducibility/verification.json').read_text());J=json.loads((OUT/'reproducibility/model_audit.json').read_text())
assert len(R)==87 and len(M)==49 and len(F)==49 and len(P)==49*200
assert np.isfinite(R[['coefficient','cluster_se','ci95_low','ci95_high','p_value']]).all().all()
assert R.ci95_low.le(R.coefficient).all() and R.ci95_high.ge(R.coefficient).all()
assert R.p_value.between(0,1).all() and F.holm_p_report.between(0,1).all()
assert M[M.variant.eq('weekly_sunday')].cards.eq(200).all()
assert V['all_existing_files_unchanged']
with zipfile.ZipFile(OUT/'추가_강건성_결과.xlsx') as z:
    ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    xml=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    cells={c.attrib['r']:c for c in xml.findall('.//m:sheetData/m:row/m:c',ns)}
    def number(address):return float(cells[address].find('m:v',ns).text)
    for i,row in F.iterrows():
        excel=i+6
        for col,var in [('C','coefficient'),('D','ci95_low'),('E','ci95_high'),('F','p_value'),('G','holm_p_report'),('I','n'),('J','cards')]:
            assert np.isclose(number(col+str(excel)),row[var],rtol=1e-12,atol=1e-15),(excel,var)
        assert number('F'+str(excel))>0,'Small p-value rounded to zero'
for file in ['prepare.py','models.py','verify.py','report.py','workbook.mjs','finalize.py']:
    shutil.copy2(ROOT/'work/robustness_extension'/file,OUT/'reproducibility'/file)
shutil.copy2(ROOT/'outputs/pokemon_empirical_2026-11-14/reproducibility/requirements.txt',OUT/'reproducibility/requirements.txt')
inspection=OUT/'추가_강건성_결과.xlsx.inspect.ndjson'
if inspection.exists():shutil.move(inspection,ROOT/'work/robustness_extension/previews/workbook_inspect.ndjson')
summary={'status':'complete','completed_utc':datetime.now(timezone.utc).isoformat(),'results_directory':str(OUT),'base_cards':200,'existing_models_reproduced':9,'additional_models':40,'total_models':49,'scientific_coefficients':87,'nuisance_trend_coefficients':1592,'weekly_sunday_rows':A['sunday_rows'],'weekly_sunday_cards':200,'weekly_sunday_first_date':A['sunday_first_date'],'weekly_sunday_last_date':A['sunday_last_date'],'original_and_existing_analysis_files_verified_unchanged':V['existing_files_verified_unchanged'],'original_and_existing_analysis_unchanged':True,'price_interpolation_or_creation':False,'POP_before_first_or_after_last_source_event':False,'weekly_future_POP_information':False,'bitcoin_analysis':False,'workbook_export_values_verified':True,'conclusion':'Premium-level association partly maintained; PSA10 stability association fails card-specific trend control; no robust short-horizon supply effect established.'}
(OUT/'ROBUSTNESS_SUMMARY.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
checks=[]
for p in sorted(OUT.rglob('*')):
    if p.is_file() and p.name!='results_sha256.csv':
        h=hashlib.sha256()
        with p.open('rb') as fi:
            for b in iter(lambda:fi.read(1024*1024),b''):h.update(b)
        checks.append({'file':str(p.relative_to(OUT)),'bytes':p.stat().st_size,'sha256':h.hexdigest()})
pd.DataFrame(checks).to_csv(OUT/'reproducibility/results_sha256.csv',index=False,encoding='utf-8-sig')
print(json.dumps(summary,ensure_ascii=False,indent=2))
