from common import *
import importlib.metadata as im
if __name__=='__main__':
 if O.exists():raise RuntimeError('New output folder already exists; inspect checkpoint before continuing')
 for sub in ['reproducibility','tables','data']:(O/sub).mkdir(parents=True,exist_ok=True)
 p=Path(__file__).with_name('PROTOCOL.md');shutil.copy2(p,O/'reproducibility/PROTOCOL.md')
 dump(dict(frozen_at_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=sha(p),external_preregistration=False),'reproducibility/protocol_freeze.json')
 save(snapshot(),'reproducibility/input_hashes_before.csv')
 manifest=pd.read_csv(R/'PokeDATA_200_History_2026-11-13/00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv',dtype=str)
 ext=pd.read_csv(E/'Matched_Cards.csv',dtype=str)
 assert len(manifest)==200 and len(ext)==182 and HOLD<=set(ext.Sample_ID)
 for d,n in [(manifest,'Long_200'),(ext,'External_182')]:
  s=d.copy();s['held_for_POP_identity_sensitivity']=s.Sample_ID.isin(HOLD);save(s,f'data/{n}_Sample_Manifest.csv')
  save(s[~s.held_for_POP_identity_sensitivity],f'data/{n.split("_")[0]}_{len(s)-9}_Sensitivity_Manifest.csv')
 old173=pd.read_csv(A/'Conservative_173_Cards.csv');assert set(ext.Sample_ID)-HOLD==set(old173.Sample_ID)
 versions={n:im.version(n) for n in ['numpy','pandas','scipy','statsmodels','linearmodels']}
 dump(dict(python=sys.version,executable=sys.executable,versions=versions,original_dependency_root=str(W/'work/analysis_deps'),held_cards=sorted(HOLD),no_original_writes=True),'reproducibility/environment.json')
 for p in Path(__file__).parent.glob('*.py'):shutil.copy2(p,O/'reproducibility'/p.name)
 log('Protocol frozen; originals hashed; 200/191 and182/173 manifests sealed')
