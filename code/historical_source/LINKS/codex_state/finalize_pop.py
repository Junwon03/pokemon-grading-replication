"""Audit latest-only scope, preserve the 228 confirmed records, and package state."""
import csv,json,hashlib,shutil,zipfile
from pathlib import Path
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
from docx import Document
from docx.oxml.ns import qn
from state import atomic,audit

ROOT=Path('@DESKTOP@/PokeDATA_Link_Verification');S=ROOT/'codex_state'
OUT=Path('@CODEX_PROJECTS@/2026-10-31/csv-daniel-collectholo-6-psa-population/outputs')
def read(n):return list(csv.DictReader(open(S/n,encoding='utf-8-sig')))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((S/'pop_recheck_manifest.json').read_text())
scope=set(manifest['scope']);vset=set(manifest['original_verified_ids'])
assert len(scope)==35 and len(vset)==228 and not scope&vset
baseline=read('before_latest_pop_20261101/verified_links.csv')
links=read('verified_links.csv');by={r['work_id']:r for r in links}
assert len(links)==263 and len(by)==263
for b in baseline:
    if b['work_id'] not in scope:assert by[b['work_id']]==b,b['work_id']
assert all(by[w]['status']=='VERIFIED' for w in vset)
cards=read('source_cards.csv');cb={r['work_id']:r for r in cards}
assert len({r['request_row'] for r in cards})==262
assert (S/'source_cards.csv').read_bytes()==(S/'before_latest_pop_20261101/source_cards.csv').read_bytes()
assert sha(Path('@DESKTOP@/psa_population_daily.csv'))==json.loads((S/'source_manifest.json').read_text())['sha256']
latest=read('daniel_latest_pop.csv');lb={r['work_id']:r for r in latest}
assert len(latest)==35 and set(lb)==scope
for w,l in lb.items():
    for k in ['request_row','language','card_name','card_number','set_name','psa_spec_id']:assert l[k]==cb[w][k]
    assert l['date']=='2026-10-17' and l['psa_9'].isdigit() and l['psa_10'].isdigit()
events=[json.loads(l) for l in (S/'pop_recheck_events.jsonl').read_text().splitlines()]
dec={e['work_id']:e for e in events if e['event']=='decision'}
assert set(dec)==scope
observed={e['url']:e for e in events if e['event']=='candidate'}
allowed={u for b in baseline if b['work_id'] in scope for u in b['candidate_urls'].split(' | ') if u}
assert set(observed)==allowed and len(observed)==38
progress=read('pop_recheck_progress.csv');assert len(progress)==35
retry=[p for p in progress if p['recheck_status']!='COMPLETE']
for p in progress:
    assert p['result']==by[p['work_id']]['status']
    assert p['next_run']==('NO' if p['recheck_status']=='COMPLETE' else 'YES')
comparison=read('latest_pop_comparison.csv');assert len(comparison)==43
assert {r['work_id'] for r in comparison}==scope
numeric=[]
for r in comparison:
    l=lb[r['work_id']]
    assert r['daniel_asof']==l['date']
    for g in ['9','10']:
        assert r['daniel_psa_'+g]==l['psa_'+g]
        p=r['pokedata_psa_'+g]
        if p!='':assert int(r['delta_psa_'+g])==int(p)-int(l['psa_'+g])
        else:assert r['delta_psa_'+g]==''
    assert r['pokedata_asof']==('UNKNOWN' if r['candidate_url'] else 'UNAVAILABLE')
    if r['pokedata_psa_9']!='' and r['pokedata_psa_10']!='':numeric.append(r)
    if r['candidate_url']:assert r['pokedata_observed_at']
journal={e['work_id']:e for e in map(json.loads,(S/'verification_events.jsonl').read_text().splitlines())}
assert all(all(str(v)==by[w][k] for k,v in e.items() if k in by[w]) for w,e in journal.items())
assert read('review_required.csv')==[r for r in links if r['status'] in ['REVIEW','NOT_FOUND']]
docpath=OUT/'PokeDATA_262_Link_Review.docx';d=Document(docpath)
assert docpath.read_bytes()==(ROOT/'manual_review'/docpath.name).read_bytes()
assert len(d.tables)==2 and len(d.tables[0].rows)==263 and len(d.tables[1].rows)==44
groups={}
for c in cards:groups.setdefault(c['request_row'],[]).append(c)
for row,(seq,cs) in zip(d.tables[0].rows[1:],groups.items()):
    assert row.cells[0].text==seq+'\n'+'\n'.join(c['psa_spec_id'] for c in cs)
    assert row.cells[1].text=='\n'.join(cs[0][k] for k in ['card_name','set_name','card_number','language'])
    assert row.cells[3].text.count('□')==3
    actual=[d.part.rels[h.get(qn('r:id'))].target_ref for h in row.cells[2]._tc.iter(qn('w:hyperlink'))]
    wanted=[]
    for c in cs:
        r=by[c['work_id']];assert r['status'] in row.cells[2].text
        wanted.extend([r['verified_url']] if r['verified_url'] else r['candidate_urls'].split(' | ') if r['candidate_urls'] else [])
    assert actual==wanted
for row,r in zip(d.tables[1].rows[1:],comparison):
    assert r['psa_spec_id'] in row.cells[0].text
    actual=[d.part.rels[h.get(qn('r:id'))].target_ref for h in row.cells[1]._tc.iter(qn('w:hyperlink'))]
    assert actual==([r['candidate_url']] if r['candidate_url'] else [])
    assert f"Daniel {r['daniel_psa_9']} / {r['daniel_psa_10']}" in row.cells[2].text
    if r in numeric:
        assert f"Poke {r['pokedata_psa_9']} / {r['pokedata_psa_10']}" in row.cells[2].text
        assert f"Δ {int(r['delta_psa_9']):+d} / {int(r['delta_psa_10']):+d}" in row.cells[2].text
pages=list(Path('work/docx_pop_qa').glob('page-*.png'));assert len(pages)==54
result={
    'checked_at':datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds'),
    'run_id':manifest['run_id'],'run_complete':not retry,
    'target_specs':35,'card_candidate_checks_attempted':35,'recheck_completed':35-len(retry),
    'numeric_comparable_specs':len({r['work_id'] for r in numeric}),
    'numeric_comparison_rows':len(numeric),'candidate_pages':len(observed),
    'no_numeric_population_specs':len(scope-{r['work_id'] for r in numeric}-{r['work_id'] for r in retry}-{r['work_id'] for r in links if r['status']=='NOT_FOUND'}),
    'not_found_specs':3,'retry_specs':[p['work_id'] for p in retry],
    'retry_reason':'Latest data panels remained loading; metadata/images loaded. No missing or zero POP was inferred.',
    'status_counts':dict(Counter(r['status'] for r in links)),
    'new_verified':len([r for r in links if r['status']=='VERIFIED' and r['work_id'] in scope]),
    'original_verified_228_records_unchanged':True,'source_metadata_and_file_unchanged':True,
    'daniel_latest_asof':'2026-10-17','pokedata_effective_date':'Not disclosed; UNKNOWN, separate from observation timestamp.',
    'historical_pop_json_collected':False,'full_time_series_analyzed':False,
    'main_csv_journal_progress_consistent':True,'docx_metadata_and_links_match_csv':True,
    'docx_appendix_comparison_rows':43,'docx_sha256':sha(docpath),'rendered_pages':len(pages),
    'visual_review':'All 54 rendered pages inspected in contact sheets; appendix pages 49 and 54 inspected at full resolution. Korean glyphs, checkboxes, margins, row boundaries and page breaks checked.'
}
atomic(S/'latest_pop_audit.json',json.dumps(result,ensure_ascii=False,indent=2))
readme=(S/'README.md').read_text().split('\n## 추가 검증 산출물 검사')[0]
readme+='\n## 추가 검증 산출물 검사\n35개 모두 카드·후보 확인을 시도했다. 수치 비교 가능 17개 규격, POP 미제공만 확인된 8개, 정확 후보 미발견 3개, POP 패널 로딩 실패 RETRY 7개다. VERIFIED 전환 0개. 기존 VERIFIED 228개 기록과 원본 파일 보존을 검사했다.\n'
readme+='전체 Word를 최신 카드 상태 및 43개 후보 비교행으로 갱신했다. 54페이지 렌더링을 확인했다. 추가 검사 결과는 latest_pop_audit.json에 있으며, 원래 final_audit.json은 첫 링크 검증 당시 기록이다. RETRY 7개가 남아 이번 POP 추가 검증 전체가 완료된 것은 아니다. 같은 채팅의 작업 재개는 R158-PSA1826793부터 POP 조회를 이어간다.\n'
atomic(S/'README.md',readme)
for name in ['pop_recheck.py','make_review.py','make_pop_review.py','finalize_pop.py']:
    shutil.copy2(Path(__file__).with_name(name),S/name)
for name in ['source_cards.csv','verified_links.csv','review_required.csv','progress.csv','daniel_latest_pop.csv','latest_pop_comparison.csv','pop_recheck_progress.csv','latest_pop_audit.json']:
    shutil.copy2(S/name,OUT/name)
archive=OUT/'PokeDATA_Link_Verification.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(ROOT.rglob('*')):
        if p.is_file() and p.suffix!='.pyc' and '__pycache__' not in p.parts and not p.name.startswith('.'):
            z.write(p,Path(ROOT.name)/p.relative_to(ROOT))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps(result,ensure_ascii=False));audit()
