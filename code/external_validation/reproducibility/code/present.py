from pathlib import Path
import json,sys,shutil,os
import pandas as pd
import numpy as np
from prepare import O,C,S,CH,W,save,dump
sys.path.insert(0,str(W/'work/analysis_deps'))
os.environ.setdefault('MPLCONFIGDIR',str(O/'reproducibility/mplconfig'))
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt

def md(df):
 def f(v):
  if pd.isna(v):return '—'
  if isinstance(v,float):return f'{v:.6g}'
  return str(v).replace('|','/').replace('\n',' ')
 return '| '+' | '.join(map(str,df.columns))+' |\n| '+' | '.join(['---']*len(df.columns))+' |\n'+'\n'.join('| '+' | '.join(f(v) for v in r)+' |' for r in df.itertuples(index=False,name=None))
def write(name,s):(O/name).write_text(s.strip()+'\n')
def read(n,**kw):return pd.read_csv(O/'tables'/n,**kw)
a=json.loads((O/'reproducibility/preparation_audit.json').read_text());cost=json.loads((O/'reproducibility/cost_audit.json').read_text())
r=read('paired_source_regressions.csv');ag=read('pop_agreement_summary.csv');matched=pd.read_csv(O/'Matched_Cards.csv',dtype=str);unmatched=pd.read_csv(O/'Unmatched_Cards.csv',dtype=str)
timing=read('matched_state_timing.csv');ts=timing.groupby('metric').agg(n=('PD_minus_CH_hours','size'),median_hours=('PD_minus_CH_hours','median'),p25_hours=('PD_minus_CH_hours',lambda x:x.quantile(.25)),p75_hours=('PD_minus_CH_hours',lambda x:x.quantile(.75)),min_hours=('PD_minus_CH_hours','min'),max_hours=('PD_minus_CH_hours','max')).reset_index();save(ts,'timing_summary.csv')
cs=read('cost_followup_descriptive.csv');corr=read('population_corrections.csv');correction_summary=corr.groupby(['source','metric'])[['decreases','increases']].sum().reset_index();save(correction_summary,'correction_summary.csv')
bycard=read('pop_agreement_by_card.csv');persistent=bycard[bycard.metric.eq('psa10')].sort_values('mean_absolute_difference',ascending=False).head(12);save(persistent,'largest_PSA10_differences_not_excluded.csv')
old=pd.read_csv(W/'outputs/pokemon_empirical_2026-11-14/tables/regression_coefficients.csv');old=old[old.variant.eq('main')&old.model.isin(['L9','L10','V9','V10'])&old.term.eq('log_total_pop')];save(old,'original_long_sample_context_unchanged_values.csv')
ar=ag[ag.group.eq('All')].copy();ar['exact_match_percent']=100*ar.exact_match_fraction
summary=ar[['interval_days','metric','n','exact_match_percent','mean_absolute_difference','correlation']].copy();summary.columns=['间隔天数','指标','N','准确一致率%','平均绝对差','相关系数'];summary.columns=['간격 일수','비교 지표','N','정확 일치율%','평균 절대차','상관계수']
core=r[r.source.isin(['PD_numeric18','CH_numeric18'])&r.variant.isin(['daily','card_trends'])&r.model.isin(['L9','L10'])]
corecols=['variant','model','source','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','dates']
costrows=[]
for keys,g in cs[cs.benchmark.eq('Strict')&cs.horizon_months.eq(1)&cs.outcome.eq('total_growth')&cs.source.isin(['PD_numeric18','CH_numeric18'])].groupby(['service','grade']):
 row=dict(service=keys[0],grade=keys[1]);
 for source in ['PD_numeric18','CH_numeric18']:
  for state in ['under_fee','above_fee']:
   z=g[g.source.eq(source)&g.state.eq(state)]
   row[source+'_'+state]=float(z.iloc[0].outcome_mean) if len(z) else np.nan
   if source=='PD_numeric18':row['n_'+state]=int(z.iloc[0].n) if len(z) else 0
 row['months']=int(g.months.max());costrows.append(row)
costtable=pd.DataFrame(costrows);save(costtable,'strict_one_month_growth_comparison.csv')
shutil.copy2(CH,O/'data/CollectHolo_original_psa_population_daily.csv');shutil.copy2(S/'00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv',O/'reproducibility/final_manifest_unchanged.csv')
# Reuse the old cost eligibility ledger to expose services that could not be aligned at all.
cov=pd.read_csv(C/'Price_Cost_Coverage.csv',usecols=['benchmark','service_offer_id','service','grade','anchor','analysis_eligible']);cov=cov[cov.anchor.eq('month_end')&cov.analysis_eligible.eq(True)]
allservices=cov[['benchmark','service_offer_id','service','grade']].drop_duplicates()
seen=cs.groupby(['benchmark','service_offer_id','service','grade']).n.max().reset_index(name='largest_followup_cell_n')
avail=allservices.merge(seen,how='left');avail['external_followup_available']=avail.largest_followup_cell_n.notna();save(avail,'cost_service_external_availability.csv')

write('External_POP_Validation_Report.md',f'''
# CollectHolo 외부 PSA POP 검증 보고서

2026-11-15. 가격과 공식 PSA 요금은 기존 원본을 사용하고 POP 출처만 바꿔 비교했다. 원본·기존 회귀·기존 보고서는 수정하지 않았다. 이번 회귀는 외부 POP 검증용 새 결과이며 기존 추정치를 덮어쓰지 않는다.

## 1. 자료와 교집합

사용 원본은 `{CH}`다. Daniel/CollectHolo가 제공했다고 사용자가 지정한 파일이며 제공자의 서버/수집법을 별도로 인증한 것은 아니다. **44,106행·263 PSA 규격·262 request_row**, 날짜2026-04-06~2026-10-17이다. 'daily'라는 파일명과 달리 초반에는 드문 관측이 있고 카드별 결측 날짜도 있다. 없는 날짜를 만들어 채우지 않았다. 같은 PSA ID·날짜 및 ID·기록시각 중복은 없고 주요 수치의 원본 결측도 없다.

최종200종과 정확한 PSA Spec ID가 겹치고 이름·언어·번호·세트 대응을 확인한 것은 **182종(EN90·JP92, 일반160·프로모22, 일반80쌍)**이다. 최종명부18종은 원본에 해당 ID가 없어 제외했다. 외부 자료에만 있는81규격도 재도입하지 않았다. 결과에 따라 표본을 교체하지 않았다.

카드명·세트 번역 및 접미사 차이는 명시적인 별칭으로만 처리했다. 원본에 판본 열이 없으므로 확정 명부의 규격 ID와 기존 판본 검증 기록을 함께 사용했다. 오래된12개 미확정 플래그는 뒤에 작성된 공식 PSA 라벨·규격 연결 검증표에서 해소된 기록을 확인했다. 이번에182종의 실물을 새로 확인했다는 뜻은 아니다. 세부 근거와 공식 라벨/URL·기존 확인 수준은 `Matched_Cards.csv`에 있다. 새 공식 규격 페이지는 로그인 연결/접근 실패가 있어 신규 확인 성공으로 기록하지 않았다.

Pikachu의 request_row34에는 Yellow Cheeks745575와 Red Cheeks544077가 모두 있다. 최종 명부의745575만 사용하고 두 규격을 합산하지 않았다. `Unmatched_Cards.csv`에는 최종18종과 외부전용81규격을 universe로 구별한다.

### 최종 명부에서 제외된18종

{md(unmatched[unmatched.universe.eq('final_200')][['Sample_ID','PSA_Spec_ID','Card_Title','exclusion_reason']])}

세 교체 카드 EN059/JP059 Mew와 EN089 Vaporeon은 현재 원본에 없다. 예전 Magmortar/Pikachu on the Ball 자료로 되돌려 채우지 않았다. 제외 기준은 자료·식별 정보에 따른 것이며 회귀 결과와 무관하다.

## 2. Total의 정의가 실제로 달랐다

원본44,106행 전부에서 **CollectHolo psa_total = 숫자18등급 합 + Auth + Qualified Total**이 성립한다. Qualified 하위항목 합도 해당 Total과 일치한다. `auth`는 이 파일의 인증등급 수량 열이며 인증토큰이 아니다.

기존 PokeDATA 계산 Total은 숫자18등급의 합이다. 따라서 CH 원래Total을 그대로 비교한 결과와, **CH 숫자18등급 합으로 정의를 맞춘 결과**를 모두 보존했다. Auth/Qualified를0으로 바꾸거나 원본Total을 수정하지 않았다. 주 출처 비교는 PD_numeric18 대 CH_numeric18이며 CH_reported_total은 별도 정의 민감도다. 기존 Total이 PSA의 모든 인증 범주를 포함한다고 쓰면 안 된다.

## 3. 시점과 가격 연결

CH `recorded_at_utc`는 Z가 붙은 실제 기록시각이고 날짜 열과 모두 같은 UTC날짜다. PD는 해당 CH시각보다 늦지 않은 최종 변경 상태를 조회하되 원본의18등급 초기화 이전/마지막 이벤트 이후는 결측이다. 실제 기록시각이 정확히 같은 관측은 **0건**이다. 아래 일치율은 동일한 CH기준시각에 비교한 **as-of 누적 상태의 일치율**이며 같은 시각에 두 업체가 PSA를 동시에 조회했다는 뜻은 아니다. PD 변경 기록이 완전한 상태 기록이라는 기존 가정도 남는다.

비교 가능한 POP행은29,185건/182종, 기간최대4월6일~10월8일이다. 전체CH 매칭행30,525건 중1,340건은 PD 관측창 밖이라 비교값을 만들지 않았다. 관측된 마지막 등급 변경이 오래됐다는 사실만으로 업데이트 실패를 단정하지 않는다.

가격은 CH 기록 뒤의 **다음 UTC자정 날짜에 실제 존재하는 PokeDATA 가격**만 연결했다. PD도 같은 CH 기준시각을 쓴다. 따라서 미래 장중 POP을 자정 가격에 붙이지 않았고, 두 출처가 같은 정보시점·가격·카드·날짜를 공유한다. 이전 같은날 마지막POP 이벤트 모형과의 시점 규칙 차이는 공개한다. 최종가격 패널30,345행/182종,4월7일~10월18일이다. CH180행은 다음자정의 원가격이 없어 제외됐다. 근접일 대체나 가격·CH POP 이월은 없다.

## 4. 두 공급자의 일치 정도

아래는 카드·관측행 가중이다. 간격0은 수준,1·7은 실제 관측 날짜가 정확히1일·7일 차이인 동일 양끝시각의 증가량이다. 카드별·언어별 결과도 모두 저장했다. 날짜간 실제 경과시간은 별도 열에 보존했고 이를24시간으로 강제하지 않았다.

{md(summary)}

정의를 맞추면 Total 수준 일치율은23.49%에서**58.73%**로 높아진다. PSA9/10은**68.06%/68.88%**다. 수준 상관계수는 모두 높지만 카드 간 규모 차이에 지배될 수 있으므로 높은 상관을 정확성 검증으로 대신하지 않는다. 일별 증가량 상관은 숫자Total 약0.398, PSA9 약0.402, PSA10 약0.418에 그친다. 주별 증가량 상관은 약0.743/0.742/0.771로 높아지지만 동일한 기록은 아니다. 따라서 수준의 유사성이 단기 공급 동학의 동등성을 보장하지 않는다.

### 갱신 시점과 수정

양쪽 변경 로그에서 유일하게 다시 나타나지 않는 같은 상태값이 관측되는 사건만 대상으로 한 최초기록 시각 차이는 다음과 같다. `PD−CH`이므로 음수는 PD의 기록시각이 먼저다.

{md(ts)}

중위약−5시간은 매칭 가능한 상태값의 기록시각 차이다. 같은숫자가 나와도 동일한 인증 사건임을 확인한 것은 아니므로 **상태값 매칭 휴리스틱이며 실제 갱신 지연의 검증치는 아니다.** 모든 카드에서 PD가5시간 빠르다거나 실제 감정일의 차이라는 뜻은 아니다. CH의 최초 관측은 실제 변경 뒤일 수 있고 초반 공백·스케줄·PD 타임스탬프 정의도 영향을 준다. 특히 긴 꼬리에는 수집 공백·규격 차이·우연한 상태값 일치가 섞일 수 있다. 최대 지연만으로 원인을 판단하지 않았으며 이 시차를 이용해 수치를 맞추지 않았다. 값 재등장과 좌측 검열은 지연 산출에서 제외했다.

{md(correction_summary)}

감소는 모두 원본대로 유지했다. 두 출처의 관측 빈도가 다르므로 감소 건수의 차이를 오류 개수의 차이로 읽지 않는다. 인증 완료 기록은 신규 제출량·고유 실물 재고와 다르며 재감정/삭제/자격표시 조정의 원인은 이 파일만으로 확인되지 않는다.

### 큰 불일치

가장 큰 평균 PSA10 차이는 **JP-033 Charizard V001, Spec3253982**로 약6,685개이며 최대6,767개다. 정상적인 수준 차이가 작은 시간지연으로 설명되는지, 규격 연결·범주·수집 차이가 있는지 다시 확인해야 한다. 이 카드는 사후에 제거하지 않고 모든 정해진 분석에 유지했다. 아래 상위 목록은 평균 절대차 순의 감사 목록이며 새로운 표본 선정 기준이 아니다.

{md(persistent[['Sample_ID','Card_Title','PSA_Spec_ID','mean_absolute_difference','max_abs_difference']])}

이 결과만으로 CH가 항상 정답이거나 PD가 조작됐다고 판정할 수 없다. 다만 '두 출처의 POP은 사실상 동일하다'는 전제는 성립하지 않는다. 그림과 카드별 기간·차이는 보조자료에 있다.

## 5. 같은 표본의 가격·POP 회귀

정의·추정 기준은 회귀 전에 동결한 `reproducibility/Analysis_Protocol.md`를 따른다. L9/L10은 ln(P9/Raw),ln(P10/Raw)~lnTotal이다. V9/V10은 과거30일 일별 로그수익률 표준편차~lnTotal+두 로그프리미엄이다. D는 하루 프리미엄 변화와 하루logPOP증가, GV는 변동성과 POP증가, R은 POP증가 후1·7·30일 수익률을 검토한다. 증가량의 단순 원시개수는 출처 비교에, 가격회귀의 주 설명변수는 기존과 같은 로그증가율에 쓴다.

각 모형의 필요한 세 POP정의·가격·통제의 교집합을 먼저 고정했다. 원값·종속변수·비POP통제·동일샘플 SHA는 출처별로 같다. 카드FE+가격날짜FE와 카드/날짜 이중군집, min(카드수,날짜수)−1의 t추론을 적용했다. 추세와 일요일 주간 민감도까지 **66개 focal POP계수**를 모두 보고하고 한 가족으로 Holm 보정했다. 통제계수도 CSV에 보존했다. 일반/프로모를 결과에 따라 나누거나 이상치 카드를 제거하는 추가 탐색은 하지 않았다.

### 핵심 수준 결과

{md(core[corecols])}

기본 L10은 두 출처 모두 음의 관계이며 보정 후 유의하다. CH β−1.249[−1.882,−0.616], PD β−1.283[−1.918,−0.647]로 비슷하다. 그러나 카드 추세를 포함하면 CH β−0.601[−2.026,0.824], PD β−0.744[−2.025,0.537]로0을 포함한다. L9의 방향도 비슷하지만 한가족 보정 후 유의하지 않다. **같은 단기 표본에서 이 수준 관계가 특정 POP 업체 하나 때문에만 생겼다는 증거는 부족하다. 인과 공급효과나 계수 동등성의 입증은 아니다.** 카드 고정효과는 지속적인 카드별 차이를 상당 부분 흡수하므로 회귀계수의 유사성이 원래POP수치의 정확성까지 보증하지 않는다.

주간 L10도 PD−1.337, CH−1.314로 음의 관계가 보정 후 남는다. 기본 V9/V10, POP증가·변동성,1·7·30일 후속 수익률에서 보정 후 일관된 관계는 남지 않았다. 일부 점추정 부호는 다르지만 넓은CI를 갖는다. 업체별 유의성 차이와 계수 차이의 유의성은 다르며, 별도의 계수차 검정이나 동등성 검정을 수행한 것으로 주장하지 않는다.

66검정의 Holm유의는 기본L10의3정의, 주간L10의3정의 **6개**다. 서로 상관된 정의·주기를 독립된6번의 재현으로 세지 않는다. 모든 비유의 계수와 표본은 Excel 및 `tables/paired_source_regressions.csv`에 있다. 주간 날짜군집은23개라 소표본 추론도 신중히 읽어야 한다. 짧은 달력기간, 큰 불일치 카드, 가격곡선의 평활화/사후수정 미확인, 날짜군집의 공통충격 연속성 한계는 남는다.0효과를 확인한 것은 아니다.

가격은 원본 그대로다. 같은 수식으로 다시 만든 변동성을 과거 파생치와 비교한 최대 절대차는 약3.74e−7/2.86e−7 일별%단위였다. 과거 큰 수익률 이후 상수구간에 남는 rolling분산의 극소 수치 잔차와 양립하며, 원래 결과를 수정하지 않았다. 새 출처 간 비교는 완전히 같은 변동성 값을 사용한다.

## 6. 비용 충당과 이후 POP

기존 파일의 가격·요금·CCR·자격·미충당 지표를 그대로 사용했고 산술 대조도 통과했다. CH와 가격을 시점에 맞게 연결할 수 있는 월말은 **5월31일~9월30일의5개**뿐이다. 4월29일 CH관측이 없어4월30일 자정에 쓸 POP을 만들지 않았다. 10월30일도 원본기간 밖이다. 과거1·3개월 POP통제까지 요구하면 최대2월 군집만 남는다.

따라서 원 비용 프로토콜의 최소8월을 충족하지 않아 **비용 회귀는0개**다. 미추정은0효과가 아니다.1·3개월 후속 결과가 실제로 존재하는 경우만 기술통계를 제시했으며6개월 후속 POP은0건이다. 미래가격과 POP의 가용성이 다른 경우 결과별 표본을 구별했다.1·3개월은 정확한 월말 목표일이며 빈 달을 건너뛰지 않았다.

아래는 가능한 **모든 Strict 서비스·등급의1개월 Total 증가율**이다. 상태별 평균이며 통제회귀·원인효과·유의성 검정이 아니다. N은 그 셀의 카드·월 수, months는 설명변수의 달 수다.

{md(costtable)}

Express는 두 출처에서 미충당 셀의 증가율이 더 크며, 다른 서비스는 차이의 방향·크기가 다르고 대부분 한 달에 한정된다. 이 표로 비용 미충당이 인증을 둔화시킨다는 일관된 증거를 주장할 수 없다. 반대로 비용효과가 없다고도 결론낼 수 없다. 서비스/집단 구성이 달라 서비스를 합쳐 독립된 표본 수로 세지 않는다.

Strict Value Bulk와 과거 유일 주 유의 결과인 Strict Super Express는 외부POP를 붙일 수 있는 월말과 공식 확인기간이 겹치지 않는다. 따라서 기존72.1%/5.1% 또는 SuperExpress3개월 결과를 이 자료로 직접 재현했다고 말할 수 없다. 행사·Sensitivity·가격/Total/9/10의 가능한 후속 결과 전체와 미추정 사유는 비용 CSV와 Excel에 보존했다. 원CCR이 같은 사실은 POP 출처를 바꿨다고 독립적인 비용효과를 식별할 수 없다는 뜻이기도 하다.

## 7. 연구 신뢰성과 논문에 추가되는 증거

| 질문 | 판단 |
| --- | --- |
| 정확히 몇 종이 겹치는가 | 확정PSA Spec ID와 문서화된 메타데이터 기준182종.18종은 해당ID 없음 |
| POP 수치가 일치하는가 | 숫자Total58.73%,9/10은68.06%/68.88%. 원Total 정의가 다르고 일부 큰 지속 차이가 있음 |
| 업체를 바꾸면 회귀가 달라지는가 | 같은 표본에서 L9/L10의 방향·L10기본결과는 유사. 일부 변동성·후속점추정은 달라지나 통계적 차이나 동등성은 입증하지 않음 |
| 같은 카드·기간에서도 차이가 남는가 | 개별 POP수치·일별 증가에는 차이가 남음. 주 수준회귀는 유사하나 추세에 민감 |
| CCR와 후속 인증수량에 일관성이 있는가 | 월기간 부족으로 통제회귀 재검증 불가. 기술통계만으로 일관된 지지 확인 불가 |
| 신뢰성이 강화됐는가 | 제한된 수준 관계의 업체 민감도 검증은 강화. Total정의와 큰 카드별 차이라는 새로운 불확실성도 발견. 전체논문 검증 완료는 아님 |

**Methods:** 최종 교집합182종, 정확 규격 매칭 근거, 숫자Total/전체Total 구별, 실제UTC시각·다음자정 가격 연결, 가격/요금 고정, 동일표본 SHA와 사전 고정한 모형 목록을 추가할 수 있다.

**Results:** 같은단기 표본의 POP 일치율·증가량 차이, 일부 지속적 큰 불일치, 두 출처에서 유사한 L10관계와 그 추세 민감도를 보고할 수 있다. 높은 수준상관만으로 타당성을 인증하거나 실제 제출량의 반응으로 부르면 안 된다.

**Robustness:** 외부 업체 자료가 특정 수준 결과를 얼마나 바꾸는지 직접 비교했다는 증거가 추가된다. 그러나 두 업체가 같은 PSA upstream을 사용하므로 완전히 독립된 측정 실험이 아니며, 실제 시장가격의 정확성·전체200종·장기비용 하방·인과 공급반응까지 검증하지 못했다. 큰 차이가 있는JP033 등은 별도 제공업체 확인 대상으로 남겨야 한다.

최종 판단: **부분적인 업체 강건성을 확인했지만 동시에 측정 정의와 규격/갱신 문제를 더 명확히 드러낸 검증**이다. 가격안정성·비용하한의 강한 결론을 새로 지지하는 근거로 과장하지 않는다.
''')

write('Robustness_Comparison.md',f'''
# 동일 표본 강건성 비교

새 결과는 최종182종의 실제CH시각과 다음자정 가격을 사용한다. 모든 비교 모형에서 두 업체와 Total 정의 민감도3종의 표본 키·종속변수·비POP 통제가 같다. 미래가격기간1·7·30일은 원본 가격이 실제 존재할 때만 사용한다. 비용POP의1·3·6개월과 혼용하지 않는다.

## 새 결과 전체

66개 focal POP계수를 한 가족으로 Holm보정했다. 개별95%CI는 동시CI가 아니다. p의 차이를 업체 계수 차이에 대한 검정으로 해석하지 않는다. 회귀는 관측적 관계이며 가격곡선·상태복원·규격 매칭 한계가 있다.

{md(r[['variant','model','source','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','dates']])}

주요 정의: L=로그가격프리미엄~logTotal. D=100×하루프리미엄차~100×하루logPOP차. V=과거30일 일별수익률표준편차~logTotal+prem9+prem10. GV는V의POP설명변수를하루logPOP증가로 대체. R은미래1/7/30일 등급수익률~하루logPOP증가+prem9+prem10. 카드/날짜FE·이중군집을 유지하고 card_trends에서만 카드추세를 추가했다. weekly_sunday는실제일요일가격이다. source CH_reported_total은Auth/Qualified를포함한다.

## 기존 장기 결과는 맥락만 제공

{md(old[['model','coefficient','ci95_low','ci95_high','p_value','p_holm_main','n','cards','dates','date_first','date_last']])}

기존200종·장기이벤트날짜와 새182종·단기·시각조정패널은 표본·기간·관측주기·시점이 다르다. 두 표의 계수 차이를 업체 차이라고 해석하지 않는다. 업체 차이는 첫 표 안에서 동일카드·날짜·종속변수로 비교한다. 기존장기모형을 이번에 다시추정하거나수정하지 않았다.

## 비용 연구

월말5개, 과거POP통제 후 최대2개월이므로 기존8개월기준을 만족하지 못한다. `tables/cost_model_not_estimated.csv`에 가능한 조합600개와 N·군집수·사유를 기록했고 회귀를 강행하지 않았다. `tables/cost_service_external_availability.csv`는 원래 서비스 중 외부 후속자료가 없는 조합도 표시한다. `tables/cost_followup_descriptive.csv`의2,076개 셀은 모든가능 서비스·행사·Strict/Sensitivity·등급·후속가격·POP를 포함하며 유의성탐색표가 아니다.

비용 회귀의 계수/CI/p는 미추정으로 남긴다.6개월POP를만들거나월간기준을주간으로바꿔표본요건을우회하지 않았다. 원CCR/가격은그대로다. 따라서 기존비용하방결론의독립적재현으로평가할수없다.
''')

write('README_Reproduce.md',f'''
# 재현 및 파일 안내

기존 입력은 모두 읽기 전용이다. 원래 외부 파일의 바이트 복사본은 `data/CollectHolo_original_psa_population_daily.csv`, 확정명부는 `reproducibility/final_manifest_unchanged.csv`다. 기존 PokeDATA·PSA비용 원본 경로는 코드 상수와 입력해시목록에 있다.

필수 출력: Matched_Cards.csv(182종),Unmatched_Cards.csv(최종18종+외부전용81규격),POP_Source_Comparison.csv(매칭CH실제관측30,525행),Matched_Price_POP_Panel.csv(실제가격결합30,345행),Replication_Results.xlsx,두한국어보고서.

추정용행은 모형별공통교집합이며 패널의모든행이 모든회귀에사용되지는않는다. 가격패널의date는실제가격UTC자정,observation_date와recorded_utc는CH실제날짜·시각,pd_time은같은기준시각이전의최종PD이벤트다. 상태복원은PD변경로그에만적용. CH와가격은보간/전방채움없음. date_sold의공급업체의미·과거수정미확인은기존한계로남는다.

재현코드는 `reproducibility/code/`에복사했다. 번들Python에 `PYTHONPATH={W}/work/analysis_deps`, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`를설정한다. prepare.py→models.py와cost.py→verify.py→present.py→workbook.mjs→seal.py 순서다. 코드의 O는이새결과폴더이며 기존분석폴더를출력으로사용하지않는다. 기존입력경로가바뀌면그경로만명시적으로수정하고원본해시를확인한다. 기존회귀모듈을 import하거나원래수집기를실행하지않는다.

회귀[공식 문서](https://bashtage.github.io/linearmodels/panel/examples/examples.html), [Holm 도구](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html)를참고했고 실제사용버전은검증로그에기록한다. 새 Excel은artifact-tool로작성한정적결과표이며회귀를Excel에서다시추정하지않는다. 원래계수표는변경하지않았다.

데이터담당자에게남길핵심질문: Total범주,JP033등큰POP차이의규격연결과시점정의,PD변경로그누락여부,CH수집주기와관측공백. 이번에제공업체에게연락을발송하지않았다.
''')

# Figures use fixed descriptive definitions and the prespecified paired models.
fig,ax=plt.subplots(figsize=(9,4.5));metrics=['Total_native','Total_numeric18','PSA9','PSA10'];xx=np.arange(4)
for j,h in enumerate([0,1,7]):
 v=ar[ar.interval_days.eq(h)].set_index('metric').loc[metrics].exact_match_percent
 ax.bar(xx+(j-1)*.25,v,.25,label={0:'Level',1:'1-day change',7:'7-day change'}[h])
ax.set_xticks(xx,['Reported total','Numeric-grade total','PSA 9','PSA 10']);ax.set_ylabel('Exact agreement (%)');ax.set_ylim(0,100);ax.legend(frameon=False);ax.set_title('CollectHolo and PokeDATA at common reference timestamps');fig.tight_layout();fig.savefig(O/'figures/POP_agreement.png',dpi=180);plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(11,7))
for ax,model in zip(axs.ravel(),['L9','L10','V9','V10']):
 for off,source,color in [(-.12,'PD_numeric18','#287f97'),(.12,'CH_numeric18','#ca862c')]:
  z=r[r.model.eq(model)&r.source.eq(source)].set_index('variant').loc[['daily','card_trends','weekly_sunday']]
  b=z.coefficient.to_numpy();ax.errorbar(b,np.arange(3)+off,xerr=np.stack([b-z.ci95_low.to_numpy(),z.ci95_high.to_numpy()-b]),fmt='o',color=color,label=source)
 ax.set_yticks(range(3),['Daily','Card trends','Weekly']);ax.axvline(0,color='gray',lw=.8);ax.set_title(model);ax.set_xlabel('Coefficient and individual 95% CI')
axs[0,0].legend(frameon=False,fontsize=8);fig.suptitle('Same card-date sample, unchanged prices, alternate POP sources');fig.tight_layout();fig.savefig(O/'figures/Matched_coefficients.png',dpi=180);plt.close(fig)
co=pd.read_csv(O/'POP_Source_Comparison.csv',parse_dates=['recorded_utc'],low_memory=False);sid=persistent.iloc[0].Sample_ID;z=co[co.Sample_ID.eq(sid)]
fig,ax=plt.subplots(figsize=(9,4));ax.plot(z.recorded_utc,z.ch_10,label='CollectHolo PSA 10');ax.plot(z.recorded_utc,z.pd_10,label='PokeDATA PSA 10, as-of');ax.legend(frameon=False);ax.set_ylabel('Cumulative POP');ax.set_title(f'{sid}: largest mean absolute PSA 10 gap; retained in all models');fig.autofmt_xdate();fig.tight_layout();fig.savefig(O/'figures/Largest_POP_gap.png',dpi=180);plt.close(fig)

def tab(df,cols):
 z=df.reindex(columns=cols).astype(object);z=z.where(pd.notna(z),None)
 return {'columns':cols,'data':z.to_numpy().tolist()}
book={'POP일치':tab(ag,['interval_days','metric','group','n','cards','exact_match_fraction','within1_fraction','mean_absolute_difference','abs_difference_p95','correlation','first','last']),
 '동일표본회귀':tab(r,['variant','model','source','coefficient','cluster_se','ci95_low','ci95_high','p_value','p_holm','n','cards','dates','date_first','date_last','sample_sha256']),
 '비용기술통계':tab(cs,['benchmark','service','grade','horizon_months','outcome','source','state','n','cards','months','outcome_mean','outcome_median','CCR_mean']),
 '비용추정불가':tab(read('cost_model_not_estimated.csv'),['benchmark','service','grade','horizon_months','outcome','n','cards','months','controlled_common_n','controlled_months','status','reason']),
 '매칭명부':tab(matched,['Sample_ID','PSA_Spec_ID','Category','Language','Card_Title','Set','Card_Number','ch_name','ch_set','ch_number','ch_rows','ch_first','ch_last','match_status','edition_basis']),
 '기존장기참고':tab(old,['model','coefficient','ci95_low','ci95_high','p_value','p_holm_main','n','cards','dates','date_first','date_last'])}
# Matched input was read as strings to preserve IDs; explicit numerical conversion for its observation count.
idx=book['매칭명부']['columns'].index('ch_rows')
for row in book['매칭명부']['data']:row[idx]=int(float(row[idx]))
(O/'reproducibility/workbook_data.json').write_text(json.dumps(book,ensure_ascii=False,allow_nan=False))
print('Reports, figures and full-precision workbook data prepared',flush=True)
