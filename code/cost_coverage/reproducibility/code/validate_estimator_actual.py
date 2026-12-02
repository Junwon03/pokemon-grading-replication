from pathlib import Path
source=Path(__file__).with_name('models.py').read_text()
exec(compile(source.split('# Independent explicit-dummy')[0],str(Path(__file__).with_name('models.py')),'exec'))
m=read(OUT/'data/monthly_actual_price_pop.csv',parse_dates=['date'])
chunks=[]
for d in pd.read_csv(OUT/'Price_Cost_Coverage.csv',chunksize=40000,low_memory=False,dtype={'grade':str},parse_dates=['date']):
 q=d[d.analysis_eligible&d.benchmark.eq('Strict')&d.anchor.eq('month_end')&((d.service.eq('Super Express')&d.grade.eq('9'))|(d.service.eq('Value Bulk')&d.grade.eq('10')))]
 if len(q):chunks.append(q)
d=pd.concat(chunks,ignore_index=True)
audit=[]
for service,grade,outcome in [('Super Express','9','return'),('Value Bulk','10','total_growth')]:
 z=d[d.service.eq(service)&d.grade.eq(grade)].merge(m,on=['Sample_ID','date','anchor'],suffixes=('','_monthly'),validate='one_to_one')
 z['log_grade_price']=z['log_price_'+grade];z['past1_grade_return']=z['past1_ret_'+grade];z['past3_grade_return']=z['past3_ret_'+grade]
 z['past1_raw_return']=z.past1_ret_raw;z['past3_raw_return']=z.past3_ret_raw
 y='f3_return_'+grade if outcome=='return' else 'f3_total_growth';x=['CCR']+Z
 z=z.dropna(subset=[y]+x)
 # Use real observations from 50 cards, preserving their unbalanced calendar.
 cards=sorted(z.Sample_ID.unique())[:50];z=z[z.Sample_ID.isin(cards)].sort_values(['Sample_ID','date'])
 e=pd.factorize(z.Sample_ID,sort=True)[0];t=pd.factorize(z.month_id,sort=True)[0];E=e.max()+1;T=t.max()+1;n=len(z);clock=z.month_id.to_numpy(float)
 Y=z[y].to_numpy(float);X=z[x].to_numpy(float)
 for trend,weighted in [(False,False),(True,False),(False,True)]:
  w=np.ones(n) if not weighted else 1/z.groupby('Sample_ID').Sample_ID.transform('size').to_numpy();w=w/w.mean()
  a=estimate(Y,X,e,t,w,trend,calendar_time=clock)
  # Explicit dummies and card trends; retain estimator's unabsorbed X columns.
  D=np.column_stack([np.eye(E)[e],np.eye(T)[t][:,1:]])
  if trend:D=np.column_stack([D,np.eye(E)[e][:,1:]*(clock-clock.mean())[:,None]])
  xx=X[:,a['kept']];A=np.column_stack([xx,D]);scale=np.std(A,axis=0);scale=np.where(scale>1e-12,scale,1.);As=A/scale
  Aw=As*np.sqrt(w)[:,None];Yw=Y*np.sqrt(w);coef=np.linalg.lstsq(Aw,Yw,rcond=1e-12)[0];res=Yw-Aw@coef
  rank=int(np.linalg.matrix_rank(Aw));inv=np.linalg.pinv(Aw.T@Aw,rcond=1e-12);score=Aw*res[:,None];ge=grouped_sum(score,e,E);gt=grouped_sum(score,t,T);dfres=n-rank
  V=inv@(E/(E-1)*(n-1)/dfres*(ge.T@ge)+T/(T-1)*(n-1)/dfres*(gt.T@gt)-n/dfres*(score.T@score))@inv
  K=len(a['kept']);beta=coef[:K]/scale[:K];cov=V[:K,:K]/scale[:K,None]/scale[None,:K]
  berror=float(np.max(np.abs(beta-a['beta'])));verror=float(np.max(np.abs(cov-a['cov'])));vrelative=verror/max(1.,float(np.max(np.abs(a['cov']))))
  assert rank==a['rank_fe']+K,(service,grade,trend,weighted,rank,a['rank_fe']+K)
  assert berror<1e-5 and vrelative<1e-6,(service,trend,weighted,berror,verror,vrelative)
  audit.append(dict(service=service,grade=grade,outcome=outcome,card_trends=trend,card_equal_weights=weighted,n=n,cards=int(E),months=int(T),explicit_design_rank=rank,absorbed_design_rank=a['rank_fe']+K,max_abs_coefficient_error=berror,max_abs_covariance_error=verror,relative_covariance_error=vrelative))
dump('estimator_actual_data_validation.json',audit)
print(json.dumps(audit,ensure_ascii=False,indent=2))
