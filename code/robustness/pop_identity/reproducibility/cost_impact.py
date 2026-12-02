"""Read saved cost-model participation only. No cost model is fitted."""
from common import *

if __name__=='__main__':
 ms=pd.read_csv(C/'tables/model_samples_and_status.csv')
 counts={};heldrows=[]
 for chunk in pd.read_csv(C/'tables/model_card_participation.csv',chunksize=200000,dtype={'Sample_ID':str}):
  for mid,g in chunk.groupby('model_id'):
   z=g[g.Sample_ID.isin(HOLD)];state=counts.setdefault(mid,dict(rows=0,cards=set(),held_rows=0,held_cards=set()))
   state['rows']+=int(g.n.sum());state['cards'].update(g.Sample_ID)
   state['held_rows']+=int(z.n.sum());state['held_cards'].update(z.Sample_ID)
  heldrows.extend(chunk[chunk.Sample_ID.isin(HOLD)].to_dict('records'))
 rows=[]
 for r in ms.to_dict('records'):
  z=counts.get(r['model_id'],dict(rows=0,cards=set(),held_rows=0,held_cards=set()))
  if r['status']=='estimated':
   assert z['rows']==r['n'] and len(z['cards'])==r['cards'],r['model_id']
  outcome_POP=r['outcome'] in ['total_growth','delta_total_pop','delta_psa_9_pop','delta_psa_10_pop']
  controls_POP=r['model']!='State'
  rows.append(r|dict(POP_outcome=outcome_POP,POP_controls=controls_POP,uses_POP=outcome_POP or controls_POP,
      held_cards_in_model=len(z['held_cards']),held_card_ids=';'.join(sorted(z['held_cards'])),held_observations=z['held_rows'],
      held_observation_fraction=z['held_rows']/r['n'] if r['n']>0 and r['status']=='estimated' else np.nan,
      influence_not_estimated=True,interpretation='Participation flags potential sensitivity only; no coefficient influence or direction estimated'))
 impact=pd.DataFrame(rows);save(impact,'tables/Cost_Model_Identity_Exposure.csv');save(pd.DataFrame(heldrows),'tables/Cost_Held_Card_Participation.csv')
 focal=pd.read_csv(C/'tables/regression_focal_coefficients.csv')
 extra=impact[['model_id','POP_outcome','POP_controls','uses_POP','held_cards_in_model','held_card_ids','held_observations','held_observation_fraction']]
 joined=focal.merge(extra,on='model_id',validate='many_to_one')
 save(joined[joined.uses_POP],'tables/Cost_POP_Results_Exposure_Unchanged_Coefficients.csv')
 est=impact[impact.status.eq('estimated')];pop=est[est.uses_POP]
 primary=joined[joined.holm_family.eq('primary')]
 summary=dict(cost_models_reestimated=0,coverage_descriptive_recomputed=False,estimated_models=len(est),POP_using_models=len(pop),POP_using_models_with_held_cards=int(pop.held_cards_in_model.gt(0).sum()),POP_outcome_models=int(est.POP_outcome.sum()),POP_control_only_models=int((est.POP_controls&~est.POP_outcome).sum()),primary_focal_results=len(primary),primary_focal_with_held=int(primary.held_cards_in_model.gt(0).sum()),held_fraction_range_POP_models=[pop.held_observation_fraction.min(),pop.held_observation_fraction.max()],held_fraction_median_POP_models=pop.held_observation_fraction.median(),held_ids_in_estimated_models=sorted({v for s in pop.held_card_ids for v in s.split(';') if v}))
 dump(summary,'reproducibility/cost_impact_audit.json');log('Cost participation audit complete without reestimating costs')
 print(json.dumps(summary,ensure_ascii=False,indent=2,default=str))
