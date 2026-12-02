from pathlib import Path
import json, shutil, hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir()); OUT=ROOT/'outputs/pokemon_empirical_2026-11-14'
T=OUT/'tables'; R=pd.read_csv(T/'regression_coefficients.csv'); M=pd.read_csv(T/'model_fit_and_sample.csv')
C=pd.read_csv(T/'card_coverage_and_usable_counts.csv'); S=pd.read_csv(T/'series_coverage.csv')
D=pd.read_csv(OUT/'data/panel_exact_observed_utc_dates.csv',low_memory=False,parse_dates=['date'])
A=json.loads((OUT/'reproducibility/audit.json').read_text()); V=json.loads((OUT/'reproducibility/verification.json').read_text())
def save(df,name):df.to_csv(T/(name+'.csv'),index=False,encoding='utf-8-sig')
complete=D[['raw_price','psa_9_price','psa_10_price','total_pop','psa_9_pop','psa_10_pop']].notna().all(axis=1)
DC=D[complete]
desc=[]
for sample,dd in [('All',DC),('General',DC[DC.Category=='General']),('Promo',DC[DC.Category=='Promo'])]:
    for var in ['raw_price','psa_9_price','psa_10_price','total_pop','psa_9_pop','psa_10_pop','prem9_pct','prem10_pct','prem10_9_pct','vol30_raw','vol30_9','vol30_10']:
        z=dd.dropna(subset=[var]);v=z[var]
        desc.append({'sample':sample,'variable':var,'n':len(z),'cards':z.Sample_ID.nunique(),'mean':v.mean(),'median':v.median(),'std':v.std(),'p25':v.quantile(.25),'p75':v.quantile(.75),'card_equal_weight_mean':z.groupby('Sample_ID')[var].mean().mean()})
desc=pd.DataFrame(desc);save(desc,'descriptive_common_dates')
labels={'L9':'PSA 9 / Raw 프리미엄','L10':'PSA 10 / Raw 프리미엄','L10_9':'PSA 10 / PSA 9 프리미엄','D9':'PSA 9 / Raw 하루 변화','D10':'PSA 10 / Raw 하루 변화','D10_9':'PSA 10 / PSA 9 하루 변화','Vraw':'Raw 변동성','V9':'PSA 9 변동성','V10':'PSA 10 변동성'}
def pstr(v):return '<0.001' if v<.001 else f'{v:.3f}'
def main(model,term=None,variant='main'):
    z=R[(R.model==model)&(R.variant==variant)]
    return z[z.term==term].iloc[0] if term else z.iloc[0]
mainpop=R[(R.variant=='main')&R.term.isin(['log_total_pop','g1_total_pop'])].copy()
save(mainpop,'main_population_results')
rob=R[R.variant.isin(['General','Promo','equal_card_weight','trim_1_99','General_pair_cluster','Promo_interaction','absolute_return','premium_change_days'])].copy()
save(rob,'robustness_results')
# Independent comparisons use identical observed dates for each metric.
joint=DC.dropna(subset=['vol30_raw','vol30_9','vol30_10'])
matched_vol=pd.DataFrame([{'series':s,'same_sample_n':len(joint),'mean':joint['vol30_'+s].mean(),'median':joint['vol30_'+s].median(),'card_equal_weight_mean':joint.groupby('Sample_ID')['vol30_'+s].mean().mean()} for s in ['raw','9','10']])
save(matched_vol,'matched_volatility_comparison')
(OUT/'figures').mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,3,figsize=(12,3.8))
for ax,mods,title,xlab in zip(axes,[['L9','L10','L10_9'],['D9','D10','D10_9'],['Vraw','V9','V10']],['Premium levels','Daily premium changes','30-day price volatility'],['Coefficient on log(Total POP)','Coefficient on daily POP growth (%)','Coefficient on log(Total POP)']):
    for j,mod in enumerate(mods):
        r=main(mod);color='#215E86' if r.p_holm_main<.05 else '#777777'
        ax.errorbar(r.coefficient,2-j,xerr=[[r.coefficient-r.ci95_low],[r.ci95_high-r.coefficient]],fmt='o',color=color,capsize=4,ms=6)
    ax.set_yticks([2,1,0],['PSA 9 / Raw','PSA 10 / Raw','PSA 10 / PSA 9'] if title!='30-day price volatility' else ['Raw','PSA 9','PSA 10'])
    ax.axvline(0,color='#BBBBBB',lw=1,ls='--');ax.set_xlabel(xlab,fontsize=9);ax.set_title(title,fontweight='bold');ax.set_ylim(-.5,2.5)
fig.suptitle('PokeDATA: card and date fixed effects, unbalanced panel',fontsize=13)
fig.text(.5,.015,'95% pointwise CIs; blue = Holm-adjusted p < .05. Observational associations; no causal interpretation.',ha='center',fontsize=9,color='#444444')
fig.tight_layout(rect=[0,.06,1,.95]);fig.savefig(OUT/'figures/main_population_coefficients.png',dpi=180);plt.close(fig)
fig,ax=plt.subplots(figsize=(8,3.6))
for cat,color in [('General','#215E86'),('Promo','#B56632')]:
    ax.hist(C.loc[C.Category==cat,'all_six_exact_date_rows'],bins=np.arange(0,676,25),alpha=.7,label=cat,color=color)
ax.set_xlabel('Actual dates with all six series');ax.set_ylabel('Number of cards');ax.legend(frameon=False);ax.set_title('Observed coverage differs across the 200 cards',fontweight='bold');fig.tight_layout();fig.savefig(OUT/'figures/card_coverage.png',dpi=180);plt.close(fig)

series_names={'raw_price':'Raw 가격','psa_9_price':'PSA 9 가격','psa_10_price':'PSA 10 가격','psa_9_pop':'PSA 9 POP (실제 변경)','psa_10_pop':'PSA 10 POP (실제 변경)','total_pop':'Total POP (복원·계산)'}
covrows=[]
for s,typ in [('raw_price','source_price'),('psa_9_price','source_price'),('psa_10_price','source_price'),('psa_9_pop','observed_pop'),('psa_10_pop','observed_pop'),('total_pop','calculated_total')]:
    z=S[(S.series==s)&(S.record_type==typ)]
    covrows.append({'series':s,'definition':series_names[s],'cards':len(z),'first_date':z.first_date.min()[:10],'last_date':z.last_date.max()[:10],'nonmissing_records':int(z.nonmissing_rows.sum()),'card_median_days':z.unique_days.median()})
cov=pd.DataFrame(covrows);save(cov,'coverage_summary')
excluded=C[C.d_prem10_usable_n==0]
zero=pd.read_csv('@DESKTOP@/PokeDATA_200_History_2026-11-13/02_combined/price_history.csv',dtype={'PSA_Spec_ID':str})
zero=zero[zero.value.le(0)].merge(C[['Sample_ID','Card_Title','PokeDATA_URL']],on='Sample_ID')
save(zero,'nonpositive_source_prices')
summarylines='\n'.join(f'| {r.definition} | {r.first_date} | {r.last_date} | {r.nonmissing_records:,} | {r.card_median_days:,.0f} |' for r in cov.itertuples())
stat_labels={'raw_price':'Raw 가격 ($)','psa_9_price':'PSA 9 가격 ($)','psa_10_price':'PSA 10 가격 ($)','total_pop':'Total POP','psa_9_pop':'PSA 9 POP','psa_10_pop':'PSA 10 POP','prem9_pct':'PSA 9 / Raw 프리미엄 (%)','prem10_pct':'PSA 10 / Raw 프리미엄 (%)','prem10_9_pct':'PSA 10 / PSA 9 프리미엄 (%)'}
statlines='\n'.join(f'| {stat_labels[r.variable]} | {r.n:,} | {r.mean:,.2f} | {r.median:,.2f} | {r.p25:,.2f} ~ {r.p75:,.2f} |' for r in desc[(desc['sample']=='All')&desc.variable.isin(stat_labels)].itertuples())
reglines=[]
for r in mainpop.itertuples():
    reglines.append(f'| {r.model}: {labels[r.model]} | {r.coefficient:.3f} | {r.cluster_se:.3f} | [{r.ci95_low:.3f}, {r.ci95_high:.3f}] | {pstr(r.p_value)} | {pstr(r.p_holm_main)} | {r.n:,} / {r.cards} |')
vlines=[]
for r in R[(R.variant=='main')&R.model.str.startswith('V')&R.term.isin(['prem9','prem10'])].itertuples():
    vlines.append(f'| {labels[r.model]} | {"PSA 9 / Raw" if r.term=="prem9" else "PSA 10 / Raw"} | {r.coefficient:.3f} | [{r.ci95_low:.3f}, {r.ci95_high:.3f}] | {pstr(r.p_value)} | {pstr(r.p_holm_main)} |')
robustlines=[]
for mod in ['L9','L10','L10_9','D9','D10','D10_9','Vraw','V9','V10']:
    g=main(mod,variant='General');pr=main(mod,variant='Promo');it=main(mod,term=('g1_total_pop' if mod.startswith('D') else 'log_total_pop')+'_x_Promo',variant='Promo_interaction')
    robustlines.append(f'| {mod} | {g.coefficient:.3f} ({pstr(g.p_value)}) | {pr.coefficient:.3f} ({pstr(pr.p_value)}) | {it.coefficient:.3f} ({pstr(it.p_value)}) |')
full=S[S.record_type=='source_price'].groupby('series')[['consecutive_day_pairs','unchanged_consecutive_day_pairs']].sum()
unch={s:100*r.unchanged_consecutive_day_pairs/r.consecutive_day_pairs for s,r in full.iterrows()}
volstring=', '.join(f"{s}: 평균 {r['mean']:.2f}%, 중앙값 {r['median']:.2f}%" for s,r in matched_vol.set_index('series').iterrows())
effect9=100*np.expm1(main('L9').coefficient*np.log(1.1));effect10=100*np.expm1(main('L10').coefficient*np.log(1.1));effectvol=main('V10').coefficient*np.log(1.1)
text=f'''# 포켓몬 200장 실증분석 보고서

2026-11-14 · PokeDATA 최종 수정 표본 · USD · 비트코인 제외

## 1. 주요 결과

전체 200장을 기본 표본으로 불균형 패널 분석을 수행했다. Total POP 수준이 높아지는 시기에 PSA 9·10의 Raw 대비 가격 프리미엄이 낮아지는 연관성이 나타났고, PSA 10 가격 곡선의 변동성도 낮았다. 그러나 **하루 POP 증가와 하루 프리미엄 변화의 관계는 유의하지 않았다.** 따라서 POP 증가가 프리미엄 하락을 유발했다고 해석할 수 없다. 가격 프리미엄 자체와 변동성의 관계 역시 15개 주 계수의 다중검정 보정 후 뚜렷하지 않았다.

## 2. 기간과 실제 사용 가능한 관측치

명부는 일반 170장(EN·JP 각 85장, 85쌍), 프로모 30장(EN·JP 각 15장)이다. 원본 1,653개 JSON과 기존 CSV는 변경하지 않았다. 가격은 개별 거래가가 아닌 PokeDATA `ebay_avg` 시장가격 곡선이다. POP은 등급별 누적 개수의 변경 기록이며, Total은 사용자가 승인한 18개 등급의 복원 합계다.

| 시계열 | 전체 중 최초일 | 전체 중 최종일 | 원본/계산 비결측 기록 | 카드당 실제 날짜 중앙값 |
|---|---|---|---:|---:|
{summarylines}

각 카드의 6개 시계열 시작일 최댓값과 종료일 최솟값으로 정의한 공통 구간은 **399~1,675일, 중앙값 {C.common_interval_calendar_days.median():,.0f}일**이다. 200장의 이 구간이 달력상 겹치는 범위는 **2025-09-05~2026-08-16**이지만, 그 기간에 200장 모두 6개 변수를 실제 기록한 동일 날짜는 **0일**이다. 한 날짜의 최대 완전 관측 카드는 197장이다. 따라서 균형 패널로 강제하지 않았다.

가격·POP의 UTC 날짜가 같은 카드-날짜는 **72,992개**, 6개 변수 모두 비결측인 날짜는 **72,846개**다. 카드당 6개 공통 실제 관측치는 **7~626개, 중앙값 {C.all_six_exact_date_rows.median():,.1f}개**다. POP 결합 회귀의 관측 범위는 **2022-03-09~2026-10-09**이며, 2026-11-13까지 있는 가격을 POP 종료일 너머로 확장하지 않았다.

카드별 6개 시작·종료일, 실제 날짜 수, 공통 구간, 모형별 사용 가능 수와 링크는 `tables/card_coverage_and_usable_counts.csv`, 원시 변경기록과 복원본을 구분한 상세 기간은 `tables/series_coverage.csv`에 있다.

가격 시각은 대체로 UTC 자정이고 POP은 장중이므로 원본 시각 자체가 일치하는 카드-시각은 1개뿐이다. **실제 UTC 날짜가 같은 행끼리만 결합**하고, 같은 날 POP 여러 기록은 마지막 이벤트를 썼다. 근접 날짜 결합, 날짜 이동, 가격 보간, 새 날짜 생성 또는 추가 POP 전방채움은 하지 않았다. 같은 날에도 POP 정보가 가격 시각보다 늦을 수 있어 선행성·예측력을 검증한 분석이 아니다.

가격 0인 원본 55개는 보존하고 로그 계산에서만 제외했다. POP 기록 간 며칠의 공백을 하루 변화로 간주하지 않았다. 하루 변화 모형은 정확히 하루 간격의 가격·POP 관측쌍만 쓰므로 **195장, 약 44,480개**로 줄어든다. 사용할 하루 POP 관측쌍이 없는 5장은 {', '.join(excluded.Sample_ID)}이며, 수준·변동성 모형에서는 그대로 포함된다.

## 3. 주요 기술통계

아래는 6개 값이 모두 있는 같은 카드-날짜 72,846개 기준이다. 장기간·자주 기록된 카드에 더 큰 가중치가 있는 관측치 단위 통계이며, 카드 동일 가중 평균은 별도 CSV에 제공한다.

| 변수 | N | 평균 | 중앙값 | 25~75백분위 |
|---|---:|---:|---:|---:|
{statlines}

변동성은 과거 30달력일의 실제 하루 로그수익률 표준편차이며 최소 15개 수익률이 필요하다. 연율화하지 않았다. 세 가격 변동성이 모두 있는 동일 표본 {len(joint):,}개에서 {volstring}. 이 비교는 거래 유동성이나 위험의 직접 측정이 아니다.

## 4. 모형과 회귀 결과

`q9=ln(P9/Raw)`, `q10=ln(P10/Raw)`, `q10_9=ln(P10/P9)`로 정의한다. 기술통계 프리미엄(%)은 `100×(가격비율−1)`이다. 모든 모형은 **카드 고정효과 + UTC 날짜 고정효과**를 포함하고 모형별 실제 비결측 관측치를 활용한다.

- L: `q_it = 카드FE + 날짜FE + β ln(TotalPOP_it) + 오차`.
- D: `100Δq_it = 카드FE + 날짜FE + β [100Δln(TotalPOP_it)] + 오차`. 두 차분 모두 실제 하루 간격.
- V: `vol30_it = 카드FE + 날짜FE + β ln(TotalPOP_it) + γ9 q9_it + γ10 q10_it + 오차`.

표준오차는 카드·날짜 양방향 군집이다. 양측 p값·95% CI는 두 군집 수 중 작은 수−1의 t 자유도를 사용했다. 주 계수 15개 전체에 Holm 보정을 적용했다. CI는 개별 95%이며 동시 신뢰구간은 아니다. 고정효과와 군집 구현은 [linearmodels 공식 문서](https://bashtage.github.io/linearmodels/panel/examples/examples.html), 다중검정은 [statsmodels 공식 문서](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html)를 참고했다.

| 모형·종속변수 | Total POP 계수 β | 군집 SE | 95% CI | p | Holm p | N / 카드 수 |
|---|---:|---:|---|---:|---:|---:|
{chr(10).join(reglines)}

L9·L10에서 Total POP 10% 증가는 PSA/Raw **가격비율 약 {effect9:.2f}%, {effect10:.2f}% 감소**와 연관된다. 이는 프리미엄의 퍼센트포인트 하락과 다르다. PSA 10/9 상대 프리미엄은 유의한 관련이 없다. 하루 변화 D 모형들은 모두 Holm p=1.000으로, 단기 공급 증가 효과를 뒷받침하지 않는다. 등급 9·10 각각의 POP 성장률을 사용하는 보조 모형도 모두 유의하지 않았다.

V10에서 Total POP 10% 증가는 일별 변동성 약 **{abs(effectvol):.3f}퍼센트포인트 감소**와 연관된다. Raw·PSA 9에서는 유의한 Total POP 관계가 없다. 프리미엄과 변동성의 조건부 관계는 다음과 같다.

| 변동성 종속변수 | 프리미엄 설명변수 | γ | 95% CI | p | Holm p |
|---|---|---:|---|---:|---:|
{chr(10).join(vlines)}

PSA 10 프리미엄과 PSA 10 변동성은 보정 전 p=0.030이지만, Holm p=0.360으로 주 결론으로 채택하지 않는다. 고정효과 제거 후 추가 설명력은 L9 **5.38%**, L10 **4.88%**, V10 **1.36%**이고, D 모형들은 **0.002% 미만**이다. 통계적 유의성이 높은 설명력이나 인과관계를 의미하지 않는다.

## 5. 일반·프로모 및 강건성

아래는 Total POP 계수이며 괄호는 **보정 전** p값이다. 집단 차이는 통합 표본에서 Promo 상호작용과 집단별 날짜효과를 넣어 직접 검정했다. 프로모 표본은 30개 카드 군집이므로 불확실성이 크다.

| 모형 | 일반 β (p) | 프로모 β (p) | 프로모−일반 기울기 차이 (p) |
|---|---:|---:|---:|
{chr(10).join(robustlines)}

일반·프로모 모두 Raw 대비 프리미엄의 POP 수준 계수는 음수다. 이 기울기의 집단 차이는 유의하지 않다. PSA 9 변동성에서는 프로모 쪽 음의 기울기가 더 크다는 탐색적 차이가 나타났다(p=0.0039). 이는 별도 다중검정으로 보정하지 않은 결과이며 확인적 결론으로 취급하지 않는다. PSA 10 변동성은 프로모만 따로 추정하면 유의하지 않지만, 집단 차이 역시 유의하지 않다(p=0.702).

카드 동일 가중치와 1·99백분위 밖 관측 제외에서도 L9·L10의 음의 관계와 V10의 음의 POP 관계는 유지됐다. V10의 β는 각각 −1.181(p<0.001), −1.217(p<0.001)이다. 일반 카드의 EN/JP 85쌍 단위 군집에서도 같은 방향이다. 절대 하루 수익률을 안정성 대체변수로 쓰면 PSA 10의 POP 계수는 −0.278(p=0.024), Raw·PSA 9는 유의하지 않았다. 실제 프리미엄이 바뀐 날짜만 쓰더라도 D 모형의 단기 관계는 유의하지 않았다. 이 결과들은 보조 검정이며 주 검정군의 Holm 보정과 구분한다.

## 6. 해석의 한계와 파일 보존

1. **수준과 변화 결과를 구분해야 한다.** 수준의 음의 연관성은 카드별 추세, 연령, 수요 변화, 제출의 역인과 또는 가격·POP의 측정방식으로도 나타날 수 있다. 카드·날짜 FE만으로 이를 제거하지 못한다. “POP 증가가 가격 프리미엄을 낮춘다”는 인과적 가설은 확인되지 않았다.
2. **가격 곡선의 평탄함이 안정성을 부풀릴 수 있다.** 전체 가격 이력의 연속 일자 중 가격 불변 비율은 Raw {unch['raw_price']:.1f}%, PSA 9 {unch['psa_9_price']:.1f}%, PSA 10 {unch['psa_10_price']:.1f}%다. 사이트 내부 곡선 생성방식은 검증되지 않았으며, 거래량·개별 체결가는 분석하지 않았다. 보고된 변동성은 이 가격 곡선의 변동성이다.
3. **이벤트 날짜 표본은 무작위가 아니다.** POP 변경일이 많고 장기간 관측된 카드가 더 많이 기여한다. POP 기록이 없는 날을 증가 0으로 간주하지 않았으므로 전체 시장의 매일 평균 효과로 일반화할 수 없다. 129건의 관측일 간 Total POP 감소도 임의 수정하지 않았다.
4. **선택·매핑·발매일 제한이 있다.** 200장은 확정된 목적 표본이며 전체 포켓몬 시장의 대표 표본이 아니다. 카드 발매일을 수집하지 않아 초기 가격의 발매 전 여부를 검증하지 못했다. 역사 곡선의 카드·판본 귀속 및 PokeDATA의 누적 POP 변경기록 완전성은 독립적인 PSA 역사자료로 재검증하지 못했다. 원본과 화면 대조는 현재 수치 199장까지이며 JP-030은 화면 비교가 불가능했던 기록이 남아 있다.
5. 원본 1,653개 JSON의 SHA-256을 모두 재검증했고, 분석 전후 원본 CSV 해시가 일치한다. 대표 표본의 명시적 더미 OLS와 FE 계수 차이는 {V['explicit_dummy_ols_coefficient_abs_error']:.2g}, 독립 군집 SE 계산 차이는 {V['independent_two_way_cluster_se_abs_error']:.2g}로 수치 허용오차 안이다. 분석은 별도 폴더에 저장했고 비트코인 분석은 수행하지 않았다.

원본: `@DESKTOP@/PokeDATA_200_History_2026-11-13`.

결과: `{OUT}`. `분석결과.xlsx`는 주요 통계·회귀·카드별 관측치를 요약한다. 전체 회귀계수·CI·p값·Holm p와 모형별 카드 참여 수는 `tables/`, 실제 결합·파생변수 패널은 `data/`, 명세·검증·해시는 `reproducibility/`에 보존했다. 원본 JSON을 다시 수집하거나 변경하지 않았다.
'''
(OUT/'포켓몬_200장_실증분석_보고서.md').write_text(text,encoding='utf-8')

# Typed values for the artifact-tool summary workbook. Full data stay in machine-readable CSV.
def records(df):
    # Preserve very small p-values; pandas' default JSON decimal precision rounded these to zero.
    rows=[[None if pd.isna(v) else v.isoformat() if isinstance(v,pd.Timestamp) else v for v in row] for row in df.itertuples(index=False,name=None)]
    return {'columns':list(df.columns),'data':rows}
cov_small=C[['Sample_ID','PSA_Spec_ID','Category','Language','common_interval_start','common_interval_end','all_six_exact_date_rows','prem9_usable_n','prem10_usable_n','d_prem9_usable_n','d_prem10_usable_n','vol30_10_usable_n','Card_Title']].copy()
for c in ['common_interval_start','common_interval_end']:cov_small[c]=pd.to_datetime(cov_small[c])
periods=C[['Sample_ID','PSA_Spec_ID']+[c for c in C if c.endswith('_start') or c.endswith('_end')]].copy()
for c in periods.columns[2:]:periods[c]=pd.to_datetime(periods[c])
pack={'관측기간':records(cov),'기술통계':records(desc),'주회귀':records(R[R.variant=='main'].drop(columns=['significant_5pct_unadjusted','significant_5pct_holm_main'])),'강건성':records(rob[['variant','model','term','coefficient','cluster_se','p_value','ci95_low','ci95_high','n','cards']]),'카드별관측수':records(cov_small),'카드별기간':records(periods)}
(ROOT/'work/empirical_workbook_data.json').write_text(json.dumps(pack,ensure_ascii=False))
shutil.copy2(ROOT/'work/prepare_empirical.py',OUT/'reproducibility/prepare_empirical.py')
shutil.copy2(ROOT/'work/run_empirical_models.py',OUT/'reproducibility/run_empirical_models.py')
shutil.copy2(ROOT/'work/verify_empirical.py',OUT/'reproducibility/verify_empirical.py')
shutil.copy2(ROOT/'work/build_empirical_report.py',OUT/'reproducibility/build_empirical_report.py')
print(desc[desc['sample']=='All'].to_string(index=False))
print(matched_vol.to_string(index=False))
print('Report saved:',len(text),'characters')
