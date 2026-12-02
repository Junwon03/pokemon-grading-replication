from pathlib import Path
import json,shutil
import pandas as pd
from prepare import O,sha

required=['Matched_Cards.csv','Unmatched_Cards.csv','POP_Source_Comparison.csv','Matched_Price_POP_Panel.csv','Replication_Results.xlsx','Robustness_Comparison.md','External_POP_Validation_Report.md']
assert all((O/p).is_file() and (O/p).stat().st_size>0 for p in required)
v=json.loads((O/'reproducibility/FINAL_VALIDATION.json').read_text())
v['model_package_versions']=json.loads((O/'reproducibility/model_package_versions.json').read_text())
v['required_outputs_present']=required
(O/'reproducibility/FINAL_VALIDATION.json').write_text(json.dumps(v,ensure_ascii=False,indent=2))
shutil.copy2(__file__,O/'reproducibility/code/finish.py')
rows=[dict(file=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(O.rglob('*')) if p.is_file() and p.name!='output_manifest.csv']
pd.DataFrame(rows).to_csv(O/'reproducibility/output_manifest.csv',index=False)
print('Complete:',len(required),'required outputs;',len(rows),'files in output manifest')
