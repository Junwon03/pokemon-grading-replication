import csv,json,hashlib,shutil,zipfile
from collections import Counter
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from docx import Document
from docx.oxml.ns import qn
from lxml import etree
from state import audit,atomic
ROOT=Path('@DESKTOP@/PokeDATA_Link_Verification'); S=ROOT/'codex_state'
OUT=Path('@CODEX_PROJECTS@/2026-10-31/csv-daniel-collectholo-6-psa-population/outputs')
def read(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
source=Path('@DESKTOP@/psa_population_daily.csv')
manifest=json.loads((S/'source_manifest.json').read_text())
assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['sha256']
keys=['request_row','language','card_name','card_number','set_name','psa_spec_id']
raw=read(source);expected=list(dict.fromkeys(tuple(r[k] for k in keys) for r in raw))
cards=read(S/'source_cards.csv'); links=read(S/'verified_links.csv');review=read(S/'review_required.csv');prog=read(S/'progress.csv')
assert [tuple(c[k] for k in keys) for c in cards]==expected
assert len(raw)==44106 and len(expected)==263
assert all(c['source_edition']==c['source_print_variant']==c['source_holo']=='UNKNOWN' for c in cards)
assert not any(r['status']=='PENDING' for r in links)
assert review==[r for r in links if r['status'] in ['REVIEW','NOT_FOUND']]
latest={e['work_id']:e for e in map(json.loads,(S/'verification_events.jsonl').read_text().splitlines())}
assert len(latest)==263
for r,p in zip(links,prog):
 assert r['work_id']==p['work_id'] and r['status']==p['status']
 assert p['process_next_run']=='NO' and p['retry_required']=='NO'
 e=latest[r['work_id']]
 for k,v in e.items():
  if k in r:assert str(v)==r[k],(r['work_id'],k)
 if r['status']=='VERIFIED':
  assert r['verified_url'].startswith('https://www.pokedata.io/card/') and not r['candidate_urls']
  assert r['evidence'] and r['image_check'] and r['checked_at']
 else:
  assert not r['verified_url'] and r['uncertainty'] and r['search_query'] and r['evidence']
  if r['status']=='REVIEW':assert r['candidate_urls']
  else:assert not r['candidate_urls']
docpath=OUT/'PokeDATA_262_Link_Review.docx';d=Document(docpath)
assert docpath.read_bytes()==(ROOT/'manual_review'/docpath.name).read_bytes()
t=d.tables[0];assert len(t.rows)==263
byrow={}
for c,r in zip(cards,links):byrow.setdefault(c['request_row'],[]).append((c,r))
all_targets=[]
for row,(seq,group) in zip(t.rows[1:],byrow.items()):
 cs=[x[0] for x in group];c=cs[0]
 assert row.cells[0].text==seq+'\n'+'\n'.join(x['psa_spec_id'] for x in cs)
 assert row.cells[1].text=='\n'.join(c[k] for k in ['card_name','set_name','card_number','language'])
 assert row.cells[3].text.count('□')==3
 actual=[d.part.rels[x.get(qn('r:id'))].target_ref for x in row.cells[2]._tc.iter(qn('w:hyperlink'))]
 wanted=[]
 for c,r in group:
  assert r['status'] in row.cells[2].text
  wanted.extend([r['verified_url']] if r['verified_url'] else r['candidate_urls'].split(' | ') if r['candidate_urls'] else [])
 assert actual==wanted,(seq,actual,wanted)
 all_targets.extend(actual)
assert not d.styles['Title'].element.xpath('./w:pPr/w:pBdr')
qa=Path('work/docx_verified_qa');pages=sorted(qa.glob('page-*.png'))
assert pages
for name in ['state.py','make_review.py','save_page.py','save_not_found.py','finalize.py']:
 shutil.copy2(Path(__file__).parent/name,S/name)
counts=dict(Counter(r['status'] for r in links))
result={'checked_at':datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds'),'source_sha256_unchanged':True,'observations':len(raw),'research_samples':262,'psa_specifications':263,'status_counts':counts,'pending':0,'source_metadata_order_preserved':True,'journal_csv_progress_consistent':True,'review_subset_consistent':True,'docx_samples':262,'docx_specifications':263,'docx_hyperlinks':len(all_targets),'docx_row_links_match_csv':True,'docx_sha256':hashlib.sha256(docpath.read_bytes()).hexdigest(),'rendered_pages':len(pages),'visual_review':'All rendered pages inspected; Korean glyphs, checkboxes, table boundaries and page breaks checked.'}
atomic(S/'final_audit.json',json.dumps(result,ensure_ascii=False,indent=2))
readme=(S/'README.md').read_text()
readme+='''\n## 전체 검증 완료 및 남은 수동 검토\n전체 미검색 항목 0개. 262개 연구 표본 / 263개 PSA 규격을 모두 처리했다. VERIFIED 228개, REVIEW 32개, NOT_FOUND 3개다.\nREVIEW는 34번의 두 Cheeks 규격, 132~144·147·149~159·161번의 Edition/후보 대응, 162~165번의 초기 일본판 인쇄 구분이다. PSA 규격 라벨 또는 Daniel의 판본 매핑이 필요하다.\nNOT_FOUND는 145 Lapras ex, 146 Magmar ex, 148 Scyther ex 일본판 구성덱 001/019다. 검색 범위와 제외한 유사 카드는 review_required.csv evidence에 있다. 사이트 미등재를 단정하지 않는다.\nWord 검토표는 최신 상태로 재생성하고 렌더링하여 모든 페이지를 확인했다. final_audit.json에 원본 보존, 순서, 상태, journal, Word 행과 링크 대응 검사를 기록했다.\nWord 재생성: 이 폴더의 make_review.py를 python-docx가 있는 Python으로 실행한다. 전체 CSV URL과 상세 근거는 그대로 보존된다.\n'''
atomic(S/'README.md',readme)
for n in ['source_cards.csv','verified_links.csv','review_required.csv','progress.csv']:
 shutil.copy2(S/n,OUT/n)
archive=OUT/'PokeDATA_Link_Verification.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(ROOT.rglob('*')):
  if p.is_file() and p.suffix not in ['.pyc'] and '__pycache__' not in p.parts and not p.name.startswith('.'):
   z.write(p,Path(ROOT.name)/p.relative_to(ROOT))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps(result,ensure_ascii=False));audit()
