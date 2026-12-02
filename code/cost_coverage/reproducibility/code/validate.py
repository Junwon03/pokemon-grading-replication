from common import *
from scipy.stats import t as student_t
from statsmodels.stats.multitest import multipletests
import bisect,zipfile,xml.etree.ElementTree as ET,collections
frozen();checks={}
m=read(OUT/'data/monthly_actual_price_pop.csv',dtype={'PSA_Spec_ID':str},parse_dates=['date','pop_event_utc','pop_window_first','pop_window_last','f1_date','f3_date','f6_date'])
assert m.Sample_ID.nunique()==200 and not m.duplicated(['Sample_ID','anchor','month_id']).any()
assert m.loc[m.anchor.eq('month_end'),'date'].dt.is_month_end.all()
assert m.loc[m.anchor.eq('day15'),'date'].dt.day.eq(15).all()
checks['monthly_rows']=len(m);checks['monthly_cards']=m.Sample_ID.nunique()
# Independent source-price match, including nulls. No nearest-date assignment.
pr=read(SRC/'02_combined/price_history.csv',usecols=['Sample_ID','series','date_utc','value'])
pr['date']=pd.to_datetime(pr.date_utc,utc=True).dt.tz_localize(None)
source=pr.set_index(['Sample_ID','date','series']).value
for c in ['raw_price','psa_9_price','psa_10_price']:
 keys=pd.MultiIndex.from_arrays([m.Sample_ID,m.date,np.repeat(c,len(m))])
 v=source.reindex(keys).to_numpy(float)
 assert np.allclose(m[c],v,rtol=1e-12,atol=1e-10,equal_nan=True),c
checks['original_price_values_compared']=len(m)*3
del pr,source
# Independent grade-by-grade binary lookup. Does not use prepared event pivot.
gr=read(SRC/'02_combined/pop_all_grades_for_total.csv')
gr['time']=pd.to_datetime(gr.date_utc,utc=True).dt.tz_localize(None)
grades=[x/2 for x in range(2,19)]+[10.]
expected=[];count=0
for sid,z in m.groupby('Sample_ID'):
 g=gr[gr.Sample_ID.eq(sid)];last=g.time.max();first=max(g[g.grade.eq(k)].time.min() for k in grades)
 vals={}
 for k in grades:
  s=g[g.grade.eq(k)].sort_values('time');times=s.time.to_numpy();numbers=s['pop'].to_numpy()
  at=np.searchsorted(times,z.date.to_numpy(),side='right')-1
  v=np.where(at>=0,numbers[np.maximum(0,at)],np.nan).astype(float);v[(z.date<first)|(z.date>last)]=np.nan
  vals[k]=v;count+=len(v)
 total=np.sum(np.stack(list(vals.values())),axis=0)
 assert np.allclose(z.total_pop,total,rtol=0,atol=0,equal_nan=True),sid
 for grade,col in [(9.,'psa_9_pop'),(10.,'psa_10_pop')]:assert np.allclose(z[col],vals[grade],rtol=0,atol=0,equal_nan=True),(sid,col)
checks['independent_pop_grade_lookups']=count
assert m.loc[m.pop_event_utc.notna(),'pop_event_utc'].le(m.loc[m.pop_event_utc.notna(),'date']).all()
for h in [1,3,6]:
 for anchor,z in m.groupby('anchor'):
  f=z.set_index(['Sample_ID','month_id'])
  keys=pd.MultiIndex.from_arrays([z.Sample_ID,z.month_id+h])
  for c in ['date','psa_9_price','psa_10_price','total_pop','psa_9_pop','psa_10_pop']:
   got=f[c].reindex(keys).reset_index(drop=True);stored=z[f'f{h}_{c}'].reset_index(drop=True)
   if c=='date':assert (got.eq(stored)|(got.isna()&stored.isna())).all()
   else:assert np.allclose(got,stored,rtol=1e-12,atol=1e-10,equal_nan=True)
checks['exact_target_month_joins']=True
cp=read(OUT/'PSA_Service_Cost_Panel.csv',parse_dates=['date','fee_source_time'])
known=cp[cp.benchmark_usable];assert known.fee_source_time.le(known.date).all()
assert not known.availability_status.str.contains('paused|closed|renamed|expired|not_listed').any()
strict=known[known.benchmark.eq('Strict')];assert strict.original_effective_start.notna().all() and strict.original_effective_end.notna().all()
checks['cost_panel_rows']=len(cp);checks['usable_service_dates']=len(known)
checks['official_standard_services']=cp[cp.offer_type.eq('standard')].service.nunique()
checks['all_service_offers']=cp.service_offer_id.nunique()
rows=eligible=negative=0;max_arith=0.
for d in pd.read_csv(OUT/'Price_Cost_Coverage.csv',chunksize=40000,low_memory=False,dtype={'grade':str,'PSA_Spec_ID':str}):
 valid=d.CCR.notna();e=d[d.analysis_eligible];rows+=len(d);eligible+=len(e);negative+=int((e.dollar_premium<0).sum())
 assert np.allclose(d.loc[valid,'CCR'],d.loc[valid,'dollar_premium']/d.loc[valid,'official_fee_usd'],rtol=1e-12,atol=1e-10)
 assert np.allclose(d.loc[valid,'Margin'],d.loc[valid,'dollar_premium']-d.loc[valid,'official_fee_usd'],rtol=1e-12,atol=1e-10)
 assert e.actual_submission_eligibility_observed.eq(False).all()
 assert e.market_value_proxy_in_range.all() and e.card_category_eligible.all()
 assert ~e.release_year_status.eq('required_release_year_unobserved').any()
 assert e.fee_basis.eq('per_card').all() and e.max_value_usd.notna().all()
 dc=d.delta_CCR.notna()
 assert np.allclose(d.loc[dc,'delta_CCR'],d.loc[dc,'delta_CCR_premium_component']+d.loc[dc,'delta_CCR_fee_component'],rtol=1e-10,atol=1e-10)
checks.update(price_cost_rows=rows,analysis_eligible_rows=eligible,negative_eligible_premiums_retained=negative)
r=read(OUT/'tables/regression_all_coefficients.csv');f=r[r.focal];ms=read(OUT/'tables/model_samples_and_status.csv')
for family in ['primary','secondary','robustness']:
 z=f[f.holm_family.eq(family)&f.p_value.notna()]
 assert np.allclose(z.p_holm,multipletests(z.p_value,method='holm')[1],atol=1e-12)
valid=r.cluster_se.notna()&r.cluster_se.gt(0)
pv=2*student_t.sf(abs(r.loc[valid,'coefficient']/r.loc[valid,'cluster_se']),r.loc[valid,'df_cluster'])
assert np.allclose(pv,r.loc[valid,'p_value'],rtol=1e-10,atol=1e-12)
q=student_t.ppf(.975,r.loc[valid,'df_cluster'])
assert np.allclose(r.loc[valid,'ci95_low'],r.loc[valid,'coefficient']-q*r.loc[valid,'cluster_se'],rtol=1e-9,atol=1e-8)
assert r.loc[r.negative_cluster_variance,['cluster_se','p_value','ci95_low','ci95_high']].isna().all().all()
checks['estimated_models']=int(ms.status.eq('estimated').sum());checks['all_coefficients']=len(r);checks['negative_focal_variances']=int(f.negative_cluster_variance.sum())
identity=read(OUT/'tables/margin_premium_identity_checks.csv');assert identity.r2_abs_error.max()<1e-9
checks['margin_premium_same_sample_checks']=len(identity)
# Card participation reconciles exact model sample totals.
parts=read(OUT/'tables/model_card_participation.csv')
assert not parts.duplicated(['model_id','Sample_ID']).any()
cnt=parts.groupby('model_id').agg(rows=('n','sum'),cards=('Sample_ID','nunique'))
est=ms[ms.status.eq('estimated')].set_index('model_id')
assert est.n.eq(cnt.rows).all() and est.cards.eq(cnt.cards).all()
checks['participation_rows']=len(parts)
dump('data_statistical_validation.json',checks)
print(json.dumps(checks,ensure_ascii=False,indent=2),flush=True)
