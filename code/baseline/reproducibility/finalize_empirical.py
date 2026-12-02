from pathlib import Path
from datetime import datetime, timezone
import json, hashlib, shutil, zipfile, xml.etree.ElementTree as ET
import pandas as pd

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir());OUT=ROOT/'outputs/pokemon_empirical_2026-11-14'
R=pd.read_csv(OUT/'tables/regression_coefficients.csv');M=pd.read_csv(OUT/'tables/model_fit_and_sample.csv')
P=pd.read_csv(OUT/'tables/model_card_participation.csv');C=pd.read_csv(OUT/'tables/card_coverage_and_usable_counts.csv')
assert len(M)==72 and len(R)==138 and len(P)==72*200
assert set(M[M.variant.eq('main')&~M.model.str.startswith('D')].cards)=={200}
assert set(M[M.variant.eq('main')&M.model.str.startswith('D')].cards)=={195}
assert len(C)==200 and C.Sample_ID.nunique()==200
assert not R.cluster_se.isna().any()
with zipfile.ZipFile(OUT/'분석결과.xlsx') as z:
    ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    e=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    cells={c.attrib['r']:c for c in e.findall('.//m:sheetData/m:row/m:c',ns)}
    for a in ['C11','C12','C13']:
        assert float(cells[a].find('m:v',ns).text)>0,a
    assert abs(float(cells['B11'].find('m:v',ns).text)-R[(R.variant=='main')&(R.model=='L9')].coefficient.iloc[0])<1e-12
    assert float(cells['B5'].find('m:v',ns).text)==200
    assert float(cells['B7'].find('m:v',ns).text)==72846
f=OUT/'포켓몬_200장_실증분석_보고서.md'
text=f.read_text()
if '![주요 POP 회귀계수]' not in text:
    text=text.replace('## 5. 일반·프로모 및 강건성',f'![주요 POP 회귀계수]({OUT}/figures/main_population_coefficients.png)\n\n## 5. 일반·프로모 및 강건성')
f.write_text(text)
for name in ['prepare_empirical.py','run_empirical_models.py','verify_empirical.py','build_empirical_report.py','build_empirical_workbook.mjs','finalize_empirical.py']:
    shutil.copy2(ROOT/'work'/name,OUT/'reproducibility'/name)
inspect=OUT/'분석결과.xlsx.inspect.ndjson'
if inspect.exists():shutil.move(inspect,ROOT/'work/empirical_previews/workbook_inspect.ndjson')
A=json.loads((OUT/'reproducibility/audit.json').read_text());V=json.loads((OUT/'reproducibility/verification.json').read_text())
summary={'status':'complete','completed_utc':datetime.now(timezone.utc).isoformat(),'source_directory':'@DESKTOP@/PokeDATA_200_History_2026-11-13','results_directory':str(OUT),'base_cards':200,'general_cards':170,'promo_cards':30,'unique_psa_spec_ids':200,'exact_utc_date_price_pop_rows':A['panel_rows'],'six_complete_rows':A['all_six_rows'],'all_200_same_day_complete_dates':0,'model_count':len(M),'coefficient_count':len(R),'main_coefficient_family':15,'main_level_and_volatility_cards':200,'main_daily_change_cards':195,'daily_change_unavailable_ids':C.loc[C.d_prem10_usable_n.eq(0),'Sample_ID'].tolist(),'raw_json_files_unchanged_verified':V['raw_json_hashes_verified_files'],'source_csvs_unchanged':True,'date_interpolation':False,'new_population_carry_forward_in_analysis':False,'bitcoin_analysis':False,'volume_or_individual_transaction_analysis':False,'workbook_export_cache_verified':True}
(OUT/'ANALYSIS_SUMMARY.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
checks=[]
for p in sorted(OUT.rglob('*')):
    if p.is_file() and p.name!='results_sha256.csv':checks.append({'file':str(p.relative_to(OUT)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
pd.DataFrame(checks).to_csv(OUT/'reproducibility/results_sha256.csv',index=False,encoding='utf-8-sig')
print(json.dumps(summary,ensure_ascii=False,indent=2))
