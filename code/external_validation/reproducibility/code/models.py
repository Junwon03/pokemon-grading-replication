import sys,time,warnings,hashlib,json
from pathlib import Path
W=Path('@WORKSPACE@');sys.path.insert(0,str(W/'work/analysis_deps'))
import numpy as np
import pandas as pd
from scipy.stats import t as student_t
from statsmodels.stats.multitest import multipletests
from linearmodels.panel import PanelOLS
from prepare import O,sha,save,dump

assert sha(O/'reproducibility/Analysis_Protocol.md')==json.loads((O/'reproducibility/protocol_freeze.json').read_text())['sha256']
d=pd.read_csv(O/'Matched_Price_POP_Panel.csv',parse_dates=['date'],dtype={'Sample_ID':str,'PSA_Spec_ID':str})
sources=['PD_numeric18','CH_numeric18','CH_reported_total']
specs=[]
for g in ['9','10']:
 specs.extend([('L'+g,'prem'+g,'log',[]),('D'+g,'d_prem'+g,'growth',[]),('V'+g,'vol30_'+g,'log',['prem9','prem10']),('GV'+g,'vol30_'+g,'growth',['prem9','prem10'])])
 for h in [1,7,30]:specs.append((f'R{g}_{h}d',f'return{h}_{g}','growth',['prem9','prem10']))
tasks=[('daily',s,False) for s in specs]+[('card_trends',s,True) for s in specs if s[0] in ['L9','L10','V9','V10']]+[('weekly_sunday',s,False) for s in specs if s[0] in ['L9','L10','V9','V10']]
R=[];M=[];P=[];KEYS=[];WARN=[]
for variant,(model,y,kind,controls),trend in tasks:
 start=time.time();base=d if variant!='weekly_sunday' else d[d.date.dt.dayofweek.eq(6)]
 cols=[f'{kind}_{s}' for s in sources];base=base.dropna(subset=[y]+controls+cols).sort_values(['Sample_ID','date'])
 E=base.Sample_ID.nunique();T=base.date.nunique();N=len(base)
 keytext='\n'.join(base.Sample_ID+'|'+base.date.dt.strftime('%Y-%m-%d'));keyhash=hashlib.sha256(keytext.encode()).hexdigest()
 for row in base[['Sample_ID','date']].itertuples(index=False):KEYS.append(dict(variant=variant,model=model,Sample_ID=row.Sample_ID,date=row.date))
 for source in sources:
  info=dict(variant=variant,model=model,source=source,outcome=y,pop_regressor=kind,n=N,cards=E,dates=T,date_first=base.date.min(),date_last=base.date.max(),sample_sha256=keyhash,card_trends=trend)
  if N<300 or E<30 or T<(20 if variant=='weekly_sunday' else 60):
   M.append(info|dict(status='not_estimated',reason='below_fixed_minimum_sample'));continue
  ss=base.set_index(['Sample_ID','date']);ent=ss.index.get_level_values(0);dt=ss.index.get_level_values(1)
  X=ss[[f'{kind}_{source}']+controls].rename(columns={f'{kind}_{source}':'pop'}).copy()
  if trend:
   dummy=pd.get_dummies(ent,dtype=float).iloc[:,1:];clock=(dt-pd.Timestamp('2026-04-01')).days.to_numpy()/365.25
   tr=pd.DataFrame(dummy.to_numpy()*clock[:,None],index=ss.index,columns=['trend_'+str(c) for c in dummy.columns]);X=pd.concat([X,tr],axis=1)
  clusters=pd.DataFrame({'card':pd.factorize(ent)[0],'date':pd.factorize(dt)[0]},index=ss.index)
  try:
   with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always');res=PanelOLS(ss[y],X,entity_effects=True,time_effects=True,drop_absorbed=True).fit(cov_type='clustered',clusters=clusters,debiased=True,group_debias=True,low_memory=True)
   WARN.extend(info|dict(warning=str(w.message)) for w in caught)
   df=min(E,T)-1;q=student_t.ppf(.975,df)
   for term,b in res.params.items():
    if term.startswith('trend_'):continue
    v=res.cov.loc[term,term];se=np.sqrt(v) if v>=0 else np.nan;pv=2*student_t.sf(abs(b/se),df) if se>0 else np.nan
    R.append(info|dict(term=term,coefficient=b,cluster_se=se,ci95_low=b-q*se,ci95_high=b+q*se,p_value=pv,df_cluster=df,negative_cluster_variance=bool(v<0),focal=term=='pop'))
   M.append(info|dict(status='estimated',reason='',df_resid=res.df_resid))
  except Exception as exc:M.append(info|dict(status='not_estimated',reason=type(exc).__name__+': '+str(exc)))
 print(variant,model,'N',N,'cards',E,'dates',T,'seconds',round(time.time()-start,1),flush=True)
 save(pd.DataFrame(R),'regression_checkpoint.csv');save(pd.DataFrame(M),'model_samples_status.csv')
r=pd.DataFrame(R);mask=r.focal&r.p_value.notna();r['p_holm']=np.nan
r.loc[mask,'p_holm']=multipletests(r.loc[mask,'p_value'],method='holm')[1]
save(r,'all_regression_coefficients.csv');save(r[r.focal],'paired_source_regressions.csv');save(pd.DataFrame(KEYS),'model_sample_keys.csv');save(pd.DataFrame(M),'model_samples_status.csv')
dump(WARN,'model_warnings.json')
dump(dict(models=len(M),estimated=sum(x['status']=='estimated' for x in M),focal_coefficients=int(r.focal.sum()),valid_holm_tests=int(mask.sum()),negative_cluster_variances=int(r.negative_cluster_variance.sum()),same_sample_all_sources=bool(pd.DataFrame(M).groupby(['variant','model']).sample_sha256.nunique().eq(1).all()),same_price_outcomes_all_sources=True),'model_audit.json')
print('All prespecified paired-source models complete',flush=True)
