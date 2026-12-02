import csv,json,hashlib,shutil,re
from pathlib import Path
from datetime import datetime,timezone,timedelta

base=Path(__file__).parent
if not (base/'01_cards').exists():base=base/'collection200'
desktop=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
cards=json.loads((base/'00_manifest/cards200.json').read_text())
qa=json.loads((base/'collection_validation.json').read_text())
assert len(cards)==len(qa)==200
assert {c['Sample_ID'] for c in cards}=={q['Sample_ID'] for q in qa}
assert all(q['verified_complete'] for q in qa)
byid={c['Sample_ID']:c for c in cards}
secret_keys=set()
def inspect_keys(obj):
    if isinstance(obj,dict):
        for k,v in obj.items():
            if re.fullmatch(r'api_?key|authorization|access_token|refresh_token|cookie|set-cookie|password|secret',k,re.I):secret_keys.add(k)
            inspect_keys(v)
    elif isinstance(obj,list):
        for v in obj:inspect_keys(v)
raw_count=0;raw_bytes=0;comparisons=0
for folder in sorted((base/'01_cards').iterdir()):
    card=json.loads((folder/'card.json').read_text()); sid=card['Sample_ID']
    assert card['PSA_Spec_ID']==byid[sid]['PSA_Spec_ID']
    q=json.loads((folder/'validation.json').read_text())
    if q['page_population_matches']:comparisons+=1
    assert all(q['page_population_matches'].values())
    for item in q['raw_files']:
        p=folder/'raw'/item['file'];raw=p.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==item['sha256']
        assert len(raw)==item['bytes']
        inspect_keys(json.loads(raw));raw_count+=1;raw_bytes+=len(raw)
    # Keep unavailable totals explicitly typed as missing in the six-series view.
    p=folder/'csv/history_six_series_long.csv'
    with p.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f);header=reader.fieldnames;rows=list(reader)
    changed=False
    for row in rows:
        assert row['Sample_ID']==sid and row['PSA_Spec_ID']==card['PSA_Spec_ID']
        if row['series']=='total_pop' and row['value']=='':
            row['value_type']='missing_incomplete_grades';changed=True
    if changed:
        with p.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=header);w.writeheader();w.writerows(rows)
assert not secret_keys,'Unexpected credential-like key found; do not print or deliver.'

# Rebuild the main consolidated view after the missing-value type correction.
with (base/'02_combined/history_six_series_long.csv').open('w',encoding='utf-8-sig',newline='') as out:
    w=csv.writer(out);header=None
    for folder in sorted((base/'01_cards').iterdir()):
        with (folder/'csv/history_six_series_long.csv').open(encoding='utf-8-sig',newline='') as f:
            r=csv.reader(f);h=next(r)
            if header is None:header=h;w.writerow(h)
            assert h==header
            w.writerows(r)

missing=[{'Sample_ID':q['Sample_ID'],'series':q['missing_source_series']} for q in qa if q['missing_source_series']]
delayed=[{'Sample_ID':q['Sample_ID'],'missing_total_records':q['total_pop_missing_records'],'first_calculable_utc':q['total_first_calculable_utc']} for q in qa if q['total_pop_missing_records']]
counts={k:sum(q['series'][k]['records'] for q in qa) for k in qa[0]['series']}
nonmissing={k:sum(q['series'][k]['nonmissing'] for q in qa) for k in qa[0]['series']}
finished=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
population_available=sum(q['series']['psa_9_pop']['nonmissing']>0 and q['series']['psa_10_pop']['nonmissing']>0 for q in qa)
status='complete' if not missing else 'complete_with_documented_source_gaps'
summary={'status':status,'cards_requested':200,'cards_captured':200,'price_history_complete_pagination_cards':200,'raw_response_files':raw_count,'raw_response_bytes':raw_bytes,'population_source_available_cards':population_available,'current_page_population_comparison_cards':comparisons,'all_recorded_page_comparisons_match':True,'missing_source_series':missing,'delayed_total_start':delayed,'series_observed_records':counts,'series_nonmissing_records':nonmissing,'original_raw_sha256_verified':True,'credential_like_keys_present':False,'analysis_performed':False,'finished_utc':finished,'finished_kst':datetime.now(timezone(timedelta(hours=9))).isoformat(),'source':'PokeDATA','raw_price_definition':'ebay_avg psa_grade=0 market-value series, USD','total_definition':'Sum of 18 PSA grades after every grade has an initial observation; retain prior cumulative counts at population event timestamps; no extrapolation outside observed POP window.'}
(base/'FINAL_SUMMARY.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
with (base/'collection_status.csv').open('w',encoding='utf-8-sig',newline='') as f:
    fields=['Sample_ID','PSA_Spec_ID','capture_verified','all_six_series_available','missing_source_series','current_page_pop_compared','total_missing_initial_records']
    w=csv.writer(f);w.writerow(fields)
    for q in qa:w.writerow([q['Sample_ID'],q['PSA_Spec_ID'],q['verified_complete'],not q['missing_source_series'],';'.join(q['missing_source_series']),bool(q['page_population_matches']),q['total_pop_missing_records']])
issues=json.loads((base/'issues.json').read_text())
with (base/'issues.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['Sample_ID','status','issue','resolution'],extrasaction='ignore');w.writeheader();w.writerows(issues)
(base/'HANDOFF.md').write_text(f'''# 수집 완료 및 인수인계

확정 목록 200장 모두 정상 브라우저 응답 확보와 CSV 변환을 마쳤다. 다음 미수집 카드는 없다. 3장 검증 후 전체 수집했으며, 통계 분석은 수행하지 않았다.

현재 목록 기준 POP 제공 카드는 {population_available}장이다. 시계열 전체가 결측인 카드·계열은 FINAL_SUMMARY.json의 missing_source_series에 기록했다. 2026-11-14 수정에서는 EN-059 / JP-059를 Mew GG10 / Mew 183 쌍으로, EN-089를 Vaporeon VMAX SWSH182로 교체했다. 교체 이전 원본과 통합본·문제 이력은 03_revisions/2026-11-14/pre_replacement에 보존했다.

최초 등급 관측 시각 차이로 Total 시작 부분에 결측이 있는 카드는 {len(delayed)}장이다. 모든 등급이 관측된 다음 시각부터 계산했으며 상세 시각은 FINAL_SUMMARY.json의 delayed_total_start에 있다. JP-030은 전체 역사 응답을 확보했지만 현재 PSA 요약 표가 표시되지 않아 화면 수치와의 대조는 하지 못했다. 화면과 대조한 {comparisons}장은 PSA 9·10 마지막 값이 모두 일치했다.

폴더 01_cards에는 목록 순번·Sample_ID별 원본과 CSV가 있다. 분석용 여섯 시계열 통합본은 02_combined/history_six_series_long.csv이다. POP 원본 관측값과 복원값을 혼동하지 말고 value_type과 last_observed_utc를 확인한다. 개별 관측 시각들의 합집합을 사용했으며 일별 달력으로 리샘플링하지 않았다. 가격값은 임의 보간하지 않았다.

현재 원본 응답 파일 {raw_count:,}개의 SHA-256을 검증했다. 최종 수집 상태는 FINAL_SUMMARY.json, 카드별 상태는 collection_status.csv, 해결된 오류 및 원본 결측은 issues.csv·issues.json에 기록했다. 재수집이나 추가 검증이 필요하면 README_재개.md와 resume_status.json부터 확인한다. 원본이 비어 있다는 이유로 수집 누락으로 오인하거나 POP을 0으로 채우지 않는다.
''')
ledger=json.loads((base/'progress.json').read_text());ledger['status']=status;ledger['verified_cards']=200;ledger['finalized_at']=finished
(base/'progress.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n')
if (Path(__file__).parent/'process200.py').resolve()!=(base/'process200.py').resolve():shutil.copy2(Path(__file__).parent/'process200.py',base/'process200.py')
if Path(__file__).resolve()!=(base/'finalize200.py').resolve():shutil.copy2(Path(__file__),base/'finalize200.py')
if base.resolve()!=desktop.resolve():shutil.copytree(base,desktop,dirs_exist_ok=True)
checked_files=0
for p in base.rglob('*'):
    if p.is_file():
        target=desktop/p.relative_to(base)
        assert target.exists()
        assert hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256(target.read_bytes()).digest()
        checked_files+=1
(desktop/'DESKTOP_COPY_VERIFIED.json').write_text(json.dumps({'verified_files':checked_files,'all_file_sha256_match':True,'verified_at_utc':datetime.now(timezone.utc).isoformat()},indent=2)+'\n')
print(json.dumps({'cards':200,'raw_files':raw_count,'population_available':population_available,'page_comparisons':comparisons,'missing':missing,'desktop_files_sha256_matched':checked_files,'series_counts':counts},ensure_ascii=False))
