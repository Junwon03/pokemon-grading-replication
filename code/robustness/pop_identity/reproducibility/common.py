from pathlib import Path
import os,sys,json,hashlib,datetime,shutil
W=Path('@WORKSPACE@')
R=Path('@RESEARCH@')
O=Path('@DESKTOP@/POP_Identity_Sensitivity_2026-11-18')
E=R/'CollectHolo_External_POP_Validation_2026-11-15'
B=W/'outputs/pokemon_empirical_2026-11-14'
T=W/'outputs/pokemon_robustness_2026-11-14'
C=R/'Pokemon_Cost_Floor_Analysis_2026-11-14'
A=Path('@DESKTOP@/CollectHolo_PokeDATA_Identity_POP_Audit_2026-11-17')
HOLD={f'JP-{i:03d}' for i in range(1,9)}|{'JP-033'}
# Match the environment of the original estimations; bundled runtime lacks
# scipy/statsmodels/linearmodels, so reuse the existing pinned research deps.
sys.path.insert(0,str(W/'work/analysis_deps'))
import numpy as np
import pandas as pd
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for z in iter(lambda:f.read(4*1024*1024),b''):h.update(z)
 return h.hexdigest()
def save(d,name):d.to_csv(O/name,index=False,encoding='utf-8-sig')
def dump(d,name):(O/name).write_text(json.dumps(d,ensure_ascii=False,indent=2,default=lambda x:x.item() if hasattr(x,'item') else str(x)),encoding='utf-8')
def snapshot():
 roots=[R,B,T,A]
 files={p for r in roots for p in r.rglob('*') if p.is_file()}
 files.update(p for r in [W/'work/collectholo_validation',W/'work/robustness_extension',W/'work/cost_floor'] for p in r.glob('*.py'))
 files.add(W/'work/run_empirical_models.py')
 return pd.DataFrame([dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(files)])
def log(s):
 v=f'{datetime.datetime.now(datetime.timezone.utc).isoformat()} {s}'
 print(v,flush=True)
 with (O/'reproducibility/progress.log').open('a') as f:f.write(v+'\n')
