from pathlib import Path
import json,hashlib,shutil,sys,datetime
import numpy as np
import pandas as pd

W=Path('@WORKSPACE@')
R=Path('@RESEARCH@')
S=R/'PokeDATA_200_History_2026-11-13'
E=R/'CollectHolo_External_POP_Validation_2026-11-15'
L=R/'PokeDATA_Link_Verification/codex_state'
O=Path('@DESKTOP@/CollectHolo_PokeDATA_Identity_POP_Audit_2026-11-17')
CH=E/'data/CollectHolo_original_psa_population_daily.csv'
SIX=['JP-033','JP-007','JP-008','JP-004','JP-005','JP-001']
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for z in iter(lambda:f.read(2**22),b''):h.update(z)
 return h.hexdigest()
def save(df,name):df.to_csv(O/name,index=False,encoding='utf-8-sig')
def dump(obj,name):(O/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str))
def snapshot():
 roots=[S,E,R/'PokeDATA_Link_Verification',R/'Pokemon_Cost_Floor_Analysis_2026-11-14',R/'Pokemon_Paper_Preparation_2026-11-15',R/'PSA_Historical_Grading_Fees_2022_2026',W/'outputs/pokemon_empirical_2026-11-14',W/'outputs/pokemon_robustness_2026-11-14']
 files=sorted({p for root in roots for p in root.rglob('*') if p.is_file()})
 return pd.DataFrame([dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
def runs(vals,times):
 best_n=0;best_span=0.;count=0;start=None;last_sign=0
 for sign,t in zip(vals,times):
  if not sign:count=0;start=None;last_sign=0;continue
  if sign!=last_sign:count=1;start=t
  else:count+=1
  best_n=max(best_n,count);best_span=max(best_span,(t-start).total_seconds()/86400);last_sign=sign
 return best_n,best_span
def symdiff(c,p):
 den=np.maximum(c,p);return np.divide(np.abs(c-p),den,out=np.zeros(len(c),dtype=float),where=den!=0)

if __name__=='__main__':
 if O.exists() and not (O/'reproducibility/PROTOCOL.md').exists():raise RuntimeError('Output folder exists without this audit marker; do not overwrite')
 for d in ['reproducibility','evidence','data']: (O/d).mkdir(parents=True,exist_ok=True)
 protocol=W/'work/identity_pop_audit/PROTOCOL.md'
 if not (O/'reproducibility/PROTOCOL.md').exists():
  shutil.copy2(protocol,O/'reproducibility/PROTOCOL.md');dump(dict(frozen_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=sha(protocol),prior_six_known=True,external_preregistration=False),'reproducibility/protocol_freeze.json')
 else:assert sha(protocol)==sha(O/'reproducibility/PROTOCOL.md')
 if not (O/'reproducibility/input_hashes_before.csv').exists():save(snapshot(),'reproducibility/input_hashes_before.csv')
 print('Original files sealed',flush=True)
 m=pd.read_csv(E/'Matched_Cards.csv',dtype=str);assert len(m)==182 and m.Sample_ID.nunique()==182 and m.PSA_Spec_ID.nunique()==182
 master=pd.read_csv(S/'00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv',dtype=str);assert len(master)==200
 assert set(m.Sample_ID)<=set(master.Sample_ID)
 shutil.copy2(E/'Matched_Cards.csv',O/'Baseline_182_Cards.csv')
 x=pd.read_csv(CH,dtype={'psa_spec_id':str});assert not x.duplicated(['psa_spec_id','date']).any()
 x['ch_time']=pd.to_datetime(x.recorded_at_utc,utc=True);x['date']=pd.to_datetime(x.date,utc=True)
 assert x.ch_time.dt.normalize().eq(x.date).all()
 mm=m[['Sample_ID','PSA_Spec_ID','Card_Title','Set','Card_Number','Language','Category','PokeDATA_URL']]
 x=x.merge(mm,left_on='psa_spec_id',right_on='PSA_Spec_ID',how='inner',validate='many_to_one').sort_values(['Sample_ID','ch_time'])
 allcomp=[];allstates=[];raw=[];observed=[];metadata=[];checks=[]
 for r in mm.to_dict('records'):
  sid=r['Sample_ID'];p=next((S/'01_cards').glob('*_'+sid));source=p/'raw/population_page_00.json';j=json.loads(source.read_text());a=pd.DataFrame(j['pop_data']);a['t']=pd.to_datetime(a.date,utc=True)
  assert set(j)=={'page','pop_data'} and all(set(v)=={'date','grade','pop'} for v in j['pop_data'])
  assert not a.duplicated(['t','grade']).any()
  for v in a[a.grade.isin([9,10])].to_dict('records'):
   observed.append(dict(Sample_ID=sid,source='PokeDATA',manifest_psa_spec_id=r['PSA_Spec_ID'],psa_spec_id_returned='',source_date_literal=v['date'],time=v['t'],grade=v['grade'],pop=v['pop'],source_file=str(source)))
  wide=a.pivot(index='t',columns='grade',values='pop').sort_index();assert wide.shape[1]==18
  wide=wide.ffill();state=pd.DataFrame({'pd_time':wide.index,'pd_9':wide[9.].values,'pd_10':wide[10.].values,'pd_total':wide.sum(axis=1,min_count=18).values})
  lo=state.loc[state.pd_total.notna(),'pd_time'].min();hi=state.pd_time.max()
  state['Sample_ID']=sid;allstates.append(state)
  c=x[x.Sample_ID.eq(sid)].copy();c=pd.merge_asof(c.sort_values('ch_time'),state.drop(columns='Sample_ID'),left_on='ch_time',right_on='pd_time',direction='backward')
  c['pd_within_window']=c.ch_time.between(lo,hi);c.loc[~c.pd_within_window,['pd_time','pd_9','pd_10','pd_total']]=np.nan
  c['pd_window_first']=lo;c['pd_window_last']=hi;c['pd_event_age_hours']=(c.ch_time-c.pd_time).dt.total_seconds()/3600
  c['ch_total_numeric18']=c[[k for k in c if k.startswith('grade_')]+['psa_9','psa_10']].sum(axis=1)
  assert c.psa_total.eq(c.ch_total_numeric18+c.auth+c.qualified_total).all()
  for grade in [9,10]:
   cc=c[f'psa_{grade}'];pp=c[f'pd_{grade}'];c[f'gap_{grade}']=cc-pp;c[f'absolute_gap_{grade}']=abs(cc-pp)
   c[f'relative_symmetric_{grade}']=np.where(c.pd_within_window,symdiff(cc.to_numpy(),pp.to_numpy()),np.nan)
   c[f'relative_to_CH_{grade}']=abs(cc-pp)/cc.where(cc>0);c[f'relative_to_PD_{grade}']=abs(cc-pp)/pp.where(pp>0)
  # Exact observed calendar endpoints, no missing-day construction.
  for days in [1,7]:
   cols=['date','ch_time','pd_time','psa_9','psa_10','pd_9','pd_10','ch_total_numeric18','pd_total']
   lag=c[cols].copy();lag['date']+=pd.Timedelta(days=days);lag=lag.rename(columns={k:f'lag{days}_{k}' for k in cols if k!='date'})
   c=c.merge(lag,on='date',how='left',validate='one_to_one');c[f'interval_hours_{days}']=(c.ch_time-c[f'lag{days}_ch_time']).dt.total_seconds()/3600
   for grade in [9,10]:
    c[f'ch_delta{days}_{grade}']=c[f'psa_{grade}']-c[f'lag{days}_psa_{grade}'];c[f'pd_delta{days}_{grade}']=c[f'pd_{grade}']-c[f'lag{days}_pd_{grade}'];c[f'delta{days}_gap_{grade}']=c[f'ch_delta{days}_{grade}']-c[f'pd_delta{days}_{grade}']
  allcomp.append(c)
  ch=c.sort_values('ch_time');meta=r|dict(ch_first=ch.ch_time.min(),ch_last=ch.ch_time.max(),ch_rows=len(ch),pd_first=lo,pd_last=hi,pd_raw_records=len(a),pd_response_has_psa_spec_id=any('spec' in k.lower() or 'psa_id' in k.lower() for k in j),pd_spec_id_origin='FINAL_MANIFEST_ASSIGNED_NOT_RETURNED_BY_POP_RESPONSE',pd_original_json=str(source),ch_original_csv=str(CH),pd_json_sha256=sha(source))
  cap=json.loads((p/'capture.json').read_text());meta['pokedata_card_id']=cap.get('pokedata_card_id');meta['pokedata_captured_at']=cap.get('captured_at')
  for grade in [9,10]:
   aa=a[a.grade.eq(grade)].sort_values('t');meta[f'pd_first_grade{grade}_time']=aa.t.iloc[0];meta[f'pd_last_grade{grade}_time']=aa.t.iloc[-1];meta[f'pd_first_grade{grade}_value']=aa['pop'].iloc[0];meta[f'pd_last_grade{grade}_value']=aa['pop'].iloc[-1]
   meta[f'ch_first_grade{grade}_value']=ch[f'psa_{grade}'].iloc[0];meta[f'ch_last_grade{grade}_value']=ch[f'psa_{grade}'].iloc[-1]
  metadata.append(meta)
  if sid in SIX:
   for v in a.to_dict('records'):raw.append(dict(Sample_ID=sid,source='PokeDATA',psa_spec_id_returned='',manifest_psa_spec_id=r['PSA_Spec_ID'],time=v['t'],source_date_literal=v['date'],grade=v['grade'],pop=v['pop'],source_file=str(source)))
   for v in ch.to_dict('records'):
    for g in [9,10]:raw.append(dict(Sample_ID=sid,source='CollectHolo',psa_spec_id_returned=v['psa_spec_id'],manifest_psa_spec_id=r['PSA_Spec_ID'],time=v['ch_time'],source_date_literal=v['recorded_at_utc'],grade=g,pop=v[f'psa_{g}'],source_file=str(CH)))
 comp=pd.concat(allcomp,ignore_index=True).sort_values(['Sample_ID','ch_time']);save(comp,'data/POP_Comparison_All_182.csv');save(pd.DataFrame(metadata),'Card_Source_Metadata.csv');save(pd.DataFrame(raw),'Priority_Six_Original_POP_Records.csv')
 save(pd.DataFrame(observed),'data/PokeDATA_Observed_Events_9_10_All_182.csv')
 save(x[['Sample_ID','psa_spec_id','card_name','card_number','set_name','language','recorded_at_utc','psa_9','psa_10']],'data/CollectHolo_Observed_9_10_All_182.csv')
 old=pd.read_csv(E/'POP_Source_Comparison.csv',dtype={'PSA_Spec_ID':str});old['ch_time']=pd.to_datetime(old.recorded_at_utc,utc=True)
 v=comp.merge(old[['Sample_ID','ch_time','pd_9','pd_10','pd_total']],on=['Sample_ID','ch_time'],suffixes=('','_old'),validate='one_to_one');assert len(v)==len(comp)
 for k in ['pd_9','pd_10','pd_total']:assert np.allclose(v[k],v[k+'_old'],equal_nan=True)
 assert len(comp)==30525 and comp.pd_within_window.sum()==29185
 metrics=[];growth=[]
 for sid,c in comp.groupby('Sample_ID'):
  c=c[c.pd_within_window].sort_values('ch_time')
  for g in [9,10]:
   d=c[f'gap_{g}'];ad=abs(d);rel=c[f'relative_symmetric_{g}'];non=d.ne(0);positive=d.gt(0).mean();negative=d.lt(0).mean();dom=max(positive,negative);nrun,spanrun=runs(np.sign(d),c.ch_time)
   n=len(c);span=(c.ch_time.max()-c.ch_time.min()).total_seconds()/86400;dn=non.sum();nzdom=max(d.gt(0).sum(),d.lt(0).sum())/dn if dn else 0
   sustained=bool(n>=30 and span>=60 and non.mean()>=.8 and dom>=.8 and nzdom>=.9 and ((ad.median()>=20 and rel.median()>=.05) or (ad.median()>=5 and rel.median()>=.2)))
   transient=bool(dn>=3 and (ad.max()>=500 or (ad.max()>=20 and rel.max()>=.5)))
   rr=dict(Sample_ID=sid,grade=g,n=n,first_comparable=c.ch_time.min(),last_comparable=c.ch_time.max(),span_days=span,exact_match_rate=d.eq(0).mean(),mean_absolute_gap=ad.mean(),median_absolute_gap=ad.median(),p95_absolute_gap=ad.quantile(.95),max_absolute_gap=ad.max(),mean_signed_gap=d.mean(),median_signed_gap=d.median(),median_relative_symmetric=rel.median(),mean_relative_symmetric=rel.mean(),p95_relative_symmetric=rel.quantile(.95),max_relative_symmetric=rel.max(),median_relative_CH=c[f'relative_to_CH_{g}'].median(),median_relative_PD=c[f'relative_to_PD_{g}'].median(),CH_mean=c[f'psa_{g}'].mean(),PD_mean=c[f'pd_{g}'].mean(),CH_median=c[f'psa_{g}'].median(),PD_median=c[f'pd_{g}'].median(),nonmatching_rows=int(dn),positive_fraction=positive,negative_fraction=negative,dominant_sign_fraction_all=dom,dominant_sign_fraction_nonzero=nzdom,longest_same_sign_observations=nrun,longest_same_sign_span_days=spanrun,persistent_large_flag=sustained,transient_large_flag=transient)
   metrics.append(rr)
  for days in [1,7]:
   for g in [9,10]:
    z=c.dropna(subset=[f'ch_delta{days}_{g}',f'pd_delta{days}_{g}']);d=z[f'delta{days}_gap_{g}'];cc=z[f'ch_delta{days}_{g}'];pp=z[f'pd_delta{days}_{g}'];corr=cc.corr(pp) if len(z)>1 and cc.std()>0 and pp.std()>0 else np.nan
    growth.append(dict(Sample_ID=sid,grade=g,interval_days=days,n=len(z),exact_match_rate=d.eq(0).mean(),mean_absolute_gap=abs(d).mean(),median_absolute_gap=abs(d).median(),p95_absolute_gap=abs(d).quantile(.95),mean_signed_gap=d.mean(),correlation=corr,CH_decreases=int(cc.lt(0).sum()),PD_decreases=int(pp.lt(0).sum()),median_actual_hours=z[f'interval_hours_{days}'].median()))
 metric=pd.DataFrame(metrics);save(metric,'Card_Grade_POP_Metrics.csv');save(pd.DataFrame(growth),'Card_Grade_Increment_Metrics.csv')
 distribution=[]
 for grade,gg in [('ALL',metric),(9,metric[metric.grade.eq(9)]),(10,metric[metric.grade.eq(10)])]:
  for col in ['exact_match_rate','mean_absolute_gap','median_absolute_gap','median_relative_symmetric','p95_relative_symmetric','dominant_sign_fraction_all','longest_same_sign_span_days']:
   a=gg[col];distribution.append(dict(grade=grade,metric=col,cards=gg.Sample_ID.nunique(),card_grade_rows=len(a),mean=a.mean(),min=a.min(),q05=a.quantile(.05),q25=a.quantile(.25),median=a.median(),q75=a.quantile(.75),q90=a.quantile(.90),q95=a.quantile(.95),q99=a.quantile(.99),max=a.max()))
 save(pd.DataFrame(distribution),'Difference_Distribution.csv')
 priority=metric.groupby('Sample_ID').agg(persistent_large_flag=('persistent_large_flag','max'),transient_large_flag=('transient_large_flag','max'),max_grade_median_relative=('median_relative_symmetric','max'),max_grade_median_absolute=('median_absolute_gap','max'),max_grade_mean_absolute=('mean_absolute_gap','max'),max_grade_p95_relative=('p95_relative_symmetric','max'),max_grade_absolute=('max_absolute_gap','max'),minimum_grade_exact_rate=('exact_match_rate','min')).reset_index().merge(mm,on='Sample_ID')
 priority['specified_six']=priority.Sample_ID.isin(SIX);priority['official_review_required']=priority.specified_six|priority.persistent_large_flag|priority.transient_large_flag
 priority=priority.sort_values(['persistent_large_flag','max_grade_median_relative','max_grade_mean_absolute'],ascending=False);save(priority,'Review_Priority.csv')
 print(priority[priority.official_review_required][['Sample_ID','persistent_large_flag','transient_large_flag','max_grade_median_relative','max_grade_mean_absolute','minimum_grade_exact_rate']].to_string(index=False),flush=True)
 # Joint-state timing, supporting observed-state correspondence only.
 events=[];cardtiming=[]
 for sid,c in comp.groupby('Sample_ID'):
  c=c.sort_values('ch_time');valid=c[c.pd_within_window].copy();p=pd.concat(allstates).query('Sample_ID == @sid').sort_values('pd_time');p=p.dropna(subset=['pd_9','pd_10'])
  ct=c[['ch_time','psa_9','psa_10']].rename(columns={'ch_time':'time','psa_9':'v9','psa_10':'v10'});pt=p[['pd_time','pd_9','pd_10']].rename(columns={'pd_time':'time','pd_9':'v9','pd_10':'v10'})
  def unique_transitions(t):
   a=t.copy();a['pair']=list(zip(a.v9.astype(int),a.v10.astype(int)));a=a[a.pair.ne(a.pair.shift())].copy();cnt=a.pair.value_counts();a=a.iloc[1:];return a[a.pair.map(cnt).eq(1)]
  ce=unique_transitions(ct);pe=unique_transitions(pt);cd={r.pair:r.time for r in ce.itertuples()};pdct={r.pair:r.time for r in pe.itertuples()};bad=valid[valid.psa_9.ne(valid.pd_9)|valid.psa_10.ne(valid.pd_10)];explained=0;lags=[];pairs=set()
  for r in bad.itertuples():
   cp=(int(r.psa_9),int(r.psa_10));pp=(int(r.pd_9),int(r.pd_10));choices=[]
   if cp in pdct:
    lag=(pdct[cp]-r.ch_time).total_seconds()/3600
    if abs(lag)<=72:choices.append((abs(lag),'CH_state_recorded_by_PD',cp,r.ch_time,pdct[cp],lag))
   if pp in cd:
    lag=(cd[pp]-r.ch_time).total_seconds()/3600
    if abs(lag)<=72:choices.append((abs(lag),'PD_state_recorded_by_CH',pp,r.ch_time,cd[pp],lag))
   if choices:
    best=min(choices);explained+=1;lags.append(best[0]);pairs.add(best[2]);events.append(dict(Sample_ID=sid,reference_CH_time=r.ch_time,reference_PD_event_time=r.pd_time,CH9=r.psa_9,CH10=r.psa_10,PD9=r.pd_9,PD10=r.pd_10,correspondence=best[1],matched9=best[2][0],matched10=best[2][1],matched_state_observed_at=best[4],offset_hours=best[5],absolute_offset_hours=best[0],evidence_limit='joint_state_correspondence_not_proof_of_same_certification_event_or_actual_fetch_latency'))
  flag=bool(len(bad)>=5 and len(pairs)>=3 and explained/len(bad)>=.8 and np.quantile(lags,.95)<=72) if len(bad) else False
  cardtiming.append(dict(Sample_ID=sid,mismatch_joint_rows=len(bad),corresponding_rows=explained,corresponding_fraction=explained/len(bad) if len(bad) else np.nan,distinct_matched_pairs=len(pairs),median_abs_offset_hours=np.median(lags) if lags else np.nan,p95_abs_offset_hours=np.quantile(lags,.95) if lags else np.nan,timing_evidence_rule_met=flag))
 save(pd.DataFrame(events),'Observed_State_Timing_Evidence.csv');save(pd.DataFrame(cardtiming),'Card_Timing_Summary.csv')
 dump(dict(cards=182,original_CH_rows=len(x),comparable_rows=int(comp.pd_within_window.sum()),baseline_exact_numeric_reproduction=True,official_review_cards=priority.loc[priority.official_review_required,'Sample_ID'].tolist(),persistent_large_cards=priority.loc[priority.persistent_large_flag,'Sample_ID'].tolist(),timing_rule_cards=[r['Sample_ID'] for r in cardtiming if r['timing_evidence_rule_met']],no_regressions=True),'reproducibility/preparation_validation.json')
 print('Prepared, no regressions',flush=True)
