import pandas as pd
import numpy as np
from prepare import O,C,save,dump

d=pd.read_csv(O/'Matched_Price_POP_Panel.csv',parse_dates=['date'])
sources={'PD_numeric18':('pd_total','pd_9','pd_10'),'CH_numeric18':('ch_total_regular','ch_9','ch_10'),'CH_reported_total':('ch_total_reported','ch_9','ch_10')}
popcols=list(dict.fromkeys(c for cs in sources.values() for c in cs))
p=d[d.date.dt.is_month_end][['Sample_ID','date','recorded_utc','pd_time']+popcols].copy()
for h in [1,3,6]:
 future=p[['Sample_ID','date']+popcols].copy();future['date']=future.date-pd.offsets.MonthEnd(h)
 future=future.rename(columns={c:f'f{h}_{c}' for c in popcols});p=p.merge(future,on=['Sample_ID','date'],how='left',validate='one_to_one')
for h in [1,3]:
 lag=p[['Sample_ID','date']+[cs[0] for cs in sources.values()]].copy();lag.date=lag.date+pd.offsets.MonthEnd(h);lag=lag.rename(columns={c:f'lag{h}_{c}' for c in lag if c not in ['Sample_ID','date']});p=p.merge(lag,on=['Sample_ID','date'],how='left',validate='one_to_one')
 for source,cs in sources.items():p[f'past{h}_growth_{source}']=100*(p[cs[0]]/p[f'lag{h}_{cs[0]}']-1)
save(p,'cost_monthly_external_pop.csv','data')
orig=pd.read_csv(C/'data/monthly_actual_price_pop.csv',parse_dates=['date']);orig=orig[orig.anchor.eq('month_end')]
oc=['Sample_ID','date','raw_price','psa_9_price','psa_10_price','past1_ret_raw','past3_ret_raw','past1_ret_9','past3_ret_9','past1_ret_10','past3_ret_10']+[f'f{h}_return_{g}' for h in [1,3,6] for g in [9,10]]
p=p.merge(orig[oc],on=['Sample_ID','date'],how='left',validate='one_to_one')
cov=pd.read_csv(C/'Price_Cost_Coverage.csv',dtype={'PSA_Spec_ID':str},parse_dates=['date'])
cov=cov[cov.anchor.eq('month_end')&cov.analysis_eligible.eq(True)]
keep=['Sample_ID','PSA_Spec_ID','date','grade','service_offer_id','service','offer_type','benchmark','raw_price','grade_price','official_fee_usd','CCR','Margin','under_fee','eligibility_status','max_value_usd','min_cards','membership','fee_source_id']
base=cov[keep].merge(p.drop(columns='raw_price'),on=['Sample_ID','date'],how='inner',validate='many_to_one')
original_prices=base.apply(lambda r:r['psa_9_price'] if r['grade']==9 else r['psa_10_price'],axis=1)
assert np.allclose(base.grade_price,original_prices,rtol=1e-12,atol=1e-10)
assert np.allclose(base.CCR,(base.grade_price-base.raw_price)/base.official_fee_usd,rtol=1e-12,atol=1e-10)
save(base,'Cost_CCR_Matched_POP_Panel.csv','data')
stats=[];status=[]
for (benchmark,offer,service,grade),g in base.groupby(['benchmark','service_offer_id','service','grade']):
 for h in [1,3,6]:
  for outcome in ['return','total_growth','delta_total','delta_psa9','delta_psa10']:
   needed=list(popcols)
   if outcome!='return':needed += [f'f{h}_{c}' for c in popcols]
   else:needed +=[f'f{h}_return_{grade}']
   z=g.dropna(subset=needed).copy()
   z=z[z[[cs[0] for cs in sources.values()]].gt(0).all(axis=1)]
   controls=['past1_ret_raw','past3_ret_raw',f'past1_ret_{grade}',f'past3_ret_{grade}']+[f'past{k}_growth_{source}' for k in [1,3] for source in sources]
   controlled=z.dropna(subset=controls)
   desc=dict(benchmark=benchmark,service_offer_id=offer,service=service,grade=grade,horizon_months=h,outcome=outcome,n=len(z),cards=z.Sample_ID.nunique(),months=z.date.nunique(),controlled_common_n=len(controlled),controlled_months=controlled.date.nunique(),status='not_estimated',reason='fewer_than_original_minimum_8_month_clusters',date_first=z.date.min(),date_last=z.date.max())
   assert desc['months']<8;status.append(desc)
   for source,cs in sources.items():
    if outcome=='return':z['outcome_value']=z[f'f{h}_return_{grade}']
    elif outcome=='total_growth':z['outcome_value']=100*(z[f'f{h}_{cs[0]}']/z[cs[0]]-1)
    else:
     c=cs[{'delta_total':0,'delta_psa9':1,'delta_psa10':2}[outcome]];z['outcome_value']=z[f'f{h}_{c}']-z[c]
    for state,zz in z.groupby('under_fee'):
     stats.append(desc|dict(source=source,state='under_fee' if state else 'above_fee',n=len(zz),cards=zz.Sample_ID.nunique(),months=zz.date.nunique(),outcome_mean=zz.outcome_value.mean(),outcome_median=zz.outcome_value.median(),CCR_mean=zz.CCR.mean(),CCR_median=zz.CCR.median()))
save(pd.DataFrame(stats),'cost_followup_descriptive.csv');save(pd.DataFrame(status),'cost_model_not_estimated.csv')
dump(dict(monthly_price_dates=sorted(p.date.dt.strftime('%Y-%m-%d').unique()),monthly_cards=p.Sample_ID.nunique(),monthly_rows=len(p),cost_comparison_rows=len(base),CCR_and_price_unchanged=True,estimated_cost_regressions=0,status_rows=len(status),max_month_clusters=max(r['months'] for r in status),max_controlled_month_clusters=max(r['controlled_months'] for r in status),six_month_followup_nonmissing=sum(r['n'] for r in status if r['horizon_months']==6)),'cost_audit.json')
print('Cost descriptive rows',len(stats),'No cost regressions: monthly clusters below eight',flush=True)
