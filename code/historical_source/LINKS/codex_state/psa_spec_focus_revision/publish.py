"""Validate and publish a reversible evidence overlay, preserving source research."""
import csv,hashlib,json,os,shutil,zipfile
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone

W=Path(__file__).resolve().parent; P=W.parents[1]; OUT=P/'outputs'; STAGE=W/'codex_state'
ROOT=Path('@DESKTOP@/PokeDATA_Link_Verification'); S=ROOT/'codex_state'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
summary=json.loads((STAGE/'psa_spec_focus_summary.json').read_text())
assert sha(Path('@DESKTOP@/psa_population_daily.csv'))==summary['source_csv_sha256']
for n,h in summary['source_files_protected'].items():
    assert sha(OUT/n)==h,n
    live=ROOT/'manual_review'/n if n.endswith('.docx') else S/n
    assert sha(live)==h,n
for n in ['main_analysis_membership.csv','printing_spec_review.csv','progress.csv','main_analysis_policy.json']:
    assert (S/n).read_bytes()==(W/'before'/n).read_bytes(),n
before_hashes={str(p.relative_to(S)):sha(p) for p in S.rglob('*') if p.is_file()}
backup=S/'psa_spec_focus_revision/before'; backup.mkdir(parents=True,exist_ok=True)
for n in ['main_analysis_membership.csv','printing_spec_review.csv','progress.csv','main_analysis_policy.json','README.md']:
    shutil.copy2(S/n,backup/n)
heading='''# 최신 일본판 PSA 집중 검증 — 2026-11-01

이 절은 아래의 이전 단계 기록보다 우선합니다. 주 분석 115쌍·230장, 원본 262장·263 규격을 동결했습니다.
이번 포함 일본판 30장 모두 조사: 공식 규격 링크 확인 28장, 미확정 Donphan 1826791·Kyurem-EX 2175899 2장. 기존 85장 검증을 유지하여 일본판 규격 확보 113장입니다.
수집 준비는 총 203장(영문 115·일문 88). 일문 27장은 보류(POP 불일치 18·Population 행 미표시 9). 양쪽 모두 준비된 쌍은 88쌍입니다. 표본 포함 여부와 수집 준비 여부는 별개입니다.
최신 원장: PokeDATA_Final_Collection_Targets.csv(후보230 전체), psa_spec_focus_review.csv(이번30), psa_spec_focus_summary.json, PSA_Spec_Focus_Readme.md. 포함 목록 전체는 main_analysis_membership.csv 263행입니다. printing_spec_review.csv는 이제 조사된 일본판 33행을 보존하며, 미확정만 담는 파일이 아닙니다.
수집을 나중에 명시적으로 승인받으면 collection_ready=YES를 준비 필터로 사용하고, 균형 표본이면 pair_collection_ready=YES를 사용하십시오. main_collection_target=YES는 후보 포함을 뜻하며 준비 완료를 뜻하지 않습니다. 역사 POP JSON 수집은 아직 하지 않았고 승인도 받지 않았습니다.
PSA 1878023은 일반 1996 Japanese Basic Pikachu로 확인했습니다. No Rarity 규격 1985256과 다릅니다. 영문 Yellow Cheeks 745575는 사용자 지정과 이전 호환 POP 비교를 유지하며 이번에 새 공식 검증을 한 것으로 표시하지 않았습니다.
기존 VERIFIED/REVIEW 원장과 latest_pop_comparison.csv는 당시 기록으로 유지합니다. 이번 POP은 psa_spec_focus_review.csv의 latest_* 열을 읽으십시오. PokeDATA 기준일은 UNKNOWN이며 조회 시각과 구분합니다. Word 문서는 이전 정책 검토본으로 보존했으며 이번 수치의 기준은 새 CSV입니다.
재개: psa_spec_focus_summary.json과 현재 원장을 먼저 읽고 보류 27장의 데이터 연결 문제 및 미확정 2장의 공식 ID 연결만 이어갑니다. 표본·대응쌍·URL을 임의 교체하지 않습니다. psa_spec_focus_revision/before는 적용 전 백업입니다. 이전 생성기를 단독 실행하지 마십시오.

## 이전 단계 기록(보존)

'''
(STAGE/'README.md').write_text(heading+(S/'README.md').read_text(),encoding='utf-8')
for p in STAGE.iterdir():
    if p.is_file():
        dest=S/p.name; tmp=dest.with_suffix(dest.suffix+'.tmp');shutil.copy2(p,tmp);os.replace(tmp,dest)
for n in ['build.py','publish.py','official_psa_evidence.json','pokedata_latest_observations.json']:
    shutil.copy2(W/n,S/'psa_spec_focus_revision'/n)
main=read(S/'PokeDATA_Final_Collection_Targets.csv');master=read(S/'main_analysis_membership.csv');focus=read(S/'psa_spec_focus_review.csv')
assert len(main)==230 and len(master)==263 and len(focus)==30
assert len({r['request_row'] for r in master})==262
assert len({r['card_id'] for r in main})==230 and len({r['pair_id'] for r in main})==115
assert Counter(r['language'] for r in main)=={'English':115,'Japanese':115}
assert sum(r['collection_ready']=='YES' for r in main)==203
assert all(r['main_analysis_included']=='YES' for r in main)
assert all(r['historical_pop_collection_performed']=='NO' for r in main)
assert {r['psa_id'] for r in main if r['request_row']=='34'}=={'745575'}
assert {r['psa_id'] for r in master if r['request_row']=='34'}=={'544077','745575'}
assert all(r['main_analysis_included']=='NO' for r in master if r['request_row'] in ['14','15','17','145','146','148'])
changed={p.name for p in STAGE.iterdir() if p.is_file()}
for n,h in before_hashes.items():
    if n not in changed:assert sha(S/n)==h,n
for n,h in summary['source_files_protected'].items():assert sha(OUT/n)==h,n
audit=dict(published_at=datetime.now(timezone.utc).isoformat(),cohort_unchanged=True,original_source_hash_preserved=True,
    protected_research_files_unchanged=True,main_rows=230,master_specs=263,master_samples=262,
    official_evidence_rows=28,latest_only_observations=30,history_json_collected=False,
    collection_ready=203,collection_hold=27,exact_japanese_spec_matches=113,
    output_hashes={n:sha(OUT/n) for n in ['PokeDATA_Final_Collection_Targets.csv','psa_spec_focus_review.csv']})
for dest in [S/'psa_spec_focus_audit.json',OUT/'psa_spec_focus_audit.json']:
    dest.write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
archive=OUT/'PokeDATA_Link_Verification.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(ROOT.rglob('*')):
        if p.is_file() and p.suffix!='.pyc' and '__pycache__' not in p.parts and not p.name.startswith('.'):
            z.write(p,Path(ROOT.name)/p.relative_to(ROOT))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert z.read('PokeDATA_Link_Verification/codex_state/PokeDATA_Final_Collection_Targets.csv')==(OUT/'PokeDATA_Final_Collection_Targets.csv').read_bytes()
    assert z.read('PokeDATA_Link_Verification/manual_review/PokeDATA_262_Link_Review.docx')==(OUT/'PokeDATA_262_Link_Review.docx').read_bytes()
print(json.dumps(audit,ensure_ascii=False,indent=2))
