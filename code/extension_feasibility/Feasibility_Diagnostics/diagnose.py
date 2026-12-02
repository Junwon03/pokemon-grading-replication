"""Read-only feasibility checks. No future price differences or statistical tests."""
from pathlib import Path
from hashlib import file_digest
from collections import Counter
import json
import runpy
import os
import numpy as np
import pandas as pd

out=Path(__file__).resolve().parent
root=Path(os.environ.get('POKEMON_WORKSPACE',str(Path.cwd()))).resolve()
desktop=Path('@DESKTOP@')
data=desktop/'pokedata_research'
manudir=desktop/'Pokemon_Manuscript_v5'
cost=data/'Pokemon_Cost_Floor_Analysis_2026-11-14'
ar=root/'outputs/Pokemon_Cost_Approach_2026-11-19'
wc=root/'work/within_card_feasibility_2026-11-24'
fee_root=data/'PSA_Historical_Grading_Fees_2022_2026'
bep=root/'outputs/Pokemon_PSA10_Breakeven_2026-11-19/BreakEven_Card_Month.csv'
metadata=root/'outputs/Pokemon_Heterogeneity_Analysis/Metadata_Support.csv'
manifest=data/'Pokemon_Sample_Master_200_Revised_2026-11-14.csv'
pricefile=data/'PokeDATA_200_History_2026-11-13/02_combined/price_history.csv'
H=28
def digest(path):
    with Path(path).open('rb') as f:
        return file_digest(f,'sha256').hexdigest()

def write(rows,name):
    pd.DataFrame(rows).to_csv(out/f'{name}.csv',index=False,encoding='utf-8-sig')

assert digest(out/'Diagnostic_Rules_Frozen.md')==(out/'Diagnostic_Rules_Frozen.sha256').read_text().split()[0]
assert digest(wc/'Protocol.md')==(wc/'Protocol.sha256').read_text().split()[0]
assert digest(ar/'approach.py')==(ar/'Feasibility_Code_Freeze.sha256').read_text().split()[0]
existing=json.loads((ar/'Input_SHA256.json').read_text())
for path,hash_ in existing.items():
    assert digest(path)==hash_,path
pathlist=list(dict.fromkeys([*map(Path,existing), ar/'approach.py',ar/'Strict_Daily_Fee_Support.csv',
    ar/'Approach_Match_Audit.csv',ar/'Approach_Match_Support.csv',wc/'support_audit.json',wc/'Protocol.md',
    bep,metadata,manifest,cost/'data/pop_state_events.csv',fee_root/'PSA_Fee_Changes.csv',fee_root/'PSA_Sources.csv',fee_root/'PSA_Historical_Fees.csv',
    manudir/'Pokemon_CIJ_Manuscript_KO_v7.docx',manudir/'Pokemon_CIJ_Supporting_Information_KO_v1.1.docx',
    desktop/'Pokemon_Research_Master_Dossier_2026-11-19_FINAL.docx']))
before={str(p):digest(p) for p in pathlist}

def month(date):
    return date.dt.to_period('M').astype(str)

def coverage_stats(s):
    if len(s)==0:
        return 0, np.nan
    return s.nunique(), s.value_counts(normalize=True).max()

def standard_diff(a,b):
    if len(a)<2: return np.nan
    diff=a.mean()-b.mean()
    pooled=np.sqrt((a.var(ddof=1)+b.var(ddof=1))/2)
    return diff/pooled if pooled>0 else (0 if diff==0 else np.inf)

def positive_price_keys(wide):
    return {k:set(g.dropna().droplevel('Sample_ID').index)
            for c in ('psa_9_price','psa_10_price')
            for sid,g in wide[c].groupby(level='Sample_ID')
            for k in [(sid,int(c.split('_')[1]))]}

def complete_future(keys,sid,grade,t):
    present=keys[(sid,grade)]
    return all(day in present for day in pd.date_range(t+pd.Timedelta(days=1),periods=H))

frozen=runpy.run_path(str(ar/'approach.py'))
features=frozen['FEATURES']
calipers=frozen['CALIPERS']
p=frozen['read_prices']()
pkeys=positive_price_keys(p)
cutoff=frozen['END']-pd.Timedelta(days=H)
past=frozen['past_panel'](p.loc[p.index.get_level_values('date')<=cutoff])
fees=pd.read_csv(ar/'Strict_Daily_Fee_Support.csv',parse_dates=['date'])
fee=fees.loc[fees.service.eq('Value Bulk')].sort_values('date').copy()
signature=fee[['interval_source_record_id','official_fee_usd','max_value_usd','value_floor_usd']].astype('string').fillna('')
fee['run']=(signature.ne(signature.shift().fillna('')).any(axis=1) | fee.date.diff().dt.days.ne(1)).cumsum()
days=frozen['eligible_days'](past,fee)
days=days.loc[days.date.le(cutoff)].dropna(subset=features).copy()
days['log_raw']=np.log(days.raw)
days['month']=month(days.date)
keys=['Sample_ID','grade','date']
entries={}
rows=[]
for k in [0,.5,1,1.5,2]:
    flag=frozen['with_distance'](days,k).entry
    candidates=days.loc[flag]
    for grade in (9,10):
        group=candidates[candidates.grade.eq(grade)]
        z=frozen['thin_events'](group).reset_index(drop=True)
        assert all(z.date.dt.normalize()==z.date)
        assert z.groupby('Sample_ID').date.diff().dropna().dt.days.gt(H).all()
        entries[k,grade]=z
        months,conc=coverage_stats(z.month)
        counts=z.Sample_ID.value_counts()
        rows.append(dict(k=k,grade=grade,entry_before_spacing=len(group),events=len(z),cards=z.Sample_ID.nunique(),
            months=months,max_month_share=conc,repeat_cards=int(counts.gt(1).sum()),
            events_on_repeat_cards=int(counts[counts.gt(1)].sum()),
            valid_days_28=sum(complete_future(pkeys,x.Sample_ID,grade,x.date) for x in z.itertuples())))
base=pd.concat([entries[1,g] for g in (9,10)])
fv=pd.read_csv(ar/'Approach_Match_Audit.csv',parse_dates=['date'],
    usecols=['event_card','grade','date','fee_multiple','service',*['event_'+name for name in features]])
fv=fv.loc[fv.fee_multiple.eq(1)&fv.service.eq('Value Bulk')].rename(columns={'event_card':'Sample_ID'})
correct=base.merge(fv,on=keys,how='outer',indicator=True,validate='one_to_one')
assert len(correct)==276 and correct._merge.eq('both').all()
assert base.groupby('grade').size().to_dict()=={9:86,10:190}
assert all(np.allclose(correct[c],correct['event_'+c],rtol=0,atol=1e-10) for c in features)
write(rows,'A_Event_Counts')
distribution=[]
eventmo=[]
for (k,g),z in entries.items():
    for field in ['price','raw',*features]:
        a=z[field].dropna()
        distribution.append(dict(k=k,grade=g,covariate=field,n=len(a),missing=len(z)-len(a),
            minimum=a.min(),p25=a.quantile(.25),median=a.median(),p75=a.quantile(.75),maximum=a.max()))
    for col in ['month','run','F']:
        for grp,n in z[col].value_counts().sort_index().items():
            eventmo.append(dict(k=k,grade=g,group=col,value=grp,events=n))
write(distribution,'A_Covariate_Distributions')
write(eventmo,'A_Events_by_Month_and_Fee')

def match_support(a,b,grade,k,design):
    if design=='same_card':
        pools={key:list(frame.itertuples()) for key,frame in b.groupby(['Sample_ID','run'])}
    else:
        pools={key:list(frame.itertuples()) for key,frame in b.groupby('date')}
    candidates_b=set()
    dest=[]
    per_event=[]
    for x in a.itertuples():
        pool=pools.get((x.Sample_ID,x.run) if design=='same_card' else x.date,[])
        options=[]
        for y in pool:
            gap=abs((y.date-x.date).days)
            if design=='same_card':
                if not 29<=gap<=56: continue
            elif y.Sample_ID==x.Sample_ID:
                continue
            diff=(np.array([getattr(x,c) for c in features])-np.array([getattr(y,c) for c in features]))/calipers
            if np.abs(diff).max()<=1:
                options.append((float(diff@diff),gap,y.date,y.Sample_ID,y.Index,y))
                candidates_b.add(y.Index)
        per_event.append(dict(k=k,grade=grade,design=design,card=x.Sample_ID,anchor=x.date,
                              candidate_count=len(options)))
        if options:
            y=min(options)[-1]
            dest.append((x,y))
    n=len(dest)
    cols=[*features,'log_raw']
    cov={c:standard_diff(pd.Series([getattr(l,c) for l,r in dest],dtype=float),
                         pd.Series([getattr(r,c) for l,r in dest],dtype=float)) for c in cols}
    if n:
        ml,cl=coverage_stats(pd.Series([a.month for a,b in dest]))
        mr,cr=coverage_stats(pd.Series([b.month for a,b in dest]))
    else:
        ml=mr=0;cl=cr=np.nan
    unique_a=len({x.Sample_ID for x,y in dest})
    unique_b=len({y.Sample_ID for x,y in dest})
    support_a=n/len(a) if len(a) else 0
    support_b=len(candidates_b)/len(b) if len(b) else 0
    repeat=n-len({(y.Sample_ID,y.date) for x,y in dest})
    max_smd=max(abs(x) for x in cov.values()) if n>=2 else np.nan
    gates=dict(pairs=n>=30,cards=unique_a>=20 and unique_b>=15,
        rate=support_a>=.5 and support_b>=.5,spread=ml>=8 and mr>=8 and cl<=.3 and cr<=.3,
        balance=pd.notna(max_smd) and max_smd<=.25)
    record=dict(grade=grade,k=k,design=design,actual_events=len(a),phantom_events=len(b),
        actual_with_candidate=n,phantom_with_candidate=len(candidates_b),actual_support=support_a,
        phantom_support=support_b,selected_actual_cards=unique_a,selected_phantom_cards=unique_b,
        actual_months=ml,phantom_months=mr,max_actual_month=cl,max_phantom_month=cr,
        max_abs_smd=max_smd,control_reuse_extra=repeat,complete_price_windows=sum(
            complete_future(pkeys,x.Sample_ID,grade,x.date) and complete_future(pkeys,y.Sample_ID,grade,y.date)
            for x,y in dest),pass_all=all(gates.values()),failed=','.join(k for k,v in gates.items() if not v))
    balances=[dict(grade=grade,k=k,design=design,covariate=c,smd=v) for c,v in cov.items()]
    return record, balances, per_event

overlap=[]
balanced=[]
matches=[]
per=[]
for grade in (9,10):
    actual=entries[1,grade]
    for k in [0,.5,1.5,2]:
        ph=entries[k,grade]
        m=actual[['Sample_ID','date']].merge(ph[['Sample_ID','date']],on='Sample_ID',suffixes=('_a','_b'))
        dt=(m.date_a-m.date_b).dt.days.abs()
        hit=m[dt.le(H)]
        overlap.append(dict(grade=grade,k=k,actual_events=len(actual),phantom_events=len(ph),
            same_card_grade_day_pairs=int(dt.eq(0).sum()),same_card_grade_window_pairs=len(hit),
            actual_events_with_overlap=len(hit[['Sample_ID','date_a']].drop_duplicates()),
            phantom_events_with_overlap=len(hit[['Sample_ID','date_b']].drop_duplicates())))
        for design in ('same_card','same_day'):
            m,c,pe=match_support(actual,ph,grade,k,design)
            matches.append(m);balanced.extend(c);per.extend(pe)
write(overlap,'A_Window_Overlap')
write(matches,'A_Support')
write(balanced,'A_Matched_Balance')
write(per,'A_Per_Actual_Event_Candidates')

old=json.loads((wc/'support_audit.json').read_text())
assert old['protocol_sha256']==digest(wc/'Protocol.md')
for source,h in old['source_sha256'].items():
    # Moving the former manuscript does not affect its stored analysis inputs.
    if Path(source).is_file(): assert digest(source)==h,source
oldrows=pd.DataFrame(old['records'])
assert len(oldrows)==276
bkeys=oldrows.assign(date=pd.to_datetime(oldrows.date)).rename(columns={'card':'Sample_ID'})
assert len(base.merge(bkeys[keys],on=keys,validate='one_to_one'))==276
bsummary=[]
bbal=[]
for g in (9,10):
    detail=old['results'][str(g)]
    selected=oldrows[(oldrows.grade.eq(g))&oldrows.control_date.notna()]
    assert len(selected)==detail['n']
    outcomes=[complete_future(pkeys,x.card,g,pd.Timestamp(x.date)) and
              complete_future(pkeys,x.card,g,pd.Timestamp(x.control_date)) for x in selected.itertuples()]
    bsummary.append(dict(grade=g,events=detail['events'],cards=detail['event_cards'],**detail['any_by_stage'],
        **{'links_'+k:v for k,v in detail['candidate_count_each_stage'].items()},matched=len(selected),
        selected_cards=detail['matched_cards'],complete_positive_windows=sum(outcomes),
        min_gap=detail['gap_min_median_max'][0],median_gap=detail['gap_min_median_max'][1],
        max_gap=detail['gap_min_median_max'][2],event_months=len(detail['months']),
        control_months=len(detail['control_months']),max_event_month_share=detail['max_event_month_share'],
        max_control_month_share=detail['max_control_month_share'],
        overlap_across_pairs=detail['overlap_pairs_distinct'],overlap_affected_pairs=detail['overlap_pairs_affected'],
        overlap_future_with_later_pre_history=detail['prehistory_overlap_n'],overlap_pre_history_median=detail['prehistory_overlap_median'],
        distinct_controls=detail['control_counts_unique'],reused_control_dates=detail['control_counts_reused'],
        controls_reused_extra=len(selected)-detail['control_counts_unique'],support=detail['supported']))
    bbal.extend(dict(grade=g,covariate=k,smd=v) for k,v in detail['balance'].items())
write(bsummary,'B_Frozen_Within_Card_Support')
write(bbal,'B_Frozen_Balance')
write(oldrows.to_dict('records'),'B_Frozen_Per_Event_Candidate_Counts')

d=pd.read_csv(bep,usecols=['Sample_ID','month','date','raw_price','official_fee_usd','fee_source_record_id'])
assert (d.Sample_ID.nunique(),len(d),d.month.nunique())==(170,1982,13)
m=pd.read_csv(manifest,usecols=['Sample_ID','Language','Category','Pair_ID','PSA_Spec_ID'],dtype={'PSA_Spec_ID':str})
assert len(m)==200 and not m.Sample_ID.duplicated().any()
md=pd.read_csv(metadata,usecols=['Sample_ID','PSA_Spec_ID','release_year_proxy','year_conflict'],dtype={'PSA_Spec_ID':str})
assert md.set_index('Sample_ID').PSA_Spec_ID.eq(m.set_index('Sample_ID').PSA_Spec_ID).all()
d=d.merge(m,on='Sample_ID',validate='many_to_one').merge(md,on=['Sample_ID','PSA_Spec_ID'],validate='many_to_one')
d['Era']=np.select([d.year_conflict|d.release_year_proxy.isna(),d.release_year_proxy.lt(2010),
                        d.release_year_proxy.lt(2020)],
                       ['unknown','before_2010','2010_2019'],default='2020_later')
d['Raw_band']=pd.cut(d.raw_price,[0,25,100,250,np.inf],right=False,labels=['<25','25–<100','100–<250','250+'])
d['Language_category']=d.Language+' '+d.Category
rows=[]
for group in ('Language','Category','Language_category','Era','Raw_band','official_fee_usd'):
    for value,z in d.groupby(group,observed=True):
        rows.append(dict(variable=group,group=str(value),cards=z.Sample_ID.nunique(),card_months=len(z),
          months=z.month.nunique(),raw_median=z.raw_price.median(),
          row_minimum_descriptive=z.Sample_ID.nunique()>=20 and len(z)>=100))
write(rows,'C_Subgroup_Support')
general=m[m.Category.eq('General')].dropna(subset=['Pair_ID'])
valid=general.groupby('Pair_ID').Language.agg(list)
valid=valid[valid.apply(lambda value:sorted(value)==['EN','JP'])]
assert len(valid)==85
pair=d[(d.Pair_ID.isin(valid.index))&d.Category.eq('General')]
ever=pair.groupby('Pair_ID').Language.nunique()
pivot=pair.pivot(index=['Pair_ID','month','official_fee_usd'],columns='Language',values='raw_price')
both=pivot.dropna()
ratio=both.EN/both.JP
rr=dict(manifest_pairs=85,both_languages_ever=int(ever.eq(2).sum()),both_languages_same_month_pairs=both.reset_index().Pair_ID.nunique(),
        same_month_pair_months=len(both),months=both.reset_index().month.nunique(),
        median_EN_Raw=both.EN.median(),median_JP_Raw=both.JP.median(),median_EN_JP_Raw_ratio=ratio.median(),
        p25_Raw_ratio=ratio.quantile(.25),p75_Raw_ratio=ratio.quantile(.75))
write([rr],'C_Paired_Support')
write(both.reset_index().groupby('month').size().rename('pairs').reset_index(),'C_Paired_Support_by_Month')

pop=pd.read_csv(cost/'data/pop_state_events.csv',usecols=['Sample_ID','pop_event_utc','total_pop'],parse_dates=['pop_event_utc'])
full=pop.groupby('Sample_ID').pop_event_utc.max().rename('last')
first=pop[pop.total_pop.notna()].groupby('Sample_ID').pop_event_utc.min().rename('first')
bounds=pd.concat([first,full],axis=1)
all_dates=pd.date_range(frozen['START'],frozen['END'])
cube=p.reindex(pd.MultiIndex.from_product([m.Sample_ID,all_dates],names=keys[::2])).notna()
vcols=['raw_price','psa_9_price','psa_10_price']
cube['prices_all']=cube[vcols].all(axis=1)
dts=cube.index.get_level_values('date')
ts=pd.Series(dts,index=cube.index)
low=cube.index.get_level_values('Sample_ID').map(bounds['first'])
high=cube.index.get_level_values('Sample_ID').map(bounds['last'])
cube['pop_asof_support']=ts.ge(low)&ts.le(high)
cube['joint']=cube['pop_asof_support']&cube['prices_all']
availability=cube.groupby(level='date').sum()
panel=pd.read_csv(cost/'PSA_Service_Cost_Panel.csv',low_memory=False,parse_dates=['date'])
pstd=panel[panel.benchmark.eq('Strict')&panel.anchor.eq('month_end')&panel.offer_type.eq('standard')].copy()
pstd['price_and_value_evidence']=pstd.benchmark_usable & (pstd.max_value_usd.notna()|pstd.value_floor_usd.notna())
dwindows=[]; dsupport=[]; trade_timeline=[]
changes=pd.read_csv(fee_root/'PSA_Fee_Changes.csv')
sids=pd.read_csv(fee_root/'PSA_Sources.csv').set_index('source_id')
for sid in ('S007','S015','F001','E001','S004','S010','S008','S009','S005','A033','A042','A047','A048'):
    row=sids.loc[sid]
    assert digest(fee_root/row.local_evidence)==row.sha256,sid
dates=['2025-01-17','2025-09-25','2026-02-10','2026-05-14','2026-05-18','2026-06-02','2025-04-08','2026-09-09','2026-10-29']
calendar=pd.date_range(all_dates.min(),all_dates.max(),freq='ME')
for idx,date in enumerate(dates):
    t=pd.Timestamp(date)
    ch=changes[changes.event_date.eq(date)&changes.event_date_status.eq('official_exact')]
    assert len(ch)>0
    trade_timeline.extend(ch.to_dict('records'))
    for side,delta in [('pre',-1),('post',1)]:
        win=pd.date_range(t-pd.Timedelta(days=28), t-pd.Timedelta(days=1)) if delta<0 else pd.date_range(t+pd.Timedelta(days=1),t+pd.Timedelta(days=28))
        available=availability.reindex(win).fillna(0).astype(int)
        anchors=calendar[calendar<t][-3:] if delta<0 else calendar[calendar>t][:3]
        amount=pstd.query('service=="Value Bulk" and benchmark_usable')
        value=pstd.query('service=="Value Bulk" and price_and_value_evidence')
        inwin=cube.loc[pd.IndexSlice[:,available.index.intersection(all_dates)],:]
        dwindows.append(dict(date=date,is_primary=idx<6,side=side,window_start=win.min(),window_end=win.max(),
            window_dates_in_sample=len(available.index.intersection(all_dates)),raw_carddays=int(available.raw_price.sum()),psa9_carddays=int(available.psa_9_price.sum()),
            psa10_carddays=int(available.psa_10_price.sum()),all_three_price_carddays=int(available.prices_all.sum()),
            pop_carddays=int(available.pop_asof_support.sum()),all_three_and_POP_carddays=int(available.joint.sum()),
            all_price_any_cards=int(inwin[inwin.prices_all].index.get_level_values('Sample_ID').nunique()),
            joint_any_cards=int(inwin[inwin.joint].index.get_level_values('Sample_ID').nunique()),
            strict_daily_value_bulk_dates=len(win.intersection(fee.date)),
            month_end_dates_in_sample=len(anchors),month_end_joint_cardrows=int(availability.reindex(anchors).joint.sum()),
            value_bulk_fee_month_ends=len(anchors.intersection(amount.date)),value_bulk_fee_value_month_ends=len(anchors.intersection(value.date))))
        services=sorted(set(ch.service)|{'Value Bulk'})
        for service in services:
            z=pstd.query('service==@service and date in @anchors')
            dsupport.append(dict(date=date,side=side,service=service,
                nominal_monthends=';'.join(t.strftime('%Y-%m-%d') for t in anchors),
                strict_fee_dates=int(z.benchmark_usable.sum()),strict_fee_value_dates=int(z.price_and_value_evidence.sum())))
write(dwindows,'D_Policy_Window_Observability')
write(dsupport,'D_Service_Month_End_Support')
write(trade_timeline,'D_Official_Policy_Changes')

# Preserve the qualifying official notice and snapshot rows as separate observations.
# Never carry an archived maximum, membership term, or time estimate to a new date.
condition_sources = ('S007','A033','F001','E001','A042','S004','A047','S010','S008','A048','S009','S005')
conditions = pd.read_csv(fee_root/'PSA_Historical_Fees.csv',dtype=str,keep_default_na=False)
conditions = conditions.loc[conditions.source_id.isin(condition_sources)&conditions.offer_type.eq('standard')]
columns = ['record_id','service','record_type','announcement_date','effective_start_date','observed_date',
    'fee_usd','fee_basis','max_value_usd','value_floor_usd','value_term','membership','min_cards',
    'minimum_condition','eligibility','availability','estimated_turnaround','verification_status',
    'source_id','source_url','supporting_source_ids']
write(conditions[columns].to_dict('records'),'D_Official_Service_Conditions')

assert all(digest(path)==h for path,h in before.items())
write([dict(path=p,sha256=h,after_same=True) for p,h in before.items()],'Input_Integrity')
print('PASS: k=1 keys 276 and covariates; B locked keys; C locked cohort; D source hashes; all input hashes preserved.')
print('This run built support only. It did not construct outcome price differences, estimate effects, or compute p-values.')
