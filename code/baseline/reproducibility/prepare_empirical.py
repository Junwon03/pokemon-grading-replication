from pathlib import Path
import json, hashlib, sys, shutil
import numpy as np
import pandas as pd

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir())
SRC=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
OUT=ROOT/'outputs/pokemon_empirical_2026-11-14'
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'tables').mkdir(exist_ok=True)
(OUT/'data').mkdir(exist_ok=True)
(OUT/'reproducibility').mkdir(exist_ok=True)
def save(df,name,sub='tables'):
    df.to_csv(OUT/sub/(name+'.csv'),index=False,encoding='utf-8-sig')
def read(name):
    d=pd.read_csv(SRC/'02_combined'/name,dtype={'Sample_ID':str,'PSA_Spec_ID':str})
    d['timestamp']=pd.to_datetime(d.date_utc,utc=True)
    d['date']=d.timestamp.dt.tz_localize(None).dt.normalize()
    return d
meta=pd.read_csv(SRC/'00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv',dtype=str)
assert len(meta)==200 and meta.Sample_ID.is_unique
save(meta,'card_manifest','reproducibility')
pr=read('price_history.csv')
obs=read('pop_observed_9_10.csv')
rec=read('pop_reconstructed_9_10.csv')
tot=read('total_pop_calculated.csv')
assert set(pr.Sample_ID)==set(meta.Sample_ID)
audit={'cards':len(meta),'composition':meta.groupby(['Category','Language']).size().to_dict().__str__()}
coverage=[]
for label,d in [('source_price',pr),('observed_pop',obs),('reconstructed_pop',rec),('calculated_total',tot)]:
    assert not d.duplicated(['Sample_ID','series','timestamp']).any()
    audit[label]={'rows':len(d),'missing':int(d.value.isna().sum()),'zero':int(d.value.eq(0).sum()),'negative':int(d.value.lt(0).sum()),'duplicate_day_keys':int(d.duplicated(['Sample_ID','series','date']).sum())}
    for (sid,s),g in d.groupby(['Sample_ID','series'],sort=False):
        v=g.dropna(subset=['value']).sort_values('timestamp')
        u=v.drop_duplicates('date',keep='last')
        gap=u.date.diff().dt.days
        coverage.append({'Sample_ID':sid,'series':s,'record_type':label,'first_utc':v.date_utc.iloc[0] if len(v) else None,'last_utc':v.date_utc.iloc[-1] if len(v) else None,'first_date':v.date.min(),'last_date':v.date.max(),'source_rows':len(g),'nonmissing_rows':len(v),'unique_days':v.date.nunique(),'max_gap_days':gap.max(),'consecutive_day_pairs':int(gap.eq(1).sum()),'unchanged_consecutive_day_pairs':int((gap.eq(1)&u.value.diff().eq(0)).sum()),'negative_changes':int(v.value.diff().lt(0).sum())})
cv=pd.DataFrame(coverage).merge(meta[['Sample_ID','PSA_Spec_ID','Category','Language','Card_Title']],on='Sample_ID',validate='many_to_one')
save(cv,'series_coverage')
# Multiple intraday events are reduced to the last actual observation on their own UTC date.
pdaily=pr.sort_values('timestamp').drop_duplicates(['Sample_ID','series','date'],keep='last')
p=pdaily.pivot(index=['Sample_ID','date'],columns='series',values='value').reset_index()
# Any zero/nonpositive price is retained in source but excluded from log calculations only.
for s in ['raw_price','psa_9_price','psa_10_price']:
    p['log_'+s]=np.log(p[s].where(p[s]>0))
p=p.sort_values(['Sample_ID','date']).reset_index(drop=True)
p['price_gap_days']=p.groupby('Sample_ID').date.diff().dt.days
for short,s in [('raw','raw_price'),('9','psa_9_price'),('10','psa_10_price')]:
    # shift must be on this series' actual nonmissing observations, not the union of other series.
    q=p.loc[p[s].notna(),['Sample_ID','date','log_'+s]].copy()
    q['ret_'+short]=100*q.groupby('Sample_ID')['log_'+s].diff()
    q.loc[q.groupby('Sample_ID').date.diff().dt.days.ne(1),'ret_'+short]=np.nan
    # A 30-calendar-day trailing window, at least 15 observed consecutive-day returns.
    vals=[]
    for sid,g in q.groupby('Sample_ID',sort=False):
        g=g.set_index('date')
        g['vol30_'+short]=g['ret_'+short].rolling('30D',min_periods=15).std(ddof=1)
        g['vol30_n_'+short]=g['ret_'+short].rolling('30D',min_periods=1).count()
        vals.append(g.reset_index()[['Sample_ID','date','ret_'+short,'vol30_'+short,'vol30_n_'+short]])
    p=p.merge(pd.concat(vals),on=['Sample_ID','date'],how='left',validate='one_to_one')
    p['absret_'+short]=p['ret_'+short].abs()
for name,num,den in [('prem9','psa_9_price','raw_price'),('prem10','psa_10_price','raw_price'),('prem10_9','psa_10_price','psa_9_price')]:
    p[name]=p['log_'+num]-p['log_'+den]
    p[name+'_pct']=100*np.expm1(p[name])
    p['d_'+name]=100*p.groupby('Sample_ID')[name].diff()
    p.loc[p.price_gap_days.ne(1),'d_'+name]=np.nan
r=rec.sort_values('timestamp').drop_duplicates(['Sample_ID','series','date'],keep='last')
t=tot.sort_values('timestamp').drop_duplicates(['Sample_ID','series','date'],keep='last')
pop=pd.concat([r[['Sample_ID','date','series','value']],t[['Sample_ID','date','series','value']]]).pivot(index=['Sample_ID','date'],columns='series',values='value').reset_index().sort_values(['Sample_ID','date'])
pop['pop_gap_days']=pop.groupby('Sample_ID').date.diff().dt.days
for s in ['total_pop','psa_9_pop','psa_10_pop']:
    pop['log_'+s]=np.log(pop[s].where(pop[s]>0))
    pop['delta_'+s]=pop.groupby('Sample_ID')[s].diff()
    pop['growth_'+s]=100*pop.groupby('Sample_ID')['log_'+s].diff()/pop.pop_gap_days
    # Exact one-day POP intervals for the primary change regressions.
    pop['g1_'+s]=pop['growth_'+s].where(pop.pop_gap_days.eq(1))
pop['share10']=pop.psa_10_pop/pop.total_pop
assert (pop.psa_9_pop+pop.psa_10_pop<=pop.total_pop).fillna(True).all()
# Inner join on observed calendar days only. No asof, reindex, date shifting or new carry-forward.
panel=p.merge(pop,on=['Sample_ID','date'],how='inner',validate='one_to_one').merge(meta,on='Sample_ID',how='left',validate='many_to_one')
assert not panel.duplicated(['Sample_ID','date']).any()
assert len(panel)==len(p.merge(pop[['Sample_ID','date']],on=['Sample_ID','date'],how='inner'))
card=[]
for sid,g in panel.groupby('Sample_ID',sort=False):
    cc=cv[(cv.Sample_ID==sid)&cv.record_type.isin(['source_price','reconstructed_pop','calculated_total'])]
    first=cc.first_date.max();last=cc.last_date.min()
    complete=g[['raw_price','psa_9_price','psa_10_price','total_pop','psa_9_pop','psa_10_pop']].notna().all(axis=1)
    row={'Sample_ID':sid,'common_interval_start':first,'common_interval_end':last,'common_interval_calendar_days':max(0,(last-first).days+1),'exact_date_price_pop_rows':len(g),'all_six_exact_date_rows':int(complete.sum())}
    for y in ['prem9','prem10','prem10_9','d_prem9','d_prem10','d_prem10_9','vol30_raw','vol30_9','vol30_10']:
        x='g1_total_pop' if y.startswith('d_') else 'log_total_pop'
        row[y+'_usable_n']=int(g[[y,x]].notna().all(axis=1).sum())
    for s in ['raw_price','psa_9_price','psa_10_price','total_pop','psa_9_pop','psa_10_pop']:
        z=cc[cc.series==s].iloc[0]
        row[s+'_start']=z.first_date;row[s+'_end']=z.last_date;row[s+'_observed_days']=int(z.unique_days)
    card.append(row)
card=pd.DataFrame(card).merge(meta[['Sample_ID','PSA_Spec_ID','Category','Language','Pair_ID','Card_Title','Set','PokeDATA_URL']],on='Sample_ID',validate='one_to_one')
save(card,'card_coverage_and_usable_counts')
save(panel,'panel_exact_observed_utc_dates','data')
# Source price-only summary retains days with no population event.
desc=[]
for sample,dd in [('All',p),('General',p[p.Sample_ID.isin(meta[meta.Category=='General'].Sample_ID)]),('Promo',p[p.Sample_ID.isin(meta[meta.Category=='Promo'].Sample_ID)])]:
    for var in ['raw_price','psa_9_price','psa_10_price','prem9_pct','prem10_pct','prem10_9_pct','vol30_raw','vol30_9','vol30_10']:
        z=dd[['Sample_ID',var]].dropna(); cs=z.groupby('Sample_ID')[var].mean()
        desc.append({'sample':sample,'variable':var,'n':len(z),'cards':z.Sample_ID.nunique(),'mean':z[var].mean(),'std':z[var].std(),'p25':z[var].quantile(.25),'median':z[var].median(),'p75':z[var].quantile(.75),'card_equal_weight_mean':cs.mean()})
save(pd.DataFrame(desc),'descriptive_prices_premiums_volatility')
popdesc=[]
for s in ['total_pop','psa_9_pop','psa_10_pop','g1_total_pop','g1_psa_9_pop','g1_psa_10_pop','pop_gap_days']:
    z=panel[s].dropna()
    popdesc.append({'variable':s,'n':len(z),'mean':z.mean(),'std':z.std(),'median':z.median(),'p25':z.quantile(.25),'p75':z.quantile(.75),'min':z.min(),'max':z.max()})
save(pd.DataFrame(popdesc),'descriptive_population_matched')
audit.update({'panel_rows':len(panel),'panel_cards':panel.Sample_ID.nunique(),'panel_first':str(panel.date.min().date()),'panel_last':str(panel.date.max().date()),'all_six_rows':int(panel[['raw_price','psa_9_price','psa_10_price','total_pop','psa_9_pop','psa_10_pop']].notna().all(axis=1).sum()),'price_dates_first':str(p.date.min().date()),'price_dates_last':str(p.date.max().date()),'exact_timestamp_price_pop_matches':len(pr[['Sample_ID','timestamp']].drop_duplicates().merge(tot[['Sample_ID','timestamp']],on=['Sample_ID','timestamp'])),'pop_gap_more_than_1':int(pop.pop_gap_days.gt(1).sum()),'pop_negative_total_changes':int(pop.delta_total_pop.lt(0).sum()),'common_all_200_start':str(card.common_interval_start.max().date()),'common_all_200_end':str(card.common_interval_end.min().date())})
files=[SRC/'00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv']+[SRC/'02_combined'/f for f in ['price_history.csv','pop_observed_9_10.csv','pop_reconstructed_9_10.csv','total_pop_calculated.csv','pop_all_grades_for_total.csv']]
hashes=[{'file':str(f),'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in files]
save(pd.DataFrame(hashes),'source_sha256','reproducibility')
(OUT/'reproducibility/audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print(json.dumps(audit,ensure_ascii=False,indent=2))
print(card[['common_interval_calendar_days','all_six_exact_date_rows','d_prem10_usable_n','vol30_10_usable_n']].describe().to_string())
