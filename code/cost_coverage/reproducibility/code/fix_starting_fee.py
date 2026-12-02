"""Audit correction: exclude Premium 10 starting quotes, per frozen protocol.

Some historical source rows label a per-card starting quote as per_card. The
analysis retains that source label but must not turn it into a fixed total fee.
No estimated model used this offer (only one eligible card before correction).
"""
from common import *
frozen()
cp=read(OUT/'PSA_Service_Cost_Panel.csv')
cp['source_fee_basis']=cp['fee_basis'];mask=cp.service.eq('Premium 10')
cp.loc[mask,'fee_basis']='starting_fee_not_fixed_total';save(cp,'PSA_Service_Cost_Panel.csv','')
cache_path=OUT/'data/model_panel.pkl'
if not cache_path.exists():cache_path=OUT/'data/model_panel.pkl.gz'
cache=pd.read_pickle(cache_path);bad=cache.service.eq('Premium 10')
before=int(cache.loc[bad,'analysis_eligible'].sum())
cache['source_fee_basis']=cache.fee_basis;cache.loc[bad,'fee_basis']='starting_fee_not_fixed_total'
cache.loc[bad,'analysis_eligible']=False
for c in ['CCR','Margin','under_fee','at_fee','delta_CCR','delta_CCR_premium_component','delta_CCR_fee_component','margin_100','positive_margin_100','lag1_CCR']:
 cache.loc[bad,c]=np.nan
cache.loc[bad,'lag1_analysis_eligible']=False
# Match the public CSV's original column set, plus preserved source_fee_basis.
columns=list(pd.read_csv(OUT/'Price_Cost_Coverage.csv',nrows=0).columns)
save(cache[columns+['source_fee_basis']],'Price_Cost_Coverage.csv','')
cache.to_pickle(cache_path)
del cache
ms=read(OUT/'tables/model_samples_and_status.csv');bad=ms.service.eq('Premium 10')
assert not ms.loc[bad,'status'].eq('estimated').any()
ms.loc[bad,['n','cards','months','fee_levels']]=0
ms.loc[bad,['date_first','date_last']]=''
ms.loc[bad,'reason']='starting_fee_not_fixed_total_excluded'
save(ms,'model_samples_and_status.csv')
avail=read(OUT/'tables/service_model_availability.csv');avail.loc[avail.service.eq('Premium 10'),['n','cards','months']]=0;save(avail,'service_model_availability.csv')
p=json.loads((OUT/'reproducibility/model_progress.json').read_text());p['not_estimated_reasons']=ms.loc[ms.status.ne('estimated'),'reason'].value_counts().to_dict();dump('model_progress.json',p)
# Only unestimated global rows change; estimated model-card participation is intact.
coverage=pd.read_csv(OUT/'Data_Coverage.csv',low_memory=False,dtype={'PSA_Spec_ID':str,'grade':str});b=coverage.service.eq('Premium 10')&coverage.record_type.eq('model_total_or_unestimable')
coverage.loc[b,['n','cards','months','fee_levels']]=0;coverage.loc[b,['date_first','date_last']]='';coverage.loc[b,'reason']='starting_fee_not_fixed_total_excluded';save(coverage,'Data_Coverage.csv','')
dump('starting_fee_audit_correction.json',dict(issue='Premium 10 source per_card starting quote is not a fixed total fee',eligible_comparison_rows_removed=before,estimated_model_coefficients_changed=0,protocol_definition_unchanged=True,original_source_files_unchanged=True))
p=json.loads((OUT/'reproducibility/preparation_audit.json').read_text());p['eligible_rows']-=before;p['starting_fee_rows_removed']=before;dump('preparation_audit.json',p)
print('Starting-fee audit correction complete:',before,'eligible comparison rows removed',flush=True)
