from common import *

def compare(df,keys,nold,nnew):
 fields=['coefficient','cluster_se','ci95_low','ci95_high','p_value','p_holm','holm_family','holm_family_size','n','cards','dates','date_first','date_last','sample_sha256','price_outcome_controls_sha256']
 a=df[df['sample'].eq(nold)][keys+fields];b=df[df['sample'].eq(nnew)][keys+fields]
 z=a.merge(b,on=keys,suffixes=(f'_{nold}',f'_{nnew}'),validate='one_to_one')
 old=z[f'coefficient_{nold}'];new=z[f'coefficient_{nnew}']
 z['coefficient_change']=new-old;z['absolute_coefficient_change']=abs(new-old)
 z['pct_change_in_absolute_magnitude']=100*(abs(new)-abs(old))/abs(old).where(old.ne(0))
 z['same_direction']=np.sign(old).eq(np.sign(new))
 z['CI_width_change']=(z[f'ci95_high_{nnew}']-z[f'ci95_low_{nnew}'])-(z[f'ci95_high_{nold}']-z[f'ci95_low_{nold}'])
 z['observations_held_out']=z[f'n_{nold}']-z[f'n_{nnew}'];z['held_observation_fraction']=z.observations_held_out/z[f'n_{nold}']
 z['coefficient_difference_formally_tested']=False
 return z

if __name__=='__main__':
 ee=pd.read_csv(O/'tables/external_full_66_by_sample.csv');ll=pd.read_csv(O/'tables/long_all_reestimated_coefficients.csv')
 ex=ee[ee.model.isin(['L9','L10'])&ee.variant.isin(['daily','card_trends','weekly_sunday'])]
 ex=compare(ex,['variant','model','source'],182,173);assert len(ex)==18
 ex['reference_type']='SAVED_182_RESULT_REPRODUCED_WITH_ORIGINAL66_HOLM'
 save(ex,'182_vs_173_Regression_Comparison.csv')
 save(compare(ee,['variant','model','source'],182,173),'tables/External_All_66_Sensitivity_Comparison.csv')
 targets=ll[ll.model.isin(['L9','L10','V9','V10'])&ll.variant.isin(['event_baseline','card_trends','requested_V9_card_trends'])&ll.term.eq('log_total_pop')]
 lo=compare(targets,['variant','model','source'],200,191);assert len(lo)==8
 lo['reference_type']=np.where(lo.variant.eq('requested_V9_card_trends'),'NEW_REQUESTED_200_V9_TREND_REFERENCE_NOT_PREVIOUS_SAVED_RESULT','SAVED_200_RESULT_REPRODUCED')
 save(lo,'200_vs_191_Long_Panel_Comparison.csv')
 gaps=[]
 for (sample,variant,model),g in ee[ee.model.isin(['L9','L10'])].groupby(['sample','variant','model']):
  p=g[g.source.eq('PD_numeric18')].iloc[0];c=g[g.source.eq('CH_numeric18')].iloc[0]
  assert p.n==c.n and p.sample_sha256==c.sample_sha256 and p.price_outcome_controls_sha256==c.price_outcome_controls_sha256
  gaps.append(dict(sample=sample,variant=variant,model=model,PD_coefficient=p.coefficient,CH_coefficient=c.coefficient,PD_minus_CH_point_estimate=p.coefficient-c.coefficient,absolute_point_estimate_gap=abs(p.coefficient-c.coefficient),n=p.n,cards=p.cards,dates=p.dates,formal_coefficient_difference_test=False))
 save(pd.DataFrame(gaps),'tables/Provider_Point_Estimate_Comparison.csv')
 participation=pd.read_csv(O/'tables/model_card_participation.csv');manifest=pd.read_csv(R/'PokeDATA_200_History_2026-11-13/00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv',dtype=str)
 save(participation[participation.Sample_ID.isin(HOLD)].merge(manifest[['Sample_ID','Card_Title','PSA_Spec_ID']],on='Sample_ID',validate='many_to_one'),'tables/Held9_Original_Model_Participation.csv')
 for row in ex.itertuples():assert row.cards_182==182 and row.cards_173==173
 for row in lo.itertuples():assert row.cards_200==200 and row.cards_191==191
 log('Requested side-by-side comparisons and source point-estimate gaps saved')
 print(ex[ex.source.ne('CH_reported_total')][['variant','model','source','coefficient_182','coefficient_173','p_holm_182','p_holm_173','n_182','n_173']].to_string(index=False))
 print(lo[['variant','model','coefficient_200','coefficient_191','ci95_low_191','ci95_high_191','p_value_191','p_holm_191','pct_change_in_absolute_magnitude','n_200','n_191']].to_string(index=False))
