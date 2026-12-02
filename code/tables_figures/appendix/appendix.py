from csv import DictReader, DictWriter
from hashlib import file_digest
from pathlib import Path

work=Path('work/cij_v7')
out=work/'Pokemon_CIJ_Reproducibility_Appendix'
out.mkdir(exist_ok=True)
src=Path('@RESEARCH@')
cost=src/'Pokemon_Cost_Floor_Analysis_2026-11-14'
fee=src/'PSA_Historical_Grading_Fees_2022_2026'
ext=src/'CollectHolo_External_POP_Validation_2026-11-15'
idpop=src/'POP_Identity_Sensitivity_2026-11-18'
existing=Path('outputs').resolve()
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(DictReader(f))
def write(path,cols,data):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=DictWriter(f,fieldnames=cols,extrasaction='ignore')
        w.writeheader()
        w.writerows(data)
    assert len(rows(path))==len(data)
def digest(path):
    with path.open('rb') as f: return file_digest(f,'sha256').hexdigest()

card=rows(src/'Pokemon_Sample_Master_200_Revised_2026-11-14.csv')
cardcols=['Sample_ID','Language','Category','Pair_ID','Card_Title','Set','Card_Number','PSA_Spec_ID']
assert len(card)==200
for k in ['Sample_ID','PSA_Spec_ID']:
    assert len({r[k] for r in card})==200 and all(r[k] for r in card)
assert len({(r['Language'],r['Set'],r['Card_Number'],r['Card_Title']) for r in card})==200
assert all(not r[c].lstrip().startswith(('=','+','-','@')) for r in card for c in cardcols)
write(out/'Card_Manifest_Public_Identifiers.csv',cardcols,card)

fees=rows(fee/'PSA_Historical_Fees.csv')
verified={'official_confirmed','official_archive_point_only'}
source={r['source_id']:r for r in rows(fee/'PSA_Sources.csv')}
selected=[]
for row in fees:
    if row['verification_status'] not in verified or not row['source_url'].startswith('https://'):continue
    cited=source[row['source_id']]
    assert cited['source_class'].startswith('official') if 'source_class' in cited else cited['requested_url'].startswith('https://')
    selected.append(row)
assert len({r['record_id'] for r in selected})==len(selected) and {'F0295','F0419','F0431'}.issubset({r['record_id'] for r in selected})
feecols=['record_id','service','service_original','record_type','offer_type','fee_usd','fee_basis','currency','max_value_usd','value_floor_usd','value_term','membership','min_cards','minimum_condition','eligibility','exclusions','announcement_date','effective_start_date','effective_end_date','start_status','end_status','observed_date','availability','fee_semantics','estimated_turnaround','source_id','source_url','supporting_source_ids','verification_status']
write(out/'PSA_Official_Fee_Evidence.csv',feecols,selected)
for sid in ('S007','S015','E001','A042','S004','S010','S008'):
    data=source[sid]
    assert digest(fee/data['local_evidence'])==data['sha256'],sid

# Only the access index is exported. These original aggregate and support files stay in place.
groups=[
    ('월별 비용 주 결과와 비교 모형',cost,[('tables/primary_regression_results.csv','Strict 주 검정 144개'),('tables/regression_focal_coefficients.csv','주·보조·강건성의 핵심 추정 계수'),('tables/regression_all_coefficients.csv','저장된 전체 계수 및 통제변수'),('tables/model_samples_and_status.csv','추정 또는 미추정 상태와 표본'),('Robustness_Results.csv','기존 강건성 결과'),('tables/robustness_evidence_counts.csv','기존 강건성 검정군 집계'),('tables/strict_sensitivity_common_observations.csv','동일 표본 비교의 지원'),('tables/margin_premium_identity_checks.csv','Margin과 달러 프리미엄 비교'),('tables/cost_incremental_fit.csv','비용 변수 추가 설명력'),('tables/service_model_availability.csv','서비스별 모형 가용성')]),
    ('비용선 접근 및 후속 가격경로',existing,[('Pokemon_Cost_Approach_2026-11-19/Approach_Match_Support.csv','비교 지원과 중단'),('Pokemon_Cost_Approach_2026-11-19/Approach_Match_Balance.csv','표준화 차이'),('Pokemon_Cost_Approach_2026-11-19/Approach_Result_Status.csv','보조 사양 및 미추정 상태'),('Pokemon_Within_Card_Feasibility_2026-11-24/Within_Card_Comparison_Feasibility_Report.md','같은 카드 비교의 별도 진단'),('Pokemon_Heterogeneity_Analysis/Subgroup_Distributions.csv','사건 기술통계 하위표본'),('Pokemon_Demand_Supply_Liquidity_Audit/Stable_Event_Quality.csv','관측 품질 구분')]),
    ('외부 POP와 판본 민감도',ext,[('tables/paired_source_regressions.csv','외부 POP 모형 비교 계수'),('tables/model_samples_status.csv','외부 POP 모델의 지원 및 상태'),('tables/cost_model_not_estimated.csv','비용 회귀 미추정 사유'),('tables/pop_agreement_summary.csv','정의별 일치율')]),
    ('판본 민감도의 대조 표본',idpop,[('182_vs_173_Regression_Comparison.csv','외부 182종·173종 비교'),('200_vs_191_Long_Panel_Comparison.csv','별도 장기 POP 회귀의 200종·191종 비교')])]
lines=['# 기존 검정 결과 파일 목록','',
       '본문은 월별 Strict 주 검정과 지정한 비교 결과를 인용한다. 아래 목록은 지원되지 않은 모형을 포함하여 나머지 기존 결과의 위치를 찾아볼 수 있게 한다. 링크는 저자 내부 보존 위치이며 공개 저장소 주소는 별도 승인 후 확정한다. 원 계수와 제공업체 원자료는 이 목록에 첨부하지 않았다.','']
n=0
for title,root,files in groups:
    lines += [f'## {title}','','| 파일 | 내용 |','|---|---|']
    for relative,note in files:
        p=root/relative
        assert p.is_file(),p
        n+=1
        lines.append(f'| [{p.name}](<{p}>) | {note} |')
    lines.append('')
(out/'Robustness_Results_Index.md').write_text('\n'.join(lines),encoding='utf-8')
(out/'README.md').write_text(f'''# 국문 v7 재현성 부속자료

[카드 식별정보 CSV](Card_Manifest_Public_Identifiers.csv)는 확정 표본의 200종을 식별한다. Sample ID와 Pair ID는 연구용 키다. 카드명·언어·세트·번호·PSA 규격 ID만 옮겼다. 카드 이미지와 제공업체의 응답 값은 넣지 않았다. 카드명에 기록된 판본 표기를 보존했다. 일부 카드의 외부 POP 연결 불확실성은 SI S2에 별도로 남겼다.

[공식료 근거 CSV](PSA_Official_Fee_Evidence.csv)는 기존 이력 중 공식 공지와 공식 페이지 보존본으로 확인 상태가 표시된 {len(selected)}개 기록을 옮겼다. 정확한 시행일, 확인된 종료 경계, 보존 관측일과 상태를 원래대로 보존했다. 중단처럼 요금이 적용되지 않는 정책 행도 포함된다. 시행·종료일 공란은 미확인 또는 해당 없음이다. 하나의 요금이 여러 번 관측될 수 있으며 기록 수를 고유한 요금 구간 수로 읽을 수 없다. 확인되지 않은 연속 적용기간을 만들지 않았다.

[기존 검정 결과 목록](Robustness_Results_Index.md)은 연구의 저장 파일 {n}개를 가리키는 내부용 안내다. 공유본을 만들 때 개인 경로를 공개 저장소의 링크나 승인된 상대경로로 교체해야 한다.

제3자 제공 가격·POP의 원자료나 판매기록 배열은 포함하지 않았다. 공개 후보인 두 CSV와 내부용 검정 목록을 구분해 관리한다. 값의 수준과 후속 변화를 직접 재현하려면 연구에 사용한 보존 시점의 제공업체 자료에 접근해야 한다.
''',encoding='utf-8')
print('Manifest:',len(card),'Official fee records:',len(selected),'Results index:',n)
