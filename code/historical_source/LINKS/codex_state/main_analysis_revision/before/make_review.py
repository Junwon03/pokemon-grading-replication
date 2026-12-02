import csv,shutil,sys
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime
from zoneinfo import ZoneInfo
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from urllib.parse import unquote_plus

ROOT=Path('@DESKTOP@/PokeDATA_Link_Verification')
STATE=ROOT/'codex_state'
OUT=Path('@CODEX_PROJECTS@/2026-10-31/csv-daniel-collectholo-6-psa-population/outputs')
def read(name):return list(csv.DictReader(open(STATE/name,encoding='utf-8-sig')))
cards=read('source_cards.csv');links={r['work_id']:r for r in read('verified_links.csv')}
groups=defaultdict(list)
for c in cards:groups[c['request_row']].append(c)
assert len(groups)==262 and len(cards)==263
doc=Document();sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.top_margin=sec.bottom_margin=Inches(.6);sec.left_margin=sec.right_margin=Inches(.65)
for sn in ['Normal','Title','Heading 1']:
    s=doc.styles[sn];s.font.name='Arial';s.font.size=Pt(10)
    s.font.color.rgb=RGBColor(0,0,0);s.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Apple SD Gothic Neo')
    for attr in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
        s.element.get_or_add_rPr().rFonts.attrib.pop(qn('w:'+attr),None)
    for b in s.element.xpath('./w:pPr/w:pBdr'):b.getparent().remove(b)
doc.styles['Title'].font.size=Pt(18)
doc.styles['Normal'].paragraph_format.space_after=Pt(2)
doc.styles['Normal'].paragraph_format.line_spacing=1.08
doc.add_paragraph('PokeDATA 262개 표본 링크 검토',style='Title')
counts=Counter(r['status'] for r in links.values())
stamp=datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds')
doc.add_paragraph(f'갱신 {stamp}\n연구 표본 262개 / PSA 규격 263개\n'+ ' / '.join(f'{k} {counts.get(k,0)}' for k in ['VERIFIED','REVIEW','NOT_FOUND','PENDING']))
doc.add_paragraph('전체 검색과 상세 페이지 대조를 마쳤습니다. Daniel 원본 정보와 링크를 확인하고 오른쪽 확인란에 표시해 주세요. VERIFIED는 확인한 링크, REVIEW는 미확정 후보, NOT_FOUND는 기록한 검색 범위에서 정확한 페이지를 찾지 못한 항목입니다.')
doc.add_paragraph('원본의 Edition과 인쇄 변형은 모든 항목에서 UNKNOWN입니다. 아래 판본 정보는 사이트 확인 정보 또는 명시된 연구 설계 조건입니다. 영어 Base Set·Jungle·Fossil은 연구 설계에 따라 1st Edition을 선택합니다. 34번 Pikachu의 PSA 규격 두 개는 하나의 표본 아래 구별합니다.')
doc.add_paragraph('카드 이미지는 원본 이미지가 제공되지 않아 원본 메타데이터와 대조했습니다. 파란 링크를 클릭하면 상세 페이지가 열립니다. 전체 URL, 검색 범위와 상세 근거는 codex_state의 CSV에 보존했습니다.')
foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
foot.add_run('PokeDATA 링크 검토  |  ')
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');foot._p.append(fld)
table=doc.add_table(rows=1,cols=4);table.alignment=WD_TABLE_ALIGNMENT.CENTER;table.autofit=False
widths=[.8,2.3,2.65,1.45]
for c,w in zip(table.columns,widths):c.width=Inches(w)
for c,t in zip(table.rows[0].cells,['순번 및 PSA ID','Daniel 원본','PokeDATA 검증 결과','사용자 확인']):
    c.text=t
    for r in c.paragraphs[0].runs:r.bold=True
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EFEFEF');c._tc.get_or_add_tcPr().append(sh)
rep=OxmlElement('w:tblHeader');table.rows[0]._tr.get_or_add_trPr().append(rep)
borders=OxmlElement('w:tblBorders')
for side in ['top','left','bottom','right','insideH','insideV']:
    edge=OxmlElement('w:'+side);edge.set(qn('w:val'),'single');edge.set(qn('w:sz'),'4');edge.set(qn('w:color'),'D9D9D9');borders.append(edge)
table._tbl.tblPr.append(borders)

def hyper(p,url,label):
    link=OxmlElement('w:hyperlink');link.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    run=OxmlElement('w:r');pr=OxmlElement('w:rPr');co=OxmlElement('w:color');co.set(qn('w:val'),'0563C1');pr.append(co)
    u=OxmlElement('w:u');u.set(qn('w:val'),'single');pr.append(u);run.append(pr)
    tx=OxmlElement('w:t');tx.text=label;run.append(tx);link.append(run);p._p.append(link)

def reason(seq,r):
    if (STATE/'pop_recheck_manifest.json').exists() and r['work_id'] in __import__('json').loads((STATE/'pop_recheck_manifest.json').read_text())['scope']:
        if r['status']=='NOT_FOUND':return '일본판 구성덱 001/019를 재검색했으나 정확한 페이지를 찾지 못했습니다. 유사 영어판은 제외했습니다. Daniel 최신 POP과 검색 근거는 부록 및 비교 CSV에 기록했습니다.'
        if seq=='34':return '두 PSA ID의 Red/Yellow Cheeks 대응이 원본에 없습니다. 두 후보의 POP을 각각 비교했지만 수치만으로 대응을 확정하지 않았습니다. 상세 비교는 부록을 참조하세요.'
        if seq in ['162','163','164','165']:return '원본은 Unnumbered이며 사이트 번호는 도감 번호입니다. 후보 스캔의 레어리티 기호는 확인했지만 원본의 초기 인쇄 구분은 미확정입니다. 추가 POP 확인은 부록을 참조하세요.'
        if seq=='156':return '009 후보의 그림은 일치하지만 Holofoil 9 후보는 카드 뒷면만 표시됩니다. 원본 Edition도 없어 PSA 판본 대응은 미확정입니다. POP 비교는 부록을 참조하세요.'
        if seq=='140':return '제목은 1st Edition이나 스캔의 판본 마크는 뚜렷하지 않습니다. 원본 Edition도 UNKNOWN입니다. 최신 POP에 큰 차이가 있어 부록에 별도 기록했습니다.'
        if seq in ['142','143','144','147','149']:return '1st Edition과 Unlimited 상세를 모두 재확인했습니다. 동일한 앞면 스캔이 쓰이고 Unlimited POP은 제공되지 않아 판본 대응은 미확정입니다. 비교는 부록을 참조하세요.'
        return '카드명·세트·번호·일본어와 후보 이미지를 재확인했습니다. 원본 Edition UNKNOWN으로 PSA 규격의 판본 대응은 미확정입니다. 최신 POP 추가 검증 결과는 부록을 참조하세요.'
    if seq=='34':return '두 PSA 규격의 Red/Yellow Cheeks 대응이 원본에 없습니다. Red Cheeks 페이지의 제목과 이미지도 충돌합니다. PSA 규격 라벨 또는 Daniel 매핑이 필요합니다.'
    if r['status']=='NOT_FOUND':return '카드명 전체 검색과 일본판 세트 목록에서 해당 덱의 001/019 페이지를 찾지 못했습니다. 유사 영어판은 제외했습니다. 사이트 미등재를 단정하지 않습니다.'
    if seq in ['162','163','164','165']:return '원본은 Unnumbered이며 사이트 번호는 도감 번호입니다. 원본에 무레어리티 등 초기 인쇄 구분이 없어 PSA 규격 라벨 확인이 필요합니다.'
    if seq=='154':return '원본과 페이지 제목 모두 Edition을 특정하지 않습니다. 046/070과 그림은 일치하나 정확한 PSA 판본 대응은 미확정입니다.'
    if seq=='156':return '두 후보 상세를 열었습니다. 009는 그림이 일치하지만 Holofoil 9는 카드 뒷면만 표시됩니다. 원본 Edition도 없어 PSA 판본 대응이 미확정입니다.'
    if 'Unlimited candidates' in r['pokedata_edition']:return '1st Edition 상세와 이미지를 확인했습니다. Unlimited는 세트 목록에서 관찰한 후보입니다. 원본 Edition이 없어 PSA 규격 라벨 또는 Daniel 매핑이 필요합니다.'
    return '1st Edition 후보의 이름·세트·번호·일본어·이미지는 일치합니다. 원본 Edition이 없어 이 PSA 규격의 판본인지는 미확정입니다. PSA 규격 라벨 또는 Daniel 매핑이 필요합니다.'

for seq,cs in groups.items():
    row=table.add_row();cells=row.cells
    for ce,w in zip(cells,widths):
        ce.width=Inches(w);ce.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        tcpr=ce._tc.get_or_add_tcPr();m=OxmlElement('w:tcMar')
        for side in ['top','left','bottom','right']:
            a=OxmlElement('w:'+side);a.set(qn('w:w'),'80');a.set(qn('w:type'),'dxa');m.append(a)
        tcpr.append(m)
    nosplit=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(nosplit)
    cells[0].text=seq+'\n'+'\n'.join(c['psa_spec_id'] for c in cs)
    c=cs[0]
    cells[1].text='\n'.join([c['card_name'],c['set_name'],c['card_number'],c['language']])
    cells[2].text=''
    for j,c in enumerate(cs):
        r=links[c['work_id']];p=cells[2].paragraphs[0] if j==0 else cells[2].add_paragraph()
        p.add_run((f"PSA {c['psa_spec_id']} " if len(cs)>1 else '')+r['status']).bold=True
        if r['status']=='PENDING':p.add_run('\n미검색 / 판본 UNKNOWN')
        else:
            edition=r['pokedata_edition']
            if 'design rule' in edition:edition='1st Edition (연구 설계 조건)'
            elif edition.startswith('UNKNOWN'):edition='Edition UNKNOWN'
            elif edition=='Not labeled; no Edition assigned':edition='Edition 표기 없음'
            elif edition.startswith('1st Edition and Unlimited'):edition='1st Edition / Unlimited 후보'
            elif edition.startswith('1st Edition'):edition='1st Edition 후보 (원본 UNKNOWN)'
            elif edition.startswith('Not assigned'):edition='Edition 지정 안 함'
            if edition or r['pokedata_variant']:p.add_run('\n'+' / '.join(x for x in [edition,r['pokedata_variant']] if x))
            if r['verified_url']:
                p.add_run('\n');hyper(p,r['verified_url'],'VERIFIED 카드 상세 페이지')
                p.add_run('\n'+r['pokedata_set']+' / '+r['pokedata_number']+' '+r['pokedata_name'])
            elif r['candidate_urls']:
                for n,url in enumerate(r['candidate_urls'].split(' | '),1):
                    p.add_run('\n');hyper(p,url,f'REVIEW 후보 {n}')
                    p.add_run(' '+unquote_plus(url.rsplit('/',1)[-1]))
            if r['status']=='REVIEW':p.add_run('\n미확정: '+reason(seq,r))
            elif r['status']=='NOT_FOUND':p.add_run('\n검색 범위: '+reason(seq,r))
    cells[3].text='□ 일치\n□ 불일치\n□ 보류\n수정 URL 또는 메모\n________________\n________________'

doc.core_properties.title='PokeDATA 262개 표본 링크 검토'
doc.core_properties.subject='Daniel 원본 262개 연구 표본과 PokeDATA 상세 페이지 대조'
doc.core_properties.author=''
dest=ROOT/'manual_review/PokeDATA_262_Link_Review.docx'
tmp=dest.with_suffix('.tmp.docx');doc.save(tmp);tmp.replace(dest)
assert len(doc.tables[0].rows)==263
OUT.mkdir(exist_ok=True);shutil.copy2(dest,OUT/dest.name)
shutil.copy2(__file__,STATE/'make_review.py')
shutil.copy2(Path(__file__).parent/'save_page.py',STATE/'save_page.py')
print(dest)
