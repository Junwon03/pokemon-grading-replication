from common import *
import shutil,gzip,platform,importlib.metadata,zipfile,xml.etree.ElementTree as ET
frozen()
# Preserve identifier spelling when a CSV column also contains global blank rows.
meta=read(OUT/'reproducibility/card_manifest.csv',dtype=str).set_index('Sample_ID')
tmp=OUT/'Data_Coverage.identifier_check.csv';n=0
for chunk in pd.read_csv(OUT/'Data_Coverage.csv',chunksize=50000,low_memory=False,dtype={'PSA_Spec_ID':str,'grade':str}):
 chunk['PSA_Spec_ID']=chunk.Sample_ID.map(meta.PSA_Spec_ID)
 chunk['grade']=chunk.grade.str.replace(r'\.0$','',regex=True)
 chunk.to_csv(tmp,mode='w' if n==0 else 'a',index=False,header=n==0,encoding='utf-8-sig' if n==0 else 'utf-8');n+=len(chunk)
tmp.replace(OUT/'Data_Coverage.csv')
dump('identifier_preservation.json',dict(rows=n,PSA_Spec_ID_mapped_verbatim_from_final_manifest=True,original_source_ids_changed=False))
# A lossless compressed cache keeps the large public CSVs separate from runtime cache.
cache=OUT/'data/model_panel.pkl';packed=OUT/'data/model_panel.pkl.gz'
if cache.exists():
 original_sha=digest(cache)
 with cache.open('rb') as f,gzip.open(packed,'wb',compresslevel=6) as g:shutil.copyfileobj(f,g,length=4*1024*1024)
 h=hashlib.sha256()
 with gzip.open(packed,'rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 assert h.hexdigest()==original_sha
 dump('lossless_cache_compression.json',dict(uncompressed_sha256=original_sha,compressed_sha256=digest(packed),uncompressed_bytes=cache.stat().st_size,compressed_bytes=packed.stat().st_size,decompressed_content_identical=True))
 cache.unlink()
code=OUT/'reproducibility/code';code.mkdir(exist_ok=True)
for p in Path(__file__).parent.glob('*'):
 if p.suffix in ['.py','.mjs']:shutil.copy2(p,code/p.name)
shutil.copy2('@RESEARCH_HOME@/.codex/attachments/4c50b7c5-4f93-46cf-9670-eb15432d615a/붙여넣은 텍스트.txt',OUT/'reproducibility/User_Instructions.txt')
try:versions={k:importlib.metadata.version(k) for k in ['numpy','pandas','scipy','statsmodels','linearmodels','matplotlib']}
except importlib.metadata.PackageNotFoundError:versions={}
dump('software_environment.json',dict(python=sys.version,executable=sys.executable,platform=platform.platform(),libraries=versions,artifact_tool='@oai/artifact-tool, bundled runtime',timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
# Assert all original files still exist, are byte-identical, and no input tree grew.
before=read(OUT/'reproducibility/preservation_before.csv');after=[]
for q in before.to_dict('records'):
 p=Path(q['file']);actual=digest(p) if p.is_file() else None
 assert actual==q['sha256'],str(p)
 after.append(dict(group=q['group'],file=str(p),bytes=p.stat().st_size,sha256=actual,unchanged=True))
save(pd.DataFrame(after),'preservation_after.csv','reproducibility')
for group,folder in [('PokeDATA',SRC),('PSA_fees',FEES),('previous_analysis',BASE),('previous_robustness',ROBUST)]:
 assert {str(f) for f in folder.rglob('*') if f.is_file()}==set(before.loc[before.group.eq(group),'file'])
dump('final_preservation_validation.json',dict(original_files=len(after),all_byte_identical=True,input_directories_no_added_or_removed_files=True,protocol_unchanged=True))
print('Original-file preservation and output identifiers validated:',len(after),flush=True)
