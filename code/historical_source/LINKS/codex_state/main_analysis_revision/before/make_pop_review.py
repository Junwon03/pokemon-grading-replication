"""Rebuild the complete review document, then append latest-only POP evidence."""
import csv,json,runpy,shutil
from pathlib import Path
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
from docx import Document
from docx.shared import Inches,Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT=Path('@DESKTOP@/PokeDATA_Link_Verification')
S=ROOT/'codex_state'
OUT=Path('@CODEX_PROJECTS@/2026-10-31/csv-daniel-collectholo-6-psa-population/outputs')
def read(name):return list(csv.DictReader(open(S/name,encoding='utf-8-sig')))
runpy.run_path(str(Path(__file__).with_name('make_review.py')))
dest=OUT/'PokeDATA_262_Link_Review.docx'
doc=Document(dest)
comp=read('latest_pop_comparison.csv');progress=read('pop_recheck_progress.csv')
links={r['work_id']:r for r in read('verified_links.csv')}
pending=[r for r in progress if r['recheck_status']!='COMPLETE']
stamp=datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds')
summary=f'최신 POP 추가 검증 {stamp}: 대상 35개. 검증 처리 {35-len(pending)}개, POP 조회 재시도 대상 {len(pending)}개. 기존 VERIFIED 228개는 재검색하지 않았습니다. 최신 비교 결과와 조회 한계는 문서 뒤 부록에 있습니다.'
intro=doc.add_paragraph(summary)
doc.paragraphs[2]._p.addprevious(intro._p)
doc.add_page_break()
doc.add_heading('추가 검증 — 최신 PSA 9·10 Population',level=1)
doc.add_paragraph('대상: 기존 REVIEW 32개와 NOT_FOUND 3개 PSA 규격. Daniel의 각 PSA ID별 마지막 관측행만 추출했습니다. 전체 시계열 분석과 역사 POP JSON 수집은 수행하지 않았습니다.')
doc.add_paragraph('Daniel 기준일은 모두 2026-10-17입니다. 아래 PokeDATA 값은 실제 페이지의 최신 Population 행 표시값이며, POP 유효 기준일은 공개되지 않아 UNKNOWN으로 기록했습니다. 관찰 시각은 기준일이 아닙니다. 업체 간 기준일 차이도 계산 불가(UNKNOWN)입니다. 원본 수집 시각과 후보별 관찰 시각 전체는 latest_pop_comparison.csv에 있습니다.')
doc.add_paragraph('각 수치 쌍은 PSA 9 / PSA 10 순서입니다. Δ = PokeDATA − Daniel. 음수·큰 차이·등급별 상반 방향은 그대로 기록했으며, 갱신 시차라고 단정하지 않았습니다. “미제공”은 로딩 완료된 표에 Population 행이 없었던 경우, “로딩 실패”는 데이터 패널이 끝나지 않은 경우입니다. 둘 다 0으로 대체하지 않았습니다.')
doc.add_paragraph('POP 수치만으로 동일 카드나 판본을 확정하지 않았습니다. 원본 Edition·초기 인쇄·Cheeks의 PSA 규격 대응이 해소되지 않아 VERIFIED 전환은 없습니다. 전체 상태: VERIFIED 228 / REVIEW 32 / NOT_FOUND 3. 아래 추가 검증 기록이 최신 판단이며, 앞의 전체 표는 카드별 수동 검토용입니다.')

def hyper(p,url,label):
    h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    r=OxmlElement('w:r');pr=OxmlElement('w:rPr');co=OxmlElement('w:color');co.set(qn('w:val'),'0563C1');pr.append(co);r.append(pr)
    t=OxmlElement('w:t');t.text=label;r.append(t);h.append(r);p._p.append(h)

t=doc.add_table(rows=1,cols=4);t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
widths=[1.25,2.45,1.65,1.85]
for col,w in zip(t.columns,widths):col.width=Inches(w)
for c,txt in zip(t.rows[0].cells,['순번 / PSA ID','PokeDATA 후보·판본','PSA 9 / PSA 10','판정·기준일·관찰']):
    c.text=txt
    for r in c.paragraphs[0].runs:r.bold=True
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EFEFEF');c._tc.get_or_add_tcPr().append(sh)
h=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(h)
borders=OxmlElement('w:tblBorders')
for side in ['top','left','bottom','right','insideH','insideV']:
    e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
t._tbl.tblPr.append(borders)
for r in comp:
    row=t.add_row();ns=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(ns)
    for c,w in zip(row.cells,widths):c.width=Inches(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    a,b,c,d=row.cells
    a.text=r['request_row']+' / '+r['psa_spec_id']+'\n'+r['card_name']
    url=r['candidate_url']
    b.text=''
    if url:
        hyper(b.paragraphs[0],url,r['pokedata_label'].replace(' / ','\n').replace('/', '\n',1))
        note=r['edition_variant_observation']
        if r['request_row'] in ['162','163','164','165']:b.add_paragraph('후보: 레어리티 기호 있음\n원본 초기 인쇄 구분 미확정')
        elif r['request_row']=='34':b.add_paragraph('1st Edition (연구 조건)\nCheeks의 PSA ID 대응 미확정')
        elif 'back' in r['image_check'].lower():b.add_paragraph('카드 뒷면만 표시 / 원본 Edition UNKNOWN')
        else:b.add_paragraph('원본 Edition·PSA 판본 대응 미확정')
    else:b.text='정확한 후보 미발견\n일본판 구성덱 001/019\n유사 영어판 대체 제외'
    c.text=f"Daniel {r['daniel_psa_9']} / {r['daniel_psa_10']}"
    if r['pokedata_psa_9']!='' and r['pokedata_psa_10']!='':
        c.add_paragraph(f"Poke {r['pokedata_psa_9']} / {r['pokedata_psa_10']}\nΔ {int(r['delta_psa_9']):+d} / {int(r['delta_psa_10']):+d}")
    elif 'loading' in r.get('pop_date_note','').lower():c.add_paragraph('Poke 로딩 실패\nΔ 계산 불가')
    else:c.add_paragraph(('Poke 미제공' if url else 'Poke 후보 없음')+'\nΔ 계산 불가')
    d.text=links[r['work_id']]['status']+' 유지\nDaniel 2026-10-17\nPoke 기준일 '+('UNKNOWN' if url else 'UNAVAILABLE')
    if r['pokedata_observed_at']:d.add_paragraph('관찰 '+r['pokedata_observed_at'].replace('T',' ').replace('+09:00',' KST'))
    if any(p['work_id']==r['work_id'] for p in pending):d.add_paragraph('POP 재시도 필요')
    for cell in row.cells:
        for p in cell.paragraphs:
            p.paragraph_format.space_after=Pt(2)
doc.add_paragraph('재개 시 codex_state/README.md와 pop_recheck_progress.csv를 읽어 첫 미완료 대상부터 진행합니다. 이미 완료한 28개와 기존 VERIFIED 228개를 다시 검색하지 않습니다.' if pending else '추가 검증 대상 35개 처리 완료. 판본 식별에 필요한 PSA 규격 라벨 또는 Daniel의 판본 매핑이 확보되기 전에는 REVIEW를 유지합니다.')
doc.core_properties.subject='전체 262개 표본 링크 검토 및 미확정 35개 PSA 규격의 최신 POP 추가 검증'
tmp=dest.with_suffix('.tmp.docx');doc.save(tmp);tmp.replace(dest)
shutil.copy2(dest,ROOT/'manual_review'/dest.name)
for name in ['make_pop_review.py','pop_recheck.py']:
    shutil.copy2(Path(__file__).with_name(name),S/name)
print(json.dumps({'docx':str(dest),'appendix_rows':len(comp),'pending':len(pending)},ensure_ascii=False))
