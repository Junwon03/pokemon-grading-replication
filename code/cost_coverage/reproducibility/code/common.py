from pathlib import Path
import sys,json,hashlib,datetime,os
ROOT=Path(__file__).resolve().parents[2]
if not (ROOT/'work/analysis_deps').is_dir():ROOT=Path('@WORKSPACE@')
ROOT=Path(os.environ.get('POKEMON_COST_PROJECT_ROOT',str(ROOT)))
sys.path.insert(0,str(ROOT/'work/analysis_deps'))
import numpy as np
import pandas as pd
OUT=Path(os.environ.get('POKEMON_COST_OUTPUT_DIR','@DESKTOP@/Pokemon_Cost_Floor_Analysis_2026-11-14'))
SRC=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
FEES=Path('@DESKTOP@/PSA_Historical_Grading_Fees_2022_2026')
BASE=ROOT/'outputs/pokemon_empirical_2026-11-14'
ROBUST=ROOT/'outputs/pokemon_robustness_2026-11-14'
for sub in ['data','tables','figures','reproducibility']:(OUT/sub).mkdir(parents=True,exist_ok=True)
def save(d,name,sub='tables'):
 p=OUT/(sub if sub else '')/name
 d.to_csv(p,index=False,encoding='utf-8-sig');return p
def read(p,**kw):return pd.read_csv(p,low_memory=False,**kw)
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def dump(name,obj):
 (OUT/'reproducibility'/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str))
def frozen():
 m=json.loads((OUT/'reproducibility/protocol_freeze.json').read_text())
 assert digest(OUT/'Analysis_Protocol.md')==m['sha256'],'Protocol changed after freezing'
 return m

