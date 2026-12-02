"""Apply the user's analysis cohort policy without changing source observations."""
import csv, hashlib, io, json, shutil
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt

W = Path(__file__).resolve().parent
PROJECT = Path('@CODEX_PROJECTS@/2026-10-31/csv-daniel-collectholo-6-psa-population')
LIVE = Path('@DESKTOP@/PokeDATA_Link_Verification/codex_state')
OUT = PROJECT / 'outputs'
STAGE = W / 'codex_state'
BACK = W / 'before'
STAMP = datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds')
YELLOW = 'https://www.pokedata.io/card/Base+Set+1st+Edition/Pikachu+Yellow+Cheeks+58'
RED = 'https://www.pokedata.io/card/Base+Set+1st+Edition/Pikachu+Red+Cheeks+58'
EXCLUDED_ROWS = {'14','15','17','145','146','148'}
PROMO_ROWS={str(x) for x in range(119,132)}|{str(x) for x in range(250,263)}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    with open(p, encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
def write(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8-sig', newline='') as f:
        wr=csv.DictWriter(f, list(rows[0])); wr.writeheader(); wr.writerows(rows)
def dump(p, obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

STAGE.mkdir(parents=True, exist_ok=True)
BACK.mkdir(exist_ok=True)
for p in LIVE.iterdir():
    if p.is_file() and not (BACK / p.name).exists(): shutil.copy2(p, BACK / p.name)
if not (BACK / 'PokeDATA_262_Link_Review.docx').exists():
    shutil.copy2(OUT / 'PokeDATA_262_Link_Review.docx', BACK / 'PokeDATA_262_Link_Review.docx')
if not (BACK / 'english_anchor_matches.csv').exists():
    shutil.copy2(LIVE / 'english_anchor_revision/english_anchor_matches.csv', BACK / 'english_anchor_matches.csv')

cards=read(BACK/'source_cards.csv')
links=read(BACK/'verified_links.csv'); bylink={r['work_id']:r for r in links}
matches=read(BACK/'english_anchor_matches.csv'); byjp={r['japanese_work_id']:r for r in matches}
comparisons=read(BACK/'latest_pop_comparison.csv')
latest=read(BACK/'daniel_latest_pop.csv')
byrow=defaultdict(list)
for c in cards: byrow[int(c['request_row'])].append(c)
assert len(cards)==263 and len(byrow)==262
for e in range(1,119):
    assert {x['card_name'].casefold() for x in byrow[e]} == {x['card_name'].casefold() for x in byrow[e+131]}
    assert all(x['language']=='English' for x in byrow[e])
    assert all(x['language']=='Japanese' for x in byrow[e+131])

def reason(c):
    row=c['request_row']
    if row in PROMO_ROWS: return 'PROMO_OUTSIDE_MAIN_RESEARCH_SCOPE', '기존 사용자 연구 범위에 따라 프로모는 주 분석에서 제외; 원본과 확보 링크 보존'
    if row in {'145','146','148'}: return 'DATA_ACCESS_UNAVAILABLE', '대응 일본판의 정확한 PokeDATA URL 미발견으로 데이터 접근 불가'
    if row in {'14','15','17'}: return 'PAIRED_JAPANESE_DATA_UNAVAILABLE', '대응 일본판의 데이터 접근 불가에 따라 영문·일문 표본 균형을 위해 제외'
    if c['psa_spec_id']=='544077': return 'ALTERNATE_RED_CHEEKS_PRINT', 'Red Cheeks 대체 인쇄 변형으로 보존하고 주 분석에서 제외; Yellow Cheeks와 POP 합산 금지'
    return '', ''

membership=[]
for c in cards:
    row=int(c['request_row']); pair=row if row<=131 else row-131
    is_promo=c['request_row'] in PROMO_ROWS
    other=None if is_promo else pair+131 if c['language']=='English' else pair
    reason_code,reason_ko=reason(c); included='NO' if reason_code else 'YES'
    v=bylink[c['work_id']]; m=byjp.get(c['work_id'])
    all_other=byrow[other] if other else []
    main_other=[x for x in all_other if not reason(x)[0]]
    url=(m['selected_japanese_url'] if m else v['verified_url'])
    edition=v['pokedata_edition']; variant=v['pokedata_variant']
    decision='EXISTING_LINK_REVIEW'; card_match='UNPAIRED_PROMO_NO_COUNTERPART_ASSIGNED' if is_promo else 'EXISTING_CORRESPONDENCE_RETAINED'
    printing='NO_OPEN_PRINT_ISSUE_IN_LEGACY_LINK_REVIEW'
    psa_link='LEGACY_VERIFIED_CARD_LINK'; pop_link='NOT_VALIDATED_BY_LINK_STATUS'
    needs='NO'; print_reason=''
    if m:
        card_match='MATCHED_CARD'; decision='CONTEMPORARY_SAME_CARD_RESEARCH'
        edition=m['site_edition_variant']; variant='Contemporary same card and artwork'
        psa_link='UNRESOLVED'; printing='PENDING_PSA_PRINT_MAPPING'; needs='YES'
        print_reason='Daniel 원본에 Edition·인쇄 변형 정보가 없어 PSA ID와 선택 일본판 인쇄 규격 연결 미확정'
        if row in [162,163,164,165]: print_reason='1996 Expansion Pack의 No Rarity 여부 및 원본 PSA ID의 정확한 인쇄 규격 확인 필요'
        if row==140: print_reason+='; 사이트 1st Edition 표기와 달리 스캔의 판본 마크는 불명확'
        if row==154: print_reason+='; Donphan 상세 제목에 Edition 미표기'
        if row in [142,143,144,147,149]: print_reason+='; 1st Edition과 Unlimited 후보를 원본 PSA ID에 배정할 근거 미확정'
        if row in [145,146,148]: printing='PENDING_PSA_PRINT_MAPPING_EXCLUDED'
        pop_link='UNRESOLVED_PSA_PRINT_MAPPING'
    if c['psa_spec_id'] in ['745575','544077']:
        yellow=c['psa_spec_id']=='745575'; url=YELLOW if yellow else RED
        edition='1st Edition'; variant='Yellow Cheeks' if yellow else 'Red Cheeks'
        decision='USER_INSTRUCTION_2026_11_01'
        printing='USER_SPECIFIED_VARIANT'; psa_link='USER_SPECIFIED_NOT_INDEPENDENTLY_VERIFIED'
        card_match='MATCHED_YELLOW_CHEEKS_PAIR' if yellow else 'ALTERNATE_PRINT_EXCLUDED'
        pop_link='LATEST_VALUES_OBSERVED_EFFECTIVE_DATE_UNKNOWN'
    selected_comps=[x for x in comparisons if x['work_id']==c['work_id'] and x['candidate_url']==url]
    obs=selected_comps[0] if selected_comps else {}
    if m and url:
        if obs.get('pokedata_psa_9') not in ['',None,'UNAVAILABLE','LOAD_FAILED'] and obs.get('pokedata_psa_10') not in ['',None,'UNAVAILABLE','LOAD_FAILED']:
            pop_link='LATEST_VALUES_OBSERVED_PRINT_MAPPING_UNRESOLVED' if str(obs.get('pokedata_psa_9','')).isdigit() and str(obs.get('pokedata_psa_10','')).isdigit() else 'LATEST_VALUES_NOT_CONFIRMED'
        else: pop_link='LATEST_VALUES_NOT_CONFIRMED_PRINT_MAPPING_UNRESOLVED'
    member=dict(c)
    member.update(
        main_analysis_included=included, main_collection_target=included,
        exclusion_reason_code=reason_code, exclusion_reason=reason_ko,
        pair_id='' if is_promo else f'PAIR-{pair:03d}', paired_request_row=str(other) if other else '',
        paired_all_work_ids=' | '.join(x['work_id'] for x in all_other),
        paired_main_work_ids=' | '.join(x['work_id'] for x in main_other),
        analysis_selected_url=url, analysis_edition=edition, analysis_print_variant=variant,
        selection_basis=decision, card_correspondence_status=card_match,
        legacy_psa_link_status=v['status'], psa_edition_link_verification=psa_link,
        printing_spec_status=printing, printing_spec_confirmation_required=needs,
        printing_spec_pending_reason=print_reason, population_link_verification=pop_link,
        data_access_status='UNAVAILABLE_EXACT_JAPANESE_URL_NOT_FOUND' if row in [145,146,148] else 'DETAIL_URL_SELECTED_POP_AVAILABILITY_SEPARATE',
        pop_aggregation_rule='DO_NOT_SUM_PSA_IDS', policy_updated_at=STAMP)
    membership.append(member)

bywork={r['work_id']:r for r in membership}
overlay_keys=[k for k in membership[0] if k not in cards[0]]
write(STAGE/'main_analysis_membership.csv',membership)
# Add policy columns without overwriting any legacy/source values or historical conclusions.
for name in ['source_cards.csv','verified_links.csv','review_required.csv','progress.csv','daniel_latest_pop.csv','latest_pop_comparison.csv','pop_recheck_progress.csv']:
    original=read(BACK/name); updated=[]
    for r in original:
        m=bywork[r['work_id']]; result=dict(r)
        result.update({k:m[k] for k in overlay_keys})
        if name=='latest_pop_comparison.csv':
            selected=r['candidate_url']==m['analysis_selected_url']
            result['candidate_selected_for_main_analysis']='YES' if selected and m['main_analysis_included']=='YES' else 'NO'
            result['current_candidate_disposition']='SELECTED_MAIN_CANDIDATE' if result['candidate_selected_for_main_analysis']=='YES' else 'HISTORICAL_CANDIDATE_NOT_SELECTED'
            if r['request_row']=='34':
                result['current_candidate_disposition']=('USER_SELECTED_YELLOW_CHEEKS_MAIN' if result['candidate_selected_for_main_analysis']=='YES' else 'ALTERNATE_RED_CHEEKS_EXCLUDED' if r['psa_spec_id']=='544077' and selected else 'CROSS_VARIANT_COMPARISON_NOT_SELECTED')
        if name in ['progress.csv','pop_recheck_progress.csv']:
            result['main_collection_next_run']='NO' if m['main_collection_target']=='NO' else r.get('pop_recheck_next_run',r.get('next_run','NO'))
        updated.append(result)
    write(STAGE/name,updated)
    assert [{k:r[k] for k in original[0]} for r in updated]==original, name

pairs=[]
for pair in range(1,119):
    es=[bywork[c['work_id']] for c in byrow[pair]]; js=[bywork[c['work_id']] for c in byrow[pair+131]]
    main_e=[x for x in es if x['main_analysis_included']=='YES']; main_j=[x for x in js if x['main_analysis_included']=='YES']
    assert len(main_e)==len(main_j) and len(main_e)<=1
    pairs.append(dict(pair_id=f'PAIR-{pair:03d}',card_name=es[0]['card_name'],main_analysis_pair_included='YES' if main_e else 'NO',english_request_row=str(pair),japanese_request_row=str(pair+131),english_all_psa_ids=' | '.join(x['psa_spec_id'] for x in es),english_main_psa_id=main_e[0]['psa_spec_id'] if main_e else '',japanese_all_psa_ids=' | '.join(x['psa_spec_id'] for x in js),japanese_main_psa_id=main_j[0]['psa_spec_id'] if main_j else '',english_selected_url=main_e[0]['analysis_selected_url'] if main_e else es[0]['analysis_selected_url'],japanese_selected_url=js[0]['analysis_selected_url'],exclusion_reason='' if main_e else js[0]['exclusion_reason'],card_correspondence_status=js[0]['card_correspondence_status'],japanese_psa_edition_link_verification=js[0]['psa_edition_link_verification']))
write(STAGE/'main_analysis_pairs.csv',pairs)
printing=[r for r in membership if r['printing_spec_confirmation_required']=='YES']
write(STAGE/'printing_spec_review.csv',printing)
mainprinting=[r for r in printing if r['main_analysis_included']=='YES']
assert len(mainprinting)==30 and len(printing)==33

updated_matches=[]
for r in matches:
    m=bywork[r['japanese_work_id']]; e=byrow[int(r['english_request_row'])]
    r=dict(r); r['prior_card_match_status']=r['card_match_status']
    if r['japanese_request_row']=='165':
        r['card_match_status']='MATCHED_CARD'
        r['note']='사용자 지정에 따라 영문 1st Edition Yellow Cheeks PSA 745575를 주 분석 대상으로 선택하고 일본 1996 Expansion Pack Yellow Cheeks와 대응시켰습니다. Red Cheeks PSA 544077는 대체 변형으로 보존하며 주 분석 제외, POP 합산 금지. 일본 No Rarity 및 PSA 1878023의 정확 인쇄 규격은 미확정입니다.'
    for k in ['main_analysis_included','main_collection_target','exclusion_reason_code','exclusion_reason','pair_id','printing_spec_status','printing_spec_confirmation_required']:
        r[k]=m[k]
    r['main_english_psa_ids']=' | '.join(x['psa_spec_id'] for x in e if not reason(x)[0])
    r['main_english_selected_url']=YELLOW if r['japanese_request_row']=='165' else r['english_existing_url']
    r['policy_updated_at']=STAMP; updated_matches.append(r)
write(STAGE/'english_anchor_revision/english_anchor_matches.csv',updated_matches)

policy=dict(updated_at=STAMP,authority='USER_INSTRUCTION',source_samples=262,source_psa_specifications=263,main_samples=230,main_psa_specifications=230,main_english_samples=115,main_japanese_samples=115,main_pairs=115,excluded_samples=32,excluded_psa_specifications=33,excluded_regular_pairs=3,excluded_promo_samples=26,pikachu_main_psa_id='745575',pikachu_main_print='1st Edition Yellow Cheeks',pikachu_alternate_psa_id='544077',pikachu_alternate_print='1st Edition Red Cheeks',pikachu_japanese_psa_id='1878023',pikachu_japanese_no_rarity='UNRESOLVED',excluded_request_rows=sorted(EXCLUDED_ROWS|PROMO_ROWS,key=int),pop_aggregation='Never sum the two English Pikachu PSA IDs',included_japanese_printing_specs_pending=30,excluded_japanese_printing_specs_pending=3,english_pikachu_psa_mapping='User specified; no independent PSA certification newly performed',other_promos='Prior user instruction to exclude promos from research applied only to cohort flags; all original records and links retained. No arbitrary English/Japanese promo pairing.',card_vs_psa_pop='Card correspondence does not complete PSA edition or population linkage')
dump(STAGE/'main_analysis_policy.json',policy)
dump(STAGE/'main_analysis_policy_event.json',dict(event='USER_COHORT_POLICY_APPLIED',**policy))

# Update the existing full review document, retaining all 262 sample rows and old POP values.
doc=Document(BACK/'PokeDATA_262_Link_Review.docx'); before=Document(BACK/'PokeDATA_262_Link_Review.docx')
doc.paragraphs[1].text=f'갱신 {STAMP}\n원본 262개 표본 및 263개 PSA 규격 보존\n주 분석 115쌍 230개 표본 및 230개 PSA 규격'
doc.paragraphs[2].text='주 분석은 영문 115개와 일문 115개입니다. 기존 연구 범위에 따라 프로모 26개도 제외하되 자료는 보존합니다. 영어 Base Set Pikachu 58/102는 1st Edition Yellow Cheeks PSA 745575만 포함합니다. Red Cheeks PSA 544077는 대체 인쇄 변형으로 보존하되 제외하며, 두 ID의 POP은 합산하지 않습니다.'
doc.paragraphs[3].text='일본 Lapras ex #145, Magmar ex #146, Scyther ex #148은 정확한 PokeDATA 링크 미발견으로 데이터 접근 불가입니다. 이 3장과 대응 영어판 #14, #15, #17을 함께 제외합니다. 카드 대응 관계는 유지하며, 원본 행이나 이미 확보한 영어판 링크는 삭제하지 않습니다.'
doc.paragraphs[4].text='기존 영문판을 기준으로 같은 시대의 동일 카드·일러스트·카드 유형인 일본판을 유지합니다. 일본 Pikachu는 1996 Expansion Pack Yellow Cheeks이며 No Rarity 여부와 PSA 1878023의 정확 인쇄 규격은 미확정입니다. 영어판 1st Edition을 일본판에 일괄 적용하지 않습니다.'
doc.paragraphs[5].text='주 분석 포함은 표본 선택을 뜻하며 데이터 추출 준비 완료를 뜻하지 않습니다. 포함 일본판 30장의 원본 PSA 인쇄 규격 연결은 확인이 필요합니다. 영어 Pikachu의 ID와 변형은 사용자 지정 근거로 기록했습니다. 외부 PSA 검증 완료로 처리하지 않았으며 기존 링크 검증 상태 VERIFIED 228 / REVIEW 32 / NOT_FOUND 3과 다른 카드·프로모 기록을 보존합니다. 프로모 26개는 임의의 영문·일문 쌍으로 배정하지 않습니다.'
doc.paragraphs[11].text='아래는 이전 최신 POP 비교 기록입니다. 수치와 관찰 당시 판정은 보존했습니다. 현재 주 분석 적용 여부는 각 행에 추가했습니다. 영어 Pikachu는 사용자 지정 Yellow Cheeks PSA 745575와 Yellow Cheeks 후보만 선택하며, 다른 후보나 Red Cheeks POP을 합산하지 않습니다. PokeDATA POP 유효 기준일은 UNKNOWN이며 카드 대응 확인만으로 PSA Edition·POP 연결을 확정하지 않습니다.'
doc.paragraphs[12].text='재개 시 codex_state/README.md의 최신 주 분석 정책과 main_analysis_membership.csv를 먼저 읽습니다. main_collection_target=YES인 항목만 수집합니다. 기존 POP 재시도 7개는 별도 미완료이며, 역사 POP JSON 수집은 수행하지 않았습니다.'

def hyperlink(p,url,label):
    h=OxmlElement('w:hyperlink'); h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    r=OxmlElement('w:r'); pr=OxmlElement('w:rPr'); co=OxmlElement('w:color'); co.set(qn('w:val'),'0563C1'); pr.append(co); r.append(pr)
    t=OxmlElement('w:t'); t.text=label; r.append(t); h.append(r); p._p.append(h)

doc.tables[0].rows[0].cells[0].text='순번 및 PSA ID\n주 분석'
for row in doc.tables[0].rows[1:]:
    seq=row.cells[0].text.split('\n')[0]; entries=[bywork[c['work_id']] for c in byrow[int(seq)]]
    included=any(x['main_analysis_included']=='YES' for x in entries)
    row.cells[0].paragraphs[0].add_run('\n포함' if included else '\n제외')
    if seq in EXCLUDED_ROWS:
        p=row.cells[2].add_paragraph('주 분석 제외');p.runs[0].bold=True
        row.cells[2].add_paragraph(entries[0]['exclusion_reason'])
        row.cells[2].add_paragraph('대응 '+('일문' if int(seq)<132 else '영문')+' #'+entries[0]['paired_request_row']+'도 제외 / 원본 및 카드 대응 보존')
    if seq=='34':
        c=row.cells[2]; c.text='주 분석 포함 Yellow Cheeks'
        c.paragraphs[0].runs[0].bold=True
        c.add_paragraph('PSA 745575 / 1st Edition\n사용자 지정 주 분석 인쇄 변형')
        hyperlink(c.add_paragraph(),YELLOW,'선택 Yellow Cheeks 상세')
        c.add_paragraph('주 분석 제외 Red Cheeks\nPSA 544077 / 1st Edition\n대체 인쇄 변형으로 원본 보존')
        hyperlink(c.add_paragraph(),RED,'보존 Red Cheeks 상세')
        c.add_paragraph('대응 일본판 #165 Yellow Cheeks\n두 PSA ID의 POP 합산 금지\nID·변형 배정 근거는 사용자 지정\n외부 PSA 검증 완료로 처리하지 않음')
    if seq=='165':
        c=row.cells[2]; c.text='동일 카드 Yellow Cheeks 대응'
        c.paragraphs[0].runs[0].bold=True
        c.add_paragraph('영문 #34 PSA 745575\nBase Set 58/102\n1st Edition Yellow Cheeks')
        c.add_paragraph('일문 1996 Expansion Pack\nPikachu Yellow Cheeks\n원본 Unnumbered / PSA 1878023')
        hyperlink(c.add_paragraph(),entries[0]['analysis_selected_url'],'유지 일본판 상세')
        hyperlink(c.add_paragraph(),byjp[entries[0]['work_id']]['evidence_source_url'],'영문 일문 카드 대응 근거')
        c.add_paragraph('No Rarity 여부와 정확 인쇄 규격 확인 필요\n영문 1st Edition의 일괄 적용 없음\n원본 PSA 연결 REVIEW 유지\nEdition·POP 연결은 미확정')

for row,comp in zip(doc.tables[1].rows[1:],comparisons):
    if comp['request_row']!='34': continue
    r=bywork[comp['work_id']]; chosen=comp['candidate_url']==r['analysis_selected_url']
    disposition='주 분석 포함 후보' if chosen and r['main_analysis_included']=='YES' else '주 분석 제외 후보'
    row.cells[3].add_paragraph(disposition+'\n현재 변형 배정은 사용자 지정\n위의 미확정 문구는 이전 조회 기록')

doc.add_page_break()
doc.add_heading('주 분석 선택과 인쇄 규격 확인 대상',1)
doc.add_paragraph('원본 262개 표본·263개 PSA 규격 중 230개 표본·230개 규격을 주 분석에 포함합니다. 영문과 일문 각 115개로 115쌍입니다. 기존 연구 범위에 따른 프로모 26개, 구성덱 카드 세 쌍의 6개 표본, 영어 Pikachu Red Cheeks 대체 규격 1개를 제외합니다. 제외는 32개 표본·33개 PSA 규격이며 Pikachu 표본 자체는 Yellow Cheeks를 통해 포함됩니다. 프로모끼리 임의 대응을 만들지 않았습니다.')
doc.add_paragraph('아래 30개 일본판은 주 분석 포함 대상이지만 원본 PSA ID의 Edition·인쇄 규격 연결이 미확정입니다. 구성덱 3장은 별도로 제외 상태에 남깁니다. 영어 Pikachu의 Yellow/Red Cheeks ID는 사용자 지정에 따라 배정했으며, 해당 배정에 대한 독립적인 PSA 확인은 새로 수행하지 않았습니다.')
t=doc.add_table(rows=1,cols=4); t.autofit=False
widths=[.65,2.35,.95,3.25]
for col,w in zip(t.columns,widths): col.width=Inches(w)
for cell,w in zip(t.rows[0].cells,widths): cell.width=Inches(w)
for c,txt in zip(t.rows[0].cells,['일문 순번','카드와 세트','PSA ID','확인할 인쇄 규격']): c.text=txt
rep=OxmlElement('w:tblHeader'); t.rows[0]._tr.get_or_add_trPr().append(rep)
for m in mainprinting:
    cells=t.add_row().cells
    for c,w in zip(cells,widths): c.width=Inches(w)
    texts=[m['request_row'],m['card_name']+'\n'+m['set_name']+' '+m['card_number'],m['psa_spec_id'],m['printing_spec_pending_reason']]
    for c,txt in zip(cells,texts):
        c.text=txt
        for p in c.paragraphs:
            p.paragraph_format.space_after=Pt(4)
            for r in p.runs:r.font.size=Pt(9)
    no=OxmlElement('w:cantSplit');t.rows[-1]._tr.get_or_add_trPr().append(no)
pr=t._tbl.tblPr
borders=OxmlElement('w:tblBorders')
for side in ['top','left','bottom','right','insideH','insideV']:
    e=OxmlElement('w:'+side); e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
pr.append(borders)
for c in t.rows[0].cells:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E7E6E6');c._tc.get_or_add_tcPr().append(sh)
    for r in c.paragraphs[0].runs:r.bold=True
doc.core_properties.subject='원본 보존과 영문 일문 115쌍의 주 분석 포함 여부 및 PSA 인쇄 규격 검토'
doc.save(OUT/'PokeDATA_262_Link_Review.docx')

# Preserve source observations, legacy statuses, existing links, and all historical POP numbers.
assert len(doc.tables[0].rows)==263
for old,new in zip(before.tables[0].rows[1:],doc.tables[0].rows[1:]):
    assert old.cells[1]._tc.xml==new.cells[1]._tc.xml
    assert old.cells[3]._tc.xml==new.cells[3]._tc.xml
    seq=old.cells[0].text.split('\n')[0]
    if seq not in EXCLUDED_ROWS|{'34','165'}:assert old.cells[2]._tc.xml==new.cells[2]._tc.xml
for a,b in zip(before.tables[1].rows,doc.tables[1].rows):
    for k in [0,1,2]:assert a.cells[k]._tc.xml==b.cells[k]._tc.xml
    if not a.cells[0].text.startswith('34 /'):assert a.cells[3]._tc.xml==b.cells[3]._tc.xml
counts=dict(total_samples=262,total_specs=263,main_samples=len({r['request_row'] for r in membership if r['main_analysis_included']=='YES'}),main_specs=sum(r['main_analysis_included']=='YES' for r in membership),main_pairs=sum(r['main_analysis_pair_included']=='YES' for r in pairs),excluded_samples=len({r['request_row'] for r in membership if r['main_analysis_included']=='NO' and r['exclusion_reason_code']!='ALTERNATE_RED_CHEEKS_PRINT'}),excluded_specs=sum(r['main_analysis_included']=='NO' for r in membership),main_languages=dict(Counter(r['language'] for r in membership if r['main_analysis_included']=='YES')),main_legacy_statuses=dict(Counter(r['legacy_psa_link_status'] for r in membership if r['main_analysis_included']=='YES')),main_japanese_print_pending=len(mainprinting))
assert counts['main_samples']==counts['main_specs']==230 and counts['main_pairs']==115
assert counts['main_languages']=={'English':115,'Japanese':115}
assert counts['excluded_specs']==33 and counts['excluded_samples']==32
assert bywork['R034-PSA745575']['main_analysis_included']=='YES'
assert bywork['R034-PSA544077']['main_analysis_included']=='NO'
source_path=Path('@DESKTOP@/psa_population_daily.csv')
assert sha(source_path)==json.loads((BACK/'source_manifest.json').read_text())['sha256']
audit=dict(updated_at=STAMP,counts=counts,original_source_sha256=sha(source_path),protected_live_files={p.name:sha(p) for p in LIVE.iterdir() if p.is_file()},previous_docx_sha256=sha(BACK/'PokeDATA_262_Link_Review.docx'),docx_sha256=sha(OUT/'PokeDATA_262_Link_Review.docx'),legacy_columns_unchanged=True,all_262_sample_rows_retained=True,historical_population_values_unchanged=True,pop_values_never_aggregated=True,existing_card_links_retained=True,render_pending=True)
dump(STAGE/'main_analysis_audit.json',audit)
latest_readme='''# 최신 주 분석 정책

2026-11-01 사용자 지정 적용. 이 절은 아래의 이전 단계 기록보다 우선합니다.
원본은 262개 표본·263개 PSA 규격 그대로 보존합니다. 주 분석은 115쌍, 영문 115개·일문 115개, 총 230개 표본·230개 PSA 규격입니다. 앞선 사용자 지시의 연구 범위인 프로모 제외를 적용했습니다. 프로모 26개는 원본·URL을 보존하고 포함 열에서만 제외하며 임의 영문·일문 대응을 만들지 않습니다.
영문 #34 Pikachu는 1st Edition Yellow Cheeks PSA 745575만 포함합니다. Red Cheeks PSA 544077는 원본에 대체 인쇄 변형으로 남기되 주 분석과 수집에서 제외합니다. 두 ID의 POP을 합산하지 않습니다. 배정 근거는 사용자 지정이며 외부 PSA 확인 완료로 승격하지 않습니다.
일문 #165는 기존 1996 Expansion Pack Yellow Cheeks 링크와 PSA 1878023을 유지합니다. No Rarity 여부와 정확 인쇄 규격은 미확정이며 영문 1st Edition을 일괄 적용하지 않습니다.
일문 #145 Lapras ex, #146 Magmar ex, #148 Scyther ex는 정확한 PokeDATA URL 미발견으로 데이터 접근 불가입니다. 대응 영문 #14, #15, #17도 균형 유지를 위해 함께 제외합니다. 확보된 영문 링크와 카드 대응 관계는 보존합니다. 제외는 프로모 26개와 구성덱 대응 표본 6개, Red Cheeks 대체 규격 1개로 총 32개 표본·33개 규격입니다.

## 현재 원장과 재개
main_analysis_membership.csv는 원본 263개 규격 전체와 main_analysis_included, main_collection_target, 제외 사유, pair_id, 대응 행, 선택 링크, PSA 인쇄 규격 상태, POP 연결 상태를 담습니다. main_analysis_pairs.csv는 비프로모 118쌍 전체와 주 분석 115쌍을 기록합니다. 프로모 26개에는 대응 쌍을 배정하지 않습니다. printing_spec_review.csv는 미확정 일본판 33개 중 포함 30개와 제외 3개를 구분합니다. main_analysis_policy.json은 사용자 선택과 집계 기준입니다.
기존 source_cards.csv, verified_links.csv, review_required.csv, progress.csv, daniel_latest_pop.csv, latest_pop_comparison.csv, pop_recheck_progress.csv에는 원래 열과 값을 유지하고 주 분석 열을 추가했습니다. 원본 관측 CSV·verification_events.jsonl·pop_recheck_events.jsonl 및 역사 POP 수치는 변경하지 않았습니다. 최신 POP 비교표의 옛 conclusion은 조회 당시 기록이며, 새 분석 후보 선택 열을 함께 읽습니다.
영문 Pikachu의 분석용 선택은 analysis_selected_url과 analysis_print_variant를 사용합니다. 기존 후보와 REVIEW 상태를 외부 검증 완료로 덮어쓰지 않았습니다. 카드 대응 확인은 PSA Edition·POP 연결 검증 완료를 뜻하지 않습니다. 기존 VERIFIED도 과거 POP 추출 가능 여부의 증거가 아닙니다.
수집은 main_collection_target=YES만 대상으로 합니다. main_collection_next_run이 있는 진행 CSV에서는 그 열을 우선합니다. 이전 POP 로딩 재시도 7개는 유지합니다. 역사 POP JSON 수집은 허용되지 않았습니다.
동일 카드 대응 원장은 english_anchor_revision/english_anchor_matches.csv이며 Pikachu는 사용자 지정 Yellow Cheeks 대응으로 변경했습니다. 원본 영어 ID 두 개는 보존하고 main_english_psa_ids에는 745575만 기록했습니다.
현재 문서는 main_analysis_revision/build.py로 생성했습니다. 이 스크립트의 before/는 적용 전 불변 백업입니다. state.py refresh나 make_review.py, make_pop_review.py, 이전 english_anchor_revision/revise.py만 실행하면 최신 분석 열이나 문서가 빠질 수 있으므로 단독 최종화하지 않습니다. 향후 검증 결과가 바뀌면 최신 원장에 사용자 정책을 다시 병합하고 Word에 반영해야 합니다.

## 이전 단계 기록
아래 기록은 당시 결과입니다. Pikachu Cheeks 배정 보류 문구와 29개 매칭 수는 이번 사용자 지정 이전의 상태이며, 현재 선택에는 위 정책을 적용합니다.

'''+(BACK/'README.md').read_text()
(STAGE/'README.md').write_text(latest_readme,encoding='utf-8')
for name in ['source_cards.csv','verified_links.csv','review_required.csv','progress.csv','daniel_latest_pop.csv','latest_pop_comparison.csv','pop_recheck_progress.csv','main_analysis_membership.csv','main_analysis_pairs.csv','printing_spec_review.csv','main_analysis_policy.json','main_analysis_audit.json']:
    shutil.copy2(STAGE/name,OUT/name)
print(json.dumps(counts,ensure_ascii=False,indent=2))
