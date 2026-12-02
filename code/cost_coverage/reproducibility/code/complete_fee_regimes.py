"""Complete prespecified Sensitivity fee-regime checks without rerunning base fits.

The original grid implemented fee regimes for Strict only. No definition or
threshold changes: this adds the same fixed core checks for Sensitivity.
"""
from pathlib import Path
source=Path(__file__).with_name('models.py').read_text()
exec(compile(source.split('group_status=[]')[0],str(Path(__file__).with_name('models.py')),'exec'))
old_r=read(OUT/'tables/regression_all_coefficients.csv',dtype={'grade':str})
old_m=read(OUT/'tables/model_samples_and_status.csv',dtype={'grade':str})
old_p=read(OUT/'tables/model_card_participation.csv')
old_progress=json.loads((OUT/'reproducibility/model_progress.json').read_text())
SEQ=max(int(x[1:]) for x in old_m.model_id if x.startswith('M') and x[1:].isdigit())
FIT=int(old_progress['estimated'])
group_status=read(OUT/'tables/service_model_availability.csv',dtype={'grade':str}).to_dict('records')
IDENT=read(OUT/'tables/margin_premium_identity_checks.csv').to_dict('records')
WARN=json.loads((OUT/'reproducibility/model_warnings.json').read_text())
def checkpoint():
 print('Additional regime checks',len(M),'estimated total',FIT,flush=True)
for reg in registry[registry.offer_type.eq('standard')].to_dict('records'):
 for grade in ['9','10']:
  g=by.get(('Sensitivity','month_end',reg['service_offer_id'],grade))
  if g is None or g.month_id.nunique()<8:continue
  desc=reg|dict(benchmark='Sensitivity',anchor='month_end',grade=grade)
  for fee,z in g.groupby('official_fee_usd',observed=True):
   for h,outcome,model in itertools.product([1,3,6],PRIMARY_Y,PRIMARY_M):
    fit(z,desc,model,outcome,h,'fee_level_'+str(fee))
new_counts=dict(attempted=len(M),estimated=FIT-old_progress['estimated'],coefficients=len(R))
R=old_r.to_dict('records')+R;M=old_m.to_dict('records')+M
P=list(old_p[['model_id','Sample_ID','n','first_date','last_date']].itertuples(index=False,name=None))+P
del old_r,old_m,old_p;gc.collect()
elapsed_prior=old_progress['elapsed_seconds'];started-=elapsed_prior
exec(compile('r=pd.DataFrame(R)'+source.split('r=pd.DataFrame(R)',1)[1],str(Path(__file__).with_name('models.py')),'exec'))
dump('fee_regime_completion.json',dict(reason='prespecified completeness: Sensitivity fee-level checks were missing from first execution',new_counts=new_counts,protocol_unchanged=True))
