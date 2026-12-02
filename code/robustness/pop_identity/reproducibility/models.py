from common import *
import warnings,time,gzip,csv
from scipy.stats import t as student_t
from statsmodels.stats.multitest import multipletests
from linearmodels.panel import PanelOLS

assert sha(O/'reproducibility/PROTOCOL.md')==json.loads((O/'reproducibility/protocol_freeze.json').read_text())['sha256']
def prior(name):
 p=O/name
 return pd.read_csv(p).to_dict('records') if p.exists() and p.stat().st_size>5 else []
ROWS=prior('tables/all_new_coefficients.csv');STATUS=prior('tables/model_status.csv');PART=prior('tables/model_card_participation.csv');NUIS=prior('tables/trend_nuisance_coefficients.csv')
WARN=json.loads((O/'reproducibility/model_warnings.json').read_text()) if (O/'reproducibility/model_warnings.json').exists() else []
def checkpoint():
 for rows,name in [(ROWS,'all_new_coefficients'),(STATUS,'model_status'),(PART,'model_card_participation'),(NUIS,'trend_nuisance_coefficients')]:
  if rows:save(pd.DataFrame(rows),f'tables/{name}.csv')
 dump(WARN,'reproducibility/model_warnings.json')

def fit(group,sample,variant,model,source,y,x,data,trend=False,origin='2022-03-09',expected_hash=None):
 start=time.time();ss=data.dropna(subset=[y]+x).sort_values(['Sample_ID','date']).set_index(['Sample_ID','date'])
 ent=ss.index.get_level_values(0);dt=ss.index.get_level_values(1);E0=ent.nunique();T0=dt.nunique();n=len(ss)
 key='|'.join(map(str,[group,sample,variant,model,source]))
 sh=hashlib.sha256('\n'.join(ent+'|'+dt.strftime('%Y-%m-%d')).encode()).hexdigest()
 if expected_hash:assert sh==expected_hash
 pp=ss[[y]+[v for v in ['raw_price','psa_9_price','psa_10_price','prem9','prem10'] if v in ss and v!=y]].copy()
 pricehash=hashlib.sha256(pd.util.hash_pandas_object(pp,index=True).to_numpy().tobytes()).hexdigest()
 info=dict(run_key=key,group=group,sample=sample,variant=variant,model=model,source=source,outcome=y,n=n,cards=E0,dates=T0,date_first=str(dt.min().date()),date_last=str(dt.max().date()),sample_sha256=sh,price_outcome_controls_sha256=pricehash,card_trends=trend,cluster1='card',cluster2='date',df_cluster=min(E0,T0)-1)
 done=[r for r in STATUS if r['run_key']==key]
 if done:
  assert done[0]['sample_sha256']==sh and int(done[0]['n'])==n
  log('Checkpoint retained '+key);return
 if group=='external' and (n<300 or E0<30 or T0<(20 if variant=='weekly_sunday' else 60)):
  STATUS.append(info|dict(status='not_estimated',reason='below_original_protocol_minimum'));checkpoint();return
 X=ss[x].copy();ref=''
 if trend:
  dummy=pd.get_dummies(ent,dtype=float).iloc[:,1:];ref=sorted(ent.unique())[0]
  clock=(dt-pd.Timestamp(origin)).days.to_numpy(dtype=float)/365.25
  tr=pd.DataFrame(dummy.to_numpy()*clock[:,None],index=ss.index,columns=['trend_'+str(c) for c in dummy.columns]);X=pd.concat([X,tr],axis=1)
 info['trend_reference_card']=ref
 clusters=pd.DataFrame({'card':pd.factorize(ent)[0],'date':pd.factorize(dt)[0]},index=ss.index)
 try:
  with warnings.catch_warnings(record=True) as caught:
   warnings.simplefilter('always')
   res=PanelOLS(ss[y],X,entity_effects=True,time_effects=True,drop_absorbed=True).fit(cov_type='clustered',clusters=clusters,debiased=True,group_debias=True,low_memory=True)
  WARN.extend(info|dict(message=str(z.message)) for z in caught)
  q=student_t.ppf(.975,info['df_cluster'])
  for term,b in res.params.items():
   v=res.cov.loc[term,term];se=np.sqrt(v) if v>=0 else np.nan;pv=2*student_t.sf(abs(b/se),info['df_cluster']) if se>0 else np.nan
   row=info|dict(term=term,coefficient=b,cluster_se=se,ci95_low=b-q*se,ci95_high=b+q*se,p_value=pv,negative_cluster_variance=bool(v<0),focal=term in ['pop','log_total_pop','g1_total_pop','g_week_total_pop'])
   (NUIS if term.startswith('trend_') else ROWS).append(row)
  STATUS.append(info|dict(status='estimated',reason='',df_resid=res.df_resid,seconds=time.time()-start))
  ns=pd.Series(ent).value_counts()
  for sid,nn in ns.items():PART.append(dict(run_key=key,group=group,sample=sample,variant=variant,model=model,source=source,Sample_ID=sid,n=int(nn)))
 except Exception as exc:
  STATUS.append(info|dict(status='not_estimated',reason=type(exc).__name__+': '+str(exc)))
  checkpoint();raise
 checkpoint();log(f'{key}: N={n}, cards={E0}, dates={T0}, seconds={time.time()-start:.1f}')

def external():
 d=pd.read_csv(E/'Matched_Price_POP_Panel.csv',parse_dates=['date'],dtype={'Sample_ID':str,'PSA_Spec_ID':str})
 assert not d.duplicated(['Sample_ID','date']).any()
 sources=['PD_numeric18','CH_numeric18','CH_reported_total'];specs=[]
 for g in ['9','10']:
  specs.extend([('L'+g,'prem'+g,'log',[]),('D'+g,'d_prem'+g,'growth',[]),('V'+g,'vol30_'+g,'log',['prem9','prem10']),('GV'+g,'vol30_'+g,'growth',['prem9','prem10'])])
  for h in [1,7,30]:specs.append((f'R{g}_{h}d',f'return{h}_{g}','growth',['prem9','prem10']))
 tasks=[('daily',s,False) for s in specs]+[('card_trends',s,True) for s in specs if s[0] in ['L9','L10','V9','V10']]+[('weekly_sunday',s,False) for s in specs if s[0] in ['L9','L10','V9','V10']]
 keyrows=[]
 for sample,dat in [(182,d),(173,d[~d.Sample_ID.isin(HOLD)])]:
  assert dat.Sample_ID.nunique()==sample
  for variant,(model,y,kind,controls),trend in tasks:
   base=dat if variant!='weekly_sunday' else dat[dat.date.dt.dayofweek.eq(6)]
   base=base.dropna(subset=[y]+controls+[f'{kind}_{s}' for s in sources]).sort_values(['Sample_ID','date'])
   h=hashlib.sha256('\n'.join(base.Sample_ID+'|'+base.date.dt.strftime('%Y-%m-%d')).encode()).hexdigest()
   for sid,dd in base[['Sample_ID','date']].itertuples(index=False,name=None):keyrows.append((sample,variant,model,sid,str(dd.date())))
   for source in sources:
    dd=base.copy();dd['pop']=dd[f'{kind}_{source}']
    fit('external',sample,variant,model,source,y,['pop']+controls,dd,trend,'2026-04-01',h)
 with gzip.open(O/'data/external_model_sample_keys.csv.gz','wt',encoding='utf-8',newline='') as f:
  w=csv.writer(f);w.writerow(['sample','variant','model','Sample_ID','date']);w.writerows(keyrows)
 rr=pd.DataFrame(ROWS);rr=rr[rr.group.eq('external')&rr.focal]
 for sample in [182,173]:
  mask=rr['sample'].eq(sample);assert mask.sum()==66 and rr.loc[mask,'p_value'].notna().all()
  rr.loc[mask,'p_holm']=multipletests(rr.loc[mask,'p_value'],method='holm')[1]
 rr['holm_family']='external_original_66';rr['holm_family_size']=66
 save(rr,'tables/external_full_66_by_sample.csv')
 status=pd.DataFrame(STATUS).query("group == 'external'")
 assert status.groupby(['sample','variant','model']).sample_sha256.nunique().eq(1).all()
 assert status.groupby(['sample','variant','model']).price_outcome_controls_sha256.nunique().eq(1).all()
 old=pd.read_csv(E/'tables/paired_source_regressions.csv');fresh=rr[rr['sample'].eq(182)]
 z=old.merge(fresh,on=['variant','model','source','term'],suffixes=('_old','_new'),validate='one_to_one')
 assert len(z)==66
 err=[]
 for field in ['coefficient','cluster_se','ci95_low','ci95_high','p_value','p_holm']:
  delta=abs(z[field+'_old']-z[field+'_new']);assert delta.max()<1e-7,(field,delta.max())
  err.append(dict(group='external182',field=field,max_abs_error=delta.max(),rows=len(z)))
 assert z.n_old.eq(z.n_new).all() and z.cards_old.eq(z.cards_new).all() and z.sample_sha256_old.eq(z.sample_sha256_new).all()
 save(pd.DataFrame(err),'reproducibility/external182_reproduction.csv')
 log('External66 family reproduced and all matched-source samples/prices verified')

def long_panel():
 def read(name):return pd.read_csv(T/'data'/name,parse_dates=['date'],dtype={'Sample_ID':str,'PSA_Spec_ID':str},low_memory=False)
 event=read('event_panel_with_update_metrics.csv');week=read('weekly_sunday_actual_prices_restored_pop.csv');wed=read('weekly_wednesday_actual_prices_restored_pop.csv');bridge=read('event_dates_pop_asof_price_timestamp.csv')
 old=pd.read_csv(T/'tables/regression_all_coefficients.csv')
 samples=pd.read_csv(T/'tables/model_samples.csv')
 assert len(samples)==49
 common=event.dropna(subset=['log_raw_price','log_psa_9_price','log_psa_10_price','log_total_pop'])
 for sr in samples.itertuples():
  variant=sr.variant;model=sr.model;y=sr.outcome
  gr=old[old.variant.eq(variant)&old.model.eq(model)];x=gr.term.tolist();assert x
  trend=variant in ['card_trends','price_decomposition_trends']
  if variant=='event_baseline' or variant=='card_trends':dat=event
  elif variant in ['price_decomposition','price_decomposition_trends']:dat=common
  elif variant in ['price_updated_dates','update_conditional_min5','update_conditional_min10']:
   k=model[1:];dat=event[event['updated_'+k].fillna(False).astype(bool)]
  elif variant=='weekly_sunday':dat=week
  elif variant=='weekly_pop_event_within_30d':dat=week[week.pop_state_age_days.le(30)]
  elif variant=='weekly_wednesday':dat=wed
  elif variant=='event_price_timestamp_pop':dat=bridge
  else:raise ValueError(variant)
  # Reproduce the original15 and three original trend targets at200 cards;
  # all49 designs at191 are needed to preserve original15/40 Holm families.
  if variant in ['event_baseline','card_trends']:
   fit('long',200,variant,model,'PokeDATA',y,x,dat,trend)
  fit('long',191,variant,model,'PokeDATA',y,x,dat[~dat.Sample_ID.isin(HOLD)],trend)
 for sample,dat in [(200,event),(191,event[~event.Sample_ID.isin(HOLD)])]:
  fit('long',sample,'requested_V9_card_trends','V9','PokeDATA','vol30_9',['log_total_pop','prem9','prem10'],dat,True)
 rr=pd.DataFrame(ROWS);rr=rr[rr.group.eq('long')].copy();rr['p_holm']=np.nan;rr['holm_family']='';rr['holm_family_size']=np.nan
 for sample in [200,191]:
  main=rr['sample'].eq(sample)&rr.variant.eq('event_baseline');assert main.sum()==15
  rr.loc[main,'p_holm']=multipletests(rr.loc[main,'p_value'],method='holm')[1];rr.loc[main,'holm_family']='long_original_15';rr.loc[main,'holm_family_size']=15
  add=rr['sample'].eq(sample)&~rr.variant.isin(['event_baseline','requested_V9_card_trends'])&rr.term.isin(['log_total_pop','g_week_total_pop'])
  if sample==191:
   assert add.sum()==40 and rr.loc[add,'p_value'].notna().all()
   rr.loc[add,'p_holm']=multipletests(rr.loc[add,'p_value'],method='holm')[1];rr.loc[add,'holm_family']='long_original_additional_40';rr.loc[add,'holm_family_size']=40
  else:
   for idx,row in rr[add].iterrows():
    v=old[old.variant.eq(row.variant)&old.model.eq(row.model)&old.term.eq(row.term)].iloc[0]
    rr.at[idx,'p_holm']=v.p_holm_additional_40;rr.at[idx,'holm_family']='long_original_additional_40';rr.at[idx,'holm_family_size']=40
 diag=rr.variant.eq('requested_V9_card_trends')&rr.term.eq('log_total_pop');assert diag.sum()==2
 rr.loc[diag,'p_holm']=multipletests(rr.loc[diag,'p_value'],method='holm')[1];rr.loc[diag,'holm_family']='requested_V9_trend_diagnostic_2_NOT_original';rr.loc[diag,'holm_family_size']=2
 save(rr,'tables/long_all_reestimated_coefficients.csv')
 check=rr[rr['sample'].eq(200)&~rr.variant.eq('requested_V9_card_trends')].merge(old,on=['variant','model','term'],suffixes=('_new','_old'),validate='one_to_one')
 assert len(check)==len(old[old.variant.isin(['event_baseline','card_trends'])])
 err=[]
 for field in ['coefficient','cluster_se','ci95_low','ci95_high','p_value']:
  delta=abs(check[field+'_old']-check[field+'_new']);assert delta.max()<1e-7,(field,delta.max())
  err.append(dict(group='long200',field=field,max_abs_error=delta.max(),rows=len(check)))
 assert check.n_old.eq(check.n_new).all() and check.cards_old.eq(check.cards_new).all()
 save(pd.DataFrame(err),'reproducibility/long200_reproduction.csv')
 log('Long original15 and original40 families preserved; requested V9 trends separately tagged')

if __name__=='__main__':
 external();long_panel();checkpoint()
 dump(dict(complete=True,models=len(STATUS),negative_non_nuisance_variances=int(pd.DataFrame(ROWS).negative_cluster_variance.sum()),no_variable_redefinition=True,no_fee_models_reestimated=True),'reproducibility/model_run_complete.json')
 log('All prespecified sensitivity estimations complete')
