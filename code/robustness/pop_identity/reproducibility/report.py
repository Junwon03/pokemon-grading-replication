from common import *

def num(v):
 if pd.isna(v):return '미확인'
 return f'{v:.3g}' if abs(v)<.001 else f'{v:.4f}'
def table(frame):
 def f(v):return str(v).replace('|','/').replace('\n',' ')
 return '| '+' | '.join(frame.columns)+' |\n| '+' | '.join(['---']*len(frame.columns))+' |\n'+'\n'.join('| '+' | '.join(f(v) for v in row)+' |' for row in frame.itertuples(index=False,name=None))
def formatted(z,old,new):
 out=[]
 for r in z.to_dict('records'):
  row={'모형':r['variant']+'/'+r['model']}
  if 'source' in r and r['source']!='PokeDATA':row['POP 출처']=r['source']
  for n in [old,new]:
   row[f'{n}장 β [개별95% CI]']=f"{num(r[f'coefficient_{n}'])} [{num(r[f'ci95_low_{n}'])}, {num(r[f'ci95_high_{n}'])}]"
   row[f'{n}장 p / Holm p']=f"{num(r[f'p_value_{n}'])} / {num(r[f'p_holm_{n}'])}"
   row[f'{n}장 N/카드/날짜']=f"{r[f'n_{n}']}/{r[f'cards_{n}']}/{r[f'dates_{n}']}"
  row['계수 절대크기 변화 %']=num(r['pct_change_in_absolute_magnitude']);out.append(row)
 return table(pd.DataFrame(out))

if __name__=='__main__':
 ext=pd.read_csv(O/'182_vs_173_Regression_Comparison.csv');lo=pd.read_csv(O/'200_vs_191_Long_Panel_Comparison.csv')
 gaps=pd.read_csv(O/'tables/Provider_Point_Estimate_Comparison.csv')
 val=json.loads((O/'reproducibility/final_validation.json').read_text());cost=json.loads((O/'reproducibility/cost_impact_audit.json').read_text())
 ce=pd.read_csv(O/'tables/Cost_POP_Results_Exposure_Unchanged_Coefficients.csv')
 prim=ce[ce.holm_family.eq('primary')]
 mainext=ext[ext.source.ne('CH_reported_total')].copy()
 mainext=mainext.assign(order_variant=mainext.variant.map({'daily':0,'card_trends':1,'weekly_sunday':2}),order_model=mainext.model.map({'L9':0,'L10':1}),order_source=mainext.source.map({'PD_numeric18':0,'CH_numeric18':1})).sort_values(['order_variant','order_model','order_source'])
 base=lo[lo.variant.eq('event_baseline')].copy();trend=lo[~lo.variant.eq('event_baseline')].copy()
 base=base.assign(order=base.model.map({'L9':0,'L10':1,'V9':2,'V10':3})).sort_values('order')
 trend=trend.assign(order=trend.model.map({'L9':0,'L10':1,'V9':2,'V10':3})).sort_values('order')
 pick=lambda v,m:lo[lo.variant.eq(v)&lo.model.eq(m)].iloc[0]
 l9=pick('event_baseline','L9');l10=pick('event_baseline','L10');v9=pick('event_baseline','V9');v10=pick('event_baseline','V10')
 t9=pick('card_trends','L9');t10=pick('card_trends','L10');tv10=pick('card_trends','V10');tv9=pick('requested_V9_card_trends','V9')
 ebase=mainext[mainext.variant.eq('daily')];etr=mainext[mainext.variant.eq('card_trends')]
 shrink9=100*(1-abs(t9.coefficient_191/l9.coefficient_191));shrink10=100*(1-abs(t10.coefficient_191/l10.coefficient_191))
 sm=ext[ext.source.ne('CH_reported_total')].groupby('variant').pct_change_in_absolute_magnitude.agg(['min','max']).reset_index()
 pair=gaps.copy();pair['point_gap']=pair.PD_minus_CH_point_estimate.map(num)
 gtab=pair.pivot(index=['variant','model'],columns='sample',values='PD_minus_CH_point_estimate').reset_index()[['variant','model',182,173]]
 gtab.columns=['모형','등급','182장 PD−CH 계수차','173장 PD−CH 계수차']
 for col in gtab.columns[2:]:gtab[col]=gtab[col].map(num)
 report=f'''# POP 판본 연결 불확실성의 최종 민감도 비교

작성일 2026-11-18. ‘최종’은 요청한 민감도 비교의 이름이며 연구 종료·최종 실증 결론 확정을 의미하지 않는다. 보류9장은 JP-001~008 및 JP-033이며 판본 연결 오류가 확정된 카드가 아니다. 기존200장 명부·원본·과거 회귀 결과를 그대로 보존했다.

## 핵심 판단

**요청한 핵심 모형에서는9장의 보류가 기존 결론을 실질적으로 뒤집지 않았다.** 외부182→173장 비교에서 기본 L9·L10의 음의 점추정치와 두 출처 간 유사성이 유지됐다. 장기200→191장 기본 L9/L10 계수 크기는 각각 {abs(l9.pct_change_in_absolute_magnitude):.2f}%/{abs(l10.pct_change_in_absolute_magnitude):.2f}% 작아졌고, V10 계수는 거의 같았다. 모든 요청 모형에서 표본 변경에 따른 계수 방향은 같았다.

이 결과는 기존 연구가 강한 인과적 POP 효과나 가격 안정성 효과를 확인했다는 뜻이 아니다. **카드별 추세를 넣으면 장기 프리미엄 관계가 크게 약해지고, V10의 음의 안정성 관계가 유지되지 않는 기존 한계가191장에도 남았다.** 비용 연구는 참여 확인만 했으므로9장 제외 후 비용 계수가 유지된다는 판단은 유보한다.

## 1. 표본·변수·추정 규칙

| 용도 | 기존 명부 | 보수적 민감도 | 처리 |
| --- | --- | --- | --- |
| PokeDATA 장기 패널 | 200장 | 191장 | 지정9장만 보류 |
| 동일 시점 외부 POP 비교 | 182장 | 173장 | 같은9장 보류, 일시 불일치7장 유지 |

200장 연구 명부는 바꾸지 않았다. 짝 카드의 반대 언어 카드를 자동 제외하지 않았다. 각 수는 명부 크기이며 다른 부가 모형은 결측 때문에 실제 참여 카드 수가 작을 수 있다. 요청한8개 장기/6개 외부 설계는 명부의 모든 카드가 참여했다. 명부는data/에 보존했다.

L9=`ln(PSA9가격/Raw가격)`, L10=`ln(PSA10가격/Raw가격)`이며 POP 설명변수는 `ln(Total POP)`이다. V9/V10은 과거30달력일의 실제 하루 로그수익률(100배) 표준편차(ddof1,최소15개)이며 `ln(Total POP)`,L9,L10을 통제한다. V계수는 일별 수익률 표준편차 단위이며 연율화하지 않았다. 여기의 Total은 Auth/Qualified를 제외한 숫자18등급 합이다. CH_reported_total은 두 범주를 포함하는 별도 정의 민감도로 남겼다.

모든 모형은 카드FE·날짜FE, 카드/날짜 이중군집, 기존 debiased/group_debias 규칙을 유지한다. CI/p는 자유도 `min(카드 수,날짜 수)−1`의 t분포다. 카드 추세는 실제 경과일수의 선형 추세로, 공통 추세가 날짜FE에 흡수되므로 첫 카드를 기준으로 상대 추세를 정규화했다.

기존 패널의 가격·POP·변수값을 다시 정의하거나 생성하지 않고 카드ID 필터만 적용했다. 외부 모형은3개 POP 정의 모두 관측 가능한 카드·날짜·종속변수·비POP통제의 공통 교집합을 먼저 고정했다. CH실제 관측 다음 UTC자정의 원본 가격, 그 CH시각 이하의 PD 누적 상태를 사용한 기존 규칙을 유지했다. 일요일은 가격날짜 기준이다. 외부 기본·추세는162개 가격날짜, 주간은23개 날짜(군집t 자유도22)로 기간이 짧다는 한계가 있다. 장기 이벤트날짜 패널의 기존 관측 규칙도 바꾸지 않았다. 가격·CH POP 보간이나 날짜 이동은 없었다.

다중검정은 외부66개 POP계수, 장기 기본15개 계수, 장기 추가40개 POP계수의 원래 Holm 검정군을 유지했다. 표에 집중하는 모형만으로 보정하지 않기 위해 기존 설계의 나머지 계수도191/173장에 반복했다. 새 가설 탐색이 아니며 전체 계수는tables/에 공개했다. 기존V9추세 모형은 없었으므로 요청된200·191장 V9추세2개는 별도 Holm2 진단군으로 명시했다. 기존15/40군에 섞거나 이전에 저장된200장 결과인 것처럼 표시하지 않았다. 각95% CI는 개별구간으로 Holm 동시구간이 아니다. 이 별도 검정군들 전체의 전역 오류율을 하나로 통제했다고 주장하지 않는다.

## 2. 외부182장 대173장: L9/L10 전체 요청 비교

다음 표의 계수는 두 표본 모두 각 업체가 정확히 같은 카드·가격날짜·가격·비POP통제를 사용한다. 주 출처 비교는 숫자18등급 합이다. CH native Total 결과까지 포함한18행 비교와 전체66개는 CSV에 보존했다.

{formatted(mainext,182,173)}

기본 L9 계수의 크기 변화는 PD −1.76%, CH +2.76%이고 기본 L10은 PD −1.37%, CH +2.19%다. 부호가 바뀌지 않았고 CI 위치와 폭도 비슷하다. 추세·주간을 포함한 요청된 두 주출처12행 중 절대크기 변화 범위는 {mainext.pct_change_in_absolute_magnitude.min():.2f}%~{mainext.pct_change_in_absolute_magnitude.max():.2f}%다. 이 연속적 변화와 CI를 보고하며 사후 ‘큰 차이’ 임계값을 만들어 판정하지 않았다.

기본/주간 L10은173장에서도 원래66개 Holm 보정 후 유의하다. L9은 기본·추세·주간에서 원p가0.05 미만이지만 Holm 보정 후 유의하지 않다는 기존 구분이 유지됐다. 추세 L10은 두 출처 모두 CI가0을 포함한다. 외부 단기 L9은 추세를 넣어 절대크기가 커지는 반면 장기 L9은 약해지므로 두 패널의 추세 반응이 같다고 쓰지 않는다.

## 3. 업체별 계수 비교

{table(gtab)}

173장에서 기본 L9의 업체 계수차는 약−0.0038, L10은 약+0.0108로 작다. 추세 L9에서도 차이가 줄었지만, 주간L10처럼 모든 설계에서 차이가 줄어든 것은 아니다. **동일 카드·기간·가격에서 음의 기본 관계와 추세 민감성의 큰 패턴이 유사하다**는 기술적 판단이다. 업체별 p의 차이는 계수 차이 검정이 아니며, CI중첩이 동등성의 입증도 아니다. 관측기간이 다른 장기 계수와 외부 단기 계수의 차이를 업체 효과로 해석하지 않았다.

## 4. 장기200장 대191장 기본 모형

{formatted(base,200,191)}

L9/L10의 음의 관계와 V10의 음의 기본 관계는 기존15개 Holm 보정 후에도 유지됐다. V9은 두 표본 모두 넓은 CI가0을 포함한다. 요청 기본4모형의 절대크기 변화는 최대 {base.pct_change_in_absolute_magnitude.abs().max():.2f}%다. 특히 V9은 작은 점추정치 주변의 상대변화이므로 백분율만으로 중요성을 과장하면 안 된다.

장기L9에서 제외된 관측은{int(l9.observations_held_out):,}/{int(l9.n_200):,}({l9.held_observation_fraction:.2%})다. 외부 기본L9에서는1,351/29,112(4.64%)다.9/200이라는 카드 비중과 실제 회귀 관측 비중은 다르다. 다만 적은 관측비중만으로 영향이 작다고 가정한 것이 아니라 동일모형을 실제 재추정해 확인했다.

## 5. 장기 카드별 추세 통제

{formatted(trend,200,191)}

191장 L9/L10은 기본계수 대비 각각 {shrink9:.1f}%/{shrink10:.1f}% 작아졌다. 원p는 각각 {num(t9.p_value_191)}/{num(t10.p_value_191)}이나 기존40개 Holm p는 {num(t9.p_holm_191)}/{num(t10.p_holm_191)}로 유의하지 않다. 따라서 음의 방향은 남지만 계수 크기와 보정 유의성이 추세 통제에 강건하다고 할 수 없다.

V10은191장에서도 기본 {num(v10.coefficient_191)}에서 추세 {num(tv10.coefficient_191)}로 부호가 바뀌고 CI[{num(tv10.ci95_low_191)},{num(tv10.ci95_high_191)}]가0을 포함한다. 추세에 취약하다는 기존 해석이 그대로 남는다. 다만 추세 V10 자체는200장 {num(tv10.coefficient_200)}→191장 {num(tv10.coefficient_191)}로 절대크기가 {abs(tv10.pct_change_in_absolute_magnitude):.1f}% 줄어 상대변화가 기본 모형보다 크다. 계수의 원단위 차이는 {num(tv10.coefficient_change)}이고 두 CI가 넓어, 이 변화를0 또는 정확히 동등한 효과로 취급하지 않는다. ‘모든 계수가 거의 같다’는 결론은 피한다.

V9 추세는 이번 요청에 따라 두 표본을 처음 비교한 별도 진단이다. 200장 {num(tv9.coefficient_200)},191장 {num(tv9.coefficient_191)}이고191장 CI[{num(tv9.ci95_low_191)},{num(tv9.ci95_high_191)}], 원p {num(tv9.p_value_191)}, 별도2개 진단군 Holm p {num(tv9.p_holm_191)}다. 기존 연구가 이미 수행한 추세 결과로 소급해서 제시하거나 새로운 주 발견으로 선택하지 않는다.

## 6. 비용 연구에 대한 영향 가능성

저장된 모델별 참여 기록을 읽어 확인한 결과 기존 비용 회귀9,628개 중 POP을 종속변수 또는 통제로 쓰는 추정 모형은{cost['POP_using_models']:,}개이고, 그중{cost['POP_using_models_with_held_cards']:,}개에 보류카드가 참여했다. POP결과 모형{cost['POP_outcome_models']:,}개와 POP통제만 쓰는 모형{cost['POP_control_only_models']:,}개를 구분했다.

주 검정144개에는 모두 보류카드가 참여했다. 관측비중은{prim.held_observation_fraction.min():.2%}~{prim.held_observation_fraction.max():.2%}(중앙값{prim.held_observation_fraction.median():.2%})다. POP사용 전체 모형의 참여비중 중앙값은{cost['held_fraction_median_POP_models']:.2%}다. **이 비중은 비용계수 영향의 추정치가 아니다.** 비용 모형을 재추정하지 않았으므로 비용/후속POP 결론에 대한9장 영향은 미확인으로 남긴다. POP을 쓰지 않는 비용충당 기술통계도 다시 계산하지 않았다. 원래 비용 계수·CI·p를 수정 없이 보존한 노출 색인은tables/Cost_POP_Results_Exposure_Unchanged_Coefficients.csv에 있다.

## 7. 여섯 질문에 대한 답

1. **182→173 핵심 계수는 실질적으로 뒤집히지 않았다.** 기본 L9/L10 크기는 약1~3% 변했고 방향과 기존 다중검정 판단이 유지됐다. 추세 모형은 최대 약10%의 크기 변화가 있지만 넓은 CI와 비강건성 판단이 그대로다. 차이 자체의 유의성 검정을 수행한 것은 아니다.
2. **두 POP 출처의 기본 결과는 여전히 유사하다.** 같은 카드·기간·가격을 쓰면 기본 점추정치는 더 가까워졌다. 모든 세부 모형이 동일하다는 결론은 아니다.
3. **추세 통제 민감성은 유지된다.** 장기 프리미엄 계수 축소, V10의 음의 안정성 관계 소멸, 단기 외부L10의 넓은 추세CI가 남는다.
4. **기존 장기 기본 결과의 큰 패턴은191장에서도 유지된다.** L9/L10 음수, V10 기본 음수, V9 관계 불명확이라는 구분과 추세 한계가 함께 유지됐다.
5. **이9장이 요청된 POP 핵심 결과를 좌우했다는 증거는 나타나지 않았다.** 식별 문제가 해결됐거나9장이 모든 연구 결과에 무관하다는 뜻은 아니다. 특히 비용회귀의 영향은 아직 재추정하지 않았다.
6. **판본 연결 확인 자체는 미해결이다.** 업체 내부 Spec 미공개, 공식 현재/과거 POP 구분,7장의 일시 갱신차이, 두 업체가 같은 PSA upstream을 쓴다는 한계가 남는다. 이번 민감도는 새로운 카드 식별 조회를 하지 않았으므로 추가 오류가 없음을 인증하는 작업도 아니다.

## 8. 검증·보존 및 사용 한계

총{val['models']}개 모형을 실행했다(기존 검정군 보존과 기준 결과 재현 포함). 기존182장66개 결과와200장 기본/기존추세 결과의 계수·SE·CI·p·표본을 재현했다. PD/CH의 모형별 표본키·가격/종속변수/통제 해시가 일치했다. 저장 패널 가격{val['unchanged_raw_price_cells']:,}개 셀은 원본 가격행과 결측 상태가 정확히 같고, 수치는 부동소수점 정밀도 이내에서 일치한다. 기존 두 CSV의 직렬화 차이로 최대 {val['raw_price_max_binary_roundtrip_difference']:.3g} USD의 마지막 이진자리 차이가 있어 이를 별도 로그에 기록했다. 기존 가격패널을 그대로 재사용했으며 값을 고치지 않았다. 실제173장 L9 CH모형을 명시적 카드·날짜 더미 OLS와 별도 이중군집 점수공식으로 독립 재계산해 계수 오차{val['independent_beta_error']:.3g},SE오차{val['independent_SE_error']:.3g}를 확인했다. 기존 파일{val['original_files_checked']:,}개 전후SHA에서 변경0개다.

이 작업은 비인과적인 표본 처리 강건성이다. 비유의성을0효과로 읽거나, 보류카드 제외 후 ‘유의한 표본’을 선택한 것으로 제시하지 않는다. 연구의 최종200장과 과거182장 결과는 그대로 남는다. 후속 분석이나 결과 확정은 별도 판단 사항이다.

주 파일:182_vs_173_Regression_Comparison.csv,200_vs_191_Long_Panel_Comparison.csv,Original_Results_Impact_Assessment.md. 전체 모형·검정군·경고·카드참여는tables/, 재현 코드·명세·검증로그·입력해시는reproducibility/, 표본 명부·외부모형 실제키는data/에 있다.
'''
 (O/'POP_Identity_Sensitivity_Report.md').write_text(report,encoding='utf-8')
 sig=prim[prim.p_holm.lt(.05)][['model_id','service','benchmark','grade','model','outcome','horizon_months','coefficient','ci95_low','ci95_high','p_holm','held_cards_in_model','held_observation_fraction']]
 exposure=ce[(ce.POP_outcome)&ce.p_holm.lt(.05)].copy()
 save(exposure,'tables/Previously_Adjusted_Significant_POP_Cost_Results_Exposure.csv')
 impact=f'''# 기존 결과에 대한 영향 평가

2026-11-18. 9장 보류는 판본 연결 불확실성에 대한 민감도이며 오류 확정이나 데이터 조작의 판정이 아니다. 최종200장 및 이전 결과는 수정하지 않았다.

| 기존 주장 범위 | 이번 확인 | 해석 가능한 범위 |
| --- | --- | --- |
| 장기 POP수준과 L9/L10의 음의 관계 |191장 기본에서 유지, 계수크기 변화 약1~2%|이9장에 의해 기본 관계가 생성됐다는 증거는 없음. 인과효과 주장은 불가|
| 장기 V10의 기본 음의 관계 |191장 −1.289, 기존 −1.288|기본 결과는 유지되지만 추세 통제 후 양수·비유의라는 한계도 유지|
| 추세에도 강건한 프리미엄/안정성 효과 |추세 계수 축소·V10 부호반전 유지|강건성 부족이라는 기존 제한을 완화하지 못함|
| 외부 PD/CH 기본 결과 유사 |173장 동일 카드·날짜·가격에서 유사|대체POP 정의에 대한 제한적 강건성. 모든일별관측/판본의 정확성 인증은 아님|
| 비용충당 기술통계 |재계산하지 않음|POP을 쓰지 않는 기술통계는 이번 표본처리의 계산 대상이 아님|
| 기존 비용의 후속POP/가격 회귀 |POP결과·POP통제 모형에9장 참여 확인|비용모형 재추정 전에는9장의 계수 영향이나 결과유지 판단을 할 수 없음|

## 비용 모형 참여 감사

저장된 모형별 카드참여의 관측수 합과 기존 모형N/카드수를 모두 대조했다. 추정모형9,628개 중 POP사용 {cost['POP_using_models']:,}개, 그중 보류카드 참여 {cost['POP_using_models_with_held_cards']:,}개다. POP결과 {cost['POP_outcome_models']:,}개, POP통제만 {cost['POP_control_only_models']:,}개다. State의 가격결과처럼POP을 쓰지 않는 모형은 구분했다. 이 분류와 참여 감사는 기존 비용계수를 새로 추정한 것이 아니다.

주144개 계수는 모두 보류카드 참여가 있다. 참여 관측비중 {prim.held_observation_fraction.min():.2%}~{prim.held_observation_fraction.max():.2%}이며 비중이 작다는 이유만으로 영향이 작다고 결론내리지 않는다.

다음은 기존 주144군에서 Holm유의였던 결과의 원래 값과 참여비중이다. 새 민감도 비용계수가 아니다.

{table(sig)}

이전에 보정유의였던 POP결과의 전체 노출 명부도 Previously_Adjusted_Significant_POP_Cost_Results_Exposure.csv에 저장했다. 유의한 행만을 새 연구 결론으로 선택하지 않고, 전체 POP사용 결과와 참여비중은 Cost_POP_Results_Exposure_Unchanged_Coefficients.csv에 공개했다.9장 모두 적어도 하나의 POP사용 비용모형에 참여했다.

## 추가 데이터 연결 확인 사항

이번 회귀 비교가9장의 판본 연결을 해결한 것은 아니다. 실제 매핑을 보여주는 업체 식별자 또는 검증된 동일판본 역사POP이 확보되기 전에는 Spec ID를 추측해 수정하지 않는다. 현 공식POP을 과거값으로 대체하지 않는다. 유지한7장은 일시 상대차가 작다는 기존 판단을 따랐으며 완전한 자료 정확성을 새로 보증한 것은 아니다. 이번 작업에서 추가9장 이외의 카드를 표본 선택하거나 새 식별 오류를 확정하지 않았다.

원고에는200/191,182/173 비교를 데이터 식별 불확실성에 대한 부록 강건성으로 추가할 수 있다. 본문은 기본 관계의 유지와 추세 민감성이라는 두 사실을 함께 유지해야 한다. 추세V10의 점추정치는+0.316→+0.237로 약25% 변했으므로 모든계수가 동일하다는 주장은 피한다. 넓은 CI와 비유의라는 해석은 유지되며, 표본 간 계수 동등성을 검정한 것은 아니다. 비용결론은 별도 미확인 영향으로 표시한다. 기존200장 결과를191장으로 덮어쓰거나 결과가 더 유의한 표본을 대표 결과로 고르지 않는다. 연구 종료·가설 최종 확정을 뜻하지 않는다.
'''
 (O/'Original_Results_Impact_Assessment.md').write_text(impact,encoding='utf-8')
 (O/'README_Reproduce.md').write_text('''# 재현 안내

주 보고서: POP_Identity_Sensitivity_Report.md. 표본 유지/보류 사유는 고정 명세reproducibility/PROTOCOL.md와data/명부를 참고하세요.

환경: common.py의 W/R/E/B/T/C/A는 기존 입력, O는 이번 새 출력 폴더입니다. 원본을 출력폴더로 지정하지 마세요. 환경과 버전은reproducibility/environment.json에 기록했습니다. 번들 Python에 기존 연구가 사용한work/analysis_deps를 재사용했습니다.

스크립트를 같은 폴더에 두고 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1을 설정한 뒤 init.py → models.py → cost_impact.py → build_comparisons.py → verify.py → report.py → seal.py 순서로 실행합니다. 새 재현은 새O를 사용하세요. init.py는 기존폴더를 덮어쓰지 않습니다. models.py는 run_key와 표본SHA가 일치하는 완료 체크포인트를 재사용합니다. 비용참여 감사는 모형추정과 독립적이며 새 비용회귀를 실행하지 않습니다.

기존66/15/40 Holm가족 보존 때문에 본문 주요 모형 이외의 기존 설계도 반복했습니다. V9 장기추세는 기존 결과에 없던 요청 진단이며200/191장2개를 별도 Holm2로 기록했습니다. CSV의 p_value는 원p, p_holm은 해당 명시된 가족의 보정p입니다. CI는 개별95%이며 동시구간이 아닙니다. 계수변화 백분율은 절대크기의 연속적 변화이며 0 근처에서는 불안정합니다. 업체/표본의 계수차에 대한 별도 유의성 검정은 수행하지 않았습니다.

기존 파일 및 결과는 읽기만 했으며 SHA 전후 비교를 기록했습니다. data/외부모형키와 tables/모형별 동일 가격 해시, 재현오차, 독립 더미OLS·군집SE검증을 확인할 수 있습니다. 새로운회귀가있는이번폴더만이 작업 산출물이며 기존173장 방침 파일은 수정하지 않습니다.
''',encoding='utf-8')
 log('Korean sensitivity and original-impact reports written')
