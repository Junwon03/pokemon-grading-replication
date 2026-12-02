"""Render the Korean report and the paired contrast figure from verified CSVs."""
import argparse
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
import pandas as pd
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
BLACK = '000000'
BLUE = '173B56'
TEAL = '007C76'
GRAY = '425262'
FONT = 'Apple SD Gothic Neo'
GROUPS = {'All': '전체', 'General': '일반', 'Promo': '프로모', 'EN': '영어판', 'JP': '일본판',
          'Paired_EN': '대응쌍 영어판', 'Paired_JP': '대응쌍 일본판'}


def value(row):
    return f'{row.estimate:.2f}'


def point_ci(row):
    return f'{row.estimate:.2f} [{row.lower:.2f}, {row.upper:.2f}]'


def values(rows):
    return f'{rows.estimate.min():.2f} ~ {rows.estimate.max():.2f}'


def make_figure(pair, output, font_path):
    output.mkdir(exist_ok=True)
    img = Image.new('RGB', (1920, 660), 'white')
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(font_path), 36)
    small = ImageFont.truetype(str(font_path), 30)
    label = ImageFont.truetype(str(font_path), 39)
    mini = ImageFont.truetype(str(font_path), 27)
    left, right = 565, 1510
    first, last = 110, 530

    def xpos(x):
        return round(left + (x + 15) * (right - left) / 30)

    for tick in range(-15, 16, 5):
        x = xpos(tick)
        draw.line((x, first, x, last), fill='#8999A3' if tick == 0 else '#DFE5E8', width=3 if tick == 0 else 2)
        draw.text((x, last + 18), str(tick), fill='#000000', font=small, anchor='mt')
    draw.text(((left+right)//2, 624), '영어판 - 일본판 (%p)', fill='#000000', font=font, anchor='ms')
    draw.text((1550, 88), '차이와 95% 구간', fill='#000000', font=small)
    for index, (metric, text) in enumerate([
        ('diff_short_9', 'PSA 9 미충당률'),
        ('diff_short_10', 'PSA 10 미충당률'),
        ('diff_gap', '두 등급의 미충당 격차'),
    ]):
        center = 172+144*index
        draw.text((18, center), text, fill='#000000', font=label, anchor='lm')
        for weight, offset, shade in [('observation', -24, BLUE), ('unit_equal', 24, TEAL)]:
            row = pair.loc[(weight, metric)]
            y = center+offset
            xlow, xhigh = xpos(row.lower), xpos(row.upper)
            x = xpos(row.estimate)
            draw.line((xlow, y, xhigh, y), fill='#'+shade, width=5)
            for end in (xlow, xhigh):
                draw.line((end, y-10, end, y+10), fill='#'+shade, width=3)
            if weight == 'observation':
                draw.ellipse((x-10,y-10,x+10,y+10), fill='#'+shade)
            else:
                draw.rectangle((x-9,y-9,x+9,y+9), fill='white', outline='#'+shade, width=4)
            draw.text((1550, y), point_ci(row), fill='#'+shade, font=mini, anchor='lm')
    draw.ellipse((18, 18, 38, 38), fill='#'+BLUE)
    draw.text((52, 28), '쌍·월 가중', fill='#'+BLUE, font=small, anchor='lm')
    draw.rectangle((292,18,312,38), fill='white', outline='#'+TEAL, width=4)
    draw.text((326, 28), '쌍 동일 가중', fill='#'+TEAL, font=small, anchor='lm')
    img.save(output/'Paired_Grade_Coverage_Contrasts.png', dpi=(300,300))


def styling(doc):
    page = doc.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = Cm(2)
    page.top_margin = Cm(1.65)
    page.bottom_margin = Cm(1.55)
    page.header_distance = page.footer_distance = Cm(.75)
    for name, size, line in [('Normal',10.6,1.18), ('Title',26,1.12), ('Subtitle',10.5,1.12),
                             ('Heading 1',17,1.15), ('Heading 2',12,1.14)]:
        s = doc.styles[name]
        s.font.name = FONT
        s.font.size = Pt(size)
        s.font.color.rgb = RGBColor.from_string(BLACK)
        rpr = s._element.get_or_add_rPr()
        rpr.rFonts.set(qn('w:eastAsia'), FONT)
        s.paragraph_format.space_after = Pt(6)
        s.paragraph_format.line_spacing = line
        if name == 'Title':
            ppr = s._element.get_or_add_pPr()
            for border in ppr.findall(qn('w:pBdr')):
                ppr.remove(border)
        if name in ('Heading 1','Heading 2'):
            s.paragraph_format.space_before = Pt(10)
    head = page.header.paragraphs[0]
    head.add_run('포켓몬 카드 인증비용 연구   |   최종 탐색적 후속 분석').font.size = Pt(8.2)
    foot = page.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    foot.add_run('2026년 12월   |   ').font.size = Pt(8.2)
    pno = OxmlElement('w:fldSimple')
    pno.set(qn('w:instr'), 'PAGE')
    foot._p.append(pno)


def paragraph(doc, text, small=False):
    p = doc.add_paragraph(text)
    if small:
        p.runs[0].font.size = Pt(9)
        p.runs[0].font.color.rgb = RGBColor.from_string(GRAY)
    return p


def heading(doc, text, level=1, new_page=False):
    h = doc.add_heading(text,level=level)
    h.paragraph_format.page_break_before = new_page
    return h


def table(doc, heads, rows, widths):
    t = doc.add_table(rows=1, cols=len(heads))
    t.autofit = False
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for column, width in zip(t.columns,widths):
        column.width = Cm(width)
    for i,vals in enumerate([heads,*rows]):
        row = t.rows[0] if i == 0 else t.add_row()
        props = row._tr.get_or_add_trPr()
        props.append(OxmlElement('w:cantSplit'))
        if i == 0:
            props.append(OxmlElement('w:tblHeader'))
        for j,(cell,s,width) in enumerate(zip(row.cells,vals,widths)):
            cell.width = Cm(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            bg = OxmlElement('w:shd')
            bg.set(qn('w:fill'), BLUE if i == 0 else 'EDF3F6' if i%2 else 'FFFFFF')
            cell._tc.get_or_add_tcPr().append(bg)
            p = cell.paragraphs[0]
            if j:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.1
            run = p.add_run(str(s))
            run.font.size = Pt(9.4)
            if i == 0:
                run.bold = True
                run.font.color.rgb = RGBColor.from_string('FFFFFF')
    return t


def build():
    data = ROOT/'results'
    groups = pd.read_csv(data/'Group_Coverage.csv').set_index(['group','weight','metric'])
    paired = pd.read_csv(data/'Paired_Coverage.csv').set_index(['weight','metric'])
    q = pd.read_csv(data/'Conditional_qstar.csv').set_index('group')
    contrast = pd.read_csv(data/'Unmatched_Gap_Contrasts.csv').set_index(['group','weight','excluded_month']).sort_index()
    month = pd.read_csv(data/'Leave_One_Month_Out.csv')
    diag = json.loads((data/'Validation.json').read_text())
    pair_diag = diag['pair']
    state_rows = pd.read_csv(data/'Pair_Membership.csv').status.value_counts()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', type=Path, default=Path('/System/Library/Fonts/AppleSDGothicNeo.ttc'))
    args = parser.parse_args()
    img_root = ROOT/'figures'
    make_figure(paired,img_root,args.font)
    doc = Document()
    styling(doc)
    doc.core_properties.title = '포켓몬 카드 인증비용 충당 격차'
    doc.core_properties.subject = '동일 카드 월과 영문 일문 대응쌍의 탐색적 분석'

    doc.add_paragraph('포켓몬 카드 인증비용 충당 격차',style='Title')
    doc.add_paragraph('동일 카드 월과 영문 일문 대응쌍의 탐색적 분석',style='Subtitle')
    paragraph(doc, 'PSA 9의 미충당률은 일반·프로모와 영어판·일본판에서 모두 PSA 10보다 높았다. '
              '같은 달에 비교한 영문·일문 대응쌍에서는 두 등급의 미충당률이 영어판에서 각각 더 낮았다. '
              '그 차이가 PSA 10에서 더 크게 나타나면서, 두 등급 간 순격차는 영어판에서 조금 더 컸다. '
              '다만 순격차의 크기는 쌍 가중에 민감했고 불확실성도 컸다.')

    heading(doc,'1  표본 재현과 그룹별 격차')
    paragraph(doc,'Strict Value Bulk 월말 공통표본 170종·1,982개 카드·월을 기존 비용 패널에서 재구성했다. '
              '2025년 1월부터 2026년 4월 사이 확인된 13개월이다. Raw 표시가격과 당시 공식료의 합계보다 낮은 행은 '
              'PSA 9 1,631건(82.29%), PSA 10 102건(5.15%)이었다. 기존 q* 유효 1,551건·중앙값 22.93%와 '
              '표시가격 역전 52건도 재현했다. 두 등급의 비율은 각 그룹에서 같은 카드·월을 분모로 사용한다.')
    headings = ['구성', '카드 / 카드·월', 'PSA 9 미달\n(%)', 'PSA 10 미달\n(%)',
                '격차 (관측 가중)\n%p [95% 구간]', '격차 (카드 동일)\n%p [95% 구간]']
    row_data = []
    for label in ('All','General','Promo','EN','JP'):
        o9 = groups.loc[(label,'observation','short_9')]
        row_data.append([GROUPS[label],f'{int(o9.units):,} / {int(o9.rows):,}',value(o9),
                         value(groups.loc[(label,'observation','short_10')]),
                         point_ci(groups.loc[(label,'observation','gap')]),
                         point_ci(groups.loc[(label,'unit_equal','gap')])])
    table(doc,headings,row_data,[2.05,2.75,2.1,2.1,4,4])
    paragraph(doc,'두 미달률은 카드·월 가중이다. 괄호 안의 구간은 카드 전체 월을 블록으로 복원추출한 2,000회 백분위 구간이다. '
              '카드 동일 가중은 먼저 카드 안의 월평균을 구하고 카드마다 동일하게 반영한다.',True)
    paragraph(doc,'프로모 격차는 일반보다 카드·월 가중에서 7.83%p, 카드 동일 가중에서 10.55%p 작았다. '
              '프로모는 PSA 9의 미충당률이 70.59%로 일반의 83.51%보다 낮았다. Raw 가격 중앙값도 프로모 $58.19, '
              '일반 $8.42로 구성 차이가 컸다. 프로모가 22종에 그치므로 차이의 크기는 제한적으로 해석한다.')
    paragraph(doc,'영어판 전체의 등급 격차는 일본판보다 카드·월 가중에서 10.61%p, 카드 동일 가중에서 9.95%p 컸다. '
              '이 비교에는 카드 유형과 관측 월의 차이가 남으므로, 일반 카드끼리 같은 달에 비교한 다음 결과가 더 직접적인 대비다.')

    heading(doc,'2  같은 대응쌍 안의 영문 일문 비교',new_page=True)
    paragraph(doc,f'최종 명부의 일반 카드 85쌍 중 68쌍에서 같은 월말에 두 언어판이 동일 공식료와 양 등급 가액 조건을 '
              f'충족했다. 총 819쌍·월이다. 나머지 {85-pair_diag["common_pairs"]}쌍은 '
              '한쪽 또는 양쪽 언어판에서 공통표본 요건을 충족한 카드·월을 확보하지 못했다. '
              '매칭 키는 명부의 Pair ID, 카드 식별자, 월말 날짜와 요금 근거를 대조했다.')
    ph = ['같은 쌍·월의 지표', '영어판\n쌍·월 가중', '일본판\n쌍·월 가중',
          'EN − JP\n쌍·월 가중', 'EN − JP\n쌍 동일 가중']
    prows = [
        [title, value(paired.loc[('observation',f'{key}_EN')]), value(paired.loc[('observation',f'{key}_JP')]),
         point_ci(paired.loc[('observation','diff_'+key)]), point_ci(paired.loc[('unit_equal','diff_'+key)])]
        for key,title in [('short_9','PSA 9 미충당률'),('short_10','PSA 10 미충당률'),('gap','등급 간 미충당 격차')]
    ]
    table(doc,ph,prows,[4.15,2.2,2.2,4.25,4.2])
    paragraph(doc,'미충당률은 %, 격차와 EN − JP는 %p다. 구간은 양 언어판과 공통 월을 함께 보존한 대응쌍 블록 백분위 구간이다. '
              '쌍 동일 가중에서는 쌍마다 공통 월 평균을 먼저 구한다.',True)
    doc.add_picture(str(img_root/'Paired_Grade_Coverage_Contrasts.png'),width=Cm(17))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph(doc,'그림 1. 같은 일반 카드 대응쌍과 동일 월에서 비교한 미충당률 차이. '
              '점은 추정치, 선은 95% 백분위 구간이다. 68쌍·819쌍·월을 사용했다.',True)
    assert state_rows.get('one_or_both_sides_without_eligible_rows',0) == 17
    paragraph(doc,'같은 쌍·월에서는 PSA 9의 미충당률 차이가 영어판 −2.93%p, PSA 10은 −7.94%p였다. '
              '전체 EN·JP 비교에서 PSA 9가 영어판에서 더 자주 미충당됐던 패턴이 대응표본에서는 방향을 바꿨다. '
              '두 등급의 차이가 상쇄되어 순격차는 +5.01%p, 쌍 동일 가중에서는 +2.94%p였다. '
              '819쌍·월 중 격차가 영어판에서 더 큰 경우는 121건, 같은 경우는 624건(76.19%), 더 작은 경우는 74건이었다.')
    paragraph(doc,'대응시켜도 판본과 시장은 서로 다르다. 대응표본의 Raw 표시가격 중앙값은 영어판 $8.42, 일본판 $6.59였다. '
              '쌍·월 EN/JP Raw 비율 중앙값은 1.25(IQR 0.81~1.90)였다. 전체 비교와 대응 비교의 차이는 '
              '일반 카드와 공통 월로 제한한 결과를 함께 반영한다.')

    heading(doc,'3  월 민감도와 조건부 손익분기 분모',new_page=True)
    paragraph(doc,'실제 관측 13개월을 하나씩 뺀 뒤 같은 가중치와 대비를 계산했다. '
              '모든 주 비교가 최소 표본 기준을 유지했다. 대응쌍 순격차는 2026년 2월을 뺄 때 가장 작았고 '
              '2025년 2월을 뺄 때 가장 컸다. 쌍 재표집 구간은 쌍의 구성 변이에 대한 결과이고, '
              '월 제외 범위는 특정 월에 대한 민감도를 보여준다. 둘 다 달력상 공통 충격을 별도로 식별하지 못한다.')
    rates = []
    for display,g,m in [('전체 등급 격차','All','gap'),('프로모 − 일반','Promo-General','diff_gap'),
                        ('EN − JP 전체','EN-JP','diff_gap'),('EN − JP 대응쌍','Paired','diff_gap')]:
        spans=[]
        for w in ('observation','unit_equal'):
            if g in ('Promo-General','EN-JP'):
                part = contrast.loc[(g,w)].drop(index='none')
            else:
                part = month.loc[month.group.eq(g) & month.metric.eq(m) & month.weight.eq(w)]
            spans.append(values(part[part.support]))
        rates.append([display,*spans])
    table(doc,['월 제외 시 격차 (%p)','관측 가중 범위','카드 또는 쌍 동일 가중 범위'],rates,[5.5,5.4,6.1])
    paragraph(doc,'Raw $25 미만과 $25~100 미만의 관측 가중 격차는 75.54%p와 82.51%p였다. '
              '카드 동일 가중에서는 73.72%p와 70.90%p로 순서가 뒤집혔다. '
              '$100 이상 두 구간과 발행시기 셀은 자료 지원이 제한되어 표본 구성만 보존했다.',True)
    heading(doc,'조건부 최소 PSA 10 확률',level=2)
    qrows=[]
    for label in GROUPS:
        v = q.loc[label]
        spread = ('기준 미달' if pd.isna(v.q_median_pct) else
                  f'{v.q_median_pct:.2f} [{v.q_p25_pct:.2f}, {v.q_p75_pct:.2f}]')
        qrows.append([GROUPS[label],f'{int(v.q_valid_rows):,} / {int(v.total_rows):,}',int(v.q_valid_units),spread])
    table(doc,['구성','유효 행 / 전체 행','유효 카드','중앙값 [사분위 범위] (%)'],qrows,[4.1,4.2,3.0,5.7])
    paragraph(doc,'q*의 유효 조건은 PSA 9 미충당·PSA 10 충당과 양의 등급 가격차다. 유효 카드 20종과 100행을 모두 확보한 경우에만 분포를 제시했다. '
              '프로모는 131행이 유효하지만 19종에 그쳤다. 대응쌍에서 두 언어판 모두 유효한 것은 62쌍·583쌍·월이며, '
              '표의 두 중앙값은 각 언어의 별도 조건부 분모다.',True)
    heading(doc,'원고 반영 권고',level=2)
    paragraph(doc,'핵심 추가 정보는 대응표본에서 PSA 9 차이의 방향이 바뀌고, PSA 10의 차이가 남으면서 순격차가 작아졌다는 점이다. '
              '이 패턴을 보충자료 표 한 장으로 싣고, 본문에는 집단 전반의 등급 비대칭과 대응 비교를 한두 문장으로 언급하는 구성이 적절하다. '
              '표시가격과 공식료를 비교한 기술분석이므로 실제 감정 성과나 비용선의 하방 효과에 대한 기존 해석은 그대로 적용된다.')
    doc.save(ROOT/'Pokemon_C_Heterogeneity_Analysis_KO.docx')

    # One flat, editable table for paper or supplementary use.
    rows = []
    def cols(row):
        return row.estimate, row.lower, row.upper
    for k in ('All','General','Promo','EN','JP'):
        v = groups.loc[(k,'observation','short_9')]
        rows.append(['A',GROUPS[k],int(v.units),int(v.rows),v.estimate,
                     groups.loc[(k,'observation','short_10')].estimate,
                     *cols(groups.loc[(k,'observation','gap')]),*cols(groups.loc[(k,'unit_equal','gap')])])
    for lang in ('EN','JP'):
        rows.append(['B',GROUPS['Paired_'+lang],68,819,paired.loc[('observation','short_9_'+lang)].estimate,
                     paired.loc[('observation','short_10_'+lang)].estimate,
                     *cols(paired.loc[('observation','gap_'+lang)]),*cols(paired.loc[('unit_equal','gap_'+lang)])])
    rows.append(['B','대응쌍 EN − JP',68,819,paired.loc[('observation','diff_short_9')].estimate,
                 paired.loc[('observation','diff_short_10')].estimate,
                 *cols(paired.loc[('observation','diff_gap')]),*cols(paired.loc[('unit_equal','diff_gap')])])
    numeric = ['obs_gap','obs_gap_lo','obs_gap_hi','equal_gap','equal_gap_lo','equal_gap_hi']
    pd.DataFrame(rows,columns=['panel','group','units','rows','obs_psa9','obs_psa10',*numeric]).to_csv(
        data/'Manuscript_Table.csv',index=False,encoding='utf-8-sig',float_format='%.6f')


if __name__ == '__main__':
    build()
