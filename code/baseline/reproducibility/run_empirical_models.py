from pathlib import Path
import json, sys, warnings, time
import numpy as np
import pandas as pd
from scipy.stats import t as student_t
from linearmodels.panel import PanelOLS
from statsmodels.stats.multitest import multipletests

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir()); OUT=ROOT/'outputs/pokemon_empirical_2026-11-14'
d=pd.read_csv(OUT/'data/panel_exact_observed_utc_dates.csv',dtype={'Sample_ID':str,'PSA_Spec_ID':str,'Pair_ID':str},parse_dates=['date'])
meta=pd.read_csv(OUT/'reproducibility/card_manifest.csv',dtype=str)
results=[]; models=[]; participation=[]; diagnostics=[]
def fit(label,y,x,data=d,variant='main',cluster='card',weight=False,trim=False,interaction=False):
    start=time.time(); sub=data.dropna(subset=[y]+x).copy()
    if trim:
        keep=np.ones(len(sub),dtype=bool)
        for v in [y]+x:
            a,b=sub[v].quantile([.01,.99]);keep&=sub[v].between(a,b)
        sub=sub.loc[keep].copy()
    sub=sub.sort_values(['Sample_ID','date']).set_index(['Sample_ID','date'])
    X=sub[x].copy()
    if interaction:
        for v in x:X[v+'_x_Promo']=X[v]*sub.Category.eq('Promo')
    yy=sub[y]
    entity=sub.index.get_level_values(0); dates=sub.index.get_level_values(1)
    c1=pd.factorize(sub.Pair_ID if cluster=='pair' else entity)[0]
    c2=pd.factorize(dates)[0]
    clusters=pd.DataFrame({'cluster1':c1,'date':c2},index=sub.index)
    weights=None
    if weight:
        n=sub.groupby(level=0)[y].transform('count'); weights=1/n
    if interaction:
        other=pd.DataFrame({'category_date':pd.Categorical(sub.Category.astype(str)+'_'+dates.astype(str))},index=sub.index)
        mod=PanelOLS(yy,X,entity_effects=True,other_effects=other,weights=weights,drop_absorbed=True)
    else:mod=PanelOLS(yy,X,entity_effects=True,time_effects=True,weights=weights,drop_absorbed=True)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        res=mod.fit(cov_type='clustered',clusters=clusters,debiased=True,group_debias=True,low_memory=True)
        for w in caught:diagnostics.append({'model':label,'variant':variant,'warning':str(w.message)})
    df=min(len(np.unique(c1)),len(np.unique(c2)))-1
    # Conservative cluster-based inference replaces library residual-df inference.
    for term,b in res.params.items():
        variance=res.cov.loc[term,term]
        se=np.sqrt(variance) if variance>=0 else np.nan
        tv=b/se if se>0 else np.nan
        pv=2*student_t.sf(abs(tv),df) if np.isfinite(tv) else np.nan
        q=student_t.ppf(.975,df)
        results.append({'model':label,'variant':variant,'outcome':y,'term':term,'coefficient':b,'cluster_se':se,'t_stat':tv,'df_cluster':df,'p_value':pv,'ci95_low':b-q*se,'ci95_high':b+q*se,'n':res.nobs,'cards':entity.nunique(),'dates':dates.nunique(),'cluster1_groups':len(np.unique(c1)),'cluster1_type':cluster,'date_first':dates.min().date().isoformat(),'date_last':dates.max().date().isoformat()})
    # Explicit FE-residual R2, distinct from library within R2 which removes entity only.
    sse=float((res.wresids**2).sum())
    tmp=pd.DataFrame({'y':yy})
    base=PanelOLS(yy,pd.DataFrame({'constant':1.0},index=yy.index),entity_effects=True,time_effects=not interaction,other_effects=other if interaction else None,weights=weights)
    br=base.fit(cov_type='unadjusted',low_memory=True)
    sst=float((br.wresids**2).sum())
    models.append({'model':label,'variant':variant,'outcome':y,'n':res.nobs,'cards':entity.nunique(),'dates':dates.nunique(),'within_entity_r2':res.rsquared_within,'partial_r2_after_all_FE':1-sse/sst if sst else np.nan,'card_FE':True,'date_FE':'category_by_date' if interaction else 'date','cluster1_type':cluster,'equal_card_weight':weight,'trim_1_99':trim,'date_first':str(dates.min().date()),'date_last':str(dates.max().date()),'seconds':time.time()-start})
    ns=pd.Series(entity).value_counts()
    for sid in meta.Sample_ID:participation.append({'model':label,'variant':variant,'Sample_ID':sid,'n':int(ns.get(sid,0)),'included':int(ns.get(sid,0))>0})
    print(f'{variant} {label}: n={res.nobs}, cards={entity.nunique()}, beta={res.params.iloc[0]:.5g}, {time.time()-start:.1f}s',flush=True)
    return res,sub

specs=[]
for k in ['9','10','10_9']:
    specs.append(('L'+k,'prem'+k,['log_total_pop']))
for k in ['9','10','10_9']:
    specs.append(('D'+k,'d_prem'+k,['g1_total_pop']))
for k in ['raw','9','10']:
    specs.append(('V'+k,'vol30_'+k,['log_total_pop','prem9','prem10']))
for label,y,x in specs:fit(label,y,x)
# Save the main family immediately for resumability.
pd.DataFrame(results).to_csv(OUT/'tables/regression_coefficients_checkpoint.csv',index=False)
for variant,dat,opts in [
    ('General',d[d.Category=='General'],{}),
    ('Promo',d[d.Category=='Promo'],{}),
    ('equal_card_weight',d,{'weight':True}),
    ('trim_1_99',d,{'trim':True}),
    ('General_pair_cluster',d[d.Category=='General'],{'cluster':'pair'}),
    ('Promo_interaction',d,{'interaction':True})]:
    for label,y,x in specs:fit(label,y,x,data=dat,variant=variant,**opts)
for k in ['9','10']:
    fit('GradeD'+k,'d_prem'+k,['g1_psa_'+k+'_pop','g1_total_pop'],variant='grade_specific')
fit('GradeD10_9','d_prem10_9',['g1_psa_10_pop','g1_psa_9_pop'],variant='grade_specific')
for k in ['raw','9','10']:
    fit('Abs'+k,'absret_'+k,['log_total_pop','prem9','prem10'],variant='absolute_return')
for k in ['9','10','10_9']:
    fit('D'+k,'d_prem'+k,['g1_total_pop'],data=d[d['d_prem'+k].ne(0)],variant='premium_change_days')
R=pd.DataFrame(results)
mask=R.variant.eq('main')
assert mask.sum()==15 and R.loc[mask,'p_value'].notna().all()
R['p_holm_main']=np.nan;R.loc[mask,'p_holm_main']=multipletests(R.loc[mask,'p_value'],method='holm')[1]
R['significant_5pct_unadjusted']=R.p_value.lt(.05)
R['significant_5pct_holm_main']=np.where(mask,R.p_holm_main.lt(.05),None)
R.to_csv(OUT/'tables/regression_coefficients.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(models).to_csv(OUT/'tables/model_fit_and_sample.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(participation).merge(meta[['Sample_ID','PSA_Spec_ID','Category','Card_Title']],on='Sample_ID').to_csv(OUT/'tables/model_card_participation.csv',index=False,encoding='utf-8-sig')
(OUT/'reproducibility/model_warnings.json').write_text(json.dumps(diagnostics,ensure_ascii=False,indent=2))
print(R[R.variant.eq('main')].to_string(index=False),flush=True)
