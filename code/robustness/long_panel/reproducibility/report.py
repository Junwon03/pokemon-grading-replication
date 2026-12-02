from pathlib import Path
import json, shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir())
OUT=ROOT/'outputs/pokemon_robustness_2026-11-14'
T=OUT/'tables'
R=pd.read_csv(T/'regression_all_coefficients.csv');M=pd.read_csv(T/'model_samples.csv')
S=pd.read_csv(T/'update_selection_and_volatility.csv');W=pd.read_csv(T/'weekly_card_coverage.csv')
A=json.loads((OUT/'reproducibility/preparation_audit.json').read_text());V=json.loads((OUT/'reproducibility/verification.json').read_text())
J=json.loads((OUT/'reproducibility/model_audit.json').read_text())
F=R[R.term.isin(['log_total_pop','g1_total_pop','g_week_total_pop'])].copy()
assert len(F)==49 and len(R)==87
variants={'event_baseline':'기존 이벤트','price_decomposition':'동일 표본 가격 분해','card_trends':'카드별 선형 추세','price_decomposition_trends':'가격 분해＋카드 추세','price_updated_dates':'가격 갱신일만·기존 변동성','update_conditional_min5':'갱신조건부 변동성·최소 5개','update_conditional_min10':'갱신조건부 변동성·최소 10개','weekly_sunday':'일요일 주간','weekly_pop_event_within_30d':'주간·POP 이벤트 30일 이내','weekly_wednesday':'수요일 주간','event_price_timestamp_pop':'이벤트일·가격시각 이전 POP'}
models={'PriceRaw':'ln Raw','Price9':'ln PSA 9','Price10':'ln PSA 10','CommonL9':'공통 표본 L9','CommonL10':'공통 표본 L10','L9':'L9','L10':'L10','L10_9':'L10/9','D9':'D9','D10':'D10','D10_9':'D10/9','Vraw':'VRaw','V9':'V9','V10':'V10'}
F['analysis_label']=F.variant.map(variants);F['model_label']=F.model.map(models)
F['holm_p_report']=F.p_holm_additional_40.combine_first(F.p_holm_original_15)
F['holm_family']=np.where(F.variant.eq('event_baseline'),'original_15','additional_40')
F.to_csv(T/'comparison_all_49_models.csv',index=False,encoding='utf-8-sig')

def row(variant,model,term='log_total_pop'):
    return R[R.variant.eq(variant)&R.model.eq(model)&R.term.eq(term)].iloc[0]
def ps(v):return '<0.001' if v<.001 else f'{v:.3f}'
def ci(r):return f'[{r.ci95_low:.3f}, {r.ci95_high:.3f}]'
def line(r,label):
    h=r.p_holm_original_15 if r.variant=='event_baseline' else r.p_holm_additional_40
    return f'| {label} | {r.coefficient:.3f} | {ci(r)} | {ps(r.p_value)} | {ps(h)} | {int(r.n):,} | {int(r.cards)} |'
def table(rows):return '\n'.join(['| 모형·표본 | POP 계수 β | 95% CI | p | Holm p | N | 카드 |','|---|---:|---|---:|---:|---:|---:|']+rows)
decomp=table([line(row('price_decomposition',m),models[m]) for m in ['PriceRaw','Price9','Price10','CommonL9','CommonL10']])
trend=table([line(row(v,m),f'{m} · {"기존" if v=="event_baseline" else "카드 추세"}') for m in ['L9','L10','V10'] for v in ['event_baseline','card_trends']])
trenddecomp=table([line(row('price_decomposition_trends',m),models[m]+' · 추세') for m in ['PriceRaw','Price9','Price10','CommonL9','CommonL10']])
update=table([line(row(v,m),f'{m} · '+{'event_baseline':'전체일','price_updated_dates':'갱신일·기존 σ','update_conditional_min5':'갱신조건부 σ (5)','update_conditional_min10':'갱신조건부 σ (10)'}[v]) for m in ['Vraw','V9','V10'] for v in ['event_baseline','price_updated_dates','update_conditional_min5','update_conditional_min10']])
week=table([line(row('weekly_sunday',m,'g_week_total_pop' if m.startswith('D') else 'log_total_pop'),models[m]+' · 주간') for m in ['L9','L10','L10_9','D9','D10','D10_9','Vraw','V9','V10']])
weekaux=table([line(row(v,m),models[m]+' · '+{'weekly_wednesday':'수요일','weekly_pop_event_within_30d':'이벤트 30일 이내','event_price_timestamp_pop':'가격시각 POP'}[v]) for v in ['weekly_wednesday','weekly_pop_event_within_30d','event_price_timestamp_pop'] for m in ['L9','L10','V10']])

sel=S[S.category.eq('All')]
def selrow(k,s):return sel[sel.price_series.astype(str).eq(k)&sel.selection.eq(s)].iloc[0]
meanrows=[];matched=[]
for k in ['raw','9','10']:
    allr=selrow(k,'all_dates');upd=selrow(k,'updated_dates');both=selrow(k,'update_vol_min5')
    ratio=both.conditional_update_vol5_mean/both.baseline_daily_vol_mean
    name={'raw':'Raw','9':'PSA 9','10':'PSA 10'}[k]
    meanrows.append(f'| {name} | {allr.baseline_daily_vol_mean:.2f} | {upd.baseline_daily_vol_mean:.2f} | {both.baseline_daily_vol_mean:.2f} | {both.conditional_update_vol5_mean:.2f} | {int(both.n):,} / {int(both.cards)} |')
    matched.append({'price':name,'same_sample_n':both.n,'cards':both.cards,'daily_volatility_mean_pct':both.baseline_daily_vol_mean,'conditional_update_volatility_mean_pct':both.conditional_update_vol5_mean,'conditional_to_daily_mean_ratio':ratio})
pd.DataFrame(matched).to_csv(T/'paired_volatility_comparison.csv',index=False,encoding='utf-8-sig')
atten={m:100*(1-row('card_trends',m).coefficient/row('event_baseline',m).coefficient) for m in ['L9','L10']}
sun=W[W.weekly_anchor.eq('Sunday')]

# Explain differences between the original two-price samples and the common decomposition sample.
E=pd.read_csv(OUT/'data/event_panel_with_update_metrics.csv',low_memory=False)
# Give every conditional descriptive mean its actual denominator. The full-selection N
# need not equal the number of windows with enough nonzero returns.
for idx,sr in S.iterrows():
    k=str(sr.price_series)
    z=E.dropna(subset=['vol30_'+k,'log_total_pop','prem9','prem10'])
    up=z['updated_'+k].fillna(False).astype(bool)
    if sr.selection=='unchanged_dates':z=z.loc[~up]
    elif sr.selection=='updated_dates':z=z.loc[up]
    elif sr.selection=='update_vol_min5':z=z.loc[up&z['update_vol5_'+k].notna()]
    elif sr.selection=='update_vol_min10':z=z.loc[up&z['update_vol10_'+k].notna()]
    if sr.category!='All':z=z[z.Category.eq(sr.category)]
    assert len(z)==int(sr.n)
    S.loc[idx,'conditional_update_vol5_nonmissing_n']=int(z['update_vol5_'+k].notna().sum())
    S.loc[idx,'conditional_update_vol10_nonmissing_n']=int(z['update_vol10_'+k].notna().sum())
for c in ['conditional_update_vol5_nonmissing_n','conditional_update_vol10_nonmissing_n']:S[c]=S[c].astype(int)
S.to_csv(T/'update_selection_and_volatility.csv',index=False,encoding='utf-8-sig')
common=E[['log_raw_price','log_psa_9_price','log_psa_10_price','log_total_pop']].notna().all(axis=1)
sample_diff=[]
for model,outcome in [('L9','prem9'),('L10','prem10')]:
    original=E[[outcome,'log_total_pop']].notna().all(axis=1)
    lost=E[original&~common]
    for sid,g in lost.groupby('Sample_ID'):
        sample_diff.append({'model':model,'Sample_ID':sid,'rows_excluded_for_common_3_price_sample':len(g),'Category':g.Category.iloc[0],'Card_Title':g.Card_Title.iloc[0]})
pd.DataFrame(sample_diff).to_csv(T/'decomposition_sample_differences.csv',index=False,encoding='utf-8-sig')

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,3,figsize=(12,4.4))
vv=[('event_baseline','Original event panel','#666666'),('card_trends','Card-specific trends','#B96930'),('weekly_sunday','Weekly Sunday','#255F86'),('weekly_wednesday','Weekly Wednesday','#4B8791')]
for ax,model,title in zip(axes,['L9','L10','V10'],['PSA 9 / Raw premium','PSA 10 / Raw premium','PSA 10 volatility']):
    for j,(v,label,color) in enumerate(vv):
        r=row(v,model);ax.errorbar(r.coefficient,3-j,xerr=[[r.coefficient-r.ci95_low],[r.ci95_high-r.coefficient]],fmt='o',capsize=4,color=color)
    ax.set_yticks([3,2,1,0],[v[1] for v in vv]);ax.axvline(0,color='#BBBBBB',ls='--',lw=1);ax.set_ylim(-.5,3.5);ax.set_title(title,fontweight='bold');ax.set_xlabel('Coefficient on log(Total POP)',fontsize=9)
fig.suptitle('Robustness of PokeDATA population associations',fontsize=14)
fig.text(.5,.02,'95% pointwise CIs. Weekly observations use actual prices and prior cumulative POP states. Associations are not causal.',ha='center',fontsize=9)
fig.tight_layout(rect=[0,.06,1,.95]);fig.savefig(OUT/'figures/key_robustness_comparison.png',dpi=180);plt.close(fig)

text=f'''# PokeDATA 200장 추가 강건성 검증

2026-11-14 · 기존 원본 및 1차 분석 결과 보존 · 카드·날짜 FE 불균형 패널

## 핵심 판정

**기존 결론은 부분적으로 유지된다.** Raw 대비 PSA 9·10 프리미엄과 POP 수준의 음의 연관성은 주간 표본에서도 나타나지만, 카드별 추세를 넣으면 크기가 약 60~68% 작아지고 원래 L9·L10의 신규 다중검정 보정 유의성은 유지되지 않는다. **Total POP과 PSA 10 가격 안정성의 관계는 카드별 추세 통제에 강건하지 않다.** 인과적 공급 효과가 확인됐다는 해석은 여전히 불가능하다.

### 공통 모형·검정

L9=`ln(P9/Raw)`, L10=`ln(P10/Raw)`, L10/9=`ln(P10/P9)`를 종속변수로 하여 `ln(Total POP)`에 회귀한다. D는 `100×Δln(가격비율)`을 해당 기간의 `100×Δln(Total POP)`에 회귀한다. V는 가격별 과거 30달력일의 일별 로그수익률(%) 표준편차를 종속변수로 하며, `ln(Total POP)`, L9·L10 프리미엄을 함께 통제한다. 기존 σ는 최소 15개 실제 하루 수익률을 요구하고 연율화하지 않는다. 모든 모형은 카드 FE와 날짜 FE를 포함한다.

군집 SE는 카드·날짜 양방향, CI·p값은 `min(카드 수−1, 날짜 수−1)` 자유도의 t분포다. 표의 p는 양측 보정 전 값, CI는 개별 95%다. Holm p는 기존 모형은 **기존 15개 검정군**, 추가 모형은 **신규 POP 계수 40개 검정군**으로 계산했다. 후속 검정은 같은 자료의 탐색적 강건성 검증이다. 모형의 프리미엄 통제계수까지 포함한 **49개 모형·87개 주요 계수의 CI·p·N·카드 수 전체**는 `tables/regression_all_coefficients.csv`와 `추가_강건성_결과.xlsx`에 제공한다. 카드별 추세 1,592개 부차 계수도 별도 CSV에 보존했다.

## 1. 가격 분해: 기본 표본에서는 Raw의 양의 연관성이 뚜렷하다

가격 분해는 세 가격이 모두 양수인 **동일 표본 72,836개·200장**을 사용했다. 각 로그가격을 같은 POP·FE에 회귀하고, 프리미엄도 같은 표본에서 추정했다.

{decomp}

추정치의 대수적 관계는 `−0.346725 = −0.068554 − 0.278171`, `−0.333741 = −0.055570 − 0.278171`이다. **Raw 가격은 POP 수준과 양의 관계**, 등급 9·10 가격은 작은 음의 점추정치지만 95% CI가 0을 포함한다. 따라서 기본 분해에서는 “PSA 가격이 뚜렷하게 하락했다”보다 **Raw 가격 상승과의 연관성이 프리미엄 축소를 설명하는 데 더 명확하다**고 해석한다. 매개효과·인과적 기여율을 추정한 것은 아니다. 차이의 CI는 프리미엄 직접 회귀로 계산해 두 가격 추정치의 공분산을 반영했다.

공통 표본은 기존 L9보다 51개, L10보다 41개 관측치가 적어 계수가 원래 −0.330·−0.324와 조금 다르다. 이 표본 차이는 `decomposition_sample_differences.csv`에 기록했다.

## 2. 카드별 시간 추세: 계수 크기와 안정성 결론이 약해진다

날짜 FE에 더해 카드별 **실제 경과일수에 대한 선형 추세**를 넣었다. 공통 선형 추세는 날짜 FE에 흡수되므로 카드 한 장을 기준으로 상대 추세를 정규화했다. 원래 L9·L10·V10 표본과 통제변수는 유지했다.

{trend}

L9·L10은 방향과 보정 전 5% 유의성은 유지하지만 계수 크기가 각각 **{atten['L9']:.1f}%, {atten['L10']:.1f}% 축소**됐다. 신규 Holm p는 0.322·0.310이다. 따라서 강한 크기·유의성이 추세 통제에도 그대로 유지된다고 할 수 없다. V10은 **−1.288에서 +0.316으로 반전**, CI가 0을 포함한다. “POP이 많아질수록 PSA 10이 안정된다”는 기존 결론은 이 통제를 통과하지 못한다.

같은 공통 가격 표본의 추세 분해도 확인했다.

{trenddecomp}

추세 통제 후 세 가격 수준 계수는 모두 유의하지 않아 Raw 가격의 양의 관계 역시 장기 추세에 민감하다. 공통 L9만 신규 Holm p=0.043으로 남지만 원래 L9 추세 모형은 그렇지 않다. **표본에 따른 유의성 차이를 포함해 프리미엄 방향의 부분적 유지로 판단한다.** 추세 통제는 실제 장기 공급 효과도 함께 흡수할 수 있으므로 원래 결과가 거짓임을 증명한 것은 아니다.

## 3. 가격 갱신일: 표본 선택과 변동성 정의를 구분해야 한다

갱신일은 양수인 가격이 직전 실제 하루 관측가격과 달라진 날이다. 부동소수점 잡음 1개만 판정에서 제외하고 가격값은 수정하지 않았다. **PokeDATA 가격 곡선 갱신이며 실제 거래 발생을 뜻하지 않는다.**

첫 검증은 기존 σ를 그대로 두고 현재 가격 갱신일만 선택했다. 다음 검증은 과거 30일 중 **불변 수익률을 제외한 갱신 수익률**의 표준편차를 계산했다. 최소 5개 및 10개 갱신이 필요하고 현재 날짜도 갱신일이다. 뒤의 지표는 매일의 위험이 아니라 **갱신 시 변화 크기의 변동성**이다.

{update}

PSA 10은 갱신일만 선택한 기존 σ 모형에서 음의 POP 계수와 Holm 유의성이 유지된다. 갱신조건부 σ도 음의 점추정치지만 최소 5·10개 기준의 신규 Holm p는 0.090·0.386으로 유의하지 않다. Raw·PSA 9는 이 검증들에서 유의한 POP 관계가 없다.

| 가격 | 전체일 평균 σ | 갱신일만 평균 기존 σ | 동일 선택 표본 기존 σ | 동일 표본 갱신조건부 σ (5) | 동일 표본 N / 카드 |
|---|---:|---:|---:|---:|---:|
{chr(10).join(meanrows)}

σ 단위는 %다. 첫 3개 수치의 σ는 하루 기준, 마지막 σ는 갱신조건부 기준이다. 동일 선택 표본에서 갱신조건부 평균은 기존 평균의 Raw **1.19배**, PSA 9 **1.50배**, PSA 10 **1.41배**다. 평탄한 가격 곡선이 변화 크기를 작게 보이게 할 가능성과 부합하지만, 이것을 “실제 일별 위험이 그만큼 과소평가됐다”고 해석하면 안 된다.

특히 **갱신일만 고르면 기존 σ 평균은 오히려 낮아진다.** 가격 변동·갱신 빈도·카드 유형과 선택이 연결되기 때문이다. PSA 10은 전체 200장에서 최소 5개 기준 171장, 최소 10개 기준 137장으로 줄어든다. 조건을 만족하지 않은 창은 0으로 만들지 않았다. 이 선택은 유동성이 높거나 자주 갱신되는 카드를 과대표집하며, 선택 편향을 제거한 보정 방법이 아니다. 변화가 기록되지 않은 날의 실제 시장가격은 이 자료만으로 복원할 수 없다.

## 4. 주간 패널: 실제 가격과 그 시각 이전 POP 상태만 사용

원시 18등급 변경 기록으로 누적 POP을 다시 복원했다. **87,071개 이벤트 시점의 Total이 기존 계산과 완전히 일치**했다. 18등급이 모두 최초 관측된 뒤부터 해당 카드의 마지막 POP 이벤트까지에 한해 직전 상태를 유지했다. 최초 이전 추정과 마지막 이후 연장은 하지 않았다.

주 패널은 **실제 일요일 UTC 자정 가격**만 선택했다. 가격 보간·전방채움·날짜 이동은 없으며 POP만 해당 가격 시각 이하의 마지막 누적 상태를 조회했다. 31,326개 행·200장, **2022-03-13~2026-10-04**이고 카드당 실제 주간 행은 **{int(sun.rows.min())}~{int(sun.rows.max())}개, 중앙값 {sun.rows.median():.1f}개**다. 가격 0 또는 일부 가격 부재 때문에 회귀별 N은 아래처럼 다르다.

{week}

L9·L10의 음의 관계는 주간에서도 신규 Holm 보정 후 유지된다. V10은 일요일 주간에서 음수·유의하지만 **앞 절의 카드 추세 검증 실패는 남는다.** 주간 D10은 보정 전 p=0.032이나 Holm p=0.570이므로 단기 공급 효과의 강건한 증거로 보지 않는다. D9와 D10/9도 보정 후 유의하지 않다. 주간 D는 정확히 7일 간격의 변화이고, 기존 하루 D와 추정 기간·POP 상태 구성이 다르다. 주간 V는 비교를 위해 **일별 수익률 30일 σ를 주간 날짜에서 관측한 모형**이며 주간 수익률의 σ가 아니다.

### 요일·POP 상태 경과일·정보시점 민감도

주간 POP 상태의 마지막 변경 후 경과일 중앙값은 **{A['sunday_pop_age_median_days']:.2f}일**, 최댓값 **{A['sunday_pop_age_max_days']:.2f}일**이다. 30일 초과 상태가 **3,471개({100*A['sunday_pop_age_over_30_days']/A['sunday_rows']:.1f}%)** 있어 이들을 제외한 3개 보조 모형도 추정했다. 오래된 변경은 실제 POP 불변일 수도 있어 누락으로 단정하지 않았다. 반대로 변경 기록 완전성은 독립적인 PSA 역사자료로 검증하지 못했으므로 긴 무변경 구간의 복원은 가정에 의존한다.

{weekaux}

수요일에서도 L9·L10의 음의 관계가 유지된다. V10은 수요일에서 보정 전 유의하지만 Holm p=0.079로 약해진다. 30일 이내 POP 이벤트 표본에서는 주요 3개가 모두 신규 Holm 보정 후 유의하지만, 이 제한도 변경 빈도가 낮은 카드·기간을 선택적으로 제거한다.

기존 이벤트 날짜만 유지하고 POP을 가격 시각 이전으로 맞춘 보조 모형의 계수는 기존과 가깝다. 따라서 주간 표본의 약화가 전부 당일 장중 POP 정보 차이 때문인 것은 아니다. 다만 주간 패널은 **빈도, 이벤트 날짜 선택, 누적 상태 유지, 정보시점**을 함께 바꾸므로 순수한 주기 효과로 분리해 주장하지 않는다.

## 최종 해석 및 보존

| 검토 대상 | 추가 검증 후 판단 |
|---|---|
| POP 수준과 Raw 대비 PSA 9·10 프리미엄의 음의 관계 | **부분 유지.** 주간·요일·정보시점에 강건하나 카드 추세에서 크기·유의성이 약화되고 표본에 민감하다. |
| 프리미엄 축소의 가격별 설명 | **PSA 가격 하락으로 단정하기 어렵다.** 기본 분해에서는 Raw의 양의 연관성이 명확하고 PSA 가격 하락은 유의하지 않다. 추세 통제 후 Raw의 관계도 약해진다. |
| POP 수준 증가가 PSA 10 가격 안정성과 연관 | **전반적인 강건성 부족.** 일부 갱신일·주간 표본에서는 유지되지만 카드 추세에서 부호 반전·비유의다. |
| 단기 POP 변화가 프리미엄 변화를 설명 | **확인되지 않음.** 주간 D10의 명목 유의성도 다중검정 후 사라진다. |

수요 변화, 카드 연령, 제출의 역인과, PSA 처리 지연, PokeDATA 가격 곡선 생성방식 및 카드 선택 편향을 제거하지 못했다. 초기 가격·판본 매핑·발매일의 독립 검증 부족이라는 기존 한계도 남는다. 이번 결과는 **관측적 연관성의 민감도**이며 인과적 공급 효과나 시장의 실제 거래 위험을 확인한 분석이 아니다.

기존 9개 모형의 계수·SE를 오차 0으로 재현했다. 대표 표본의 카드 추세 회귀는 명시적 더미 OLS와 계수 차이 {V['explicit_dummy_ols_trend_beta_error']:.2g}, 독립 군집 SE 계산 차이 {V['independent_two_way_cluster_se_error']:.2g}였다. 기준 카드 변경 오차는 {V['alternative_reference_card_beta_error']:.2g}다. 주간 가격 187,226개 셀은 모두 원본과 일치하고, 주간 각 행의 POP은 원시 등급별 과거 기록을 별도로 조회해 검증했다. **기존 원본·분석 파일 {V['existing_files_verified_unchanged']:,}개의 SHA-256이 모두 일치**했다.

추정은 [PanelOLS 공식 문서](https://bashtage.github.io/linearmodels/panel/panel/linearmodels.panel.model.PanelOLS.html)를 참고했다. POP 과거 상태 조회에는 [pandas의 과거 방향 조회](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html)를 사용했으며 가격에는 적용하지 않았다.

새 결과 폴더: `{OUT}`. 보고서·엑셀·전체 계수 CSV, 카드별 모형 관측치, 주간 패널과 가격/POP 시각, 사전 작업 명세·검증·보존 해시·재현 스크립트를 각각 저장했다. 기존 원본과 1차 결과는 변경하지 않았으며 비트코인 분석은 진행하지 않았다.

![기존·추세·주간 결과 비교]({OUT}/figures/key_robustness_comparison.png)
'''
(OUT/'추가_강건성_검증_보고서.md').write_text(text,encoding='utf-8')

def records(df):
    data=[[None if pd.isna(v) else v.isoformat() if isinstance(v,pd.Timestamp) else v for v in row] for row in df.itertuples(index=False,name=None)]
    return {'columns':list(df.columns),'data':data}
fcols=['analysis_label','model_label','coefficient','ci95_low','ci95_high','p_value','holm_p_report','holm_family','n','cards','dates']
allco=R.copy();allco['analysis_label']=allco.variant.map(variants)
acols=['analysis_label','model','outcome','term','coefficient','cluster_se','ci95_low','ci95_high','p_value','p_holm_additional_40','p_holm_original_15','n','cards']
ss=sel[['price_series','selection','n','cards','baseline_daily_vol_mean','conditional_update_vol5_mean','conditional_update_vol10_mean','total_pop_mean','price_median','promo_fraction']].copy()
# In the reader workbook show conditional means only where N is the identical
# selection denominator; other available-window means remain in CSV with explicit counts.
ss.loc[~ss.selection.isin(['update_vol_min5','update_vol_min10']),'conditional_update_vol5_mean']=np.nan
ss.loc[~ss.selection.eq('update_vol_min10'),'conditional_update_vol10_mean']=np.nan
wc=W[['Sample_ID','PSA_Spec_ID','weekly_anchor','rows','six_series_positive_complete_rows','first_date','last_date','seven_day_pairs','max_pop_state_age_days','pop_state_over_30_days_rows','Category','Card_Title']].copy()
for c in ['first_date','last_date']:wc[c]=pd.to_datetime(wc[c])
pack={'핵심비교':records(F[fcols]),'전체계수':records(allco[acols]),'갱신일선택':records(ss),'주간관측수':records(wc)}
(ROOT/'work/robustness_extension/workbook_data.json').write_text(json.dumps(pack,ensure_ascii=False))
print('Report characters',len(text),'49-model comparison and workbook data ready',flush=True)
