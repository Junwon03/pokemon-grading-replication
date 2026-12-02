from common import *
import re,collections,gc
frozen()
before=OUT/'reproducibility/preservation_before.csv'
if not before.exists():
 hh=[]
 for group,folder in [('PokeDATA',SRC),('PSA_fees',FEES),('previous_analysis',BASE),('previous_robustness',ROBUST)]:
  for f in sorted(folder.rglob('*')):
   if f.is_file():hh.append(dict(group=group,file=str(f),bytes=f.stat().st_size,sha256=digest(f)))
 save(pd.DataFrame(hh),'preservation_before.csv','reproducibility')
 print('Original files hashed:',len(hh),flush=True)
meta=read(SRC/'00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv',dtype=str)
assert len(meta)==200 and meta.Sample_ID.is_unique and meta.PSA_Spec_ID.nunique()==200
assert meta.set_index('Sample_ID').loc['EN-059','Card_Title'].startswith('Mew')
assert 'Vaporeon' in meta.set_index('Sample_ID').loc['EN-089','Card_Title']
save(meta,'card_manifest.csv','reproducibility')

def prepare_observations():
 pr=read(SRC/'02_combined/price_history.csv',usecols=['Sample_ID','PSA_Spec_ID','date_utc','series','value','currency'],dtype={'Sample_ID':str,'PSA_Spec_ID':str,'series':'category'})
 assert pr.currency.eq('USD').all();pr['date']=pd.to_datetime(pr.date_utc,utc=True).dt.tz_localize(None)
 assert pr.date.eq(pr.date.dt.normalize()).all() and not pr.duplicated(['Sample_ID','date','series']).any()
 p=pr.pivot(index=['Sample_ID','date'],columns='series',values='value').reset_index().sort_values(['Sample_ID','date'])
 update_month=[];price_ranges=[]
 for short,col in [('raw','raw_price'),('9','psa_9_price'),('10','psa_10_price')]:
  q=p[p[col].notna()].copy();prev=q.groupby('Sample_ID')[col].shift();gap=q.groupby('Sample_ID').date.diff().dt.days
  q['update']=gap.eq(1)&q[col].gt(0)&prev.gt(0)&q[col].sub(prev).abs().gt(1e-10*np.maximum(1,prev.abs()))
  q['month']=q.date.dt.to_period('M').astype(str)
  z=q.groupby(['Sample_ID','month'],observed=True).agg(updates=('update','sum'),source_price_days=(col,'count')).reset_index();z['grade']=short;update_month.append(z)
  for sid,g in q.groupby('Sample_ID',observed=True):price_ranges.append(dict(Sample_ID=sid,series=col,first_date=g.date.min(),last_date=g.date.max(),source_rows=len(g),nonpositive_values=int(g[col].le(0).sum())))
 updates=pd.concat(update_month,ignore_index=True)
 save(updates,'price_update_months.csv','data');save(pd.DataFrame(price_ranges),'price_series_coverage.csv')
 
 # Rebuild cumulative POP from original per-grade events; no prices are carried.
 gr=read(SRC/'02_combined/pop_all_grades_for_total.csv',dtype={'Sample_ID':str,'PSA_Spec_ID':str})
 gr['timestamp']=pd.to_datetime(gr.date_utc,utc=True).dt.tz_localize(None)
 expected=[v/2 for v in range(2,19)]+[10.0]
 total=read(SRC/'02_combined/total_pop_calculated.csv',usecols=['Sample_ID','date_utc','value'])
 total['timestamp']=pd.to_datetime(total.date_utc,utc=True).dt.tz_localize(None)
 states={};windows=[]
 for sid,g in gr.groupby('Sample_ID',sort=False):
  assert sorted(g.grade.unique())==expected
  wide=g.pivot(index='timestamp',columns='grade',values='pop').sort_index().reindex(columns=expected)
  state=wide.ffill()
  s=pd.DataFrame(dict(pop_event_utc=state.index,total_pop=state.sum(axis=1,min_count=18).values,psa_9_pop=state[9.0].values,psa_10_pop=state[10.0].values,initialized_grades=state.notna().sum(axis=1).values))
  orig=total[total.Sample_ID.eq(sid)].set_index('timestamp').value
  assert orig.index.equals(pd.Index(s.pop_event_utc)) and np.allclose(orig,s.total_pop,equal_nan=True,rtol=0,atol=0)
  first=s.loc[s.total_pop.notna(),'pop_event_utc'].min();last=s.pop_event_utc.max()
  states[sid]=s
  windows.append(dict(Sample_ID=sid,first_all_grades_utc=first,last_pop_event_utc=last,pop_event_rows=len(s),negative_total_changes=int(s.total_pop.diff().lt(0).sum())))
 save(pd.DataFrame(windows),'population_windows.csv')
 
 monthly=[]
 for anchor in ['month_end','day15']:
  sel=p.date.dt.is_month_end if anchor=='month_end' else p.date.dt.day.eq(15)
  w=p[sel].copy();w=w[w.date.between('2021-09-01','2026-10-31')]
  out=[]
  for sid,g in w.groupby('Sample_ID',sort=False):
   s=states[sid];win=next(x for x in windows if x['Sample_ID']==sid)
   g=pd.merge_asof(g.sort_values('date'),s.sort_values('pop_event_utc'),left_on='date',right_on='pop_event_utc',direction='backward')
   valid=g.date.between(win['first_all_grades_utc'],win['last_pop_event_utc'])
   g.loc[~valid,['total_pop','psa_9_pop','psa_10_pop','initialized_grades','pop_event_utc']]=np.nan
   good=g.pop_event_utc.notna()
   assert g.loc[good,'pop_event_utc'].le(g.loc[good,'date']).all()
   g['pop_state_age_days']=(g.date-g.pop_event_utc).dt.total_seconds()/86400
   g['pop_window_first']=win['first_all_grades_utc'];g['pop_window_last']=win['last_pop_event_utc'];out.append(g)
  w=pd.concat(out,ignore_index=True).merge(meta[['Sample_ID','PSA_Spec_ID','Category','Language','Pair_ID','Card_Title','Set','PokeDATA_URL']],on='Sample_ID',validate='many_to_one')
  w['month']=w.date.dt.to_period('M').astype(str);w['month_id']=w.date.dt.year*12+w.date.dt.month-1;w['anchor']=anchor
  assert not w.duplicated(['Sample_ID','month']).any()
  for short,col in [('raw','raw_price'),('9','psa_9_price'),('10','psa_10_price')]:w['log_price_'+short]=np.log(w[col].where(w[col]>0))
  w['log_total_pop']=np.log(w.total_pop.where(w.total_pop>0))
  for k in [1,3]:
   cols=['log_price_raw','log_price_9','log_price_10','total_pop']
   old=w[['Sample_ID','month_id']+cols].copy();old['month_id']+=k;old=old.rename(columns={c:f'lag{k}_{c}' for c in cols})
   w=w.merge(old,on=['Sample_ID','month_id'],how='left',validate='one_to_one')
   for short in ['raw','9','10']:w[f'past{k}_ret_{short}']=100*(w['log_price_'+short]-w[f'lag{k}_log_price_{short}'])
   w[f'past{k}_pop_growth']=100*(w.total_pop/w[f'lag{k}_total_pop'].where(w[f'lag{k}_total_pop']>0)-1)
  for short in ['raw','9','10']:
   if anchor=='month_end':
    z=updates[updates.grade.eq(short)][['Sample_ID','month','updates']].rename(columns={'updates':'past1_updates_'+short})
   else:
    q=pr[pr.series.eq('raw_price' if short=='raw' else 'psa_'+short+'_price')].sort_values(['Sample_ID','date']).copy()
    prev=q.groupby('Sample_ID').value.shift();gap=q.groupby('Sample_ID').date.diff().dt.days
    q['update']=gap.eq(1)&q.value.gt(0)&prev.gt(0)&q.value.sub(prev).abs().gt(1e-10*np.maximum(1,prev.abs()))
    # 15th anchors: actual updates in (previous 15th, current 15th].
    q['month_id']=q.date.dt.year*12+q.date.dt.month-1+(q.date.dt.day>15).astype(int)
    z=q.groupby(['Sample_ID','month_id']).update.sum().reset_index(name='past1_updates_'+short)
   keys=['Sample_ID','month'] if anchor=='month_end' else ['Sample_ID','month_id'];w=w.merge(z,on=keys,how='left',validate='one_to_one')
  for h in [1,3,6]:
   cols=['raw_price','psa_9_price','psa_10_price','total_pop','psa_9_pop','psa_10_pop','date']
   fut=w[['Sample_ID','month_id']+cols].copy();fut['month_id']-=h;fut=fut.rename(columns={c:f'f{h}_{c}' for c in cols})
   w=w.merge(fut,on=['Sample_ID','month_id'],how='left',validate='one_to_one')
   for short in ['9','10']:
    now=w['psa_'+short+'_price'];future=w[f'f{h}_psa_{short}_price'];valid=now.gt(0)&future.gt(0)
    w[f'f{h}_return_{short}']=(100*np.log(future/now)).where(valid)
    w[f'f{h}_decline_{short}']=future.lt(now).astype(float).where(valid)
    w[f'f{h}_downside_{short}']=np.maximum(-100*(future/now-1),0).where(valid)
    w[f'f{h}_premium_change_{short}']=((future-w[f'f{h}_raw_price'])-(now-w.raw_price)).where(valid&w.raw_price.gt(0)&w[f'f{h}_raw_price'].gt(0))
    # Endpoint update restriction is reported as selection on outcomes, never a baseline regressor.
    w[f'f{h}_price_changed_{short}']=future.sub(now).abs().gt(1e-10*np.maximum(1,now.abs())).where(valid)
   w[f'f{h}_total_growth']=100*(w[f'f{h}_total_pop']/w.total_pop.where(w.total_pop>0)-1)
   for pop in ['total_pop','psa_9_pop','psa_10_pop']:w[f'f{h}_delta_{pop}']=w[f'f{h}_{pop}']-w[pop]
  w=w[w.date.between('2022-01-01','2026-10-31')].copy();monthly.append(w)
 monthly=pd.concat(monthly,ignore_index=True)
 save(monthly,'monthly_actual_price_pop.csv','data')
 save(pd.concat([s.assign(Sample_ID=sid) for sid,s in states.items()],ignore_index=True),'pop_state_events.csv','data')
 del pr,p,gr,total,states;gc.collect()
 return monthly

cache=OUT/'data/monthly_actual_price_pop.csv'
if cache.exists():
 monthly=read(cache,dtype={'Sample_ID':str,'PSA_Spec_ID':str},parse_dates=['date','pop_event_utc','pop_window_first','pop_window_last','f1_date','f3_date','f6_date'])
else:monthly=prepare_observations()

# Official service chronology; archived observations are not backdated.
fees=read(FEES/'PSA_Historical_Fees.csv').replace({np.nan:None}).to_dict('records')
sources={r['source_id']:r for r in read(FEES/'PSA_Sources.csv').replace({np.nan:None}).to_dict('records')}
def actual_source_time(r):
 u=sources[r['source_id']]['requested_url'];m=re.search(r'/web/(\d{14})',u)
 if m:return pd.Timestamp(datetime.datetime.strptime(m[1],'%Y%m%d%H%M%S'))
 if r.get('effective_start_date'):
  date=pd.Timestamp(r['effective_start_date'])
  if r['source_id']=='S005':return date+pd.Timedelta(hours=15) # October Pacific daylight time: 8AM=15UTC.
  return date+pd.Timedelta(days=1)
 if r.get('observed_date'):return pd.Timestamp(r['observed_date'])+pd.Timedelta(days=1)
 return None
def offerkey(r):
 if r['offer_type']=='standard':return 'STD_'+r['service'].replace(' ','_')
 raw='|'.join(str(r.get(k) or '') for k in ['service_original','effective_end_date','fee_usd'])
 return 'PROMO_'+hashlib.sha256(raw.encode()).hexdigest()[:12]
official=[r for r in fees if r['verification_status']!='secondary_only']
for r in official:r['_time']=actual_source_time(r);r['service_offer_id']=offerkey(r)
standard=sorted(set(r['service'] for r in official if r['offer_type']=='standard'))
allkeys=sorted(set(r['service_offer_id'] for r in official if r.get('fee_usd') is not None))
events=collections.defaultdict(list)
for r in official:
 if r['_time'] is not None:events[r['service_offer_id']].append(r)
# The two stand-alone official promotion notices are mapped to their own offer.
for key in events:events[key].sort(key=lambda r:(r['_time'],r['record_type']=='archived_price_observation'))
def known(v):return v is not None and str(v) not in ['','not_stated','not_stated_in_snapshot']
def conditionfields(r):
 return {k:r.get(k) for k in ['max_value_usd','value_floor_usd','value_term','membership','min_cards','minimum_condition','eligibility','exclusions','fee_basis']}

# Complete historical pricing snapshots may demonstrate a retired tier is no
# longer listed. The common-level early service page is deliberately not complete.
complete=[]
for sid,s in sources.items():
 if sid.startswith('C') or (sid.startswith('A') and sid[1:].isdigit() and int(sid[1:])>=30):
  rr=[r for r in official if r['source_id']==sid and r['record_type']=='archived_price_observation']
  if rr:complete.append((rr[0]['_time'],set(r['service'] for r in rr),sid))
special_pages=[]
for sid,s in sources.items():
 if not sid.startswith('B') or s.get('http_status')!=200:continue
 f=FEES/'evidence'/sid/'page_text.txt'
 if not f.exists() or len(f.read_text())<300:continue
 if 'PSA Grading Specials' not in f.read_text():continue
 tm=re.search(r'/web/(\d{14})',s['requested_url'])
 if tm:special_pages.append((pd.Timestamp(datetime.datetime.strptime(tm[1],'%Y%m%d%H%M%S')),set(r['service_offer_id'] for r in official if r['source_id']==sid),sid))

bench=[]
dates=monthly[['date','month','month_id','anchor']].drop_duplicates().sort_values('date')
for key in allkeys:
 evs=events[key];prototype=next(r for r in evs if r.get('fee_usd') is not None);s=prototype['service'];promo=prototype['offer_type']!='standard'
 for a in dates.to_dict('records'):
  date=a['date'];past=[r for r in evs if r['_time']<=date]
  state={};fee=None;price_source=None;last=None;status='unknown_before_first_evidence';fields_source=None
  for r in past:
   if r.get('fee_usd') is not None:
    # A changed price announcement with no qualification details does not prove
    # the previous cap/minimum still applies. A later snapshot can document it.
    if fee is not None and r['fee_usd']!=fee:state={}
    fee=r['fee_usd'];price_source=r;status='listed_continuity_assumed'
   for k,v in conditionfields(r).items():
    if known(v):state[k]=v;fields_source=r
   if r['availability'] in ['paused_new_submissions','merged_closed_separate_tier']:
    status=r['availability'];last=r
   elif r['record_type'] in ['official_effective_event','preperiod_baseline'] and r['availability']=='open_new_submissions':
    status='official_open_then_continuity_assumed';last=r
   elif r.get('fee_usd') is not None:last=r
  if last is not None:
   if s=='Economy' and date<pd.Timestamp('2022-05-11'):status='allocation_or_acceptance_uncertain'
   if s=='Bulk' and date>=pd.Timestamp('2023-01-05'):status='legacy_tier_replaced'
   if s=='Regular' and date>=pd.Timestamp('2026-09-10'):status='renamed_to_Priority'
   if s=='Walk-Through' and date>=pd.Timestamp('2026-09-10'):status='renamed_to_Premier'
   if not promo:
    absent=[(tm,names,sid) for tm,names,sid in complete if tm<=date and tm>last['_time'] and s not in names]
    if absent:status='not_listed_on_later_complete_schedule'
   else:
    deadline=last.get('effective_end_date')
    if deadline and date>pd.Timestamp(deadline)+pd.Timedelta(days=1):status='promotion_expired'
    absent=[(tm,keys,sid) for tm,keys,sid in special_pages if tm<=date and tm>last['_time'] and key not in keys]
    if absent:status='promotion_not_listed_on_later_specials_page'
  for mode in ['Strict','Sensitivity']:
   f=fee;basis=state.get('fee_basis','per_card');rec=price_source
   usable_status=status in ['listed_continuity_assumed','official_open_then_continuity_assumed']
   interval_source='';interval_start='';interval_end='';unknown_reason=''
   if mode=='Strict':
    intervals=[r for r in evs if r.get('fee_usd') is not None and r.get('effective_start_date') and r.get('effective_end_date') and r['_time']<=date<=pd.Timestamp(r['effective_end_date'])+pd.Timedelta(days=1)-pd.Timedelta(nanoseconds=1)]
    if intervals:
     rec=max(intervals,key=lambda r:r['_time']);f=rec['fee_usd'];basis=rec.get('fee_basis') or 'per_card';interval_source=rec['record_id'];interval_start=rec['effective_start_date'];interval_end=rec['effective_end_date']
     usable_status=usable_status and (fee is not None and abs(fee-f)<1e-10)
    else:
     f=None;usable_status=False;unknown_reason='no_documented_closed_effective_interval'
   elif price_source:
    interval_start=price_source.get('effective_start_date') or '';interval_end=price_source.get('effective_end_date') or '';interval_source=price_source['record_id']
   source_fee_basis=basis
   if s=='Premium 10':basis='starting_fee_not_fixed_total'
   if not usable_status:unknown_reason=unknown_reason or status
   if f is None:unknown_reason=unknown_reason or 'fee_unknown'
   b=dict(service_offer_id=key,service=s,offer_name=prototype['service_original'],offer_type=prototype['offer_type'],benchmark=mode,date=date,month=a['month'],month_id=a['month_id'],anchor=a['anchor'],official_fee_usd=f if usable_status else None,last_posted_fee_usd=fee,fee_basis=basis,availability_status=status,benchmark_usable=bool(usable_status and f is not None),fee_source_record_id=rec['record_id'] if rec else '',fee_source_id=rec['source_id'] if rec else '',fee_source_time=rec['_time'] if rec else None,qualification_source_record_id=fields_source['record_id'] if fields_source else '',interval_source_record_id=interval_source,original_effective_start=interval_start,original_effective_end=interval_end,reason=unknown_reason)
   b.update(state);b['source_fee_basis']=source_fee_basis;b['fee_basis']=basis;bench.append(b)
bench=pd.DataFrame(bench);bench['cost_assumption']=np.where(bench.benchmark.eq('Strict'),'documented_bounded_regime','last_known_official_listing_continues;no_backdating')
save(bench,'PSA_Service_Cost_Panel.csv','')

# Grade-specific conditional price/fee comparisons; no actual route assumed.
coverage=[];cards=meta.set_index('Sample_ID')
for grade in ['9','10']:
 d=monthly.copy();d['grade']=grade;d['grade_price']=d['psa_'+grade+'_price'];d['dollar_premium']=(d.grade_price-d.raw_price).where(d.grade_price.gt(0)&d.raw_price.gt(0));d['log_grade_price']=d['log_price_'+grade]
 d['past1_grade_return']=d['past1_ret_'+grade];d['past3_grade_return']=d['past3_ret_'+grade];d['past1_raw_return']=d.past1_ret_raw;d['past3_raw_return']=d.past3_ret_raw
 d['past1_grade_updates']=d['past1_updates_'+grade]
 # Unknown/closed fee rows remain in the service panel. They cannot define CCR,
 # so do not replicate every such empty row across 200 cards and two grades.
 d=d.merge(bench[bench.benchmark_usable],on=['date','month','month_id','anchor'],how='inner',validate='many_to_many')
 eligibility=d.eligibility.fillna('').str.lower();names=d.offer_name.fillna('').str.lower()
 excluded=names.str.contains('sports|vintage|nfl|star wars|one piece|1950',regex=True)&~names.str.contains('non-sports|tcg',regex=True)
 excluded|=eligibility.str.contains('all sports|pro football|sports cards only|major league baseball|star wars cards only|only one piece',regex=True)
 excluded&=~names.str.contains('tcg|non-sports|pokémon|pokemon',regex=True)
 # For all-sports older specials and known non-Pokemon IPs, exclusion is explicit.
 excluded|=names.str.contains('star wars|one piece|1950',regex=True)
 d['card_category_eligible']=~excluded
 restriction=(d.eligibility.fillna('')+' '+d.offer_name.fillna('')).str.lower()
 restricted_year=restriction.str.contains(r'(?:199[7-9]|20\d{2})\s*(?:-|–|to)\s*(?:present|202\d)|2022\s*(?:&|and)\s*2023|1996\s*[-–]\s*2022',regex=True)
 # Release year is not a field in the final manifest. Do not silently make
 # 2000/2020-present specials available to vintage cards without that field.
 d['release_year_status']=np.where(restricted_year,'required_release_year_unobserved','no_additional_unverified_release_year_restriction')
 d['value_cap_known']=d.max_value_usd.notna()|d.value_floor_usd.notna()
 inrange=(d.max_value_usd.isna()|d.grade_price.le(d.max_value_usd))&(d.value_floor_usd.isna()|d.grade_price.ge(d.value_floor_usd))
 d['market_value_proxy_in_range']=inrange&d.value_cap_known
 cc=d.membership.fillna('').str.contains('Collectors Club',case=False)
 qty=d.min_cards.fillna(0).gt(0)
 incomplete=d.membership.isna()|d.membership.fillna('').isin(['not_stated','not_stated_in_snapshot'])|d.minimum_condition.isna()
 d['eligibility_status']=np.select([~d.benchmark_usable.fillna(False),excluded,restricted_year,~d.value_cap_known,~inrange,cc|qty,incomplete],['benchmark_unavailable','category_ineligible','release_year_unobserved','value_range_unknown','market_value_proxy_outside_range','conditional_membership_or_batch','conditional_incomplete_qualification'],default='conditional_value_proxy_only')
 d['actual_submission_eligibility_observed']=False
 d['analysis_eligible']=d.benchmark_usable.fillna(False)&~excluded&~restricted_year&d.market_value_proxy_in_range&d.dollar_premium.notna()&d.official_fee_usd.gt(0)&d.fee_basis.eq('per_card')
 d['CCR']=(d.dollar_premium/d.official_fee_usd).where(d.dollar_premium.notna()&d.official_fee_usd.gt(0)&d.fee_basis.eq('per_card'))
 d['Margin']=(d.dollar_premium-d.official_fee_usd).where(d.CCR.notna());d['under_fee']=d.Margin.le(1e-8).astype(float).where(d.Margin.notna());d['at_fee']=d.Margin.abs().le(1e-8).astype(float).where(d.Margin.notna())
 coverage.append(d)
coverage=pd.concat(coverage,ignore_index=True)
keys=['Sample_ID','grade','service_offer_id','benchmark','anchor']
lag=coverage[keys+['month_id','CCR','dollar_premium','official_fee_usd','analysis_eligible']].copy();lag['month_id']+=1
lag=lag.rename(columns={c:'lag1_'+c for c in ['CCR','dollar_premium','official_fee_usd','analysis_eligible']})
coverage=coverage.merge(lag,on=keys+['month_id'],how='left',validate='one_to_one')
both=coverage.analysis_eligible&coverage.lag1_analysis_eligible.fillna(False)
coverage['delta_CCR']=(coverage.CCR-coverage.lag1_CCR).where(both)
coverage['delta_CCR_premium_component']=((coverage.dollar_premium-coverage.lag1_dollar_premium)/coverage.official_fee_usd).where(both)
coverage['delta_CCR_fee_component']=(coverage.lag1_dollar_premium*(1/coverage.official_fee_usd-1/coverage.lag1_official_fee_usd)).where(both)
coverage['premium_100']=coverage.dollar_premium/100;coverage['margin_100']=coverage.Margin/100;coverage['positive_margin_100']=coverage.margin_100.clip(lower=0)
assert not coverage.duplicated(keys+['month_id']).any()
assert np.allclose(coverage.delta_CCR,coverage.delta_CCR_premium_component+coverage.delta_CCR_fee_component,equal_nan=True)
for h in [1,3,6]:
 for metric in ['return','decline','downside','premium_change']:
  coverage[f'f{h}_{metric}']=np.where(coverage.grade.eq('9'),coverage[f'f{h}_{metric}_9'],coverage[f'f{h}_{metric}_10'])
 coverage[f'f{h}_endpoint_price_changed']=np.where(coverage.grade.eq('9'),coverage[f'f{h}_price_changed_9'],coverage[f'f{h}_price_changed_10'])
cols=['Sample_ID','PSA_Spec_ID','Category','Language','Pair_ID','Card_Title','Set','PokeDATA_URL','date','month','month_id','anchor','grade','service_offer_id','service','offer_name','offer_type','benchmark','raw_price','grade_price','dollar_premium','official_fee_usd','CCR','Margin','under_fee','at_fee','analysis_eligible','eligibility_status','actual_submission_eligibility_observed','card_category_eligible','release_year_status','market_value_proxy_in_range','max_value_usd','value_floor_usd','value_term','membership','min_cards','eligibility','exclusions','availability_status','fee_basis','fee_source_record_id','fee_source_id','fee_source_time','qualification_source_record_id','reason','delta_CCR','delta_CCR_premium_component','delta_CCR_fee_component','total_pop','psa_9_pop','psa_10_pop','pop_event_utc','pop_state_age_days']
save(coverage[cols+['source_fee_basis']],'Price_Cost_Coverage.csv','')
coverage.to_pickle(OUT/'data/model_panel.pkl.gz',compression={'method':'gzip','compresslevel':6})
save(monthly.groupby(['Sample_ID','anchor']).agg(first_month=('date','min'),last_month=('date','max'),actual_price_months=('date','count'),total_pop_months=('total_pop','count')).reset_index(),'monthly_card_coverage.csv')
dump('preparation_audit.json',dict(protocol=frozen(),cards=200,monthly_base_rows=len(monthly),benchmarks=len(bench),cost_coverage_rows=len(coverage),eligible_rows=int(coverage.analysis_eligible.sum()),eligible_cards=int(coverage.loc[coverage.analysis_eligible,'Sample_ID'].nunique()),price_interpolation=False,pop_no_future_information=True,all_grades_original_total_exact=True,first_date=monthly.date.min(),last_date=monthly.date.max(),standard_services=standard,offers=len(allkeys),actual_submission_route_observed=False))
print('Monthly panel and benchmark prepared:',len(monthly),len(coverage),'rows',flush=True)
