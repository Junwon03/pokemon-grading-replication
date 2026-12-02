from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir())
BASE=ROOT/'outputs/pokemon_empirical_2026-11-14'
SRC=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
OUT=ROOT/'outputs/pokemon_robustness_2026-11-14'
for sub in ['data','tables','reproducibility','figures']:(OUT/sub).mkdir(parents=True,exist_ok=True)
def save(d,name,sub='tables'):d.to_csv(OUT/sub/(name+'.csv'),index=False,encoding='utf-8-sig')
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
before=OUT/'reproducibility/preservation_before.csv'
if not before.exists():
    hh=[]
    for group,folder in [('original_collection',SRC),('previous_analysis',BASE)]:
        for f in sorted(folder.rglob('*')):
            if f.is_file():hh.append({'group':group,'file':str(f),'bytes':f.stat().st_size,'sha256':digest(f)})
    save(pd.DataFrame(hh),'preservation_before','reproducibility')
    print('Preservation snapshot',len(hh),'files',flush=True)
meta=pd.read_csv(BASE/'reproducibility/card_manifest.csv',dtype=str)
assert len(meta)==200 and meta.Sample_ID.is_unique and meta.PSA_Spec_ID.nunique()==200
save(meta,'card_manifest','reproducibility')
metacols=['Sample_ID','PSA_Spec_ID','Category','Language','Pair_ID','Card_Title','Set','PokeDATA_URL']
event=pd.read_csv(BASE/'data/panel_exact_observed_utc_dates.csv',dtype={'Sample_ID':str,'PSA_Spec_ID':str,'Pair_ID':str},parse_dates=['date'],low_memory=False)
keep=metacols+['date','raw_price','psa_9_price','psa_10_price','log_raw_price','log_psa_9_price','log_psa_10_price','prem9','prem10','prem10_9','d_prem9','d_prem10','d_prem10_9','total_pop','psa_9_pop','psa_10_pop','log_total_pop','g1_total_pop','ret_raw','ret_9','ret_10','vol30_raw','vol30_9','vol30_10']
event=event[keep].copy()
pr=pd.read_csv(SRC/'02_combined/price_history.csv',dtype={'Sample_ID':str,'PSA_Spec_ID':str})
pr['timestamp']=pd.to_datetime(pr.date_utc,utc=True)
assert pr.timestamp.eq(pr.timestamp.dt.normalize()).all(),'Prices are not all UTC midnight; revise protocol before proceeding.'
assert not pr.duplicated(['Sample_ID','timestamp','series']).any()
p=pr.pivot(index=['Sample_ID','timestamp'],columns='series',values='value').reset_index().rename(columns={'timestamp':'price_utc'})
p['date']=p.price_utc.dt.tz_localize(None)
p=p.sort_values(['Sample_ID','date'])
for s in ['raw_price','psa_9_price','psa_10_price']:p['log_'+s]=np.log(p[s].where(p[s]>0))
for name,num,den in [('prem9','psa_9_price','raw_price'),('prem10','psa_10_price','raw_price'),('prem10_9','psa_10_price','psa_9_price')]:p[name]=p['log_'+num]-p['log_'+den]
updates=[];price_audit=[]
for short,s in [('raw','raw_price'),('9','psa_9_price'),('10','psa_10_price')]:
    chunks=[]; z=p[p[s].notna()].copy()
    for sid,g in z.groupby('Sample_ID',sort=False):
        g=g.sort_values('date').copy();prev=g[s].shift();gap=g.date.diff().dt.days
        positive=g[s].gt(0)&prev.gt(0)
        valid=gap.eq(1)&positive
        g['ret_'+short]=(100*g['log_'+s].diff()).where(valid)
        tolerance=1e-10*np.maximum(1,prev.abs())
        exact=g[s].ne(prev)&valid
        update=g[s].sub(prev).abs().gt(tolerance)&valid
        g['updated_'+short]=update
        g=g.set_index('date')
        ret=g['ret_'+short]
        g['vol30_'+short]=ret.rolling('30D',min_periods=15).std(ddof=1)
        active=ret.where(g['updated_'+short])
        g['update_vol5_'+short]=active.rolling('30D',min_periods=5).std(ddof=1)
        g['update_vol10_'+short]=active.rolling('30D',min_periods=10).std(ddof=1)
        g['updates30_'+short]=active.rolling('30D',min_periods=1).count()
        cols=['Sample_ID','ret_'+short,'vol30_'+short,'updated_'+short,'update_vol5_'+short,'update_vol10_'+short,'updates30_'+short]
        chunks.append(g[cols].reset_index())
        price_audit.append({'Sample_ID':sid,'series':s,'source_price_rows':len(g),'valid_daily_returns':int(valid.sum()),'exact_price_change_days':int(exact.sum()),'price_update_days_tolerance':int(update.sum()),'numeric_noise_days_excluded':int((exact&~update).sum())})
    q=pd.concat(chunks,ignore_index=True)
    p=p.merge(q,on=['Sample_ID','date'],how='left',validate='one_to_one')
save(pd.DataFrame(price_audit),'price_update_counts')
extra_cols=['Sample_ID','date']+[c for c in p.columns if c.startswith(('updated_','update_vol','updates30_'))]
event=event.merge(p[extra_cols],on=['Sample_ID','date'],how='left',validate='one_to_one')
# Independent reconstruction of the previous volatility measures from original price curves.
cmp=event[['Sample_ID','date','vol30_raw','vol30_9','vol30_10']].merge(p[['Sample_ID','date','vol30_raw','vol30_9','vol30_10']],on=['Sample_ID','date'],suffixes=('_old','_rebuilt'),validate='one_to_one')
vol_errors={}
for k in ['raw','9','10']:
    a=cmp['vol30_'+k+'_old'];b=cmp['vol30_'+k+'_rebuilt']
    assert a.isna().equals(b.isna())
    assert np.allclose(a,b,equal_nan=True,rtol=1e-8,atol=1e-7)
    vol_errors[k]=float((a-b).abs().max())
save(event,'event_panel_with_update_metrics','data')
print('Event panel',len(event),'volatility reconstruction max errors',vol_errors,flush=True)

gr=pd.read_csv(SRC/'02_combined/pop_all_grades_for_total.csv',dtype={'Sample_ID':str,'PSA_Spec_ID':str})
gr['timestamp']=pd.to_datetime(gr.date_utc,utc=True)
total=pd.read_csv(SRC/'02_combined/total_pop_calculated.csv')
total['timestamp']=pd.to_datetime(total.date_utc,utc=True)
expected=[v/2 for v in range(2,19)]+[10.0]
states=[];restored=[];caps=[]
for sid,g in gr.groupby('Sample_ID',sort=False):
    assert sorted(g.grade.unique())==expected
    wide=g.pivot(index='timestamp',columns='grade',values='pop').sort_index().reindex(columns=expected)
    state=wide.ffill()  # Allowed POP cumulative-state reconstruction; never applied to prices.
    s=pd.DataFrame({'pop_event_utc':state.index,'total_pop':state.sum(axis=1,min_count=18).values,'psa_9_pop':state[9.0].values,'psa_10_pop':state[10.0].values,'initialized_grades':state.notna().sum(axis=1).values})
    s['Sample_ID']=sid
    original=total[total.Sample_ID.eq(sid)].set_index('timestamp').value
    check=s.set_index('pop_event_utc').total_pop
    assert len(original)==len(check) and original.index.equals(check.index)
    assert np.allclose(original,check,equal_nan=True,atol=0,rtol=0)
    states.append(s)
    good=s[s.total_pop.notna()]
    first=good.pop_event_utc.min();last=s.pop_event_utc.max()
    pp=p[p.Sample_ID.eq(sid)].copy()
    before_first=int(pp.price_utc.lt(first).sum());after_last=int(pp.price_utc.gt(last).sum())
    pp=pp[pp.price_utc.between(first,last)]
    rr=pd.merge_asof(pp.sort_values('price_utc'),s.drop(columns='Sample_ID').sort_values('pop_event_utc'),left_on='price_utc',right_on='pop_event_utc',direction='backward',allow_exact_matches=True)
    assert rr.total_pop.notna().all() and rr.initialized_grades.eq(18).all()
    assert rr.pop_event_utc.le(rr.price_utc).all()
    assert rr.price_utc.between(first,last).all()
    rr['pop_state_age_days']=(rr.price_utc-rr.pop_event_utc).dt.total_seconds()/86400
    rr['pop_window_first_utc']=first;rr['pop_window_last_utc']=last
    rr['log_total_pop']=np.log(rr.total_pop.where(rr.total_pop>0))
    restored.append(rr)
    caps.append({'Sample_ID':sid,'first_all_18_grades_utc':first,'last_source_pop_event_utc':last,'source_event_timestamps':len(s),'price_dates_before_initialization_excluded':before_first,'price_dates_after_last_pop_excluded':after_last,'daily_actual_price_rows_in_pop_window':len(rr)})
daily=pd.concat(restored,ignore_index=True).merge(meta[metacols],on='Sample_ID',validate='many_to_one')
assert not daily.duplicated(['Sample_ID','date']).any()
save(pd.concat(states,ignore_index=True),'population_state_events_rebuilt','data')
save(pd.DataFrame(caps),'population_reconstruction_windows')

weekly=[];cover=[]
for day,name in [(6,'Sunday'),(2,'Wednesday')]:
    w=daily[daily.date.dt.dayofweek.eq(day)].sort_values(['Sample_ID','date']).copy()
    w['weekly_gap_days']=w.groupby('Sample_ID').date.diff().dt.days
    w['g_week_total_pop']=(100*w.groupby('Sample_ID').log_total_pop.diff()).where(w.weekly_gap_days.eq(7))
    for k in ['9','10','10_9']:w['d_week_prem'+k]=(100*w.groupby('Sample_ID')['prem'+k].diff()).where(w.weekly_gap_days.eq(7))
    w['weekly_anchor']=name
    assert w.date.dt.dayofweek.eq(day).all()
    for sid,g in w.groupby('Sample_ID'):
        cover.append({'Sample_ID':sid,'weekly_anchor':name,'rows':len(g),'six_series_positive_complete_rows':int(g[['log_raw_price','log_psa_9_price','log_psa_10_price','log_total_pop']].notna().all(axis=1).sum()),'first_date':g.date.min(),'last_date':g.date.max(),'seven_day_pairs':int(g.weekly_gap_days.eq(7).sum()),'max_pop_state_age_days':g.pop_state_age_days.max(),'pop_state_over_30_days_rows':int(g.pop_state_age_days.gt(30).sum())})
    save(w,'weekly_'+name.lower()+'_actual_prices_restored_pop','data');weekly.append(w)
save(pd.DataFrame(cover).merge(meta[metacols],on='Sample_ID'),'weekly_card_coverage')
# Bridge: retain original event dates, but use only POP known at the price's actual midnight timestamp.
bridge=daily.merge(event[['Sample_ID','date']],on=['Sample_ID','date'],how='inner',validate='one_to_one')
save(bridge,'event_dates_pop_asof_price_timestamp','data')

selection=[];bycard=[]
for k in ['raw','9','10']:
    base=event.dropna(subset=['vol30_'+k,'log_total_pop','prem9','prem10']).copy()
    is_update=base['updated_'+k].fillna(False).astype(bool)
    subgroups=[('all_dates',np.ones(len(base),dtype=bool)),('unchanged_dates',~is_update),('updated_dates',is_update),('update_vol_min5',is_update&base['update_vol5_'+k].notna()),('update_vol_min10',is_update&base['update_vol10_'+k].notna())]
    for label,mask in subgroups:
        z=base.loc[mask]; vals=z['vol30_'+k]
        for cat in ['All','General','Promo']:
            zz=z if cat=='All' else z[z.Category.eq(cat)]
            selection.append({'price_series':k,'selection':label,'category':cat,'n':len(zz),'cards':zz.Sample_ID.nunique(),'baseline_daily_vol_mean':zz['vol30_'+k].mean(),'baseline_daily_vol_median':zz['vol30_'+k].median(),'conditional_update_vol5_mean':zz['update_vol5_'+k].mean(),'conditional_update_vol5_median':zz['update_vol5_'+k].median(),'conditional_update_vol10_mean':zz['update_vol10_'+k].mean(),'total_pop_mean':zz.total_pop.mean(),'price_median':zz['raw_price' if k=='raw' else 'psa_'+k+'_price'].median(),'promo_fraction':zz.Category.eq('Promo').mean()})
    for sid in meta.Sample_ID:
        z=base[base.Sample_ID.eq(sid)];up=z['updated_'+k].fillna(False).astype(bool)
        bycard.append({'Sample_ID':sid,'price_series':k,'base_vol_n':len(z),'updated_dates_n':int(up.sum()),'update_vol_min5_n':int((up&z['update_vol5_'+k].notna()).sum()),'update_vol_min10_n':int((up&z['update_vol10_'+k].notna()).sum())})
save(pd.DataFrame(selection),'update_selection_and_volatility')
save(pd.DataFrame(bycard).merge(meta[metacols],on='Sample_ID'),'update_selection_by_card')
audit={'base_cards':len(meta),'event_rows':len(event),'rebuilt_population_timestamps':sum(len(s) for s in states),'reconstructed_total_matches_original_all_timestamps':True,'price_timestamps_all_midnight_utc':True,'price_interpolation_or_carry_forward':False,'weekly_pop_first_observation_boundary_enforced':True,'weekly_pop_last_source_boundary_enforced':True,'weekly_pop_future_information_used':False,'volatility_reconstruction_max_abs_error':vol_errors,'daily_actual_price_rows_in_pop_window':len(daily),'sunday_rows':len(weekly[0]),'sunday_cards':weekly[0].Sample_ID.nunique(),'wednesday_rows':len(weekly[1]),'wednesday_cards':weekly[1].Sample_ID.nunique(),'asof_event_date_bridge_rows':len(bridge),'numeric_noise_change_days_excluded':int(pd.DataFrame(price_audit).numeric_noise_days_excluded.sum()),'sunday_first_date':str(weekly[0].date.min().date()),'sunday_last_date':str(weekly[0].date.max().date()),'sunday_pop_age_median_days':weekly[0].pop_state_age_days.median(),'sunday_pop_age_max_days':weekly[0].pop_state_age_days.max(),'sunday_pop_age_over_30_days':int(weekly[0].pop_state_age_days.gt(30).sum())}
(OUT/'reproducibility/preparation_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print(json.dumps(audit,ensure_ascii=False,indent=2),flush=True)
