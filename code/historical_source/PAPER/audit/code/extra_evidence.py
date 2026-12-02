from pathlib import Path
import json,hashlib,shutil
import pandas as pd
from urllib.request import urlopen,Request
from pypdf import PdfReader
O=Path('@DESKTOP@/Pokemon_Paper_Preparation_2026-11-15')
S=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
C=Path('@DESKTOP@/Pokemon_Cost_Floor_Analysis_2026-11-14')
W=Path('@WORKSPACE@')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[];copies=[]
for card in sorted((S/'01_cards').iterdir()):
 if not card.is_dir():continue
 cap=json.loads((card/'capture.json').read_text());rows.append(dict(Sample_ID=cap['Sample_ID'],capture_timestamp=cap.get('captured_at'),has_capture_timestamp=bool(cap.get('captured_at')),has_capture_record=True,capture_path=str(card/'capture.json'),raw_file_count=len(list((card/'raw').glob('*.json')))))
 # Local working copies are examined as possible vintages, not assumed to be independent captures.
 for p in (card/'raw').glob('*.json'):
  for folder in ['collection200','replacement_20261114']:
   other=W/'work'/folder/'01_cards'/card.name/'raw'/p.name
   if other.exists():copies.append(dict(Sample_ID=cap['Sample_ID'],active=str(p),other=str(other),identical_bytes=sha(p)==sha(other)))
pd.DataFrame(rows).to_csv(O/'audit/capture_provenance_inventory.csv',index=False)
pd.DataFrame(copies).to_csv(O/'audit/local_copy_vintage_comparison.csv',index=False)
print('Capture records',len(rows),'with timestamps',sum(r['has_capture_timestamp'] for r in rows),'copy comparisons',len(copies),'different',sum(not r['identical_bytes'] for r in copies),flush=True)
f=pd.read_csv(C/'tables/regression_focal_coefficients.csv');p=pd.read_csv(C/'tables/primary_regression_results.csv');r=pd.read_csv(C/'Robustness_Results.csv')
selectors=(f.service.eq('Value Bulk')&f.grade.eq(10)&f.horizon_months.eq(3)&f.benchmark.eq('Strict')&f.variant.eq('base')&f.model.eq('AdjustedState'))
cols=['service','grade','outcome','model','variant','horizon_months','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','months','date_first','date_last','model_id','holm_family']
f[selectors][cols].to_csv(O/'tables/value_bulk_precision_example_unchanged.csv',index=False)
for name in ['primary_evidence_counts.csv','robustness_evidence_counts.csv','model_samples_and_status.csv','service_model_availability.csv','undercoverage_spell_summary.csv','margin_premium_identity_checks.csv','cost_incremental_fit.csv']:
 shutil.copy2(C/'tables'/name,O/'tables'/name)
for name in ['coverage_by_service.png','primary_state_results.png']:shutil.copy2(C/'figures'/name,O/'figures'/name)
# Public author-hosted copy; preserves the published/online-first distinction.
url='https://adamhay.es/wp-content/uploads/2019/02/Hayes-AEL-2018.pdf'
try:
 with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=40) as x:raw=x.read()
 dest=O/'evidence/literature/Hayes_2019_online_first_2018.pdf';dest.write_bytes(raw)
 pdf=PdfReader(dest);(dest.with_suffix('.txt')).write_text('\n\n'.join('PDF PAGE '+str(i+1)+'\n'+p.extract_text() for i,p in enumerate(pdf.pages)))
 print('Hayes PDF',len(pdf.pages),'pages',flush=True)
except Exception as e:print('Hayes download failed',str(e),flush=True)
