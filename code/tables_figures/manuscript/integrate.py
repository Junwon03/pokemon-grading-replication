"""Integrate frozen C results into the existing CIJ source DOCX packages."""
import argparse
from copy import deepcopy
from hashlib import file_digest
import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

DESKTOP = Path('@MANUSCRIPT@')
C = DESKTOP / 'Final_Extension_Feasibility' / 'C_Final_Analysis'
WORK = Path(__file__).resolve().parent
MAIN_OLD = 'Pokemon_CIJ_Manuscript_KO_v7.docx'
SI_OLD = 'Pokemon_CIJ_Supporting_Information_KO_v1.1.docx'
MAIN_NEW = 'Pokemon_CIJ_Manuscript_KO_v7.1.docx'
SI_NEW = 'Pokemon_CIJ_Supporting_Information_KO_v1.2.docx'
S6 = 'S6. 등급별 비용 충당 구조의 이질성과 영문·일문 대응쌍 비교'
CAPTION = 'Table S26  카드 유형별 비용 미충당률 및 영문·일문 대응쌍 비교'

METHOD = ('기존 전체 결과를 확인한 뒤 설계한 탐색적 후속 기술분석에서도 Strict Value Bulk의 동일 170종·1,982개 '
          '카드·월을 사용했다. 일반·프로모 및 영어판·일본판의 등급별 미충당률을 비교하고, 같은 월에 동일 공식료가 '
          '적용된 영문·일문 일반 카드 대응쌍을 별도로 살폈다. 관측 가중치와 카드 또는 대응쌍 동일 가중치를 적용한 결과를 '
          '함께 제시한다. 카드·대응쌍 단위 블록 부트스트랩과 월 제외 민감도 분석의 세부 방법은 보충자료 S6에 제시한다.')
RESULT = ('전체 공통표본의 미충당률을 재현했으며, 일반·프로모와 영어판·일본판 모두에서 PSA 9 미충당률이 PSA 10보다 '
          '높았다. 동일 월·공식료로 비교한 일반 카드 68쌍·819쌍·월에서는 두 등급 모두 영어판의 미충당률이 더 낮았다. '
          'PSA 9의 영어판−일본판 차이는 전체 비교의 +4.74%p에서 대응쌍 비교의 −2.93%p로 바뀌었다. '
          '두 등급 간 미충당 격차의 언어판별 차이는 쌍·월 가중에서 +5.01%p, 쌍 동일 가중에서 +2.94%p였으며 '
          '두 95% 블록 부트스트랩 구간은 0을 포함했다(보충자료 S6, Table S26).')
DISCUSSION = ('등급별 비용 충당의 비대칭성은 일반·프로모와 두 언어판에서 공통으로 관측됐다. '
              '언어판 간 격차는 비교에 포함된 카드와 월 및 가중 방식에 따라 달라졌으므로, 전체 집계의 차이를 '
              '언어 자체의 경제적 효과로 해석하기 어렵다(보충자료 S6).')


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def one(doc, prefix):
    found = [p for p in doc.paragraphs if p.text.startswith(prefix)]
    assert len(found) == 1, prefix
    return found[0]


def before(anchor, value, style='Normal', model=None):
    new = anchor.insert_paragraph_before(value, style)
    if model is not None and model._p.pPr is not None:
        new._p.remove(new._p.pPr)
        new._p.insert(0, deepcopy(model._p.pPr))
    return new


def replace_text(p, old, new):
    matches = [run for run in p.runs if old in run.text]
    assert len(matches) == 1 and matches[0].text.count(old) == 1, old
    matches[0].text = matches[0].text.replace(old, new)


def verify_c():
    records = pd.read_csv(C/'Output_Integrity.csv')
    hashes = dict(zip(records.relative_path, records.sha256))
    after = {r.relative_path: digest(C/r.relative_path) for r in records.itertuples()}
    changed = {k for k in hashes if after[k] != hashes[k]}
    protocol = 'C_Analysis_Protocol_Frozen.md'
    assert changed == {protocol} and len(records) == 24
    sealed = WORK.parent / 'final_c' / 'C_Final_Analysis' / protocol
    assert digest(sealed) == hashes[protocol] == json.loads((C/'C_Analysis_Freeze.json').read_text())['protocol_sha256']
    assert (C/protocol).read_text().replace('동작업 시결 자료', '동결 자료') == sealed.read_text()
    baseline = json.loads((C/'results/Validation.json').read_text())
    assert (baseline['baseline']['cards'], baseline['baseline']['card_months']) == (170,1982)
    assert baseline['under_fee_counts'] == {'9':1631,'10':102}
    assert (baseline['pair']['common_pairs'], baseline['pair']['pair_months'], baseline['pair']['months']) == (68,819,13)
    frame = pd.read_csv(C/'results/Manuscript_Table.csv')
    a, b = frame.iloc[:5], frame.iloc[5:]
    assert list(a.group) == ['전체','일반','프로모','영어판','일본판']
    assert list(b.group) == ['대응쌍 영어판','대응쌍 일본판','대응쌍 EN − JP']
    groups = pd.read_csv(C/'results/Group_Coverage.csv').set_index(['group','weight','metric'])
    pairs = pd.read_csv(C/'results/Paired_Coverage.csv').set_index(['weight','metric'])
    contrast = pd.read_csv(C/'results/Unmatched_Gap_Contrasts.csv')
    contrasts = contrast.query("group == 'EN-JP' and excluded_month == 'none'").set_index('weight')
    assert f"{contrasts.at['observation','estimate']:.2f}" == '10.61'
    monthly = pd.read_csv(C/'results/Leave_One_Month_Out.csv')
    matched = monthly.query("group == 'Paired' and metric == 'diff_gap' and weight == 'observation' and support")
    assert len(matched) == 13 and (f'{matched.estimate.min():.2f}', f'{matched.estimate.max():.2f}') == ('3.97','5.70')
    # Verify each source cell against the full-precision results used to build it.
    cols = ['obs_psa9','obs_psa10','obs_gap','obs_gap_lo','obs_gap_hi','equal_gap','equal_gap_lo','equal_gap_hi']
    for i,(label,prefix,suffix) in enumerate(
        [(x,'','') for x in ['All','General','Promo','EN','JP']] +
        [('', '', '_EN'),('', '', '_JP'),('', 'diff_', '')]
    ):
        rows = (groups.loc[label] if label else pairs)
        lookup = lambda w,m: rows.loc[(w,prefix+m+suffix)]
        obs = lookup('observation','gap')
        eq = lookup('unit_equal','gap')
        expected = [lookup('observation','short_9').estimate,lookup('observation','short_10').estimate,
                    obs.estimate,obs.lower,obs.upper,eq.estimate,eq.lower,eq.upper]
        assert all(abs(float(frame.iloc[i][k])-v) <= 0.00000051 for k,v in zip(cols,expected))
        assert frame.iloc[i].units == obs.units and frame.iloc[i].rows == obs.rows
    return frame,pairs


def pretty(value, signed=False):
    return format(value, '+.2f' if signed else '.2f').replace('-', '−')


def ci(value, lo, hi, signed=False):
    return f'{pretty(value,signed)} [{pretty(lo)}, {pretty(hi)}]'


def wide_table(si, anchor, frame):
    widths = [3.2, 2.2, 2.36, 2.36, 3.48, 3.48]
    table = si.add_table(rows=0, cols=len(widths))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for column,width in zip(table.columns,widths):
        column.width = Cm(width)
    rows = [('header', ['구성', '단위 / 관측', 'PSA 9\n미충당률', 'PSA 10\n미충당률',
                        '관측 가중 격차\n[95% 구간]', '동일 가중 격차\n[95% 구간]'])]
    for idx,r in enumerate(frame.itertuples(index=False)):
        if idx == 0:
            rows.append(('panel', ['Panel A. 공통표본의 하위집단']))
        if idx == 5:
            rows.append(('panel', ['Panel B. 동일 월·동일 공식료 영문·일문 대응쌍']))
        signed = idx == len(frame)-1
        left, right = pretty(r.obs_psa9), pretty(r.obs_psa10)
        label = {'일반':'일반 카드','대응쌍 영어판':'영어판','대응쌍 일본판':'일본판',
                 '대응쌍 EN − JP':'EN−JP'}.get(r.group,r.group)
        rows.append(('body',[label,f'{r.units:,} / {r.rows:,}',left,right,
                     ci(r.obs_gap,r.obs_gap_lo,r.obs_gap_hi,signed),
                     ci(r.equal_gap,r.equal_gap_lo,r.equal_gap_hi,signed)]))
    for idx,(kind,values) in enumerate(rows):
        row = table.add_row()
        prop = row._tr.get_or_add_trPr()
        prop.append(OxmlElement('w:cantSplit'))
        if kind == 'header':
            prop.append(OxmlElement('w:tblHeader'))
        for cell,width in zip(row.cells,widths):
            cell.width = Cm(width)
        if kind == 'panel':
            row.cells[0].merge(row.cells[-1])
            targets = [row.cells[0]]
        else:
            targets = row.cells
        for j,(cell,value) in enumerate(zip(targets,values)):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            color = '17364D' if kind == 'header' else 'DCE8EF' if kind == 'panel' else 'F0F4F7' if idx%2 else 'FFFFFF'
            fill = OxmlElement('w:shd')
            fill.set(qn('w:fill'),color)
            cell._tc.get_or_add_tcPr().append(fill)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1.25)
            p.paragraph_format.space_after = Pt(1.25)
            p.paragraph_format.line_spacing = 1.06
            if kind == 'panel':
                p.paragraph_format.keep_with_next = True
            run = p.add_run(value)
            run.font.size = Pt(9.1)
            run.bold = kind != 'body' or idx == len(rows)-1
            if kind == 'header':
                run.font.color.rgb = RGBColor.from_string('FFFFFF')
    anchor._p.addprevious(table._tbl)
    return table


def change_toc(si, label):
    t = si.tables[0]
    old_refs = t.rows[-1]
    row = deepcopy(t.rows[-2]._tr)
    old_refs._tr.addprevious(row)
    copied = t.rows[-2]
    for cell,value in zip(copied.cells,('S6 비용 충당 이질성', '3.1절·4.1절·5절 · 하위집단 및 대응쌍, Table S26',label)):
        replace_text(cell.paragraphs[0],cell.text,value)
    ref_label = str(int(label.split('–')[-1])+1)
    replace_text(old_refs.cells[2].paragraphs[0],'23',ref_label)


def integrate(label):
    frame,pairs = verify_c()
    main = Document(DESKTOP/MAIN_OLD)
    before(one(main,'3.2 월별 후속'), METHOD, model=one(main,'PSA 10 표시가격이 더 높다는'))
    before(one(main,'4.2 후속 가격과'), RESULT, model=one(main,'Strict Value Bulk의 동일 170종'))
    before(one(main,'제3자 인증의 정보 기능과'), DISCUSSION, model=one(main,'등급별 미달률과 조건부 확률은'))
    replace_text(one(main,'주 분석에 사용한 가격과 역사적 POP은'),
                 '보충자료 S1~S5는 자료 구성·검증, 공식 요금과 월별 분석, 접근 사건의 비교 지원, 관측 가격경로를 제시한다.',
                 '보충자료 S1~S6은 자료 구성·검증, 공식 요금과 월별 분석, 접근 사건의 비교 지원, 관측 가격경로와 비용 충당의 하위집단·대응쌍 집계를 제시한다.')
    main.core_properties.title = '포켓몬 카드 재판매시장 연구 국문 v7.1'
    main.save(WORK/'out'/MAIN_NEW)

    si = Document(DESKTOP/SI_OLD)
    replace_text(one(si,'포켓몬 카드 재판매시장의 제3자 인증과 등급별 감정료 충당 비대칭성'),
                 '국문 본문 v7 대응 · 보충자료 v1.1','국문 본문 v7.1 대응 · 보충자료 v1.2')
    replace_text(one(si,'최종 카드 200종의 구성과 자료 가공을 설명하고'),
                 '각 보충표는 사용한 관측 단위와 확인 범위를 밝힌다.',
                 'S6은 등급별 비용 충당의 하위집단과 대응쌍을 비교한다. 각 보충표는 관측 단위와 확인 범위를 밝힌다.')
    change_toc(si,label)
    references = one(si,'참고 출처와 자료 접근')
    old_break = references._p.getprevious()
    assert old_break.xpath('.//w:br/@w:type') == ['page']
    def s6(text,style='Normal'):
        p=before(references,text,style)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(4)
        if style=='Heading 2':
            p.paragraph_format.space_before = Pt(5)
        return p

    s6(S6,'Heading 1')
    s6('S6.1 분석 목적과 표본','Heading 2')
    s6('기존 결과를 확인한 뒤 설계한 탐색적 후속 기술분석이다. Strict Value Bulk의 동일 170종·1,982개 카드·월과 기존 13개월을 사용했다. 일반 카드 85쌍 중 같은 월·공식료에서 양쪽 카드의 두 등급이 모두 기존 가액 조건을 충족한 68쌍·819쌍·월을 비교했다. 결측과 미확인 조건을 소급 보완하지 않았다.')
    s6('S6.2 지표와 가중 방법','Heading 2')
    s6('등급 표시가격이 Raw 표시가격과 공식료의 합보다 낮으면 I(g) = 1이다. 등급 간 격차는 G = I(PSA 9) − I(PSA 10), 대응쌍 순격차는 ΔG = G(EN) − G(JP)다. 언어판 대비는 EN−JP로 통일한다.')
    s6('관측 가중은 카드·월 또는 쌍·월의 평균이다. 동일 가중은 각 카드·쌍의 월평균을 같은 비중으로 반영한다. 카드 또는 양 언어판의 공통 월을 묶은 쌍 단위로 2,000회 복원추출했다(시드 20261201). 백분위 구간은 관측된 카드·쌍과 기간을 전제로 한 개별 기술 구간이며, 시장 전체의 추론과 공통 달력 충격의 통제는 별도의 문제다.')
    s6('S6.3 하위집단과 대응쌍의 미충당 비교','Heading 2')
    s6(CAPTION,'Caption SI')
    wide_table(si,references,frame)
    intervals = []
    for metric in ('diff_short_9','diff_short_10'):
        r=pairs.loc[('observation',metric)]
        intervals.append(f'{pretty(r.lower)}~{pretty(r.upper)}')
    s6('미충당률은 %, 격차와 EN−JP 대비는 %p다. 단위·관측은 A에서 카드·카드월, B에서 쌍·쌍월이다. PSA 9·10 열은 관측 가중이다. 전체 EN−JP 순격차는 +10.61%p다. 대괄호는 95% 블록 구간이다. 같은 쌍·월의 EN−JP 구간은 PSA 9 '+intervals[0]+'%p, PSA 10 '+intervals[1]+'%p다.','Note SI')
    s6('S6.4 민감도와 해석','Heading 2')
    s6('13개월을 하나씩 제외하면 대응쌍·월 순격차는 3.97~5.70%p였다. 월 제외보다 표본·가중치 변경의 영향이 컸다. 대응 비교에서 프로모가 빠지고 일반 카드와 관측 월도 바뀌므로 PSA 9 대비의 역전을 언어의 효과로 해석하기 어렵다. 실제 지급 감정료, 등급 획득확률과 순수익은 미관측이다.')
    # The old break starts S6. A separate break retains the references on their own page.
    references._p.addprevious(deepcopy(old_break))
    replace_text(one(si,'이 보충자료와 별도 부속자료는 집계'),
                 '공식료 근거 및 변수 정의를 제공한다.',
                 '공식료 근거 및 변수 정의를 제공한다. S6에는 집단과 대응쌍의 집계 결과를 제시한다.')
    si.core_properties.title = '포켓몬 카드 재판매시장 연구 보충자료 v1.2'
    si.save(WORK/'out'/SI_NEW)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--s6-page', default='23')
    args = cli.parse_args()
    (WORK/'out').mkdir(exist_ok=True)
    integrate(args.s6_page)
