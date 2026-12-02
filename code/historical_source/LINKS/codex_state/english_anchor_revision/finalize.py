import csv,json,shutil,hashlib,zipfile,os
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from docx import Document
from docx.oxml.ns import qn

W=Path(__file__).resolve().parent
ROOT=Path('@DESKTOP@/PokeDATA_Link_Verification');S=ROOT/'codex_state'
OUT=Path('@CODEX_PROJECTS@/2026-10-31/csv-daniel-collectholo-6-psa-population/outputs')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
meta=json.loads((W/'english_anchor_audit.json').read_text())
for name,h in meta['protected_state_sha256'].items():
    if name!='README.md':assert sha(S/name)==h,name
docpath=OUT/'PokeDATA_262_Link_Review.docx'
assert sha(docpath)==meta['docx_sha256']
old=Document(W/'before.docx');new=Document(docpath)
pairs=list(csv.DictReader(open(W/'english_anchor_matches.csv',encoding='utf-8-sig')))
by={r['japanese_request_row']:r for r in pairs}
assert len(by)==33 and len(new.tables[0].rows)==263 and len(new.tables[1].rows)==44
assert old.tables[1]._tbl.xml==new.tables[1]._tbl.xml
for a,b in zip(old.tables[0].rows[1:],new.tables[0].rows[1:]):
    seq=a.cells[0].text.split('\n')[0]
    if seq not in by:assert a._tr.xml==b._tr.xml
    else:
        m=by[seq]
        for k in [0,1,3]:assert a.cells[k]._tc.xml==b.cells[k]._tc.xml
        urls=[new.part.rels[h.get(qn('r:id'))].target_ref for h in b.cells[2]._tc.iter(qn('w:hyperlink'))]
        expected=([m['selected_japanese_url']] if m['selected_japanese_url'] else [])+[m['additional_official_source'] or m['evidence_source_url']]
        assert urls==expected
        assert f"영문 #{m['english_request_row']} {m['english_card_name']}" in b.cells[2].text
        assert m['original_psa_validation_status'] in b.cells[2].text
source_manifest=json.loads((S/'source_manifest.json').read_text())
assert sha(Path('@DESKTOP@/psa_population_daily.csv'))==source_manifest['sha256']
render=Path('@CODEX_PROJECTS@/2026-10-31/csv-daniel-collectholo-6-psa-population/work/english_anchor_revision/render_final')
pages=list(render.glob('page-*.png'));assert len(pages)==56
meta.update(document_render_pending=False,rendered_pages=56,visual_review='All pages reviewed in contact sheets. Changed/reflowed pages 1-6 and 23-56 inspected at full page resolution; pages 7-22 are pixel-identical to the previously reviewed render. Korean text, links, row boundaries, checkboxes and footers checked.',final_checked_at=datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds'),selected_url_links_match_document=True,legacy_population_table_xml_unchanged=True,unrelated_card_rows_xml_unchanged=True,source_file_sha256_unchanged=True)
(W/'english_anchor_audit.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
searches={'checked_at':meta['checked_at'],'pokedata_search_mode':'Cards search, rows per page All, existing language settings English/Japanese/Chinese enabled. No search result prices saved.','queries':[{'query':'Lapras','required':'Japanese Mudkip Constructed Starter Deck Lapras ex 001/019','finding':'No exact Japanese ex deck entry found. English Ruby and Sapphire ex 99 and newer 001/non-ex or modern ex cards excluded.'},{'query':'Magmar','required':'Japanese Torchic Constructed Starter Deck Magmar ex 001/019','finding':'No exact Japanese deck entry found. English Ruby and Sapphire ex 100 excluded.'},{'query':'Scyther','required':'Japanese Treecko Constructed Starter Deck Scyther ex 001/019','finding':'No exact Japanese ex deck entry found. English ex 102, Rocket cards and unrelated Japanese non-ex 001 cards excluded.'}],'donphan_detail_recheck':{'url':'https://www.pokedata.io/card/HeartGold+Collection/Donphan+046','finding':'Japanese Donphan Prime front 046/070 confirmed; page title has no edition label. Official Pokemon card-search 25082 corroborates 046/070.'}}
(W/'additional_searches.json').write_text(json.dumps(searches,ensure_ascii=False,indent=2),encoding='utf-8')
D=S/'english_anchor_revision';D.mkdir(exist_ok=True)
for name in ['before.docx','pair_sources.json','english_anchor_matches.csv','english_anchor_audit.json','additional_searches.json','revise.py','finalize.py']:
    dest=D/name
    if name=='before.docx' and dest.exists():assert sha(dest)==sha(W/name)
    else:shutil.copy2(W/name,dest)
if not (D/'README_before.md').exists():shutil.copy2(S/'README.md',D/'README_before.md')
readme=(S/'README.md').read_text().split('\n## 영문판 기준 동일 카드 매칭 갱신')[0]
readme+='''
## 영문판 기준 동일 카드 매칭 갱신
최신 사용자 기준: 기존 영문판을 앵커로 같은 시대·같은 카드·같은 일러스트·같은 카드 유형의 일본어판을 연결한다. 영문 전체가 1st Edition이라는 전제나 일본판 초판 일괄 지정은 적용하지 않는다. 후대 복각·다른 그림·Reverse Holo 대체를 금지한다. 일본 초기 Base Set을 임의로 No Rarity로 바꾸지 않는다.
이번 수정 범위는 미확정 일본판 33개 행이다. 카드 대응 33개 확인, 사이트 선택 링크 30개(동일 카드 매칭 29개 + Pikachu Cheeks 변형 검토 1개), 정확 URL 미발견 3개. 미발견은 Lapras ex/Mudkip, Magmar ex/Torchic, Scyther ex/Treecko의 2003 구성덱 001/019 정규 카드다. 프로모로 제외하거나 유사 카드로 대체하지 않는다. 기존 VERIFIED 228개 및 프로모 기록은 보존한다.
새 기준의 원장은 english_anchor_revision/english_anchor_matches.csv, 근거는 pair_sources.json 및 additional_searches.json, 검사는 english_anchor_audit.json에 있다. 기존 verified_links.csv 등의 PSA 규격·POP 연결 상태를 연구 카드 대응 상태로 덮어쓰지 않았다. Daniel 원본 ID와 메타데이터는 그대로다. POP 재시도 7개는 이전 단계의 미완료로 별도 유지한다.
Word는 262개 표본 전체를 보존하고 해당 일본판 행에 대응 영문 순번·번호·선택 일본 링크·근거를 넣었다. 이전 POP 비교표는 XML 수준에서 그대로 보존했다. 이전 Word는 english_anchor_revision/before.docx에 보존했다.
같은 채팅에서 재개하면 이 최신 기준과 english_anchor_matches.csv를 먼저 읽는다. 카드 대응 완료 29개와 기존 확정 자료를 반복 검색하지 않는다. 남은 카드 식별 문제는 Pikachu Cheeks 변형, 남은 사이트 검색 문제는 구성덱 ex 3개의 정확 URL이다. 원본 PSA ID의 Edition 매핑과 POP 사용 가능 여부는 별도 확인 대상으로 유지한다.
현재 기준 Word 재생성은 english_anchor_revision/revise.py이며, 원래 make_review.py 또는 make_pop_review.py만 실행하면 이번 영문 앵커 표시가 빠질 수 있으므로 최종본으로 사용하지 않는다. 재생성 후 documents renderer로 렌더링·검사하고 Desktop 수동 검토 문서에 반영한다.
'''
temp=S/'README.md.tmp';temp.write_text(readme,encoding='utf-8');temp.replace(S/'README.md')
dest=ROOT/'manual_review/PokeDATA_262_Link_Review.docx'
with open(dest,'wb') as f:
    f.write(docpath.read_bytes());f.flush();os.fsync(f.fileno())
assert dest.read_bytes()==docpath.read_bytes()
for name,h in meta['protected_state_sha256'].items():
    if name!='README.md':assert sha(S/name)==h,name
archive=OUT/'PokeDATA_Link_Verification.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(ROOT.rglob('*')):
        if p.is_file() and p.suffix!='.pyc' and '__pycache__' not in p.parts and not p.name.startswith('.'):
            z.write(p,Path(ROOT.name)/p.relative_to(ROOT))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'docx_saved':str(dest),'samples':262,'paired_japanese_rows_updated':33,'selected_links':30,'matched_card':29,'cheeks_review':1,'exact_urls_not_found':3,'legacy_state_files_unchanged_except_readme':True,'rendered_pages':56},ensure_ascii=False))
