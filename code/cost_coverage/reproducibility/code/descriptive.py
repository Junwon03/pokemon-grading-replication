from common import *
frozen()
d=read(OUT/'Price_Cost_Coverage.csv',dtype={'Sample_ID':str,'PSA_Spec_ID':str,'grade':str},parse_dates=['date'])
d=d[d.anchor.eq('month_end')].copy()
eligible=d[d.analysis_eligible].copy()
keys=['benchmark','service_offer_id','service','offer_name','offer_type','grade']
def quant(x,w,q):
 x=np.asarray(x,float);w=np.asarray(w,float);good=np.isfinite(x)&np.isfinite(w)&(w>0);x=x[good];w=w[good]
 if not len(x):return np.nan
 if np.ptp(w)<1e-14:return float(np.quantile(x,q))
 k=np.argsort(x);x=x[k];w=w[k];p=(np.cumsum(w)-.5*w)/w.sum();return float(np.interp(q,p,x))
def summarize(g,weight):
 n=len(g);cards=g.Sample_ID.nunique()
 weights=np.ones(n) if weight=='observation' else 1/g.groupby('Sample_ID').Sample_ID.transform('size').to_numpy()
 o=dict(n_card_months=n,cards=cards,first_date=g.date.min() if n else None,last_date=g.date.max() if n else None,weight=weight)
 for var in ['dollar_premium','CCR','Margin']:
  if n:
   x=g[var].to_numpy(float);good=np.isfinite(x)
   o[var+'_mean']=float(np.average(x[good],weights=weights[good])) if good.any() else np.nan
   for q,name in [(.05,'p05'),(.25,'p25'),(.5,'median'),(.75,'p75'),(.95,'p95')]:o[var+'_'+name]=quant(x,weights,q)
  else:
   for name in ['mean','p05','p25','median','p75','p95']:o[var+'_'+name]=np.nan
 o['fraction_CCR_le1']=float(np.average(g.under_fee,weights=weights)) if n else np.nan
 o['fraction_CCR_lt1']=float(np.average(g.Margin.lt(-1e-8),weights=weights)) if n else np.nan
 o['fraction_CCR_eq1']=float(np.average(g.at_fee,weights=weights)) if n else np.nan
 o['fraction_negative_premium']=float(np.average(g.dollar_premium.lt(0),weights=weights)) if n else np.nan
 return o

summary=[];groups=[];statuses=[];time=[];regimes=[]
for k,g0 in d.groupby(keys,observed=True,dropna=False):
 key=dict(zip(keys,k));g=g0[g0.analysis_eligible]
 for weight in ['observation','card_equal']:summary.append(key|summarize(g,weight))
 for status,z in g0.groupby('eligibility_status',observed=True):
  statuses.append(key|dict(eligibility_status=status,n_card_months=len(z),cards=z.Sample_ID.nunique(),nonmissing_CCR=int(z.CCR.notna().sum()),basic_analysis_eligible=int(z.analysis_eligible.sum())))
 if not len(g):continue
 for label,z in [('All',g),('General',g[g.Category.eq('General')]),('Promo',g[g.Category.eq('Promo')]),('EN',g[g.Language.eq('EN')]),('JP',g[g.Language.eq('JP')])]:
  for weight in ['observation','card_equal']:groups.append(key|dict(group=label)|summarize(z,weight))
 for month,z in g.groupby('month',observed=True):
  time.append(key|dict(month=month)|summarize(z,'observation'))
 for fee,z in g.groupby('official_fee_usd',observed=True):
  regimes.append(key|dict(official_fee_usd=fee)|summarize(z,'observation'))
save(pd.DataFrame(summary),'coverage_service_summary.csv')
save(pd.DataFrame(groups),'coverage_group_comparison.csv')
save(pd.DataFrame(statuses),'eligibility_status_counts.csv')
save(pd.DataFrame(time),'coverage_by_month.csv')
save(pd.DataFrame(regimes),'coverage_by_fee_level.csv')

# Global dollar premium distribution: no service replication and no fee-cap selection.
m=read(OUT/'data/monthly_actual_price_pop.csv',dtype={'Sample_ID':str,'PSA_Spec_ID':str},parse_dates=['date'])
m=m[m.anchor.eq('month_end')]
prem=[]
for grade in ['9','10']:
 z=m[m.raw_price.gt(0)&m['psa_'+grade+'_price'].gt(0)].copy();z['dollar_premium']=z['psa_'+grade+'_price']-z.raw_price
 for group,g in [('All',z),('General',z[z.Category.eq('General')]),('Promo',z[z.Category.eq('Promo')]),('EN',z[z.Language.eq('EN')]),('JP',z[z.Language.eq('JP')])]:
  for weight in ['observation','card_equal']:
   w=np.ones(len(g)) if weight=='observation' else 1/g.groupby('Sample_ID').Sample_ID.transform('size').to_numpy()
   r=dict(grade=grade,group=group,weight=weight,n_card_months=len(g),cards=g.Sample_ID.nunique(),first_date=g.date.min(),last_date=g.date.max(),dollar_premium_mean=np.average(g.dollar_premium,weights=w),fraction_negative=np.average(g.dollar_premium.lt(0),weights=w))
   for q,name in [(.05,'p05'),(.25,'p25'),(.5,'median'),(.75,'p75'),(.95,'p95')]:r['dollar_premium_'+name]=quant(g.dollar_premium,w,q)
   prem.append(r)
save(pd.DataFrame(prem),'dollar_premium_unique_card_months.csv')

# Consecutive observed monthly states, not daily duration imputation.
spells=[]
for key,g in d.groupby(['benchmark','service_offer_id','service','grade','Sample_ID'],observed=True):
 g=g.sort_values('month_id').reset_index(drop=True);on=(g.analysis_eligible&g.under_fee.eq(1)).to_numpy();ids=g.month_id.to_numpy();i=0
 while i<len(g):
  if not on[i]:i+=1;continue
  j=i
  while j+1<len(g) and on[j+1] and ids[j+1]==ids[j]+1:j+=1
  left=i==0 or ids[i-1]!=ids[i]-1 or not bool(g.analysis_eligible.iloc[i-1])
  right=j+1==len(g) or ids[j+1]!=ids[j]+1 or not bool(g.analysis_eligible.iloc[j+1])
  r=dict(zip(['benchmark','service_offer_id','service','grade','Sample_ID'],key));r.update(PSA_Spec_ID=str(g.PSA_Spec_ID.iloc[i]),first_under_observation=g.date.iloc[i],last_under_observation=g.date.iloc[j],consecutive_under_month_end_observations=j-i+1,days_between_first_and_last_anchors=(g.date.iloc[j]-g.date.iloc[i]).days,left_censored=left,right_censored=right,daily_continuity_verified=False)
  spells.append(r);i=j+1
sp=pd.DataFrame(spells);save(sp,'undercoverage_observed_spells.csv')
spstats=sp.groupby(['benchmark','service_offer_id','service','grade'],observed=True).agg(spells=('Sample_ID','size'),cards=('Sample_ID','nunique'),median_observed_months=('consecutive_under_month_end_observations','median'),max_observed_months=('consecutive_under_month_end_observations','max'),left_censored_fraction=('left_censored','mean'),right_censored_fraction=('right_censored','mean')).reset_index()
save(spstats,'undercoverage_spell_summary.csv')

common=d[d.analysis_eligible][['Sample_ID','grade','service_offer_id','month','benchmark','CCR','Margin','official_fee_usd']]
a=common[common.benchmark.eq('Strict')].drop(columns='benchmark');b=common[common.benchmark.eq('Sensitivity')].drop(columns='benchmark')
cmp=a.merge(b,on=['Sample_ID','grade','service_offer_id','month'],suffixes=('_strict','_sensitivity'),validate='one_to_one')
save(cmp,'strict_sensitivity_common_observations.csv')
dump('descriptive_audit.json',dict(month_end_cost_rows=len(d),eligible_month_end_rows=len(eligible),eligible_cards=eligible.Sample_ID.nunique(),service_summary_rows=len(summary),unique_price_premium_observations={g:len(m[m.raw_price.gt(0)&m['psa_'+g+'_price'].gt(0)]) for g in ['9','10']},strict_sensitivity_common_rows=len(cmp),strict_sensitivity_common_max_CCR_difference=float((cmp.CCR_strict-cmp.CCR_sensitivity).abs().max()) if len(cmp) else None,spells=len(sp),daily_duration_inferred=False))
print('Descriptives saved:',len(summary),'service rows;',len(sp),'observed spells',flush=True)
