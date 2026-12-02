from common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
frozen()
progress=json.loads((OUT/'reproducibility/model_progress.json').read_text());assert progress['complete']
r=read(OUT/'tables/regression_focal_coefficients.csv',dtype={'grade':str})
ms=read(OUT/'tables/model_samples_and_status.csv',dtype={'grade':str})
summary=read(OUT/'tables/coverage_service_summary.csv',dtype={'grade':str})
groups=read(OUT/'tables/coverage_group_comparison.csv',dtype={'grade':str})
monthly=read(OUT/'tables/coverage_by_month.csv',dtype={'grade':str})
prem=read(OUT/'tables/dollar_premium_unique_card_months.csv',dtype={'grade':str})
spells=read(OUT/'tables/undercoverage_spell_summary.csv',dtype={'grade':str})
identity=read(OUT/'tables/margin_premium_identity_checks.csv')
inc=read(OUT/'tables/cost_incremental_fit.csv',dtype={'grade':str})
primary=r[r.holm_family.eq('primary')].copy()
def evidence(z):
 rows=[]
 for k,g in z.groupby(['outcome','model','term'],dropna=False):
  expect=-1 if k[0]=='total_growth' and k[2]=='under_fee' else 1 if k[0]=='total_growth' and k[2]=='CCR' else 1 if k[0]=='return' and k[2]=='under_fee' else -1 if k[0]=='return' and k[2]=='CCR' else None
  rows.append(dict(outcome=k[0],model=k[1],term=k[2],models=len(g),raw_p_lt05=int(g.p_value.lt(.05).sum()),holm_lt05=int(g.p_holm.lt(.05).sum()),expected_direction=expect,positive=int(g.coefficient.gt(0).sum()),negative=int(g.coefficient.lt(0).sum()),supporting_holm=int((g.p_holm.lt(.05)&g.coefficient.mul(expect or 0).gt(0)).sum()),opposite_holm=int((g.p_holm.lt(.05)&g.coefficient.mul(expect or 0).lt(0)).sum()),min_n=int(g.n.min()),max_n=int(g.n.max()),min_cards=int(g.cards.min()),max_cards=int(g.cards.max()),min_months=int(g.months.min()),max_months=int(g.months.max())))
 return rows
ev=evidence(primary);save(pd.DataFrame(ev),'primary_evidence_counts.csv')
rob=[]
for variant,g in r[r.holm_family.eq('robustness')].groupby('variant',observed=True):
 for x in evidence(g):rob.append(dict(variant=variant)|x)
save(pd.DataFrame(rob),'robustness_evidence_counts.csv')

# Preserve zero-coverage services in the main comparison workbook.
reg=read(OUT/'PSA_Service_Cost_Panel.csv')[['service_offer_id','service','offer_name','offer_type']].drop_duplicates()
spells=spells.merge(reg[['service_offer_id','offer_name','offer_type']],on='service_offer_id',validate='many_to_one')
grids=[]
for rec in reg[reg.offer_type.eq('standard')].to_dict('records'):
 for mode in ['Strict','Sensitivity']:
  for grade in ['9','10']:
   for weight in ['observation','card_equal']:grids.append(rec|dict(benchmark=mode,grade=grade,weight=weight))
standard=pd.DataFrame(grids).merge(summary,on=['service_offer_id','service','offer_name','offer_type','benchmark','grade','weight'],how='left',validate='one_to_one')
standard['n_card_months']=standard.n_card_months.fillna(0).astype(int);standard['cards']=standard.cards.fillna(0).astype(int)
standard['comparison_status']=np.where(standard.n_card_months.gt(0),'conditional_comparison_not_actual_cost','no_usable_interval_or_no_eligible_price_pairs')
save(standard,'all_standard_service_comparison.csv')

order=['Bulk','TCG Bulk','Value Bulk','Value','Value Plus','Value Max','Economy','Standard','Regular','Priority','Express','Super Express','Walk-Through','Premier','Premium 1','Premium 2','Premium 3','Premium 5','Premium 10']
fig,axs=plt.subplots(1,2,figsize=(15,9),sharey=True)
for ax,mode in zip(axs,['Strict','Sensitivity']):
 for j,grade in enumerate(['9','10']):
  z=standard[(standard.benchmark==mode)&(standard.grade==grade)&standard.weight.eq('observation')].set_index('service').reindex(order)
  y=np.arange(len(order))+(j-.5)*.34;v=100*z.fraction_CCR_le1.to_numpy(float)
  ax.barh(y,np.nan_to_num(v,nan=0),height=.3,color=['#287A93','#C87D32'][j],label='PSA '+grade)
  for a,b,n in zip(y,v,z.n_card_months):
   if np.isnan(b):ax.text(1,a,'n/a',va='center',fontsize=7,color='#777')
 ax.set_title(mode);ax.set_xlim(0,103);ax.set_xlabel('Observed CCR <= 1 (%)');ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
axs[0].set_yticks(np.arange(len(order)),order);axs[0].invert_yaxis();axs[1].legend(loc='lower right')
fig.suptitle('Official fee coverage: conditional card-month comparisons',fontsize=14)
fig.text(.5,.015,'Different periods and value-cap samples; not realized grading costs. Missing intervals are n/a.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.035,1,.96));fig.savefig(OUT/'figures/coverage_by_service.png',dpi=180);plt.close(fig)

state=primary[primary.model.eq('AdjustedState')]
services=sorted(state.service.unique())
fig,axs=plt.subplots(2,2,figsize=(16,max(8,len(services)*1.3)),sharey=True)
for i,grade in enumerate(['9','10']):
 for j,outcome in enumerate(['return','total_growth']):
  ax=axs[i,j]
  for h,color,offset in [(1,'#287A93',-.22),(3,'#C87D32',0),(6,'#69579E',.22)]:
   z=state[(state.grade==grade)&(state.outcome==outcome)&state.horizon_months.eq(h)].set_index('service').reindex(services)
   yy=np.arange(len(services))+offset;good=z.coefficient.notna()&z.ci95_low.notna()&z.ci95_high.notna()
   ax.errorbar(z.loc[good,'coefficient'],yy[good],xerr=np.vstack([z.loc[good,'coefficient']-z.loc[good,'ci95_low'],z.loc[good,'ci95_high']-z.loc[good,'coefficient']]),fmt='o',markersize=3,capsize=2,color=color,label=str(h)+' months')
   for k,(b,pv) in enumerate(zip(z.coefficient,z.p_holm)):
    if pd.notna(pv) and pv<.05:ax.text(b,yy[k],' *',color=color,fontsize=10)
  ax.axvline(0,color='#555',lw=.8);ax.set_title('PSA '+grade+' | '+('Forward log return' if outcome=='return' else 'Forward Total POP growth'));ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
  ax.set_yticks(np.arange(len(services)),services);ax.set_xlabel('Coefficient on CCR <= 1 (95% CI)')
axs[0,0].invert_yaxis();axs[0,1].legend(loc='best')
fig.suptitle('Strict, card + month FE, past price/POP controls',fontsize=14)
fig.text(.5,.01,'* Holm p < .05 across the primary family. Return: log percentage points; growth: percentage points.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.03,1,.96));fig.savefig(OUT/'figures/primary_state_results.png',dpi=180);plt.close(fig)

def pack(df,columns):
 # Native JSON float serialization preserves tiny p-values and numerical
 # identity errors; pandas' decimal-limited to_json can round them to zero.
 z=df.reindex(columns=columns).astype(object)
 return dict(columns=columns,data=z.where(pd.notna(z),None).to_numpy().tolist())
covcols=['benchmark','service','grade','weight','n_card_months','cards','fraction_CCR_le1','CCR_median','Margin_median','dollar_premium_median','first_date','last_date','comparison_status']
groupcols=['benchmark','service','offer_name','grade','group','weight','n_card_months','cards','fraction_CCR_le1','CCR_median','Margin_median']
focalcols=['service','grade','horizon_months','outcome','model','term','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','months','benchmark','variant','date_first','date_last','cluster_se','r2_within','holm_family','negative_cluster_variance','model_id']
costbook={
 '서비스요약':pack(standard.sort_values(['benchmark','service','grade','weight']),covcols),
 '등급프리미엄':pack(prem,['grade','group','weight','n_card_months','cards','dollar_premium_mean','dollar_premium_median','dollar_premium_p25','dollar_premium_p75','fraction_negative','first_date','last_date']),
 '집단비교':pack(groups[groups.offer_type.eq('standard')],groupcols),
 '월별충당':pack(monthly[monthly.offer_type.eq('standard')],['benchmark','service','grade','month','n_card_months','cards','fraction_CCR_le1','CCR_median','Margin_median']),
 '요금수준별':pack(read(OUT/'tables/coverage_by_fee_level.csv',dtype={'grade':str}),['benchmark','service','offer_name','grade','official_fee_usd','n_card_months','cards','fraction_CCR_le1','CCR_median','Margin_median','first_date','last_date']),
 '연속관측':pack(spells,['benchmark','service','offer_name','offer_type','grade','spells','cards','median_observed_months','max_observed_months','left_censored_fraction','right_censored_fraction']),
 '할인요약':pack(summary[summary.offer_type.ne('standard')],['benchmark','offer_name','grade','weight','n_card_months','cards','fraction_CCR_le1','CCR_median','Margin_median','first_date','last_date']),
}
regbook={
 '주결과':pack(primary.sort_values(['outcome','model','service','grade','horizon_months']),focalcols),
 '보조모형':pack(r[r.holm_family.isin(['secondary','identity_replication_not_independent_test'])],focalcols),
 '강건성':pack(r[r.holm_family.eq('robustness')],focalcols),
 '추정표본':pack(ms,['model_id','benchmark','service','grade','horizon_months','outcome','model','variant','n','cards','months','status','reason','date_first','date_last','dropped_controls']),
 '추가설명력':pack(inc,['benchmark','service_offer_id','grade','outcome','horizon_months','n','cards','months','dollar_r2_within','joint_r2_within','additional_within_r2','interpretation']),
 '항등식검증':pack(identity,['dollar_model_id','margin_model_id','n','fitted_standardized_max_abs_error','r2_abs_error','fee_month_FE_identity']),
}
dump('workbook_data.json',dict(cost=costbook,regression=regbook,model_summary=progress))
dump('results_summary.json',dict(primary_evidence=ev,primary_models=len(primary),models=progress,margin_identity_models=len(identity),margin_identity_max_fitted_error=float(identity.fitted_standardized_max_abs_error.max()),margin_identity_max_r2_error=float(identity.r2_abs_error.max()),incremental_models=len(inc),incremental_r2_median=float(inc.additional_within_r2.median()),incremental_r2_max=float(inc.additional_within_r2.max()),standard_comparison_rows=len(standard),primary_services=services,primary_n_range=[int(primary.n.min()),int(primary.n.max())],primary_cards_range=[int(primary.cards.min()),int(primary.cards.max())],primary_months_range=[int(primary.months.min()),int(primary.months.max())]))
print('Figures and workbook tables prepared',flush=True)
