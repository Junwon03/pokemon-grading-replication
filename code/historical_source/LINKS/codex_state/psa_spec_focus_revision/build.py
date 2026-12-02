"""Freeze the cohort; add PSA evidence and independent collection-readiness fields."""
import csv, hashlib, json, shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
W=ROOT/'work/psa_spec_focus'; OUT=ROOT/'outputs'; STAGE=W/'codex_state'; STAGE.mkdir(exist_ok=True)
NOW=datetime.now(timezone.utc).isoformat()
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')
before=W/'before';before.mkdir(exist_ok=True)
names=['main_analysis_membership.csv','printing_spec_review.csv','main_analysis_policy.json','progress.csv']
for n in names:
    if not (before/n).exists():shutil.copy2(OUT/n,before/n)
original=read(before/'main_analysis_membership.csv')
proofs={r['request_row']:r for r in json.loads((W/'official_psa_evidence.json').read_text())}
pop={r['request_row']:r for r in json.loads((W/'pokedata_latest_observations.json').read_text())}
daniel={r['work_id']:r for r in read(OUT/'daniel_latest_pop.csv')}
source_hash=json.loads((OUT/'main_analysis_audit.json').read_text())['original_source_sha256']
assert len(original)==263 and len(proofs)==28 and len(pop)==30
focus_ids={r['work_id'] for r in original if r['request_row'] in pop}
old_pop=read(OUT/'latest_pop_comparison.csv')
allrows=[]
for old in original:
    r=dict(old); inc=r['main_analysis_included']=='YES'; row=r['request_row']; d=daniel.get(r['work_id'],{})
    r.update(card_id=r['work_id'],psa_id=r['psa_spec_id'],url=r['analysis_selected_url'],pokedata_card_id='',
        verification_status='EXCLUDED' if not inc else 'LEGACY_VERIFIED' if r['legacy_psa_link_status']=='VERIFIED' else 'USER_SELECTED_VARIANT',
        identity_evidence_basis='LEGACY_LINK_REVIEW_NOT_RESEARCHED_THIS_RUN' if r['legacy_psa_link_status']=='VERIFIED' else 'USER_SELECTION_NOT_NEW_OFFICIAL_VERIFICATION',
        exact_psa_mapping_confirmed='YES_LEGACY' if r['legacy_psa_link_status']=='VERIFIED' else 'USER_SPECIFIED' if r['psa_spec_id']=='745575' else 'NO',
        collection_ready='YES' if inc and (r['legacy_psa_link_status']=='VERIFIED' or r['psa_spec_id']=='745575') else 'NO',
        collection_preparation_status='EXCLUDED' if not inc else 'READY_LEGACY_LINK' if r['legacy_psa_link_status']=='VERIFIED' else 'READY_USER_SELECTED_WITH_PRIOR_COMPATIBLE_POP',
        readiness_note='기존 검증을 유지; 역사 POP 접근·연속성은 이번 작업에서 시험하지 않음',
        official_psa_label='',official_psa_cert_url='',official_psa_spec_url='',official_psa_checked_at='',
        daniel_asof=d.get('date',''),daniel_psa_9=d.get('psa_9',''),daniel_psa_10=d.get('psa_10',''),
        latest_pokedata_psa_9='',latest_pokedata_psa_10='',pokedata_effective_asof='UNKNOWN',pokedata_observed_at='',
        latest_delta_psa_9='',latest_delta_psa_10='',latest_pop_status='NOT_RECHECKED_EXISTING_RESULT_RETAINED',
        update_lag_status='UNKNOWN_EFFECTIVE_ASOF_NOT_DISCLOSED',data_date_gap_days='UNKNOWN',
        historical_pop_collection_performed='NO',verification_updated_at=NOW)
    if r['psa_spec_id']=='745575':
        p=next(p for p in old_pop if p['work_id']==r['work_id'] and p['candidate_url']==r['url'])
        r.update(latest_pokedata_psa_9=p['pokedata_psa_9'],latest_pokedata_psa_10=p['pokedata_psa_10'],
            latest_delta_psa_9=p['delta_psa_9'],latest_delta_psa_10=p['delta_psa_10'],pokedata_observed_at=p['pokedata_observed_at'],
            latest_pop_status='PRIOR_COMPATIBLE_VALUES_USER_SELECTED_PSA_ID',readiness_note='사용자가 지정한 Yellow Cheeks 745575를 유지; 기존 POP 1174/550 대 Daniel 1175/550. 이번 일본판 검증에서 영문판은 재검색하지 않음')
    if inc and row in pop:
        p=pop[row]; proof=proofs.get(row)
        assert r['language']=='Japanese'
        r.update(identity_evidence_basis='OFFICIAL_PSA_CERT_LABEL_AND_OBSERVED_SPEC_LINK' if proof else 'OFFICIAL_SPEC_LINK_NOT_CONFIRMED',
            exact_psa_mapping_confirmed='YES_OFFICIAL' if proof else 'NO',
            verification_status='SPEC_VERIFIED' if proof else 'REVIEW_SPEC_MAPPING',collection_ready='NO',
            printing_spec_confirmation_required='NO' if proof else 'YES',
            psa_edition_link_verification='VERIFIED_OFFICIAL_PSA_TO_POKEDATA_EDITION' if proof else 'UNRESOLVED',
            printing_spec_status='VERIFIED_OFFICIAL_PSA_PRINT_MAPPING' if proof else 'PENDING_PSA_PRINT_MAPPING',
            printing_spec_pending_reason='' if proof else ('PSA 1826791의 판본 링크를 공개 자료로 확정하지 못했고 PokeDATA Donphan 046도 Edition을 명시하지 않음' if row=='154' else '1st Edition과 Unlimited #022는 별도 규격; PSA 2175899로 연결되는 공식 라벨·링크를 확보하지 못함'),
            pokedata_observed_at=p['observed_at'],official_psa_checked_at=NOW,
            data_access_status='DETAIL_AND_PSA_TABLE_LOADED_LATEST_POP_ONLY',
            latest_pop_status='POP_NOT_DISPLAYED' if p['psa_9'] is None else 'POP_CONFLICT',
            collection_preparation_status='HOLD_POP_NOT_DISPLAYED' if p['psa_9'] is None else 'HOLD_POP_CONFLICT',
            readiness_note='PSA 통계 표는 로드됐으나 Population 행이 없음. 누락은 0이 아님.' if p['psa_9'] is None else 'PSA 판본 확인과 별개로 업체 POP 연결에 큰 차이가 남음. 기준일 미공개이므로 갱신 시차로 단정하지 않음.')
        if proof:
            assert proof['psa_spec_id']==r['psa_spec_id']
            r.update(official_psa_label=proof['official_label'],official_psa_cert_url=proof['official_cert_url'],official_psa_spec_url=proof['official_spec_link'])
        if p['psa_9'] is not None:
            r.update(latest_pokedata_psa_9=str(p['psa_9']),latest_pokedata_psa_10=str(p['psa_10']),
                latest_delta_psa_9=str(p['psa_9']-int(d['psa_9'])),latest_delta_psa_10=str(p['psa_10']-int(d['psa_10'])))
        if row in ['163','164','165']:
            assert proof and all(abs(int(r['latest_delta_psa_'+g]))/int(r['daniel_psa_'+g])<.02 for g in ['9','10'])
            r.update(collection_ready='YES',collection_preparation_status='READY_OFFICIAL_SPEC_WITH_COMPATIBLE_POP',
                latest_pop_status='COMPATIBLE_NOT_IDENTICAL_ASOF_UNKNOWN',verification_status='VERIFIED_SPEC_POP_COMPATIBLE',
                readiness_note='공식 PSA ID·일반 레어리티 판본과 PokeDATA 카드 이미지가 대응. 최신 POP 차이는 두 등급 각각 2% 미만으로 갱신 시차와 양립하나 시차 자체는 확인되지 않음. 수치 유사성만으로 식별하지 않음.')
        elif proof:r['verification_status']='SPEC_VERIFIED_'+r['latest_pop_status']
        if not proof:r['collection_preparation_status']='HOLD_SPEC_AND_POP'
        r['population_link_verification']=r['latest_pop_status']
    allrows.append(r)
main=[r for r in allrows if r['main_analysis_included']=='YES']
by_pair={}
for r in main:by_pair.setdefault(r['pair_id'],[]).append(r)
for r in allrows:r['pair_collection_ready']='YES' if r['pair_id'] in by_pair and len(by_pair[r['pair_id']])==2 and all(x['collection_ready']=='YES' for x in by_pair[r['pair_id']]) else 'NO'
assert len(main)==230 and len(by_pair)==115 and all(len(x)==2 for x in by_pair.values())
assert Counter(r['language'] for r in main)=={'English':115,'Japanese':115}
frozen=['work_id','request_row','psa_spec_id','language','pair_id','main_analysis_included','analysis_selected_url','paired_main_work_ids','exclusion_reason_code']
assert [{k:r[k] for k in frozen} for r in original]==[{k:r[k] for k in frozen} for r in allrows]
for a,b in zip(original,allrows):
    if a['work_id'] not in focus_ids:
        assert all(a[k]==b[k] for k in a),a['work_id']
focused=[r for r in allrows if r['work_id'] in focus_ids]
ready=[r for r in main if r['collection_ready']=='YES'];hold=[r for r in main if r['collection_ready']=='NO']
assert len(ready)==203 and len(hold)==27
assert sum(r['language']=='Japanese' and r['exact_psa_mapping_confirmed'] in ['YES_LEGACY','YES_OFFICIAL'] for r in main)==113
write(STAGE/'main_analysis_membership.csv',allrows)
write(STAGE/'printing_spec_review.csv',[r for r in allrows if r['request_row'] in {str(i) for i in range(132,166)} and r['request_row']!='160'])
write(STAGE/'psa_spec_focus_review.csv',focused)
prefix=['card_id','language','pair_id','card_name','card_number','set_name','url','psa_id','verification_status','main_analysis_included','collection_ready','pair_collection_ready']
write(STAGE/'PokeDATA_Final_Collection_Targets.csv',[{**{k:r[k] for k in prefix},**r} for r in main])
policy=json.loads((before/'main_analysis_policy.json').read_text());policy.update(updated_at=NOW,pikachu_japanese_no_rarity='NO_STANDARD_RARITY_SPEC_1878023_OFFICIAL_CONFIRMED',included_japanese_printing_specs_pending=2,psa_spec_focus_completed=30,cohort_frozen=True)
js(STAGE/'main_analysis_policy.json',policy)
progress=read(before/'progress.csv');index={r['work_id']:r for r in allrows}
for r in progress:
    m=index[r['work_id']];r.update(psa_focus_verification_status=m['verification_status'],collection_ready=m['collection_ready'],pair_collection_ready=m['pair_collection_ready'],psa_focus_checked_at=NOW if r['work_id'] in focus_ids else '')
write(STAGE/'progress.csv',progress)
summary=dict(updated_at=NOW,original_samples=262,original_psa_specs=263,main_candidates=230,pairs=115,
    unchanged_cohort=True,only_researched_japanese_ids=sorted(focus_ids),japanese_reviewed=30,new_official_spec_matches=28,
    japanese_exact_mapping_total=113,japanese_exact_mapping_basis={'previous_verification_retained':85,'new_official_psa':28},
    japanese_print_mapping_unresolved=2,japanese_unresolved_cards=[{'request_row':r['request_row'],'card_name':r['card_name'],'psa_id':r['psa_id'],'reason':r['printing_spec_pending_reason']} for r in focused if r['exact_psa_mapping_confirmed']=='NO'],
    collection_ready_total=len(ready),collection_ready_by_language=dict(Counter(r['language'] for r in ready)),
    collection_hold_total=len(hold),collection_hold_by_language=dict(Counter(r['language'] for r in hold)),
    english_ready_basis={'legacy_verified':114,'user_selected_yellow_cheeks_with_prior_compatible_pop':1},
    complete_ready_pairs=sum(all(r['collection_ready']=='YES' for r in rows) for rows in by_pair.values()),
    focus_pop_outcomes=dict(Counter(r['latest_pop_status'] for r in focused)),
    source_csv_sha256=source_hash,historical_pop_json_collected=False,
    readiness_definition='Ready to attempt population collection using current exact card/edition URL and no identified blocker. Legacy 199 cards retained without re-search; 1 English card user-selected. Historical series availability/continuity not tested.',
    population_comparison_rule='PSA labels and observed official spec links identify printings. POP is secondary. Compatible three Base cards each differ below 2% per grade; no effective PokeDATA date disclosed and no verified update lag. All other numeric discrepancies held, not explained away.',
    source_files_protected={n:sha(OUT/n) for n in ['source_cards.csv','verified_links.csv','review_required.csv','daniel_latest_pop.csv','latest_pop_comparison.csv','main_analysis_pairs.csv','PokeDATA_262_Link_Review.docx']},
    frozen_cohort_columns=frozen,psa_ids_are_specification_ids_not_cert_numbers=True)
js(STAGE/'psa_spec_focus_summary.json',summary)
for n in ['official_psa_evidence.json','pokedata_latest_observations.json']:shutil.copy2(W/n,STAGE/n)
readme='''# 일본판 PSA 규격 집중 검증 — 2026-11-01

주 분석 후보 115쌍·230장과 원본 262장·263 PSA 규격을 유지했습니다. 역사 POP JSON은 수집하지 않았습니다.

- 일본판 정확한 규격 대응: 113장 = 기존 검증 85장 + 이번 PSA 공식 라벨·규격 링크 확인 28장. 기존 85장은 재검색하지 않았습니다.
- 수집 준비: 총 203장(영문 115·일문 88), 보류 27장(모두 일문). 영문 115에는 사용자 지정 Yellow Cheeks 745575 1장이 포함됩니다. 신규 일문 준비 3장은 거북왕·이상해꽃·피카츄입니다.
- 양쪽 모두 준비된 쌍: 88쌍. 나머지 27쌍도 230장 후보 목록에 그대로 남습니다. 준비 여부 때문에 표본을 제외하거나 대체하지 않았습니다.
- 30장 최신 POP 조회: 큰 불일치 18장, Population 행 미표시 9장, 공식 판본 확인 후 시차와 양립하는 작은 차이 3장. PokeDATA 유효 기준일은 모두 UNKNOWN입니다.
- 판본 미확정 2장: Donphan 046(PSA 1826791; PokeDATA Edition 불명확), Kyurem-EX 022(2175899; 공식 ID 연결 미확보). POP 보류 27장과 판본 미확정 2장은 서로 다른 집계이며 2장은 27장 안에 포함됩니다.
- Pikachu 1878023은 일반 1996 Japanese Basic, No Rarity 규격은 별도 1985256으로 확인했습니다. Yellow Cheeks 745575와 Red Cheeks 544077는 합산하지 않습니다.

## CSV 사용

PokeDATA_Final_Collection_Targets.csv는 후보 230장 전체입니다. card_id는 기존 work_id이며 PokeDATA 숫자 ID가 아닙니다. 확인되지 않은 pokedata_card_id는 공란입니다. psa_id는 카드 규격 ID이고 official_psa_cert_url의 인증서 번호와 다릅니다.

main_analysis_included는 모두 YES이며 표본을 고정합니다. collection_ready=YES는 현 단계 수집 시도 준비, pair_collection_ready=YES는 두 언어 모두 준비된 쌍입니다. 역사 POP의 제공 범위·연속성·다운로드 가능성을 보증하지 않습니다. 기존 검증 199장에는 새로운 POP 검증을 시행하지 않았습니다.

verification_status와 exact_psa_mapping_confirmed를 POP 상태와 별도로 보십시오. SPEC_VERIFIED_POP_CONFLICT는 판본은 확인됐으나 데이터를 사용할 준비가 안 된 상태입니다. POP_NOT_DISPLAYED는 통계 표가 로드됐지만 Population 행이 없는 상태이며 0이 아닙니다. 기존 latest_pop_comparison.csv는 이전 관측값 이력으로 보존하고, 이번 30장 최신 관측은 psa_spec_focus_review.csv를 사용합니다.

원본·기존 조사·Word 문서는 보존했습니다. 이번 집중 검증 결과의 최신 기준은 위 두 CSV와 psa_spec_focus_summary.json입니다.
'''
(STAGE/'PSA_Spec_Focus_Readme.md').write_text(readme,encoding='utf-8')
for n in ['main_analysis_membership.csv','printing_spec_review.csv','progress.csv','main_analysis_policy.json','psa_spec_focus_review.csv','PokeDATA_Final_Collection_Targets.csv','psa_spec_focus_summary.json','PSA_Spec_Focus_Readme.md']:
    shutil.copy2(STAGE/n,OUT/n)
print(json.dumps({k:summary[k] for k in ['new_official_spec_matches','japanese_exact_mapping_total','collection_ready_total','collection_ready_by_language','collection_hold_total','focus_pop_outcomes','complete_ready_pairs']},ensure_ascii=False,indent=2))
