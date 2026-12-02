from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.sandwich_covariance import cov_cluster_2groups
from linearmodels.panel import PanelOLS

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir())
OUT=ROOT/'outputs/pokemon_robustness_2026-11-14'
SRC=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
def read(name):return pd.read_csv(OUT/'data'/name,parse_dates=['date'],dtype={'Sample_ID':str,'PSA_Spec_ID':str},low_memory=False)
event=read('event_panel_with_update_metrics.csv')
ss=event.dropna(subset=['prem9','log_total_pop'])
ids=sorted(ss.Sample_ID.unique())[:6]
ss=ss[ss.Sample_ID.isin(ids)&ss.date.between('2025-01-01','2025-06-30')].sort_values(['Sample_ID','date']).set_index(['Sample_ID','date'])
ent=ss.index.get_level_values(0);dt=ss.index.get_level_values(1)
ec=pd.factorize(ent)[0];tc=pd.factorize(dt)[0]
t=(dt-dt.min()).days.to_numpy(dtype=float)/365.25
ed=pd.get_dummies(ent,dtype=float);td=pd.get_dummies(dt,dtype=float).iloc[:,1:]
tr=ed.iloc[:,1:].to_numpy()*t[:,None]
def slope_fit(ref):
    dum=ed.drop(columns=ref).to_numpy()*t[:,None]
    x=pd.DataFrame(np.column_stack([ss.log_total_pop,dum]),index=ss.index,columns=['log_total_pop']+['slope_'+s for s in ed.columns if s!=ref])
    c=pd.DataFrame({'card':ec,'date':tc},index=ss.index)
    return PanelOLS(ss.prem9,x,entity_effects=True,time_effects=True).fit(cov_type='clustered',clusters=c,group_debias=True,debiased=True,low_memory=True)
res=slope_fit(ed.columns[0]);alt=slope_fit(ed.columns[-1])
X=np.column_stack([ss.log_total_pop,ed.to_numpy(),td.to_numpy(),tr])
ols=sm.OLS(ss.prem9.to_numpy(),X).fit()
beta_err=float(abs(ols.params[0]-res.params['log_total_pop']))
independent_se=np.sqrt(cov_cluster_2groups(ols,ec,tc,use_correction=True)[0][0,0])
se_err=float(abs(independent_se-res.std_errors['log_total_pop']))
reference_err=float(abs(res.params['log_total_pop']-alt.params['log_total_pop']))
assert beta_err<1e-7 and reference_err<1e-7
assert np.isclose(independent_se,res.std_errors['log_total_pop'],atol=1e-7,rtol=1e-6)
print('Trend dummy/normalization/cluster covariance crosscheck',beta_err,reference_err,se_err,flush=True)

gr=pd.read_csv(SRC/'02_combined/pop_all_grades_for_total.csv')
gr['timestamp']=pd.to_datetime(gr.date_utc,utc=True)
price=pd.read_csv(SRC/'02_combined/price_history.csv')
price['price_utc']=pd.to_datetime(price.date_utc,utc=True)
checks=[]
for name in ['weekly_sunday_actual_prices_restored_pop.csv','weekly_wednesday_actual_prices_restored_pop.csv']:
    w=read(name);w['price_utc']=pd.to_datetime(w.price_utc,utc=True);w['pop_event_utc']=pd.to_datetime(w.pop_event_utc,utc=True)
    long=w.melt(id_vars=['Sample_ID','price_utc'],value_vars=['raw_price','psa_9_price','psa_10_price'],var_name='series',value_name='extracted_price').dropna(subset=['extracted_price'])
    match=long.merge(price[['Sample_ID','price_utc','series','value']],on=['Sample_ID','price_utc','series'],how='left',validate='one_to_one')
    assert len(match)==len(long) and match.value.notna().all()
    price_error=float((match.extracted_price-match.value).abs().max())
    assert np.allclose(match.extracted_price,match.value,rtol=1e-12,atol=1e-12)
    max_pop_error=0;checked=0
    # Independent per-grade binary lookup directly in observed changes; no joint event-state table used.
    for sid,g in w.groupby('Sample_ID',sort=False):
        history=gr[gr.Sample_ID.eq(sid)]
        pt=g.price_utc.to_numpy(dtype='datetime64[ns]').astype('int64')
        total=np.zeros(len(g),dtype=np.int64)
        firsts=[]
        for grade,h in history.groupby('grade'):
            h=h.sort_values('timestamp');ts=h.timestamp.to_numpy(dtype='datetime64[ns]').astype('int64')
            firsts.append(ts[0]);ix=np.searchsorted(ts,pt,side='right')-1
            assert (ix>=0).all()
            counts=h['pop'].to_numpy(dtype=np.int64)[ix];total+=counts
            if grade in [9,10]:assert np.array_equal(counts,g['psa_'+str(int(grade))+'_pop'].to_numpy())
        assert (pt>=max(firsts)).all()
        assert (g.price_utc<=history.timestamp.max()).all()
        assert np.array_equal(total,g.total_pop.to_numpy())
        max_pop_error=max(max_pop_error,float(np.max(np.abs(total-g.total_pop.to_numpy()))));checked+=len(g)
    assert w.pop_event_utc.le(w.price_utc).all()
    checks.append({'panel':name,'rows':len(w),'cards':w.Sample_ID.nunique(),'actual_source_price_cells_matched':len(match),'max_price_abs_error':price_error,'independent_pop_rows_checked':checked,'max_pop_count_abs_error':max_pop_error,'future_POP_used':False})
    print('Weekly original price/independent grade POP check',checks[-1],flush=True)

before=pd.read_csv(OUT/'reproducibility/preservation_before.csv')
pres=[]
for row in before.itertuples():
    f=Path(row.file);h=hashlib.sha256()
    assert f.is_file(),row.file
    with f.open('rb') as fi:
        for b in iter(lambda:fi.read(1024*1024),b''):h.update(b)
    after=h.hexdigest();good=after==row.sha256 and f.stat().st_size==row.bytes
    assert good,row.file
    pres.append({'file':row.file,'unchanged':good,'sha256_after':after})
pd.DataFrame(pres).to_csv(OUT/'reproducibility/preservation_after.csv',index=False,encoding='utf-8-sig')
audit={'independent_trend_test_n':len(ss),'explicit_dummy_ols_trend_beta_error':beta_err,'alternative_reference_card_beta_error':reference_err,'independent_two_way_cluster_se_error':se_err,'weekly_checks':checks,'existing_files_verified_unchanged':len(pres),'all_existing_files_unchanged':True}
(OUT/'reproducibility/verification.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print(json.dumps(audit,ensure_ascii=False,indent=2),flush=True)
