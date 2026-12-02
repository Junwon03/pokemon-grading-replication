"""Publish the verified cohort revision and preserve its before-state."""
import csv,hashlib,json,os,shutil,zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from docx import Document

W=Path(__file__).resolve().parent
PROJECT=Path('@CODEX_PROJECTS@/2026-10-31/csv-daniel-collectholo-6-psa-population')
OUT=PROJECT/'outputs'
ROOT=Path('@DESKTOP@/PokeDATA_Link_Verification')
S=ROOT/'codex_state';STAGE=W/'codex_state';BACK=W/'before'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def savejson(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

audit=json.loads((STAGE/'main_analysis_audit.json').read_text())
assert audit['render_pending'] is False
for name,h in audit['protected_live_files'].items():assert sha(S/name)==h,name
assert sha(OUT/'PokeDATA_262_Link_Review.docx')==audit['docx_sha256']
assert sha(Path('@DESKTOP@/psa_population_daily.csv'))==audit['original_source_sha256']
members=read(STAGE/'main_analysis_membership.csv'); included=[m for m in members if m['main_analysis_included']=='YES']
assert len(members)==263 and len(included)==230
assert Counter(m['language'] for m in included)=={'English':115,'Japanese':115}
assert Counter(m['exclusion_reason_code'] for m in members if m['main_analysis_included']=='NO')=={'PROMO_OUTSIDE_MAIN_RESEARCH_SCOPE':26,'DATA_ACCESS_UNAVAILABLE':3,'PAIRED_JAPANESE_DATA_UNAVAILABLE':3,'ALTERNATE_RED_CHEEKS_PRINT':1}
for name in ['source_cards.csv','verified_links.csv','review_required.csv','progress.csv','daniel_latest_pop.csv','latest_pop_comparison.csv','pop_recheck_progress.csv']:
    old=read(BACK/name);new=read(STAGE/name)
    assert [{k:r[k] for k in old[0]} for r in new]==old,name
    assert (OUT/name).read_bytes()==(STAGE/name).read_bytes()
doc=Document(OUT/'PokeDATA_262_Link_Review.docx');assert len(doc.tables[0].rows)==263
assert len(doc.tables[1].rows)==44 and len(doc.tables[2].rows)==31

dest_revision=S/'main_analysis_revision';dest_revision.mkdir(exist_ok=True)
shutil.copytree(BACK,dest_revision/'before',dirs_exist_ok=True)
for name in ['build.py','verify.py','publish.py']:shutil.copy2(W/name,dest_revision/name)
for p in STAGE.rglob('*'):
    if p.is_file():
        dest=S/p.relative_to(STAGE);dest.parent.mkdir(exist_ok=True,parents=True)
        tmp=dest.with_name(dest.name+'.tmp');shutil.copy2(p,tmp);os.replace(tmp,dest)
dest_doc=ROOT/'manual_review/PokeDATA_262_Link_Review.docx'
with open(dest_doc,'wb') as f:
    f.write((OUT/'PokeDATA_262_Link_Review.docx').read_bytes());f.flush();os.fsync(f.fileno())
assert dest_doc.read_bytes()==(OUT/'PokeDATA_262_Link_Review.docx').read_bytes()
# Files outside the explicitly changed projection/README set remain byte-identical.
changed={p.name for p in STAGE.iterdir() if p.is_file()}
for name,h in audit['protected_live_files'].items():
    if name not in changed:assert sha(S/name)==h,name
archive=OUT/'PokeDATA_Link_Verification.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(ROOT.rglob('*')):
        if p.is_file() and p.suffix!='.pyc' and '__pycache__' not in p.parts and not p.name.startswith('.'):
            z.write(p,Path(ROOT.name)/p.relative_to(ROOT))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert z.read('PokeDATA_Link_Verification/codex_state/main_analysis_membership.csv')==(STAGE/'main_analysis_membership.csv').read_bytes()
    assert z.read('PokeDATA_Link_Verification/manual_review/PokeDATA_262_Link_Review.docx')==(OUT/'PokeDATA_262_Link_Review.docx').read_bytes()
print(json.dumps(dict(published=True,counts=audit['counts'],source_preserved=True,legacy_csv_columns_preserved=True,desktop_docx_identical=True,archive_verified=True),ensure_ascii=False,indent=2))
