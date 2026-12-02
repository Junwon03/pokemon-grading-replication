from pathlib import Path
import json, time, warnings, gc
import numpy as np
import pandas as pd
from scipy.stats import t as student_t
from linearmodels.panel import PanelOLS
from statsmodels.stats.multitest import multipletests

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir())
OUT=ROOT/'outputs/pokemon_robustness_2026-11-14'; BASE=ROOT/'outputs/pokemon_empirical_2026-11-14'
meta=pd.read_csv(OUT/'reproducibility/card_manifest.csv',dtype=str)
def read(name):return pd.read_csv(OUT/'data'/name,parse_dates=['date'],dtype={'Sample_ID':str,'PSA_Spec_ID':str},low_memory=False)
event=read('event_panel_with_update_metrics.csv')
R=[];M=[];N=[];parts=[];warn=[];fitted={};reproduction=[];identity=[]

def fit(model,y,x,data,variant,trend=False,reference=None,keep_result=False):
    start=time.time()
    ss=data.dropna(subset=[y]+x).sort_values(['Sample_ID','date']).set_index(['Sample_ID','date'])
    ent=ss.index.get_level_values(0);dt=ss.index.get_level_values(1)
    assert len(ss)>0 and ent.nunique()>1
    X=ss[x].copy();ref=None
    if trend:
        names=sorted(ent.unique());ref=reference or names[0]
        assert ref in names
        t=(dt-pd.Timestamp('2022-03-09')).days.to_numpy(dtype=float)/365.25
        dummies=pd.get_dummies(ent,dtype=float).drop(columns=ref)
        tr=pd.DataFrame(dummies.to_numpy()*t[:,None],index=ss.index,columns=['trend_'+c for c in dummies.columns])
        X=pd.concat([X,tr],axis=1)
    clusters=pd.DataFrame({'card':pd.factorize(ent)[0],'date':pd.factorize(dt)[0]},index=ss.index)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        mod=PanelOLS(ss[y],X,entity_effects=True,time_effects=True,drop_absorbed=True)
        res=mod.fit(cov_type='clustered',clusters=clusters,group_debias=True,debiased=True,low_memory=True)
        for w in caught:warn.append({'model':model,'variant':variant,'message':str(w.message)})
    df=min(ent.nunique(),dt.nunique())-1;q=student_t.ppf(.975,df)
    cov=res.cov
    for term,b in res.params.items():
        variance=cov.loc[term,term];se=np.sqrt(variance) if variance>=0 else np.nan
        stat=b/se if se>0 else np.nan
        pv=2*student_t.sf(abs(stat),df) if np.isfinite(stat) else np.nan
        rr={'variant':variant,'model':model,'outcome':y,'term':term,'coefficient':b,'cluster_se':se,'ci95_low':b-q*se,'ci95_high':b+q*se,'p_value':pv,'df_cluster':df,'n':res.nobs,'cards':ent.nunique(),'dates':dt.nunique(),'date_first':str(dt.min().date()),'date_last':str(dt.max().date()),'card_linear_trends':trend,'trend_reference_card':ref,'negative_cluster_variance':bool(variance<0)}
        (N if term.startswith('trend_') else R).append(rr)
    ns=pd.Series(ent).value_counts()
    for sid in meta.Sample_ID:parts.append({'variant':variant,'model':model,'Sample_ID':sid,'n':int(ns.get(sid,0))})
    M.append({'variant':variant,'model':model,'outcome':y,'n':res.nobs,'cards':ent.nunique(),'dates':dt.nunique(),'date_first':str(dt.min().date()),'date_last':str(dt.max().date()),'card_linear_trends':trend,'trend_terms':sum(c.startswith('trend_') for c in res.params.index),'trend_reference_card':ref,'df_resid':res.df_resid,'seconds':time.time()-start})
    row=[r for r in R if r['variant']==variant and r['model']==model][0]
    print(f'{variant} {model}: b={row["coefficient"]:.6f}, p={row["p_value"]:.5g}, N={res.nobs}, cards={ent.nunique()}, seconds={time.time()-start:.1f}',flush=True)
    if keep_result:fitted[(variant,model)]=(res,ss)
    return res,ss

specs=[]
for k in ['9','10','10_9']:specs.append(('L'+k,'prem'+k,['log_total_pop']))
for k in ['9','10','10_9']:specs.append(('D'+k,'d_prem'+k,['g1_total_pop']))
for k in ['raw','9','10']:specs.append(('V'+k,'vol30_'+k,['log_total_pop','prem9','prem10']))
old=pd.read_csv(BASE/'tables/regression_coefficients.csv').query("variant == 'main'")
for model,y,x in specs:
    res,ss=fit(model,y,x,event,'event_baseline')
    for term in x:
        orig=old[(old.model==model)&(old.term==term)].iloc[0]
        new=[r for r in R if r['variant']=='event_baseline' and r['model']==model and r['term']==term][0]
        err=abs(new['coefficient']-orig.coefficient);seerr=abs(new['cluster_se']-orig.cluster_se)
        assert err<1e-10 and seerr<1e-10,(model,term,err,seerr)
        reproduction.append({'model':model,'term':term,'coefficient_abs_error':err,'se_abs_error':seerr,'original_p_holm':orig.p_holm_main})
common=event.dropna(subset=['log_raw_price','log_psa_9_price','log_psa_10_price','log_total_pop'])
decomp=[('PriceRaw','log_raw_price'),('Price9','log_psa_9_price'),('Price10','log_psa_10_price'),('CommonL9','prem9'),('CommonL10','prem10')]
for name,y in decomp:fit(name,y,['log_total_pop'],common,'price_decomposition')
for k in ['9','10']:fit('L'+k,'prem'+k,['log_total_pop'],event,'card_trends',trend=True)
fit('V10','vol30_10',['log_total_pop','prem9','prem10'],event,'card_trends',trend=True)
for name,y in decomp:fit(name,y,['log_total_pop'],common,'price_decomposition_trends',trend=True)
for variant in ['price_decomposition','price_decomposition_trends']:
    values={r['model']:r['coefficient'] for r in R if r['variant']==variant and r['term']=='log_total_pop'}
    for k in ['9','10']:
        err=abs(values['CommonL'+k]-(values['Price'+k]-values['PriceRaw']))
        assert err<1e-8,(variant,k,err)
        identity.append({'variant':variant,'grade':k,'premium_beta':values['CommonL'+k],'graded_minus_raw_beta':values['Price'+k]-values['PriceRaw'],'absolute_error':err})

for k in ['raw','9','10']:
    upd=event[event['updated_'+k].fillna(False).astype(bool)]
    fit('V'+k,'vol30_'+k,['log_total_pop','prem9','prem10'],upd,'price_updated_dates')
    fit('V'+k,'update_vol5_'+k,['log_total_pop','prem9','prem10'],upd,'update_conditional_min5')
    fit('V'+k,'update_vol10_'+k,['log_total_pop','prem9','prem10'],upd,'update_conditional_min10')

week=read('weekly_sunday_actual_prices_restored_pop.csv')
for model,y,x in specs:
    if model.startswith('D'):
        y='d_week_prem'+model[1:];x=['g_week_total_pop']
    fit(model,y,x,week,'weekly_sunday')
for model,y,x in [('L9','prem9',['log_total_pop']),('L10','prem10',['log_total_pop']),('V10','vol30_10',['log_total_pop','prem9','prem10'])]:fit(model,y,x,week[week.pop_state_age_days.le(30)],'weekly_pop_event_within_30d')
wed=read('weekly_wednesday_actual_prices_restored_pop.csv')
for model,y,x in [('L9','prem9',['log_total_pop']),('L10','prem10',['log_total_pop']),('V10','vol30_10',['log_total_pop','prem9','prem10'])]:fit(model,y,x,wed,'weekly_wednesday')
bridge=read('event_dates_pop_asof_price_timestamp.csv')
for model,y,x in [('L9','prem9',['log_total_pop']),('L10','prem10',['log_total_pop']),('V10','vol30_10',['log_total_pop','prem9','prem10'])]:fit(model,y,x,bridge,'event_price_timestamp_pop')

r=pd.DataFrame(R);r['p_holm_additional_40']=np.nan;r['p_holm_original_15']=np.nan
mask=r.variant.ne('event_baseline')&r.term.isin(['log_total_pop','g_week_total_pop'])
assert mask.sum()==40 and r.loc[mask,'p_value'].notna().all(),(mask.sum(),r.loc[mask,'p_value'].isna().sum())
r.loc[mask,'p_holm_additional_40']=multipletests(r.loc[mask,'p_value'],method='holm')[1]
for v in reproduction:
    ix=r.variant.eq('event_baseline')&r.model.eq(v['model'])&r.term.eq(v['term']);r.loc[ix,'p_holm_original_15']=v['original_p_holm']
assert len(M)==49
for df,name in [(r,'regression_all_coefficients'),(pd.DataFrame(M),'model_samples'),(pd.DataFrame(N),'card_trend_nuisance_coefficients'),(pd.DataFrame(parts).merge(meta[['Sample_ID','PSA_Spec_ID','Category','Card_Title']],on='Sample_ID'),'model_card_participation'),(pd.DataFrame(reproduction),'baseline_reproduction'),(pd.DataFrame(identity),'price_decomposition_identity')]:df.to_csv(OUT/'tables'/(name+'.csv'),index=False,encoding='utf-8-sig')
(OUT/'reproducibility/model_warnings.json').write_text(json.dumps(warn,ensure_ascii=False,indent=2))
(OUT/'reproducibility/model_audit.json').write_text(json.dumps({'models':len(M),'reported_scientific_coefficients':len(r),'nuisance_trend_coefficients':len(N),'focal_holm_family':int(mask.sum()),'baseline_reproduction_max_beta_error':max(v['coefficient_abs_error'] for v in reproduction),'baseline_reproduction_max_se_error':max(v['se_abs_error'] for v in reproduction),'decomposition_max_identity_error':max(v['absolute_error'] for v in identity),'negative_focal_cluster_variances':int(r.negative_cluster_variance.sum()),'warnings':len(warn)},indent=2))
print(r[r.term.isin(['log_total_pop','g1_total_pop','g_week_total_pop'])].to_string(index=False),flush=True)
