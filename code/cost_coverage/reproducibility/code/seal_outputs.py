from common import *
import shutil
frozen()
required=['Analysis_Protocol.md','PSA_Service_Cost_Panel.csv','Price_Cost_Coverage.csv','Cost_Coverage_Summary.xlsx','Regression_Results.xlsx','Robustness_Results.csv','Data_Coverage.csv','Pokemon_Cost_Analysis_Report.md']
for name in required:assert (OUT/name).stat().st_size>0,name
v=json.loads((OUT/'reproducibility/workbook_cell_validation.json').read_text());assert len(v)==13 and all(q['no_error_cells'] for q in v)
precision=json.loads((OUT/'reproducibility/workbook_precision_validation.json').read_text());assert precision['positive_pvalues_rounded_to_zero']==0
assert json.loads((OUT/'reproducibility/final_preservation_validation.json').read_text())['all_byte_identical']
for f in Path(__file__).parent.glob('*'):
 if f.suffix in ['.py','.mjs']:shutil.copy2(f,OUT/'reproducibility/code'/f.name)
for f in (Path(__file__).parent/'previews').glob('*.png'):shutil.copy2(f,OUT/'reproducibility/previews'/f.name)
dump('completion_status.json',dict(status='complete',completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),required_files=required,original_files_unchanged=4220,workbook_sheets_verified=13,all_focal_regression_values_precision_preserved=True,known_limits=['Strict estimates mainly 2025–2026; earlier continuous fees not verified','Conditional service eligibility; actual grading costs not estimated','26 focal two-way cluster variances negative: inference left missing','No consistent cost-floor or subsequent POP slowdown evidence; some sensitivity-specific patterns'],bitcoin_or_collectholo_analysis_performed=False))
files=[]
for p in sorted(OUT.rglob('*')):
 if p.is_file() and p.name!='output_file_manifest.csv':files.append(dict(file=str(p.relative_to(OUT)),bytes=p.stat().st_size,sha256=digest(p)))
save(pd.DataFrame(files),'output_file_manifest.csv','reproducibility')
print('Completed outputs sealed:',len(files),'files;',sum(q['bytes'] for q in files),'bytes',flush=True)
