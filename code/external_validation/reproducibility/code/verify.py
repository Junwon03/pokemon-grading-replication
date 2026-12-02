from pathlib import Path
import sys,json,hashlib
import numpy as np
import pandas as pd
from prepare import O,S,CH,save,dump,snapshot,sha

def independent_FE_beta(z,y,x,trend=False):
 e=pd.factorize(z.Sample_ID,sort=True)[0];t=pd.factorize(z.date,sort=True)[0];E=e.max()+1;T=t.max()+1
 A=np.column_stack([z[x].to_numpy(float),np.eye(E)[e],np.eye(T)[t][:,1:]])
 if trend:A=np.column_stack([A,np.eye(E)[e][:,1:]*(z.date-pd.Timestamp('2026-04-01')).dt.days.to_numpy()[:,None]/365.25])
 scale=np.std(A,axis=0);scale[scale<1e-12]=1
 coef=np.linalg.lstsq(A/scale,z[y].to_numpy(float),rcond=1e-11)[0]/scale
 return coef[0]

if __name__=='__main__':
 p=pd.read_csv(O/'Matched_Price_POP_Panel.csv',parse_dates=['date','recorded_utc','observation_date','pd_time'],low_memory=False,dtype={'Sample_ID':str,'PSA_Spec_ID':str})
 m=pd.read_csv(O/'Matched_Cards.csv',dtype=str);x=pd.read_csv(CH,dtype={'psa_spec_id':str});comp=pd.read_csv(O/'POP_Source_Comparison.csv',parse_dates=['recorded_utc','pd_time'],low_memory=False,dtype={'psa_spec_id':str,'PSA_Spec_ID':str})
 assert p.recorded_utc.lt(p.date).all() and p.date.eq(p.observation_date+pd.Timedelta(days=1)).all()
 assert not p.duplicated(['Sample_ID','date']).any()
 assert comp.loc[comp.pd_time.notna(),'pd_time'].le(comp.loc[comp.pd_time.notna(),'recorded_utc']).all()
 # Exact original price equality at every used price cell, independently of transformations.
 price=pd.read_csv(S/'02_combined/price_history.csv',dtype={'Sample_ID':str},parse_dates=['date_utc']);price['date']=pd.to_datetime(price.date_utc,utc=True).dt.tz_localize(None)
 q=p.melt(id_vars=['Sample_ID','date'],value_vars=['raw_price','psa_9_price','psa_10_price'],var_name='series',value_name='panel_price').dropna()
 q=q.merge(price[['Sample_ID','date','series','value']],on=['Sample_ID','date','series'],how='left',validate='one_to_one')
 assert q.value.notna().all() and np.allclose(q.panel_price,q.value,rtol=1e-12,atol=1e-10)
 # Original CH counts at the exact selected raw rows.
 co=comp.merge(x[['psa_spec_id','recorded_at_utc','psa_total','psa_9','psa_10']],on=['psa_spec_id','recorded_at_utc'],validate='one_to_one')
 assert co.ch_total_reported.eq(co.psa_total).all() and co.ch_9.eq(co.psa_9).all() and co.ch_10.eq(co.psa_10).all()
 results=pd.read_csv(O/'tables/paired_source_regressions.csv');keys=pd.read_csv(O/'tables/model_sample_keys.csv',parse_dates=['date'])
 assert results.groupby(['variant','model'])[['sample_sha256','n','cards','dates']].nunique().eq(1).all().all()
 # Independent explicit-dummy OLS validates substantive coefficients on the actual complete samples.
 independent=[]
 for variant,model,source,y in [('daily','L10','CH_numeric18','prem10'),('card_trends','L9','PD_numeric18','prem9')]:
  ss=keys[(keys.variant==variant)&(keys.model==model)][['Sample_ID','date']].merge(p,on=['Sample_ID','date'],validate='one_to_one').sort_values(['Sample_ID','date']);xx='log_'+source
  b=independent_FE_beta(ss,y,[xx],trend=variant=='card_trends');orig=results[(results.variant==variant)&(results.model==model)&(results.source==source)].iloc[0].coefficient
  err=abs(b-orig);assert err<1e-6,(variant,model,err);independent.append(dict(variant=variant,model=model,source=source,explicit_dummy_beta=b,stored_beta=orig,absolute_error=err,n=len(ss)))
 dump(independent,'independent_OLS_validation.json')
 # Recompute CIs, cluster p values and Holm independently using existing coefficients, not refitting.
 sys.path.insert(0,str(Path(__file__).parents[1]/'analysis_deps'))
 from scipy.stats import t
 pv=2*t.sf(abs(results.coefficient/results.cluster_se),results.df_cluster)
 assert np.allclose(pv,results.p_value,rtol=1e-10,atol=1e-14)
 order=np.argsort(pv);adjusted=np.empty(len(pv));adjusted[order]=np.minimum(1,np.maximum.accumulate((len(pv)-np.arange(len(pv)))*pv[order]))
 assert np.allclose(adjusted,results.p_holm,rtol=1e-10,atol=1e-14)
 before=pd.read_csv(O/'reproducibility/input_hashes_before.csv');after=snapshot('input_hashes_after.csv');z=before.merge(after,on='path',how='outer',suffixes=('_before','_after'),indicator=True)
 changed=z[(z['_merge']!='both')|z.sha256_before.ne(z.sha256_after)];save(changed,'input_changes.csv','reproducibility');assert changed.empty
 dump(dict(matched_cards=len(m),original_price_cells_verified=len(q),original_external_rows_verified=len(co),same_sample_hash_each_source=True,explicit_dummy_checks=independent,cluster_p_and_Holm_checked=True,input_files_unchanged=len(before),input_files_changed=len(changed),no_cost_regressions_run=True),'VALIDATION.json')
 print('Independent validation passed',len(q),'price cells;',len(before),'inputs unchanged',flush=True)
