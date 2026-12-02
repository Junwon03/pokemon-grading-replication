from common import *
import time,warnings,gc,itertools
from scipy.stats import t as student_t
from statsmodels.stats.multitest import multipletests
frozen()
Z=['log_grade_price','log_price_raw','past1_grade_return','past3_grade_return','past1_raw_return','past3_raw_return','log_total_pop','past1_pop_growth','past3_pop_growth']
XS={'State':['under_fee'],'AdjustedState':['under_fee']+Z,'CCR':['CCR']+Z,'DeltaCCR':['delta_CCR']+Z,'Dollar':['premium_100']+Z,'Margin':['margin_100']+Z,'Joint':['premium_100','CCR']+Z,'Threshold':['under_fee','margin_100','positive_margin_100']+Z}
FOCAL={'State':['under_fee'],'AdjustedState':['under_fee'],'CCR':['CCR'],'DeltaCCR':['delta_CCR'],'Dollar':['premium_100'],'Margin':['margin_100'],'Joint':['CCR'],'Threshold':['under_fee','margin_100','positive_margin_100']}
OUTCOMES=['return','decline','downside','premium_change','total_growth','delta_total_pop','delta_psa_9_pop','delta_psa_10_pop']
PRIMARY_Y=['return','total_growth'];PRIMARY_M=['AdjustedState','CCR']

def grouped_sum(a,g,G):
 r=np.zeros((G,a.shape[1]));np.add.at(r,g,a);return r
def residualize(a,e,t,w,trend=False,tol=1e-11,maxiter=6000,calendar_time=None):
 E=int(e.max()+1);T=int(t.max()+1);sw_e=np.bincount(e,weights=w,minlength=E);sw_t=np.bincount(t,weights=w,minlength=T)
 clock=t.astype(float) if calendar_time is None else np.asarray(calendar_time,float)
 r=a.copy();tc=clock-np.bincount(e,weights=w*clock,minlength=E)[e]/sw_e[e]
 vt=np.bincount(e,weights=w*tc*tc,minlength=E)
 for iteration in range(maxiter):
  old=r.copy();r-=grouped_sum(w[:,None]*r,e,E)[e]/sw_e[e,None]
  if trend:
   b=grouped_sum((w*tc)[:,None]*r,e,E);b=np.divide(b,vt[:,None],out=np.zeros_like(b),where=vt[:,None]>1e-14);r-=tc[:,None]*b[e]
  r-=grouped_sum(w[:,None]*r,t,T)[t]/sw_t[t,None]
  if np.max(np.abs(r-old))<tol:return r,iteration+1
 raise ValueError('FE_absorber_did_not_converge')
def connected(e,t):
 E=int(e.max()+1);T=int(t.max()+1);parent=list(range(E+T))
 def root(x):
  while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
  return x
 for a,b in zip(e,t):
  ra,rb=root(int(a)),root(E+int(b))
  if ra!=rb:parent[rb]=ra
 return len({root(i) for i in range(E+T)})
def estimate(y,X,e,t,w,trend=False,calendar_time=None):
 sy=float(np.std(y));sx=np.std(X,axis=0);sx=np.where(sx>1e-12,sx,1.)
 if sy<1e-12:raise ValueError('outcome_has_no_variation')
 a=np.column_stack([(y-y.mean())/sy,(X-X.mean(axis=0))/sx])
 r,it=residualize(a,e,t,w,trend,calendar_time=calendar_time)
 yr=r[:,0];xr=r[:,1:];sqrtw=np.sqrt(w);yw=yr*sqrtw;xw=xr*sqrtw[:,None]
 # Preserve requested focal terms; omit only controls absorbed by FE or
 # redundant with already entered columns. The caller checks focal retention.
 kept=[];dropped=[];q=[]
 for j in range(X.shape[1]):
  v=xw[:,j].copy();base=np.linalg.norm(v)
  for z in q:v-=z*np.dot(z,v)
  norm=np.linalg.norm(v)
  if base<1e-9 or norm<1e-9*max(1,base):dropped.append(j)
  else:kept.append(j);q.append(v/norm)
 if not kept:raise ValueError('all_predictors_absorbed')
 xw=xw[:,kept];xr=xr[:,kept]
 b=np.linalg.lstsq(xw,yw,rcond=1e-11)[0];u=yw-xw@b
 n=len(y);E=int(e.max()+1);T=int(t.max()+1);C=connected(e,t)
 clock=t.astype(float) if calendar_time is None else np.asarray(calendar_time,float)
 slopes=int(np.sum(np.bincount(e,weights=(clock-np.bincount(e,weights=clock)[e]/np.bincount(e)[e])**2)>1e-12)) if trend else 0
 rank_fe=E+T-C+(max(0,slopes-C) if trend else 0)
 df_res=n-rank_fe-len(kept)
 if df_res<=0:raise ValueError('no_residual_degrees_of_freedom')
 bread=np.linalg.inv(xw.T@xw);score=xw*u[:,None]
 se=grouped_sum(score,e,E);st=grouped_sum(score,t,T)
 V=bread@((E/(E-1)*(n-1)/df_res)*(se.T@se)+(T/(T-1)*(n-1)/df_res)*(st.T@st)-(n/df_res)*(score.T@score))@bread
 scale=sy/sx[kept];b=b*scale;V=V*scale[:,None]*scale[None,:]
 tss=float(np.dot(yw,yw));rss=float(np.dot(u,u));df=min(E,T)-1
 return dict(beta=b,cov=V,kept=kept,dropped=dropped,iterations=it,rank_fe=rank_fe,df_resid=df_res,df_cluster=df,rss=rss,tss=tss,r2_within=1-rss/tss if tss>1e-20 else np.nan,fitted=REDACTED_EMAIL(xw,yw,rcond=1e-11)[0],residualized_y=yw)

# Independent explicit-dummy OLS and two-way score covariance on a deterministic
# test panel. This checks the estimator, not a mirror of a data transformation.
def selftest():
 rng=np.random.default_rng(20261114);E,T=40,16;e=np.repeat(np.arange(E),T);t=np.tile(np.arange(T),E);n=len(e)
 X=rng.normal(size=(n,3));y=REDACTED_EMAIL([.4,-.25,.08])+rng.normal(size=E)[e]+rng.normal(size=T)[t]+rng.normal(size=n)
 errors=[]
 for trend in [False,True]:
  clock=t+np.where(t>=6,3,0) # Actual elapsed months with a three-month gap.
  a=estimate(y,X,e,t,np.ones(n),trend,calendar_time=clock)
  D=np.column_stack([np.eye(E)[e],np.eye(T)[t][:,1:]])
  if trend:D=np.column_stack([D,np.eye(E)[e][:,1:]*(clock-clock.mean())[:,None]])
  design=np.column_stack([X,D]);b=np.linalg.lstsq(design,y,rcond=None)[0];u=y-design@b;inv=np.linalg.inv(design.T@design);score=design*u[:,None];ge=grouped_sum(score,e,E);gt=grouped_sum(score,t,T);dfres=n-np.linalg.matrix_rank(design)
  V=inv@(E/(E-1)*(n-1)/dfres*(ge.T@ge)+T/(T-1)*(n-1)/dfres*(gt.T@gt)-n/dfres*(score.T@score))@inv
  err=float(np.max(np.abs(b[:3]-a['beta'])));verr=float(np.max(np.abs(V[:3,:3]-a['cov'])))
  assert err<1e-9 and verr<1e-9,(trend,err,verr)
  errors.append(dict(trend=trend,beta_max_abs_error=err,cov_max_abs_error=verr,explicit_rank=n-dfres,absorbed_rank=a['rank_fe']+3))
 dump('estimator_independent_validation.json',errors)
 return errors
selftest();print('Estimator independently checked',flush=True)

raw=pd.read_pickle(OUT/'data/model_panel.pkl.gz')
need=['Sample_ID','PSA_Spec_ID','Category','Language','date','month_id','anchor','grade','service_offer_id','service','offer_name','offer_type','benchmark','analysis_eligible','official_fee_usd','eligibility_status','under_fee','CCR','Margin','dollar_premium','premium_100','margin_100','positive_margin_100','delta_CCR','past1_grade_updates']+Z
for h in [1,3,6]:need += [f'f{h}_{y}' for y in OUTCOMES]+[f'f{h}_endpoint_price_changed']
data=raw.loc[raw.analysis_eligible,list(dict.fromkeys(need))].copy();del raw;gc.collect()
meta=read(OUT/'reproducibility/card_manifest.csv',dtype=str)
R=[];M=[];P=[];WARN=[];IDENT=[];SEQ=0;FIT=0;started=time.time();by={}
for key,g in data.groupby(['benchmark','anchor','service_offer_id','grade'],observed=True):by[key]=g.sort_values(['Sample_ID','date'])
registry=read(OUT/'PSA_Service_Cost_Panel.csv',dtype={'service_offer_id':str})[['service_offer_id','service','offer_name','offer_type']].drop_duplicates().sort_values('service_offer_id')
def checkpoint():
 save(pd.DataFrame(R),'regression_all_coefficients.csv');save(pd.DataFrame(M),'model_samples_and_status.csv')
 if P:save(pd.DataFrame(P,columns=['model_id','Sample_ID','n','first_date','last_date']),'model_card_participation.csv')
 dump('model_progress.json',dict(attempted=len(M),estimated=FIT,coefficients=len(R),elapsed_seconds=time.time()-started,protocol_sha256=frozen()['sha256'],complete=False))

def fit(g,desc,model,outcome,h,variant='base',trend=False,weight=False):
 global SEQ,FIT
 SEQ+=1;mid=f'M{SEQ:05d}';fields=desc|dict(model_id=mid,variant=variant,model=model,outcome=outcome,horizon_months=h,card_trends=trend,card_equal_weights=weight)
 y=f'f{h}_{outcome}';x=XS[model];focal=FOCAL[model]
 ss=g.dropna(subset=[y]+x).copy()
 ss=ss[np.isfinite(ss[[y]+x].to_numpy(float)).all(axis=1)]
 if variant=='past_price_updates':ss=ss[ss.past1_grade_updates.ge(1)]
 if variant=='past_and_endpoint_updates':ss=ss[ss.past1_grade_updates.ge(1)&ss[f'f{h}_endpoint_price_changed'].eq(True)]
 ss=ss.sort_values(['Sample_ID','date'])
 n=len(ss);E=ss.Sample_ID.nunique();T=ss.month_id.nunique()
 fields.update(n=n,cards=E,months=T,date_first=str(ss.date.min().date()) if n else '',date_last=str(ss.date.max().date()) if n else '',fee_levels=ss.official_fee_usd.nunique(),status='not_estimated',reason='')
 reason=''
 if n<300 or E<30 or T<8:reason='below_protocol_minimum_300_rows_30_cards_8_months'
 elif model in ['State','AdjustedState','Threshold'] and (ss.under_fee.eq(1).sum()<30 or ss.under_fee.eq(0).sum()<30):reason='fewer_than_30_observations_in_either_threshold_state'
 elif model=='Joint' and fields['fee_levels']<2:reason='CCR_exact_scaling_of_premium_at_single_fee_level'
 if reason:fields['reason']=reason;M.append(fields);return None
 e=pd.factorize(ss.Sample_ID,sort=True)[0];t=pd.factorize(ss.month_id,sort=True)[0]
 w=np.ones(n) if not weight else 1/ss.groupby('Sample_ID').Sample_ID.transform('size').to_numpy();w=w/w.mean()
 try:
  est=estimate(ss[y].to_numpy(float),ss[x].to_numpy(float),e,t,w,trend,calendar_time=ss.month_id.to_numpy(float))
  if any(x.index(c) not in est['kept'] for c in focal):raise ValueError('requested_focal_predictor_absorbed_or_collinear')
 except (ValueError,np.linalg.LinAlgError) as err:
  fields['reason']=str(err);M.append(fields);return None
 fields.update(status='estimated',iterations=est['iterations'],rank_fe=est['rank_fe'],df_resid=est['df_resid'],r2_within=est['r2_within'],dropped_controls=';'.join(x[j] for j in est['dropped']))
 M.append(fields);FIT+=1
 q=student_t.ppf(.975,est['df_cluster'])
 primary=fields['benchmark']=='Strict' and fields['anchor']=='month_end' and variant=='base' and fields['offer_type']=='standard' and model in PRIMARY_M and outcome in PRIMARY_Y
 robust=(variant!='base' or fields['benchmark']=='Sensitivity') and model in PRIMARY_M and outcome in PRIMARY_Y
 family='primary' if primary else 'robustness' if robust else 'secondary'
 for j,b in enumerate(est['beta']):
  term=x[est['kept'][j]];v=est['cov'][j,j];se=np.sqrt(v) if v>=0 else np.nan;pv=2*student_t.sf(abs(b/se),est['df_cluster']) if se>0 else np.nan
  r=fields|dict(term=term,coefficient=b,cluster_se=se,ci95_low=b-q*se,ci95_high=b+q*se,p_value=pv,df_cluster=est['df_cluster'],focal=term in focal,holm_family=family,negative_cluster_variance=bool(v<0),p_holm=np.nan)
  if model=='Margin':r['holm_family']='identity_replication_not_independent_test'
  R.append(r)
  if term in focal and (v<0 or not np.isfinite(pv)):WARN.append(dict(model_id=mid,term=term,reason='negative_cluster_variance' if v<0 else 'inference_unavailable'))
 for sid,z in ss.groupby('Sample_ID',observed=True):P.append((mid,sid,len(z),str(z.date.min().date()),str(z.date.max().date())))
 if FIT%50==0:
  print('Estimated',FIT,'models; attempted',len(M),'; seconds',round(time.time()-started,1),flush=True);checkpoint()
 return est,ss,mid

group_status=[]
for reg in registry.to_dict('records'):
 key=reg['service_offer_id']
 for benchmark,grade in itertools.product(['Strict','Sensitivity'],['9','10']):
  g=by.get((benchmark,'month_end',key,grade))
  desc=reg|dict(benchmark=benchmark,anchor='month_end',grade=grade)
  group_status.append(desc|dict(n=0 if g is None else len(g),cards=0 if g is None else g.Sample_ID.nunique(),months=0 if g is None else g.month_id.nunique()))
  if g is None or g.month_id.nunique()<8:
   M.append(desc|dict(model_id=f'GROUP_{key}_{benchmark}_{grade}',variant='base',model='all_protocol_models',outcome='all',horizon_months=None,n=0 if g is None else len(g),cards=0 if g is None else g.Sample_ID.nunique(),months=0 if g is None else g.month_id.nunique(),date_first='',date_last='',status='not_estimated',reason='no_usable_fee_or_fewer_than_8_months_for_entire_offer'))
   continue
  for h,outcome in itertools.product([1,3,6],OUTCOMES):
   dollar=None
   for model in XS:
    got=fit(g,desc,model,outcome,h)
    if model=='Dollar':dollar=got
    if model=='Margin' and got is not None and dollar is not None:
     a,sa,ma=dollar;b,sb,mb=got
     if sa.index.equals(sb.index):
      err=float(np.max(np.abs(a['fitted']-b['fitted'])));rerr=abs(a['r2_within']-b['r2_within']);assert err<1e-6 and rerr<1e-9,(ma,mb,err,rerr)
      IDENT.append(dict(dollar_model_id=ma,margin_model_id=mb,n=len(sa),fitted_standardized_max_abs_error=err,r2_abs_error=rerr,fee_month_FE_identity=True))
   if dollar is not None:
    # Within-sample Joint/Dollar comparison uses exported model R2 and later
    # verifies equality of sample keys before computing extra explained share.
    pass
  if reg['offer_type']!='standard':continue
  # Apply the prespecified fee-level comparison to both benchmark modes.
  for fee,z in g.groupby('official_fee_usd',observed=True):
   for h,outcome,model in itertools.product([1,3,6],PRIMARY_Y,PRIMARY_M):fit(z,desc,model,outcome,h,'fee_level_'+str(fee))
  # Sensitivity benchmarks were already estimated above on the full fixed grid.
  # Remaining robustness checks use Strict as the anchor, avoiding duplicate fits.
  if benchmark!='Strict':continue
  variants=[('card_trends',g,True,False),('card_equal',g,False,True),('General',g[g.Category.eq('General')],False,False),('Promo',g[g.Category.eq('Promo')],False,False),('EN',g[g.Language.eq('EN')],False,False),('JP',g[g.Language.eq('JP')],False,False),('past_price_updates',g,False,False),('past_and_endpoint_updates',g,False,False)]
  day15=by.get((benchmark,'day15',key,grade))
  if day15 is not None:variants.append(('day15_anchor',day15,False,False))
  for variant,z,trend,weight in variants:
   dd=desc|dict(anchor='day15' if variant=='day15_anchor' else 'month_end')
   for h,outcome,model in itertools.product([1,3,6],PRIMARY_Y,PRIMARY_M):fit(z,dd,model,outcome,h,variant,trend,weight)

r=pd.DataFrame(R);ms=pd.DataFrame(M)
for family in ['primary','secondary','robustness']:
 mask=r.focal&r.holm_family.eq(family)&r.p_value.notna()
 if mask.any():r.loc[mask,'p_holm']=multipletests(r.loc[mask,'p_value'],method='holm')[1]
save(r,'regression_all_coefficients.csv');save(ms,'model_samples_and_status.csv')
focal=r[r.focal].copy();save(focal,'regression_focal_coefficients.csv')
save(focal[focal.holm_family.eq('primary')],'primary_regression_results.csv')
save(focal[focal.holm_family.eq('robustness')],'Robustness_Results.csv','')
save(pd.DataFrame(IDENT),'margin_premium_identity_checks.csv');save(pd.DataFrame(group_status),'service_model_availability.csv')
pp=pd.DataFrame(P,columns=['model_id','Sample_ID','n','first_date','last_date']);save(pp,'model_card_participation.csv')
# Full manifest is retained even when a particular model uses fewer cards.
coverage=pp.merge(ms.drop_duplicates('model_id')[['model_id','benchmark','anchor','service','service_offer_id','grade','variant','model','outcome','horizon_months']],on='model_id',validate='many_to_one').merge(meta[['Sample_ID','PSA_Spec_ID','Category','Language','Card_Title']],on='Sample_ID',validate='many_to_one')
coverage['record_type']='model_card'
base=read(OUT/'tables/monthly_card_coverage.csv',dtype={'Sample_ID':str}).merge(meta[['Sample_ID','PSA_Spec_ID','Category','Language','Card_Title']],on='Sample_ID');base['record_type']='card_monthly_source';base=base.rename(columns={'actual_price_months':'n','first_month':'first_date','last_month':'last_date'})
global_cov=ms.copy();global_cov['record_type']='model_total_or_unestimable'
save(pd.concat([base,coverage,global_cov],ignore_index=True),'Data_Coverage.csv','')

# Same-sample incremental fit from Joint. R2 is a within fit measure, not a
# causal cost effect or an out-of-sample predictive validation.
inc=[]
for key,g in ms[ms.status.eq('estimated')&ms.model.isin(['Dollar','Joint'])].groupby(['benchmark','anchor','service_offer_id','grade','variant','outcome','horizon_months'],dropna=False):
 if set(g.model)!=set(['Dollar','Joint']):continue
 a=g[g.model.eq('Dollar')].iloc[0];b=g[g.model.eq('Joint')].iloc[0]
 if a.n==b.n and a.cards==b.cards and a.months==b.months:
  aa=pp[pp.model_id.eq(a.model_id)][['Sample_ID','n','first_date','last_date']].reset_index(drop=True);bb=pp[pp.model_id.eq(b.model_id)][['Sample_ID','n','first_date','last_date']].reset_index(drop=True)
  if aa.equals(bb):inc.append(dict(zip(['benchmark','anchor','service_offer_id','grade','variant','outcome','horizon_months'],key))|dict(dollar_model_id=a.model_id,joint_model_id=b.model_id,n=a.n,cards=a.cards,months=a.months,dollar_r2_within=a.r2_within,joint_r2_within=b.r2_within,additional_within_r2=b.r2_within-a.r2_within,interpretation='time_varying_premium_scaling_not_independent_causal_cost_effect'))
save(pd.DataFrame(inc),'cost_incremental_fit.csv')
dump('model_warnings.json',WARN)
dump('model_progress.json',dict(attempted=len(M),estimated=FIT,coefficients=len(R),focal_coefficients=len(focal),elapsed_seconds=time.time()-started,complete=True,protocol_sha256=frozen()['sha256'],holm_family_sizes={fam:int((r.focal&r.holm_family.eq(fam)&r.p_value.notna()).sum()) for fam in ['primary','secondary','robustness']},negative_focal_cluster_variances=int(focal.negative_cluster_variance.sum()),not_estimated_reasons=ms.loc[ms.status.ne('estimated'),'reason'].value_counts().to_dict()))
print('Model grid complete:',FIT,'estimated models;',len(focal),'focal coefficients',flush=True)
