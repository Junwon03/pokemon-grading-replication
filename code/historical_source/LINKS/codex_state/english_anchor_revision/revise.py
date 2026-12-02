"""Select contemporary Japanese counterparts without changing legacy PSA records."""
import csv,json,hashlib,shutil
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from collections import Counter
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

W=Path(__file__).resolve().parent
ROOT=Path('@DESKTOP@/PokeDATA_Link_Verification')
S=ROOT/'codex_state'
OUT=Path('@CODEX_PROJECTS@/2026-10-31/csv-daniel-collectholo-6-psa-population/outputs')
def read(n):return list(csv.DictReader(open(S/n,encoding='utf-8-sig')))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
stamp=datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds')
cards=read('source_cards.csv');links={r['work_id']:r for r in read('verified_links.csv')}
sources={r['work_id']:r for r in json.loads((W/'pair_sources.json').read_text())}
obs={}
for line in (S/'pop_recheck_events.jsonl').read_text().splitlines():
    r=json.loads(line)
    if r['event']=='candidate':obs[r['url']]=r
english={}
for c in cards:
    if c['language']=='English':english.setdefault(int(c['request_row']),[]).append(c)
records=[]
for j in cards:
    if j['work_id'] not in sources:continue
    row=int(j['request_row']);es=english[row-131];e=es[0];v=links[j['work_id']];evidence=sources[j['work_id']]
    assert all(x['card_name'].lower()==j['card_name'].lower() for x in es)
    if j['card_number']!='Unnumbered' and row!=154:assert any(j['card_number'] in fact for fact in evidence['facts'])
    if row==154:assert evidence['official_source_url'].endswith('/25082/')
    candidates=v['candidate_urls'].split(' | ') if v['candidate_urls'] else []
    chosen=candidates[0] if candidates else ''
    if chosen:assert chosen in obs
    o=obs.get(chosen,{})
    status='MATCHED_CARD' if chosen else 'CARD_CONFIRMED_URL_NOT_FOUND'
    note='영문 원판과 같은 시대의 동일 카드 대응을 확인했습니다. 기존 후보 중 해당 일본판 앞면을 확인한 링크를 선택했습니다. 원본 PSA ID의 Edition 및 POP 연결은 기존 미확정 상태를 유지합니다.'
    if row in [162,163,164]:
        note='영문 Base Set과 대응하는 1996 일본 Expansion Pack 원판의 일반 Holo 링크를 선택했습니다. 시대·카드·그림 대응이며, 영문 1st Edition과 일본 No Rarity의 초판 대 초판 비교를 뜻하지 않습니다. 원본 Unnumbered는 보존합니다.'
    if row==154:note='영문 HGSS 107/123과 일본 HeartGold 046/070의 Donphan Prime을 대응시켰습니다. 공식 일본 카드 검색과 PokeDATA 앞면으로 046/070을 확인했습니다. 사이트 제목은 Edition을 특정하지 않아 새로 지정하지 않았습니다.'
    if row==140:note+=' 사이트 제목은 1st Edition이나 스캔의 마크는 불명확하므로 이미지의 인쇄 판본 확인은 보류합니다.'
    if row==156:note+=' 009 앞면 후보를 선택하고 카드 뒷면만 표시되는 Holofoil 9 후보는 선택하지 않았습니다. 기존 후보 기록은 보존합니다.'
    if row==165:
        status='REVIEW_CHEEKS_VARIANT'
        note='동일 Base Set 카드 계보와 일본 Yellow Cheeks 그림을 확인했습니다. 영문 원본은 한 표본에 Red/Yellow 후보와 PSA ID 두 개가 있어 언어만 다른 정확한 변형 쌍은 아직 하나로 배정하지 않았습니다. 두 원본 PSA ID를 보존합니다.'
    if not chosen:
        note='영문 EX Ruby & Sapphire와 일본 2003 구성덱 001/019의 정확한 카드 대응을 확인했습니다. 프로모로 제외하지 않습니다. PokeDATA 카드명 전체 검색을 재확인했으나 해당 일본판 URL은 미발견입니다. 유사 영문판·현대판·Rocket 카드로 대체하지 않았습니다.'
    record=dict(japanese_work_id=j['work_id'],english_request_row=e['request_row'],english_work_ids=' | '.join(x['work_id'] for x in es),english_psa_ids=' | '.join(x['psa_spec_id'] for x in es),english_card_name=e['card_name'],english_set=e['set_name'],english_number=e['card_number'],english_design_edition=e['design_edition'],english_existing_url=' | '.join(dict.fromkeys(links[x['work_id']]['verified_url'] or links[x['work_id']]['candidate_urls'] for x in es)),japanese_request_row=j['request_row'],japanese_card_name=j['card_name'],japanese_set=j['set_name'],japanese_number=j['card_number'],japanese_original_psa_id=j['psa_spec_id'],selected_japanese_url=chosen,site_edition_variant=o.get('edition_variant','UNAVAILABLE'),card_match_status=status,original_psa_validation_status=v['status'],original_psa_edition_mapping='UNRESOLVED',evidence_source_url=evidence['source_url'],additional_official_source=evidence.get('official_source_url',''),note=note,checked_at=stamp)
    records.append(record)
assert len(records)==33
with open(W/'english_anchor_matches.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,list(records[0]));w.writeheader();w.writerows(records)
byrow={r['japanese_request_row']:r for r in records}
doc=Document(W/'before.docx')
before=Document(W/'before.docx')
doc.paragraphs[1].text=f'갱신 {stamp}\n연구 표본 262개 / 원본 PSA 규격 263개\n기존 PSA 연결 검증 상태 보존: VERIFIED 228 / REVIEW 32 / NOT_FOUND 3'
doc.paragraphs[2].text='영문판 기준 일본판 재정리: 미확정 일본판 33개 표본의 카드 대응을 확인했습니다. PokeDATA 링크 선택 30개 중 동일 카드 매칭 29개, Pikachu Cheeks 변형 검토 1개입니다. 일본 구성덱 ex 3개는 카드 대응은 확인했지만 사이트 URL이 미발견입니다.'
doc.paragraphs[3].text='기존 영문판을 기준으로 같은 시대의 동일 카드·일러스트·카드 종류에 해당하는 일본어판을 연결했습니다. 후대 복각판·다른 그림·Reverse Holo로 대체하지 않습니다. 아래의 동일 카드 매칭과 원본 PSA 규격·POP 연결 검증은 별도로 표시합니다.'
doc.paragraphs[4].text='영문 전체를 1st Edition으로 지정한 것은 아닙니다. 기존 Base Set·Jungle·Fossil 10개 표본(11개 PSA 규격)의 1st Edition 선택은 유지합니다. 일본판은 실제 사이트 표기를 기록하며 초판을 일괄 강제하지 않습니다. 일본 초기 Base Set은 원래 시대의 일반판 링크를 선택했으며 No Rarity로 바꾸지 않았습니다. 원본에 없는 Edition은 생성하지 않습니다.'
doc.paragraphs[5].text='기존 VERIFIED 228개와 프로모 기록은 보존했습니다. 이번에는 미확정 일본판 행만 갱신했습니다. 영문 34번 Pikachu의 PSA ID 두 개는 한 연구 표본 아래 유지합니다. 이전 POP 비교값·기준일·조회 실패 기록은 뒤의 부록에 그대로 남겼으며, 새 카드 선택을 근거로 다른 판본의 POP을 옮겨 쓰지 않았습니다.'
doc.paragraphs[7].text='기존 PSA 규격의 최신 Population 추가 검증 기록'
doc.paragraphs[11].text='아래 표는 앞선 최신 POP 추가 검증 기록입니다. 이번 카드 대응 정리로 원본 PSA ID의 판본이나 POP 연결까지 확정한 것은 아닙니다. 기존 상태 VERIFIED 228 / REVIEW 32 / NOT_FOUND 3을 보존하며, 이번에 정리한 동일 카드 선택은 앞의 전체 카드 표에 따로 표시했습니다.'

def hyper(p,url,label):
    h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    r=OxmlElement('w:r');pr=OxmlElement('w:rPr');co=OxmlElement('w:color');co.set(qn('w:val'),'0563C1');pr.append(co);r.append(pr)
    tx=OxmlElement('w:t');tx.text=label;r.append(tx);h.append(r);p._p.append(h)

for row in doc.tables[0].rows[1:]:
    seq=row.cells[0].text.split('\n')[0]
    if seq not in byrow:continue
    m=byrow[seq];c=row.cells[2];c.text=''
    p=c.paragraphs[0]
    label={'MATCHED_CARD':'동일 카드 매칭 확인','REVIEW_CHEEKS_VARIANT':'동일 카드 계보 확인 / Cheeks 검토','CARD_CONFIRMED_URL_NOT_FOUND':'카드 대응 확인 / URL 미발견'}[m['card_match_status']]
    p.add_run(label).bold=True
    p.add_run(f"\n영문 #{m['english_request_row']} {m['english_card_name']}\n{m['english_set']} {m['english_number']}")
    p.add_run(f"\n일문 {m['japanese_set']} {m['japanese_number']}")
    if m['selected_japanese_url']:
        p=c.add_paragraph();hyper(p,m['selected_japanese_url'],'선택 일본판 상세')
        if seq in ['162','163','164']:c.add_paragraph('원래 시대의 일반 Holo / No Rarity 선택 아님')
        elif seq=='165':c.add_paragraph('일문 Yellow Cheeks 그림 / 영문 두 PSA ID의 변형 배정 보류')
        elif seq=='154':c.add_paragraph('Prime Holo / 사이트 Edition 미표기')
        else:
            variant='일반 Holo' if int(seq)<=141 else 'ex Holo' if int(seq)<=151 else 'Prime Holo' if int(seq)<=158 else '일반 EX Holo'
            c.add_paragraph('사이트 1st Edition 표기\n카드 유형 '+variant)
    else:c.add_paragraph('2003 일본 구성덱 정규 카드\n프로모 제외 대상 아님 / 유사 카드 대체 없음')
    if seq=='140':c.add_paragraph('스캔의 판본 마크는 불명확')
    if seq=='156':c.add_paragraph('009 앞면 후보 선택 / 뒷면만 표시된 후보 제외')
    p=c.add_paragraph();hyper(p,m['additional_official_source'] or m['evidence_source_url'],'영문·일문 카드 대응 근거' if seq!='154' else '일본 공식 카드 번호 근거')
    c.add_paragraph('원본 PSA 연결: '+m['original_psa_validation_status']+' 유지\nEdition·POP 연결은 미확정')

# Keep every unrelated card row and all historical POP table cells untouched.
for old,new in zip(before.tables[0].rows[1:],doc.tables[0].rows[1:]):
    seq=old.cells[0].text.split('\n')[0]
    if seq not in byrow:assert old._tr.xml==new._tr.xml
    else:
        for k in [0,1,3]:assert old.cells[k]._tc.xml==new.cells[k]._tc.xml
assert before.tables[1]._tbl.xml==doc.tables[1]._tbl.xml
doc.core_properties.subject='영문판을 기준으로 같은 시대의 동일 일본판을 연결한 262개 표본 검토'
dest=OUT/'PokeDATA_262_Link_Review.docx';tmp=dest.with_suffix('.tmp.docx');doc.save(tmp);tmp.replace(dest)
protected={p.name:sha(p) for p in S.iterdir() if p.is_file()}
manifest={'checked_at':stamp,'interpretation':'Keep existing English anchors; select the same card, artwork and card class from its contemporary Japanese release. Do not require all Japanese cards to be first edition, and do not replace early Base cards with No Rarity or later reprints.','scope_japanese_rows':[r['japanese_request_row'] for r in records],'counts':dict(Counter(r['card_match_status'] for r in records)),'selected_japanese_urls':sum(bool(r['selected_japanese_url']) for r in records),'original_psa_records_unchanged':True,'unrelated_docx_card_rows_unchanged':True,'source_metadata_and_checks_unchanged':True,'historical_population_table_unchanged':True,'protected_state_sha256':protected,'before_docx_sha256':sha(W/'before.docx'),'docx_sha256':sha(dest),'document_render_pending':True}
(W/'english_anchor_audit.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in manifest.items() if k!='protected_state_sha256'},ensure_ascii=False))
