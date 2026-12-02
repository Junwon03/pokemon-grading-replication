from common import *
frozen()
r=read(OUT/'tables/regression_focal_coefficients.csv',dtype={'grade':str})
p=r[r.holm_family.eq('primary')];rob=r[r.holm_family.eq('robustness')];secondary=r[r.holm_family.eq('secondary')]
s=read(OUT/'tables/all_standard_service_comparison.csv',dtype={'grade':str})
prem=read(OUT/'tables/dollar_premium_unique_card_months.csv',dtype={'grade':str})
ev=read(OUT/'tables/primary_evidence_counts.csv')
prog=json.loads((OUT/'reproducibility/model_progress.json').read_text())
res=json.loads((OUT/'reproducibility/results_summary.json').read_text())
audit=json.loads((OUT/'reproducibility/data_statistical_validation.json').read_text())
stats=read(OUT/'tables/model_samples_and_status.csv',dtype={'grade':str})
inc=read(OUT/'tables/cost_incremental_fit.csv',dtype={'grade':str})
groups=read(OUT/'tables/coverage_group_comparison.csv',dtype={'grade':str})
sp=read(OUT/'tables/undercoverage_spell_summary.csv',dtype={'grade':str})
def num(x,n=3):return '—' if pd.isna(x) else f'{x:,.{n}f}'
def pv(x):return '—' if pd.isna(x) else f'{x:.3g}'
def rng(z):return str(int(z.min())) if z.min()==z.max() else f'{int(z.min()):,}–{int(z.max()):,}'
def table(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(str(v).replace('|','/') for v in row)+' |' for row in rows])
def result_table(z,extra=None):
 labels={'service':'서비스','grade':'등급','horizon_months':'후속 개월','outcome':'결과','model':'모형','benchmark':'비용 기준','variant':'강건성 조건','term':'설명변수'}
 heads=[labels.get(x,x) for x in (extra or [])]+['β','95% CI','원 p','Holm p','N','카드','월']
 rows=[]
 for _,q in z.iterrows():rows.append([q[c] for c in (extra or [])]+[num(q.coefficient),f'[{num(q.ci95_low)}, {num(q.ci95_high)}]',pv(q.p_value),pv(q.p_holm),f'{int(q.n):,}',int(q.cards),int(q.months)])
 return table(heads,rows)
paras=[]
paras.append('''# PSA 공식 비용 벤치마크·가격 하방·후속 POP 분석

작성일: 2026-11-14. 대상은 최종 수정 포켓몬 카드 200장, 자료 범위는 2022-01-01~2026-10-31이다. 기존 수집 자료와 이전 실증분석은 변경하지 않았다. 비트코인 및 CollectHolo 분석, 개별 카드의 실제 감정비용·기대수익 계산은 수행하지 않았다.

## 핵심 판단

- **RQ1: 조건부 기술통계로 확인 가능.** 관측 프리미엄이 공식 요금을 충당하는 빈도는 등급·서비스·가액 범위에 따라 크게 다르다. Strict Value Bulk에서 미충당 비율은 PSA 9 72.1%, PSA 10 5.1%였다. 실제 제출 자격이나 수익성의 확정 비율은 아니다.
- **RQ2: 주 분석의 증거 부족, 일부 반대 방향 및 가정 의존 패턴.** Strict 주 검정 144개 중 Holm 보정 후 유의한 관계는 한 건이며, 높은 CCR가 더 높은 후속 수익률과 연결되는 방향이었다. 이 관계도 카드 추세 통제 후 약해졌다. 수수료 기준선이 특별한 가격 하방을 만든다고 결론내릴 수 없다. 일부 Sensitivity에서는 미충당 뒤 높은 수익률·낮은 하락폭이 나타나지만 Strict에서 일관되게 재현되지 않는다.
- **RQ3: 일관된 둔화 근거 부족.** Strict 주 POP 모형 72개 중 보정 후 유의한 관계는 없다. 추세 모형의 Value Bulk·PSA 10·3개월 CCR 한 건은 예상 방향이지만 고립된 결과다. 감정 완료 POP을 신규 제출 행동으로 해석할 수 없다.
- **독립적인 생산비용 효과는 식별하지 못한다.** 월 공통 수수료를 빼는 Margin과 Dollar Premium은 월 고정효과 아래 같은 정보를 담는다. CCR의 추가 설명력도 월별 프리미엄 기울기 변화와 분리되지 않는다.

## 1. 사전 명세와 자료 구성

[Analysis_Protocol.md](Analysis_Protocol.md)를 새로운 기술통계와 회귀 전에 확정했다. 동결 SHA-256은 `9f204456ca3c2e3cbcd9fd9c2257d41d921b5892be5dc1d52c580a49b34f6599`이다. 분석 후 기준값·시차·표본을 유의성에 맞춰 바꾸지 않았다. 누락된 Sensitivity 요금 수준별 검증을 동일한 명세로 보완했으며, 검증 중 발견한 Premium 10 시작 요금의 62개 조건부 비교 행은 명세대로 제외했다. 이 서비스의 추정된 회귀는 원래 없었으므로 회귀계수 변경은 없다. 관련 로그를 보존했다.

기본 앵커는 **UTC 월말 00:00의 실제 관측 가격**, 민감도 앵커는 매월 15일이다. Raw와 해당 PSA 등급 가격이 같은 날짜에 존재하고 양수인 경우만 가격차를 계산했다. PSA 9 표본에 PSA 10 가격을 요구하지 않았다. 가격 보간·이월·최근 날짜 대체는 하지 않았다. PokeDATA의 일별 가격곡선은 개별 체결 가격을 뜻하지 않는다.

POP은 원시 18등급 누적 변경 기록에서 상태를 복원했다. 전체 등급 초기화 이후부터 마지막 원시 이벤트까지, 가격 시각 이전의 최근 상태만 사용했다. 최초 관측 이전과 마지막 원시 관측 이후는 결측이며 수정 감소도 유지했다. 1·3·6개월 후속 관측과 과거 통제는 정확한 목표 달 키로 결합했다. 누락된 달을 행 이동으로 건너뛰지 않았다.

200장 모두 기본 월간 자료에 보존했다. 월말·15일을 합한 원래 카드·앵커 관측은 20,956개이며, 서비스·등급 복제 관측과 구별한다. 원본 관측 시각의 정합성은 확인했지만 과거 가격곡선이 사후에 재산정되었는지에 관한 vintage 정보는 없으므로 당시 실시간 이용 가능성까지 입증한 것은 아니다.

## 2. A: 공식 서비스 비용 벤치마크

19개 정규 서비스와 54개 구분된 행사 옵션, 총 73개를 서비스 비용 패널에 보존했다. 16,936개 행은 서비스×앵커×Strict/Sensitivity 상태이며 미확인·중단도 포함한다. 행사 옵션 수가 독립적인 요금 변경 횟수를 뜻하지 않는다.

- **Strict:** 공식 시행일과 종료 경계가 근거로 확인된 구간만 연결했다. 과거 페이지의 점 관측은 월말까지 소급하지 않았다. 조사 종료일을 미확인 요금의 종료일로 가정하지 않았다. 따라서 Strict 기술통계에 2022년 Bulk 한 달이 포함되지만, 회귀 요건을 충족하는 서비스의 설명변수 기간은 주로 **2025-01~2026-08**이다. 전체 2022~2026 기간의 연속 수수료 이력을 확인했다고 주장하지 않는다.
- **Sensitivity:** 이미 관측한 마지막 공식 요금·조건이 다음 확인·중단·개명·명시 종료까지 유지됐다고 가정한다. 관측 이전으로 소급하지 않았다. 이 가정은 실제 요금의 계속 적용을 검증한 사실이 아니다. 일부 행사도 시작·철회가 불명확하여 긴 가정 구간이 생길 수 있으므로 행사 결과는 보조 자료로만 읽는다.
- 스포츠·타 IP 전용 서비스는 포켓몬 부적격으로 분리했다. 출시연도 제한이 있지만 최종 명부에 연도가 없어 자격을 확인할 수 없는 행사도 기본 비교에서 제외했다. 회원·최소 수량·가액 상한과 원문 조건을 보존했다. Value 계열 신규 접수 중단을 이용 가능 기간으로 처리하지 않았다.
- 감정 후 PSA 평가액이 없으므로 해당 등급 시장가격을 가액 범위의 **대용치**로 사용했다. 범위 밖·상한 미확인은 기본 비교에서 제외한다. 회원·묶음 제출·실제 경로는 미관측이어서 범위 안 관측도 모두 **조건부 비교**다. 시장가격이 범위 밖이라는 이유로 실제 PSA 거절을 관측했다고 말할 수 없다.
- Premium 10은 전체 고정 요금이 아닌 시작 요금이므로 정확 CCR에서 제외했다. 실제 오버차지·상위 서비스 변경·배송·보험·판매비·회원비 배분·등급 확률은 계산하지 않았다. 언어 EN/JP는 미국 직접 제출 여부를 나타내지 않는다.

현재 비용·가격 비교 파일은 705,198행이며, 두 앵커를 합한 기본 조건부 비교 대상은 514,414행이다. 같은 카드·월이 서비스별로 반복되므로 이를 독립 카드 가격 표본 수로 합산하지 않는다. 미확인 비용 행은 카드마다 반복하지 않고 서비스 패널에 한 번씩 보존했다. 출처 URL·원래 시행일과 보존 시각은 [근거 대조표](reproducibility/PSA_Source_Crosswalk.csv) 및 비용 패널에 분리했다.

## 3. B: 프리미엄과 비용 충당

`Premium = PSA 가격 − Raw 가격`, `CCR = Premium / 공식 서비스 요금`, `Margin = Premium − 요금`이다. 음수 프리미엄을 보존했다. CCR=1은 공식 감정료만 충당하는 산술 기준이며 실제 투자수익 손익분기점이 아니다.

### 서비스 중복 없는 달러 프리미엄
''')
z=prem[prem.group.eq('All')&prem.weight.eq('observation')].sort_values('grade')
paras.append(table(['등급','카드·월 N','카드','중위 USD','25%–75% USD','평균 USD','음수 비율'],[[q.grade,f'{int(q.n_card_months):,}',int(q.cards),num(q.dollar_premium_median,2),f'{num(q.dollar_premium_p25,2)}–{num(q.dollar_premium_p75,2)}',num(q.dollar_premium_mean,2),f'{100*q.fraction_negative:.2f}%'] for _,q in z.iterrows()]))
paras.append('''
평균이 중위보다 훨씬 커 고가 카드의 오른쪽 꼬리가 강하다. 사후 윈저화·이상치 제거를 하지 않았다. 가격차는 서로 다른 Raw·PSA 시장 시계열의 차이이며 동일 실물 카드의 감정 전후 이익이 아니다.

### 모든 정규 서비스의 Strict 미충당 비율

각 셀은 `CCR≤1 비율 / 카드·월 N / 카드 수`다. —는 0%가 아니라 검증된 기간 또는 적격 가격쌍이 없음을 뜻한다. 서로 다른 서비스·등급의 가액 범위와 기간이 다르다.
''')
rows=[]
for service in s.service.drop_duplicates():
 cells=[]
 for grade in ['9','10']:
  q=s[s.service.eq(service)&s.grade.eq(grade)&s.benchmark.eq('Strict')&s.weight.eq('observation')].iloc[0]
  cells.append('—' if q.n_card_months==0 else f'{100*q.fraction_CCR_le1:.1f}% / {int(q.n_card_months):,} / {int(q.cards)}')
 rows.append([service]+cells)
paras.append(table(['서비스','PSA 9','PSA 10'],rows))
paras.append('''
Value Bulk의 CCR 중위는 PSA 9 **0.613**, PSA 10 **2.642**, Margin 중위는 각각 **−$8.05**, **+$35.36**이었다. Value는 각각 CCR **0.490**, **2.132**, Margin **−$13.74**, **+$30.90**이었다. 단일 요금을 실제 원가로 지정한 결과가 아니며 저가 서비스와 고가 서비스의 미충당 비율 차이는 산술적으로도 발생한다.

일반/프로모 및 언어 집단의 차이도 있다. 아래는 동일한 Value Bulk 조건에서의 기술 비교이며, 집단별 카드 구성·기간·가격 범위 차이를 통제한 인과 비교가 아니다.
''')
g=groups[groups.benchmark.eq('Strict')&groups.service.eq('Value Bulk')&groups.weight.eq('observation')&groups.group.ne('All')]
paras.append(table(['등급','집단','미충당 비율','N','카드'],[[q.grade,q.group,f'{100*q.fraction_CCR_le1:.1f}%',f'{int(q.n_card_months):,}',int(q.cards)] for _,q in g.iterrows()]))
paras.append('''
관측치 가중과 카드 동일 가중의 분포·평균·비율, 모든 Sensitivity 서비스·행사, 월별 변화 및 요금 수준별 비교는 `Cost_Coverage_Summary.xlsx`와 `tables/coverage_*.csv`에 보존했다. 공통 카드·서비스·월에서 Strict/Sensitivity의 CCR 차이는 0이었으며, 양자의 전체 차이는 주로 추가되는 기간·표본에서 비롯된다. 전체 비율 차이를 수수료 차이의 순수 효과로 해석하지 않는다.

미충당 지속은 **연속 월말 관측 수**로 측정했다. 중간 달의 결측·부적격·중단은 구간을 끊고 양끝 검열을 표시했다. 월내 일별 상태의 지속기간을 복원한 것이 아니다.
''')
z=sp[sp.benchmark.eq('Strict')&sp.service.isin(['Value Bulk','Value'])&sp.service_offer_id.str.startswith('STD_')]
paras.append(table(['서비스','등급','관측 구간','월 수 중위','월 수 최대','시작 검열','끝 검열'],[[q.service,q.grade,int(q.spells),num(q.median_observed_months,1),int(q.max_observed_months),f'{100*q.left_censored_fraction:.1f}%',f'{100*q.right_censored_fraction:.1f}%'] for _,q in z.iterrows()]))
paras.append('''
## 4. C: 모형·표본과 검정

서비스와 PSA 등급을 각각 분리하고 1·3·6개월 후속 결과를 추정했다. 기본식은 `Y_i,t+h = β X_i,t + Z_i,t θ + 카드 FE + 달력 월 FE + 오차`다. Z는 현재 등급·Raw 로그가격, 직전 1·3개월 등급·Raw 로그수익률, 현재 log Total POP 및 직전 1·3개월 POP 증가율이다.

X는 미충당 지표(AdjustedState), CCR, ΔCCR, Dollar Premium/100, Margin/100, Premium+CCR, 기준 1 전역 분절 모형이다. 무통제 State는 보조 기술 비교다. 후속 결과는 등급 로그수익률, 하락 여부, 하락폭, 달러 프리미엄 변화, Total POP 증가율·증가량, PSA 9·10 POP 증가량이다. 하락폭은 `max(−단순수익률%,0)`로 비하락 행의 0을 유지했다. 하락 여부는 선형확률모형이므로 β×100이 퍼센트포인트 차이다.

카드·월 이중 군집 표준오차, 유한표본 보정 및 `t(min(카드 수,월 수)−1)`를 사용했다. CI는 개별 95% 구간으로 동시 신뢰구간이 아니며, 검정 판단에는 Holm 보정 p를 사용한다. 최소 300행·30장·8개월 및 필요한 상태별 관측을 충족하지 못하면 미추정으로 표시했다. 주 분석은 Strict의 AdjustedState/CCR × 가격수익률/Total 증가율 × 모든 가능한 정규 서비스·등급·시차, 총 144계수다.

주 분석 가능 서비스는 Express, Regular, Super Express, Value, Value Bulk, Value Plus 6개다. Bulk·TCG Bulk·Value Max의 Strict 기간은 너무 짧고, 다른 등급은 검증된 연속 구간이 없거나 가격쌍·자격이 부족하여 주 회귀를 추정하지 못했다. 개별 모형에 200장이 모두 포함된 것은 아니다.

### 후속 시차별 Strict 주 분석의 실제 표본

아래 범위는 모든 가능한 서비스와 두 주 모형 사이의 최소~최대다. 카드 수나 관측치를 서비스 사이에서 더하지 않았다. 기간은 설명변수의 관측 기간이며 후속 결과의 끝은 최대 2026-10이다.
''')
rows=[]
for (grade,h,out),q in p.groupby(['grade','horizon_months','outcome']):rows.append([grade,int(h),'수익률' if out=='return' else 'Total 증가율',rng(q.n),rng(q.cards),rng(q.months),q.date_first.min()[:10]+'~'+q.date_last.max()[:10]])
paras.append(table(['등급','후속 개월','결과','N 범위','카드 범위','월 군집 범위','분석 앵커 기간'],rows))
paras.append(f'''
전체 사전 모형·보조·강건성 중 추정된 모형은 {prog['estimated']:,}개이며, 이는 새로운 독립 표본 수가 아니다. 모든 계수와 통제변수는 `tables/regression_all_coefficients.csv`, 핵심 계수는 `tables/regression_focal_coefficients.csv`, 모형별 미추정 사유는 `tables/model_samples_and_status.csv`, 카드별 실제 참여 수는 `Data_Coverage.csv`에 있다. `Data_Coverage.csv`는 Excel 단일 시트의 행 제한보다 크므로 카드별 조회에는 CSV 분석 도구를 사용한다.

## 5. 주 결과와 RQ2·RQ3 판단

주 검정 144개를 한 가족으로 Holm 보정했다. 아래 부호 수는 독립된 반복 실험의 수가 아니다. 높은 CCR가 낮은 미래 수익률/높은 POP 증가율과, 미충당 지표가 높은 미래 수익률/낮은 POP 증가율과 연결되면 가설 방향으로 읽되 인과해석은 하지 않는다.
''')
paras.append(table(['결과','설명변수','계수 + / −','원 p<.05','Holm p<.05','가설 방향 유의'],[[q.outcome,q.term,f'{int(q.positive)} / {int(q.negative)}',int(q.raw_p_lt05),int(q.holm_lt05),int(q.supporting_holm)] for _,q in ev.iterrows()]))
paras.append('''
**보정 후 유의한 주 결과 전체**는 다음 한 건이다. CCR 1단위 증가와 후속 3개월 로그수익률 약 6.64포인트 증가의 조건부 연관성이다. 같은 달의 해당 서비스 요금이 $299이면 CCR 1단위는 프리미엄 $299 차이에 해당한다. 낮은 충당 여력에서 하락이 완화된다는 방향과 반대지만 그 자체로 반대 인과관계를 입증하지 않는다.
''')
paras.append(result_table(p[p.p_holm.lt(.05)],['service','grade','horizon_months','outcome','model']))
paras.append('''
### 카드 추세 및 다른 강건성

이 주 결과 한 건의 모든 사전 강건성 결과를 아래에 함께 보인다. 추세를 넣으면 β는 0.764로 줄고 CI가 0을 포함한다. 15일 앵커에서는 양의 관계가 남지만, 카드 동일 가중·집단·가격 변경 제한에서는 넓은 강건성 검정군 보정 후 유의하지 않았다. 표본 제한 결과가 비유의라는 사실은 효과 부재의 확정 증거가 아니다.
''')
z=r[r.service.eq('Super Express')&r.grade.eq('9')&r.horizon_months.eq(3)&r.outcome.eq('return')&r.model.eq('CCR')]
paras.append(result_table(z,['benchmark','variant']))
paras.append('''
과거 1개월 내 실제 가격 변경이 있었던 행과 과거·후속 종점 가격 모두 달라진 행을 따로 제한했다. 종점 변경 조건은 미래 결과로 표본을 선택하므로 안정성·수익률 비교에 선택 편의가 생긴다. 주 표본을 대체하는 더 정확한 인과 표본으로 취급하지 않았다. 프로모·EN 등 일부 집단·서비스 조합은 최소 표본 요건을 충족하지 못했다.

### Sensitivity 및 고립된 POP 결과

Strict에서 가격 하방의 일관된 근거는 부족하지만, 마지막 공식 요금의 지속 가정 아래 Value·PSA 10의 미충당 지표는 1/3/6개월 수익률과 모두 양의 관계를 보인다. 이는 기간과 표본을 추가한 결과이고, Strict에서의 안정적인 재현이나 카드 추세까지 통과한 독립 비용효과로 해석할 수 없다.
''')
z=rob[rob.benchmark.eq('Sensitivity')&rob.variant.eq('base')&rob.service.eq('Value')&rob.grade.eq('10')&rob.model.eq('AdjustedState')&rob.outcome.eq('return')]
paras.append(result_table(z,['service','grade','horizon_months','outcome','model']))
paras.append('''
Strict 카드 추세 검증에서 유일하게 보정 후 남는 POP 관계는 다음과 같다. 높은 CCR와 높은 후속 증가율이라는 가설 방향이지만 한 서비스·등급·시차에 한정되며 기본 주 POP 모형에서 재현되지 않는다. 적은 월 군집 및 군집 분산의 민감성도 함께 고려해야 한다.
''')
paras.append(result_table(rob[rob.benchmark.eq('Strict')&rob.variant.eq('card_trends')&rob.p_holm.lt(.05)],['service','grade','horizon_months','outcome','model']))
paras.append('''
보조 PSA 9·10 증가량 검정 중 보정 후 남은 관계 전체는 아래 두 건이며 모두 Sensitivity에 의존한다. PSA 10 증가량에서는 보정 후 유의한 관계가 없다. 증가율과 증가량, 지표·연속 변화, 1/3/6개월에서 일관된 공급 둔화 패턴을 확인했다고 할 수 없다.
''')
z=secondary[secondary.outcome.isin(['delta_psa_9_pop','delta_psa_10_pop'])&secondary.p_holm.lt(.05)]
paras.append(result_table(z,['benchmark','service','grade','horizon_months','outcome','model','term']))
paras.append('''
따라서 RQ2는 **Strict 증거 부족·일부 반대 방향 관측, Sensitivity에서 부분적 패턴**, RQ3는 **일관된 지지 근거 부족**으로 평가한다. 전체 보조 모형에는 통계적으로 유의한 관계도 다수 있으므로 모두 표에 보존했으며, 이 보고서의 결론은 특정 유의 계수 하나를 골라 내린 것이 아니다. Strict의 통제된 하락 여부·하락폭·기준선 분절 검증에서도 Holm 보정 후 남는 관계는 없었다. 이는 기준선 효과가 없음을 입증한 동등성 검정은 아니다.

## 6. 비용의 추가 설명력과 평균회귀 문제

동일 서비스·월에서 공통 요금을 F라 하면 `Margin = Premium − F`이다. 월 고정효과가 F를 흡수하므로 두 변수의 잔차는 같다. 동일 표본 984쌍의 Dollar/Margin 모형을 대조한 최대 표준화 적합값 차이는 약 2.10×10⁻¹³, Within R² 차이는 약 3.33×10⁻¹⁶이었다. Margin 결과를 새로운 비용효과로 셀 수 없다.

CCR는 같은 월 안에서 Premium의 스케일 변환이다. 단일 요금 구간에서 Premium과 CCR를 함께 넣는 Joint 모형은 정확히 공선적이어서 추정하지 않았다. 요금 수준이 여러 개인 경우에도 추가항은 월별 프리미엄 기울기 변화와 구분되지 않는다.
''')
paras.append(f'''
동일 표본 Joint/Premium 비교 {len(inc):,}개에서 추가 Within R²의 중위는 **{res['incremental_r2_median']:.6f}**, 최대는 **{res['incremental_r2_max']:.6f}**였다. 이는 표본 내 설명력 변화이며 표본 밖 예측력이나 독립적인 비용 인과효과가 아니다. 최대값 한 건으로 비용설을 지지하지 않는다. 전체 비교는 `tables/cost_incremental_fit.csv`와 회귀 통합문서에 있다.

현재 가격 수준과 과거 수익률·POP 추세, 카드별 장기 추세를 검토했어도 낮은 현재 가격 뒤의 평균회귀·품질 차이·가격곡선 재산정·서비스 선택을 제거했다고 주장할 수 없다. State와 통제 모형은 사용 가능한 행 수가 달라 원계수 변화 전체를 통제변수 추가의 효과로만 해석하지 않는다. 수수료에 근접한 가격을 인위적으로 선택하거나 대역폭을 반복 탐색하지 않았다. CCR=1 분절 모형도 전역적 관측 모형이며 회귀불연속 인과설계가 아니다.

## 7. 한계와 검증 결과

1. **비용 자료의 공백:** Strict 회귀는 사실상 2025~2026에 집중된다. Sensitivity의 2022~2026 장기 결과는 마지막 관측의 유지 가정에 의존한다. 서비스별 시기·상한·회원/수량 조건이 달라 등급 간 차이를 순수 등급 효과로 읽을 수 없다.
2. **실제 원가·제출 자격 미관측:** 회원비, 경로, 주문 규모, 실제 사후 가액과 오버차지, 운송/판매비, 등급 확률을 모른다. 가액 상한에 현재 등급 가격을 쓰면서 표본 선택이 생길 수 있다. 기대수익·수익성·차익거래·물리적 원가 하한을 추정하지 않았다.
3. **가격 자료:** 일별 곡선은 거래별 체결이 아니며 정체·갱신 지연이 있다. 갱신 표본 제한도 선택 편의를 만든다. 희소 고가 카드와 극단적인 오른쪽 꼬리가 결과에 영향을 줄 수 있다.
4. **공급 측정:** POP은 누적 인증 완료 수량이며 신규 제출이 아니다. 대기 물량과 서비스 처리 지연으로 제출 결정과 완료 시점이 다르다. 감소는 원시 수정으로 보존했다. POP 이월은 변경 기록의 누적 상태 복원이고 수집 누락의 복원이 아니다.
5. **표본·추론:** 최종 200장 선정 및 자료 가용성에 따른 선택 편의가 있을 수 있다. 일반/프로모·언어별 구성이 다르고 일부 그룹이 작다. 주 회귀 월 군집은 12~20개여서 유한표본 추론은 불안정할 수 있다. 중첩 후속 구간은 카드 군집으로 고려했지만 장기 공통 오차를 완전히 해결하지 못한다. 많은 서로 의존적인 모형이 있어 원 p와 Holm p를 함께 제공한다. 개별 95% CI와 다중검정 판단은 구별해야 한다.
6. **수치적 추론 불가:** 전체 핵심 계수 중 음의 이중 군집 분산이 {prog['negative_focal_cluster_variances']}개 있었다. 계수는 남기고 SE·CI·p는 결측 및 명시적 플래그로 처리했다. 유리한 대체 표준오차로 교체하지 않았다. 이는 개별 검정의 수치·군집 한계이며 모든 회귀가 실패했다는 뜻은 아니다.

검증에서는 결측을 포함한 월간 가격 셀 {audit['original_price_values_compared']:,}개를 기존 가격 CSV와 대조했고, 등급별 독립 시각 조회 {audit['independent_pop_grade_lookups']:,}건으로 POP 상태를 확인했다. 교체 카드를 포함한 10장의 실제 가격 2,973개는 원 JSON과도 대조했다. 목표 달 연결, 미래 이벤트 비사용, 요금·중단·자격 분리, CCR/Margin/ΔCCR 산술, 모형 참여 수, t 신뢰구간 및 Holm 계산을 검증했다. 실제 카드 50장씩을 사용한 두 결과변수의 기본·추세·가중 모형 6개에서 명시적 더미 OLS/군집 공분산과 별도로 대조해 일치했다. 기존 4개 입력 폴더의 4,220개 파일은 최종 해시 대조 로그에 보존한다.

## 8. 향후 비트코인 비교에 쓸 수 있는 지표

차원이 없는 `CCR`, `Margin/F = CCR−1`, 미충당 관측 비율과 연속 관측 구간, 이후 수익률·하락폭·공급 증가율을 비교 축으로 사용할 수 있다. 다만 PSA 인증은 기존 카드의 인증 상태를 바꾸는 선택적 서비스이며 비트코인 신규 발행과 동일한 생산 과정이 아니다. 감정료와 채굴 비용의 범위도 다르므로 어느 쪽도 동일한 원가 하한으로 강제하지 않는다. 이번에는 비트코인 자료나 회귀를 실행하지 않았다.

## 9. 파일과 재현 방법

저장 위치: `{OUT}/`

- `Analysis_Protocol.md`: 결과 확인 전 동결한 정의·추정·검정 기준.
- `PSA_Service_Cost_Panel.csv`: 모든 서비스·행사의 요금/조건·미확인·중단 상태와 근거 시각.
- `Price_Cost_Coverage.csv`: 날짜·Sample_ID·PSA Spec ID, 가격차·CCR·Margin·자격/가정 플래그. 두 앵커가 포함되어 `anchor`로 구분한다.
- `Cost_Coverage_Summary.xlsx`: 서비스별·집단별·월별·요금 수준별·행사 비교와 지속 관측 요약.
- `Regression_Results.xlsx`: 주 결과·모든 보조 핵심 계수·강건성·모형별 표본·추가 설명력·항등식 검증. β·95% CI·원 p·Holm p·N·카드 수·기간을 제공한다.
- `Robustness_Results.csv`: 보정 결과와 추론 불가 플래그를 포함한 전체 강건성 핵심 계수.
- `Data_Coverage.csv`: 원 카드별 기간, 추정 모델의 카드별 참여 수 및 미추정 사유.
- `tables/`: 모든 회귀 통제계수, 상세 분포·추정/미추정 로그·개별 관측 지속 구간.
- `data/`: 실제 월간 가격/POP, 복원 POP 이벤트 및 재현용 모형 캐시.
- `figures/`: 서비스별 미충당 비율과 전체 Strict 미충당 지표 계수 그래프.
- `reproducibility/`: 코드·프로토콜 동결·출처 대조·검증·입력/출력 해시 로그.

분석 코드는 `reproducibility/code/`에 보존한다. `README_Reproduce.md`에 실행 순서와 환경·보존 확인을 기록했다. CSV의 빈칸은 미확인·관측 불가·추론 불가일 수 있으므로 상태 열과 함께 읽어야 하며 0으로 치환하면 안 된다.

![서비스별 조건부 미충당 비율](figures/coverage_by_service.png)

![Strict 미충당 지표의 전체 주 계수](figures/primary_state_results.png)
''')
(OUT/'Pokemon_Cost_Analysis_Report.md').write_text('\n\n'.join(paras))
print('Korean research report saved',flush=True)
