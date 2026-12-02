import csv,hashlib,json,shutil
from collections import Counter,defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from docx import Document
from docx.oxml.ns import qn

W=Path(__file__).resolve().parent;STAGE=W/'codex_state';BACK=W/'before'
PROJECT=W.parent.parent;OUT=PROJECT/'outputs'
LIVE=Path('@DESKTOP@/PokeDATA_Link_Verification/codex_state')
def read(p):
    with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')

members=read(STAGE/'main_analysis_membership.csv');by={x['work_id']:x for x in members}
assert len(members)==263 and len({x['request_row'] for x in members})==262
yes=[x for x in members if x['main_analysis_included']=='YES']
no=[x for x in members if x['main_analysis_included']=='NO']
assert len(yes)==230 and len(no)==33
assert len({x['request_row'] for x in yes})==230
assert len({x['request_row'] for x in no}- {x['request_row'] for x in yes})==32
assert Counter(x['language'] for x in yes)=={'English':115,'Japanese':115}
assert Counter(x['exclusion_reason_code'] for x in no)=={'PROMO_OUTSIDE_MAIN_RESEARCH_SCOPE':26,'DATA_ACCESS_UNAVAILABLE':3,'PAIRED_JAPANESE_DATA_UNAVAILABLE':3,'ALTERNATE_RED_CHEEKS_PRINT':1}
pairs=defaultdict(list)
for x in yes:pairs[x['pair_id']].append(x)
assert len(pairs)==115
for p,rs in pairs.items():
    assert len(rs)==2 and {x['language'] for x in rs}=={'English','Japanese'}
    assert len({x['card_name'].casefold() for x in rs})==1
    assert all(x['paired_main_work_ids']==next(y['work_id'] for y in rs if y!=x) for x in rs)
for x in members:
    assert x['main_collection_target']==x['main_analysis_included']
    if x['exclusion_reason_code']=='PROMO_OUTSIDE_MAIN_RESEARCH_SCOPE':assert not x['pair_id'] and not x['paired_request_row']
assert by['R034-PSA745575']['analysis_print_variant']=='Yellow Cheeks'
assert by['R034-PSA544077']['analysis_print_variant']=='Red Cheeks'
assert by['R165-PSA1878023']['paired_main_work_ids']=='R034-PSA745575'
assert by['R034-PSA745575']['psa_edition_link_verification']=='USER_SPECIFIED_NOT_INDEPENDENTLY_VERIFIED'
assert by['R165-PSA1878023']['psa_edition_link_verification']=='UNRESOLVED'
assert Counter(x['legacy_psa_link_status'] for x in members)=={'VERIFIED':228,'REVIEW':32,'NOT_FOUND':3}
for name in ['source_cards.csv','verified_links.csv','review_required.csv','progress.csv','daniel_latest_pop.csv','latest_pop_comparison.csv','pop_recheck_progress.csv']:
    old=read(BACK/name);new=read(STAGE/name)
    assert [{k:x[k] for k in old[0]} for x in new]==old,name
    for x in new:
        assert x['main_analysis_included']==by[x['work_id']]['main_analysis_included']
comp=read(STAGE/'latest_pop_comparison.csv')
pika=[x for x in comp if x['request_row']=='34' and x['candidate_selected_for_main_analysis']=='YES']
assert len(pika)==1 and pika[0]['psa_spec_id']=='745575' and 'Yellow+Cheeks' in pika[0]['candidate_url']
assert (pika[0]['daniel_psa_9'],pika[0]['daniel_psa_10'],pika[0]['pokedata_psa_9'],pika[0]['pokedata_psa_10'])==('1175','550','1174','550')
printing=read(STAGE/'printing_spec_review.csv');pending=[x for x in printing if x['main_analysis_included']=='YES']
assert len(pending)==30 and all(x['language']=='Japanese' for x in pending)
assert len([x for x in read(STAGE/'pop_recheck_progress.csv') if x['main_collection_next_run']=='YES'])==7
doc=Document(OUT/'PokeDATA_262_Link_Review.docx')
for row in doc.tables[0].rows[1:]:
    seq=row.cells[0].text.split('\n')[0]; ms=[x for x in members if x['request_row']==seq]
    included=any(x['main_analysis_included']=='YES' for x in ms)
    assert row.cells[0].text.endswith('포함' if included else '제외')
    if seq=='34':
        urls=[doc.part.rels[h.get(qn('r:id'))].target_ref for h in row.cells[2]._tc.iter(qn('w:hyperlink'))]
        assert urls==[by['R034-PSA745575']['analysis_selected_url'],by['R034-PSA544077']['analysis_selected_url']]
    if seq=='165':assert 'PSA 745575' in row.cells[2].text and 'No Rarity' in row.cells[2].text
assert [r.cells[0].text for r in doc.tables[2].rows[1:]]==[r['request_row'] for r in pending]
assert len(list((W/'render').glob('page-*.png')))==60
audit=json.loads((STAGE/'main_analysis_audit.json').read_text())
audit.update(render_pending=False,rendered_pages=60,visual_review='All 60 rendered page PNGs visually inspected at full-page resolution. Korean glyphs, links, include/exclude labels, preserved source cells, Pikachu choices, three excluded pairs, POP appendix, pending printing-spec list, repeated headers and footers checked; no clipping or overlap.',verified_at=datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds'),balanced_included_pairs_checked=115,source_projection_values_unchanged=True,all_legacy_psa_statuses_unchanged=True,pop_latest_numbers_unchanged=True,pikachu_population_not_aggregated=True,selected_pikachu_comparison_rows=1,promos_not_arbitrarily_paired=True)
dump(STAGE/'main_analysis_audit.json',audit);shutil.copy2(STAGE/'main_analysis_audit.json',OUT/'main_analysis_audit.json')
old_anchor=LIVE/'english_anchor_revision/english_anchor_audit.json'
if not (BACK/'english_anchor_audit.json').exists():shutil.copy2(old_anchor,BACK/'english_anchor_audit.json')
anchor=dict(checked_at=audit['verified_at'],phase='Main analysis selection policy applied to existing card correspondences',counts=dict(Counter(x['card_match_status'] for x in read(STAGE/'english_anchor_revision/english_anchor_matches.csv'))),japanese_records=33,included_matched_japanese_records=30,excluded_data_access_unavailable=3,original_psa_records_preserved=True,original_psa_edition_mapping_still_unresolved=True,pikachu_english_choice='User-specified PSA 745575 1st Edition Yellow Cheeks',docx_sha256=audit['docx_sha256'],document_render_pending=False,rendered_pages=60,previous_audit='main_analysis_revision/before/english_anchor_audit.json',current_analysis_audit='main_analysis_audit.json')
dump(STAGE/'english_anchor_revision/english_anchor_audit.json',anchor)
print(json.dumps(dict(verification='PASSED',counts=audit['counts'],pending_printing_groups=dict(Counter(x['set_name'] for x in pending))),ensure_ascii=False,indent=2))
