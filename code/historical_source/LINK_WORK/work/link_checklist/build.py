"""Create a user-editable paired link checklist without changing research state."""
import csv,hashlib,json,zipfile
from collections import defaultdict,Counter
from pathlib import Path
from urllib.parse import unquote_plus,urlsplit
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches,Mm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from lxml import etree

P=Path(__file__).resolve().parents[2]; W=Path(__file__).resolve().parent
OUT=P/'outputs'; TARGET=OUT/'PokeDATA_Paired_Link_Checklist.docx'
INPUT=OUT/'main_analysis_membership.csv'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
protected={str(p):sha(p) for p in OUT.iterdir() if p.is_file() and p!=TARGET}
with INPUT.open(encoding='utf-8-sig',newline='') as f:cards=list(csv.DictReader(f))
pairs=defaultdict(dict)
for c in cards:
    if c['pair_id'] and c['psa_spec_id']!='544077':pairs[c['pair_id']][c['language']]=c
main=[(k,v) for k,v in sorted(pairs.items()) if all(c['main_analysis_included']=='YES' for c in v.values())]
excluded=[(k,v) for k,v in sorted(pairs.items()) if not all(c['main_analysis_included']=='YES' for c in v.values())]
promos={lang:[c for c in cards if c['language']==lang and c['exclusion_reason_code']=='PROMO_OUTSIDE_MAIN_RESEARCH_SCOPE'] for lang in ['English','Japanese']}
alternate=next(c for c in cards if c['psa_spec_id']=='544077')
assert len(cards)==263 and len(main)==115 and len(excluded)==3
assert all(len(v)==2 and set(v)=={'English','Japanese'} for _,v in main+excluded)
assert all(len(v)==13 for v in promos.values())

doc=Document(); sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.left_margin=Mm(16);sec.right_margin=Mm(16);sec.top_margin=Mm(15);sec.bottom_margin=Mm(15)
sec.header_distance=Mm(6);sec.footer_distance=Mm(6)
WIDTH=(sec.page_width-sec.left_margin-sec.right_margin)/914400
FONT='Arial'; EAST='Apple SD Gothic Neo'
for name in ['Normal','Title','Heading 1','Heading 2','Caption']:
    s=doc.styles[name];s.font.name=FONT;s.font.color.rgb=RGBColor(0,0,0)
    s.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),EAST)
    s.paragraph_format.space_after=Pt(6);s.paragraph_format.line_spacing=1.08
doc.styles['Normal'].font.size=Pt(10.5)
doc.styles['Title'].font.size=Pt(20);doc.styles['Title'].font.bold=True
doc.styles['Title'].paragraph_format.space_after=Pt(10)
doc.styles['Heading 1'].font.size=Pt(14);doc.styles['Heading 1'].paragraph_format.space_before=Pt(12)
doc.styles['Heading 1'].paragraph_format.space_after=Pt(7)
doc.core_properties.title='PokeDATA 영문판 일본판 링크 확인표'
doc.core_properties.subject='사용자가 링크를 직접 확인하고 최종 수집 목록을 결정하기 위한 확인표'
doc.core_properties.author='';doc.core_properties.keywords='PokeDATA, link review, paired cards'

def font(run,size=10,bold=False,color='000000'):
    run.font.name=FONT;run.font.size=Pt(size);run.font.bold=bold;run.font.color.rgb=RGBColor.from_string(color)
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),EAST)
    return run
def para(cell,text='',size=9,color='000000',bold=False,new=False):
    p=cell.add_paragraph() if new else cell.paragraphs[0]
    p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(1)
    p.paragraph_format.line_spacing=1.08
    if text:font(p.add_run(text),size,bold,color)
    return p
def hyperlink(p,text,url):
    h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    h.set(qn('w:history'),'1');r=OxmlElement('w:r');pr=OxmlElement('w:rPr')
    for tag,attrs in [('rFonts',{'ascii':FONT,'hAnsi':FONT,'eastAsia':EAST}),('color',{'val':'155B9E'}),('sz',{'val':'21'}),('b',{}),('u',{'val':'single'})]:
        e=OxmlElement('w:'+tag)
        for k,v in attrs.items():e.set(qn('w:'+k),v)
        pr.append(e)
    r.append(pr);t=OxmlElement('w:t');t.text=text;r.append(t);h.append(r);p._p.append(h)

shown=[]; link_expected=[]; blank_cells=[]
def fill_card(cell,c,show_flags=True):
    shown.append(c['work_id']);url=c['analysis_selected_url']
    path=urlsplit(url).path.split('/') if url else []
    title=unquote_plus(path[-1]) if url else c['card_name']+' '+c['card_number']
    set_name=unquote_plus(path[-2]) if url else c['set_name']
    p=para(cell)
    if url:
        hyperlink(p,title,url);link_expected.append((c['work_id'],url,title))
    else:font(p.add_run(title),10.5,True)
    para(cell,set_name,size=9,new=True)
    number=c['card_number'] if c['card_number']!='Unnumbered' else '번호 없음'
    para(cell,f'원본 {number}  ·  PSA {c["psa_spec_id"]}',size=8.3,color='555555',new=True)
    flags=[]
    if not url:flags.append('PokeDATA 링크 미발견')
    if show_flags and c['main_analysis_included']=='YES' and c['language']=='Japanese':
        if c['exact_psa_mapping_confirmed']=='NO':flags.append('PSA 판본 미확정')
        if c['latest_pop_status']=='POP_CONFLICT':flags.append('POP 수치 차이 검토')
        elif c['latest_pop_status']=='POP_NOT_DISPLAYED':flags.append('Population 미표시')
    if flags:para(cell,' · '.join(flags),size=8.2,color='8A4B11',new=True)

def table(headers,widths):
    t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for col,w in zip(t.columns,widths):col.width=Inches(w)
    pr=t._tbl.tblPr
    borders=OxmlElement('w:tblBorders')
    for edge in ['top','left','bottom','right','insideH','insideV']:
        e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
    pr.append(borders)
    mar=OxmlElement('w:tblCellMar')
    for edge,val in [('top',90),('bottom',85),('left',100),('right',100)]:
        e=OxmlElement('w:'+edge);e.set(qn('w:w'),str(val));e.set(qn('w:type'),'dxa');mar.append(e)
    pr.append(mar)
    row=t.rows[0];trpr=row._tr.get_or_add_trPr();trpr.append(OxmlElement('w:tblHeader'))
    for c,h,w in zip(row.cells,headers,widths):
        c.width=Inches(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E8F0F7');c._tc.get_or_add_tcPr().append(sh)
        p=para(c,h,size=9.5,bold=True);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    return t
def body_row(t,widths):
    r=t.add_row();trpr=r._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
    for c,w in zip(r.cells,widths):c.width=Inches(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    return r
def blank(c):
    p=para(c);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing=1.15
    blank_cells.append(c)
def pairs_table(rows):
    widths=[.67,(WIDTH-.67-.55)/2,(WIDTH-.67-.55)/2,.55]
    t=table(['Pair ID','영문판 이름과 링크','일본판 이름과 링크','확인'],widths)
    for k,v in rows:
        r=body_row(t,widths);p=para(r.cells[0],k,size=7.5);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        fill_card(r.cells[1],v['English']);fill_card(r.cells[2],v['Japanese']);blank(r.cells[3])
    return t
def individual_table(rows,label):
    widths=[.67,WIDTH-.67-.55,.55];t=table(['원본 번호',label,'확인'],widths)
    for c in rows:
        r=body_row(t,widths);p=para(r.cells[0],c['request_row'],size=9);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        fill_card(r.cells[1],c,False);blank(r.cells[2])
        for cell in r.cells:
            mar=OxmlElement('w:tcMar')
            for edge in ['top','bottom']:
                e=OxmlElement('w:'+edge);e.set(qn('w:w'),'60');e.set(qn('w:type'),'dxa');mar.append(e)
            cell._tc.get_or_add_tcPr().append(mar)
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.02
    return t

doc.add_paragraph('PokeDATA 영문판 일본판 링크 확인표','Title')
p=doc.add_paragraph('주 분석 후보 115쌍 230장  ·  2026년 11월 1일 기준')
for r in p.runs:font(r,10,color='444444')
doc.add_paragraph('카드 이름을 누르면 PokeDATA 상세 페이지가 열립니다. 한 줄의 영문판과 일본판을 모두 확인하고 문제가 없으면 오른쪽 빈 확인란에 숫자 0 하나만 입력해 주세요.')
doc.add_paragraph('문제가 있는 줄은 공란으로 두고 해당 줄에 메모해 주세요. POP 차이와 판본 미확정 표시는 기존 검증 메모입니다. 사용자 확인 후 최종 수집 목록을 정하며, 현재 후보 목록은 유지합니다.')
doc.add_paragraph('프로모 26장은 뒤에 언어별로 정리했습니다. 기존 제외 3쌍과 Red Cheeks 대체판본도 별도 참고 구역에 있습니다.')
doc.add_paragraph('주 분석 후보 115쌍','Heading 1')
main_t=pairs_table(main)

h=doc.add_paragraph('기존 제외 카드 참고 확인','Heading 1');h.paragraph_format.page_break_before=True
doc.add_paragraph('아래 3쌍은 일본판의 정확한 PokeDATA 링크가 없어 기존 주 분석에서 제외한 항목입니다. 확보된 영문판 링크를 보존했으며, 이 표의 확인 표시만으로 후보 목록을 변경하지 않습니다.')
excluded_t=pairs_table(excluded)
doc.add_paragraph('영문판 Pikachu 대체 인쇄 변형','Heading 2')
doc.add_paragraph('주 분석의 PAIR-034는 Yellow Cheeks PSA 745575입니다. 아래 Red Cheeks PSA 544077는 대체 인쇄 변형으로 별도 보존하며 두 규격의 POP을 합산하지 않습니다.')
alternate_t=individual_table([alternate],'영문판 대체 인쇄 변형 이름과 링크')

h=doc.add_paragraph('영문판 프로모 카드 13장','Heading 1');h.paragraph_format.page_break_before=True
doc.add_paragraph('프로모는 현재 주 분석 후보에서 제외되어 있습니다. 각 카드의 링크를 개별 확인하고 문제가 없으면 해당 빈 확인란에 0을 입력해 주세요.')
promo_en_t=individual_table(promos['English'],'영문판 프로모 이름과 링크')
h=doc.add_paragraph('일본판 프로모 카드 13장','Heading 1');h.paragraph_format.page_break_before=True
doc.add_paragraph('일본판 프로모를 개별 확인하는 목록입니다. 앞의 영문판 프로모와 행 순서로 대응시키지 않습니다.')
promo_jp_t=individual_table(promos['Japanese'],'일본판 프로모 이름과 링크')

footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
font(footer.add_run('PokeDATA 링크 확인표  |  '),8,color='666666')
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)

for root in [doc.element,doc.styles.element]:
    for e in list(root.iter(qn('w:pBdr'))):e.getparent().remove(e)
assert len(shown)==263 and set(shown)=={c['work_id'] for c in cards} and len(set(shown))==263
assert len(blank_cells)==145 and all(c.text=='' for c in blank_cells)
assert len(link_expected)==260
doc.save(TARGET)
with zipfile.ZipFile(TARGET) as z:
    xml=etree.fromstring(z.read('word/document.xml')); ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    assert len(xml.xpath('//w:hyperlink',namespaces=ns))==260
    assert not xml.xpath('//w:documentProtection',namespaces=ns)
    assert not b'\xe2\x80\x8b' in z.read('word/document.xml')
    relationships=etree.fromstring(z.read('word/_rels/document.xml.rels'))
    targets={e.get('Id'):e.get('Target') for e in relationships}
    ns['r']='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    actual=[(targets[e.get(qn('r:id'))],''.join(e.xpath('.//w:t/text()',namespaces=ns))) for e in xml.xpath('//w:hyperlink',namespaces=ns)]
    assert actual==[(u,t) for _,u,t in link_expected]
assert all(sha(Path(p))==h for p,h in protected.items())
audit=dict(document=str(TARGET),main_pairs=115,main_cards=230,excluded_reference_pairs=3,alternate_prints=1,
    english_promos=13,japanese_promos=13,total_original_samples=262,total_psa_specs=263,clickable_card_links=260,
    links_not_found=3,blank_confirmation_cells=145,all_confirmation_cells_blank=True,
    existing_files_unchanged=True,history_collection_performed=False,render_qa_pending=True,
    input_sha256=sha(INPUT),document_sha256=sha(TARGET))
(W/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(audit,ensure_ascii=False,indent=2))
