from pathlib import Path
import json,hashlib,re,unicodedata,shutil
import pandas as pd
import numpy as np

W=Path('@WORKSPACE@')
O=Path('@DESKTOP@/CollectHolo_External_POP_Validation_2026-11-15')
S=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
C=Path('@DESKTOP@/Pokemon_Cost_Floor_Analysis_2026-11-14')
CH=Path('@DESKTOP@/psa_population_daily.csv')
E=Path('@DESKTOP@/PokeDATA_Link_Verification/codex_state')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(4*1024*1024),b''):h.update(x)
 return h.hexdigest()
def save(df,name,sub='tables'):
 df.to_csv(O/sub/name if sub else O/name,index=False,encoding='utf-8-sig')
def dump(obj,name): (O/'reproducibility'/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=lambda x:x.item() if hasattr(x,'item') else str(x)))
def snapshot(name):
 paths=[]
 for b in [S,C,Path('@DESKTOP@/PSA_Historical_Grading_Fees_2022_2026'),W/'outputs/pokemon_empirical_2026-11-14',W/'outputs/pokemon_robustness_2026-11-14',Path('@DESKTOP@/Pokemon_Paper_Preparation_2026-11-15')]:paths.extend(x for x in b.rglob('*') if x.is_file())
 paths += [CH,E/'verified_links.csv',E/'psa_spec_focus_review.csv',E/'official_psa_evidence.json',E/'daniel_latest_pop.csv']
 df=pd.DataFrame([dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(set(paths))]);save(df,name,'reproducibility');return df
def norm(s):return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower())

if __name__=='__main__':
 if not (O/'reproducibility/input_hashes_before.csv').exists():snapshot('input_hashes_before.csv')
 print('Inputs sealed',flush=True)
 m=pd.read_csv(S/'00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv',dtype=str)
 x=pd.read_csv(CH,dtype={'psa_spec_id':str});assert not x.duplicated(['psa_spec_id','date']).any()
 x['recorded_utc']=pd.to_datetime(x.recorded_at_utc,utc=True).dt.tz_localize(None);x['observation_date']=pd.to_datetime(x.date)
 assert x.recorded_utc.dt.normalize().eq(x.observation_date).all()
 gradecols=[k for k in x if k.startswith('grade_')]+['psa_9','psa_10'];qcols=[k for k in x if k.startswith('qualified_') and k!='qualified_total']
 assert len(gradecols)==18 and (x[gradecols+qcols+['auth','qualified_total','psa_total']]>=0).all().all()
 x['ch_total_regular']=x[gradecols].sum(axis=1)
 assert x.psa_total.eq(x.ch_total_regular+x.qualified_total+x.auth).all();assert x[qcols].sum(axis=1).eq(x.qualified_total).all()
 x=x.rename(columns={'psa_total':'ch_total_reported','psa_9':'ch_9','psa_10':'ch_10'})
 u=x.groupby('psa_spec_id').agg(ch_name=('card_name','first'),ch_number=('card_number','first'),ch_set=('set_name','first'),ch_language=('language','first'),ch_rows=('date','size'),ch_first=('date','min'),ch_last=('date','max'),request_row=('request_row','first')).reset_index()
 assert x.groupby('psa_spec_id')[['card_name','card_number','set_name','language']].nunique().max().max()==1
 old=pd.read_csv(E/'verified_links.csv',dtype=str).drop_duplicates('psa_spec_id').set_index('psa_spec_id')
 focus=pd.read_csv(E/'psa_spec_focus_review.csv',dtype=str).drop_duplicates('psa_spec_id').set_index('psa_spec_id')
 aliases={'Ruby and Sapphire':'EX Ruby & Sapphire','Sandstorm':'EX Sandstorm','Reshiram-EX Battle Strength Deck':'Reshiram EX Battle Strength Deck','Base Set 1st Edition':'Base Set','Jungle 1st Edition':'Jungle','Fossil 1st Edition':'Fossil','Strength Expansion Pack Sun & Moon':'Enhanced Expansion Pack Sun & Moon','Light Consuming Darkness':'Darkness that Consumes Light','Shining Legends Japanese':'Shining Legends','Seen the Rainbow Battle':'To Have Seen the Battle Rainbow','Transdimensional Beast':'Ultradimensional Beasts','V Starter Set (Grass)':'V Starter Set Grass','VMAX Starter Set (Charizard)':'Charizard VMAX Starter Set','Astonishing Volt Tackle':'Amazing Volt Tackle','Pokemon Card 151':'151','Pokemon Card 151 Japanese':'Pokémon Card 151','Scarlet & Violet Base':'Scarlet & Violet','Scarlet & Violet Promos':'SVP Black Star Promos','Sword & Shield Promo':'SWSH Black Star Promos','Sun & Moon Black Star Promo':'SM Black Star Promos','S-P Promos':'S-P Promotional cards','SM-P Promos':'SM-P Promotional cards','XY Promos':'XY-P Promotional cards','SV-P Promos':'SV-P Promotional cards'}
 namealias={'JP-093':'Pikachu (Munch / The Scream)','JP-097':'Pretend Tea Ceremony Pikachu'}
 matches=[];bad=[]
 for r in m.merge(u,left_on='PSA_Spec_ID',right_on='psa_spec_id',how='left').to_dict('records'):
  reasons=[];spec=r['PSA_Spec_ID'];legacy=old.loc[spec].to_dict() if spec in old.index else {};proof=focus.loc[spec].to_dict() if spec in focus.index else legacy
  if pd.isna(r['psa_spec_id']):reasons.append('no_exact_PSA_spec_in_external_original')
  else:
   if {'EN':'English','JP':'Japanese'}[r['Language']]!=r['ch_language']:reasons.append('language_conflict')
   num='Unnumbered' if r['Card_Number']=='번호 없음' else r['Card_Number']
   if norm(num)!=norm(r['ch_number']):reasons.append('number_conflict')
   if norm(aliases.get(r['Set'],r['Set']))!=norm(r['ch_set']):reasons.append('set_not_verified_alias')
   if norm(r['ch_name']) not in norm(r['Card_Title']) and namealias.get(r['Sample_ID'])!=r['ch_name']:reasons.append('name_conflict')
   if proof.get('printing_spec_confirmation_required')=='YES':reasons.append('unresolved_printing_specification')
  r.update(match_status='excluded' if reasons else 'matched_exact_spec_metadata',exclusion_reason=';'.join(reasons),edition_basis=proof.get('psa_edition_link_verification','final_approved_spec_and_metadata'),printing_evidence=proof.get('analysis_edition',''),official_psa_label=proof.get('official_psa_label',''),official_psa_cert_url=proof.get('official_psa_cert_url',''),official_psa_spec_url=proof.get('official_psa_spec_url',''),identity_evidence_file=str(E/('psa_spec_focus_review.csv' if spec in focus.index else 'verified_links.csv')),universe='final_200')
  (bad if reasons else matches).append(r)
 matched=pd.DataFrame(matches);save(matched,'Matched_Cards.csv','')
 for r in u[~u.psa_spec_id.isin(m.PSA_Spec_ID)].to_dict('records'):bad.append(r|dict(universe='external_not_final_200',exclusion_reason='not_in_final_200_no_reintroduction',match_status='excluded'))
 save(pd.DataFrame(bad),'Unmatched_Cards.csv','');print('Matched',len(matched),'excluded final',200-len(matched),flush=True)
 if len(matched)<30:raise RuntimeError('Too few securely matched cards; inspect identity audit')
 mm=matched[['Sample_ID','PSA_Spec_ID','Category','Language','Pair_ID','Card_Title','Set','PokeDATA_URL']]
 ch=x.merge(mm,left_on='psa_spec_id',right_on='PSA_Spec_ID',how='inner',validate='many_to_one').sort_values(['Sample_ID','recorded_utc'])
 save(ch,'CollectHolo_matched_original_rows.csv','data')
 # Rebuild the existing 18 numeric grade states, without extending beyond the last source event.
 gr=pd.read_csv(S/'02_combined/pop_all_grades_for_total.csv',dtype={'Sample_ID':str});gr['timestamp']=pd.to_datetime(gr.date_utc,utc=True).dt.tz_localize(None)
 states={};windows=[];comp=[]
 for sid,g in gr[gr.Sample_ID.isin(mm.Sample_ID)].groupby('Sample_ID'):
  wide=g.pivot(index='timestamp',columns='grade',values='pop').sort_index();assert wide.shape[1]==18
  s=wide.ffill();s=pd.DataFrame(dict(pd_time=s.index,pd_total=s.sum(axis=1,min_count=18).values,pd_9=s[9.].values,pd_10=s[10.].values))
  first=s.loc[s.pd_total.notna(),'pd_time'].min();last=s.pd_time.max();states[sid]=s
  a=ch[ch.Sample_ID.eq(sid)].copy();a=pd.merge_asof(a.sort_values('recorded_utc'),s,left_on='recorded_utc',right_on='pd_time',direction='backward')
  a['pd_within_window']=a.recorded_utc.between(first,last);a.loc[~a.pd_within_window,['pd_total','pd_9','pd_10','pd_time']]=np.nan
  a['pd_state_age_days']=(a.recorded_utc-a.pd_time).dt.total_seconds()/86400
  a['pd_window_first']=first;a['pd_window_last']=last;a['exact_timestamp_match']=a.recorded_utc.eq(a.pd_time)
  for label,c,p in [('total_native','ch_total_reported','pd_total'),('total_numeric18','ch_total_regular','pd_total'),('psa9','ch_9','pd_9'),('psa10','ch_10','pd_10')]:
   a[label+'_difference']=a[c]-a[p];a[label+'_relative_difference']=100*(a[c]-a[p])/a[p].where(a[p]>0)
  for days in [1,7]:
   lag=a[['observation_date','recorded_utc','ch_total_reported','ch_total_regular','ch_9','ch_10','pd_total','pd_9','pd_10','pd_time']].copy();lag.observation_date+=pd.Timedelta(days=days)
   lag=lag.rename(columns={k:f'lag{days}_{k}' for k in lag if k!='observation_date'})
   a=a.merge(lag,on='observation_date',how='left',validate='one_to_one')
   a[f'actual_interval_hours_{days}d']=(a.recorded_utc-a[f'lag{days}_recorded_utc']).dt.total_seconds()/3600
   for c in ['ch_total_reported','ch_total_regular','ch_9','ch_10','pd_total','pd_9','pd_10']:a[f'delta{days}_{c}']=a[c]-a[f'lag{days}_{c}']
  comp.append(a)
 comparison=pd.concat(comp,ignore_index=True);save(comparison,'POP_Source_Comparison.csv','')
 assert comparison.loc[comparison.pd_time.notna(),'pd_time'].le(comparison.loc[comparison.pd_time.notna(),'recorded_utc']).all()
 # Distributional comparisons at identical CH reference timestamps, with exact calendar endpoint differences.
 summaries=[]
 for interval in [0,1,7]:
  for label,cc,pc in [('Total_native','ch_total_reported','pd_total'),('Total_numeric18','ch_total_regular','pd_total'),('PSA9','ch_9','pd_9'),('PSA10','ch_10','pd_10')]:
   a=cc if interval==0 else f'delta{interval}_{cc}';b=pc if interval==0 else f'delta{interval}_{pc}'
   for group,df in [('All',comparison),('EN',comparison[comparison.Language.eq('EN')]),('JP',comparison[comparison.Language.eq('JP')])]:
    z=df.dropna(subset=[a,b]);d=z[a]-z[b]
    summaries.append(dict(interval_days=interval,metric=label,group=group,n=len(z),cards=z.Sample_ID.nunique(),exact_match_fraction=d.eq(0).mean(),within1_fraction=d.abs().le(1).mean(),difference_mean=d.mean(),difference_median=d.median(),mean_absolute_difference=d.abs().mean(),abs_difference_p95=d.abs().quantile(.95),difference_min=d.min(),difference_max=d.max(),CH_mean=z[a].mean(),PD_mean=z[b].mean(),first=z.observation_date.min(),last=z.observation_date.max(),correlation=z[a].corr(z[b])))
 save(pd.DataFrame(summaries),'pop_agreement_summary.csv')
 cardsum=[]
 for sid,g in comparison.groupby('Sample_ID'):
  for label in ['total_native','total_numeric18','psa9','psa10']:
   d=g[label+'_difference'].dropna();cardsum.append(dict(Sample_ID=sid,metric=label,n=len(d),match_fraction=d.eq(0).mean(),mean_difference=d.mean(),mean_absolute_difference=d.abs().mean(),max_abs_difference=d.abs().max(),first=g.observation_date.min(),last=g.observation_date.max()))
 save(pd.DataFrame(cardsum).merge(mm,on='Sample_ID'),'pop_agreement_by_card.csv')
 events=[];lagrows=[]
 for sid,g in comparison.groupby('Sample_ID'):
  s=states[sid];start=g.recorded_utc.min();end=g.recorded_utc.max()
  for metric,cc,pc in [('Total_numeric18','ch_total_regular','pd_total'),('PSA9','ch_9','pd_9'),('PSA10','ch_10','pd_10')]:
   ct=g[['recorded_utc',cc]].rename(columns={'recorded_utc':'t',cc:'value'}).copy();pt=s[['pd_time',pc]].rename(columns={'pd_time':'t',pc:'value'}).dropna().copy()
   ce=ct[ct.value.diff().ne(0)].copy();pe=pt[pt.value.diff().ne(0)].copy();ce=ce.iloc[1:];pe=pe[pe.t.between(start,end)]
   for source,table in [('CollectHolo',ct),('PokeDATA',pt[pt.t.between(start,end)])]:
    tt=table.copy();tt['delta']=tt.value.diff();events.append(dict(Sample_ID=sid,metric=metric,source=source,rows=len(tt),decreases=int(tt.delta.lt(0).sum()),increases=int(tt.delta.gt(0).sum()),unchanged=int(tt.delta.eq(0).sum()),max_increase=tt.delta.max(),max_decrease=tt.delta.min()))
   # Unique state transitions only, no retrospective optimal lag search.
   ce=ce[~ce.value.duplicated(False)];pe=pe[~pe.value.duplicated(False)];common=ce.merge(pe,on='value',suffixes=('_CH','_PD'))
   for r in common.itertuples():lagrows.append(dict(Sample_ID=sid,metric=metric,state_value=r.value,CH_first_observed=r.t_CH,PD_first_observed=r.t_PD,PD_minus_CH_hours=(r.t_PD-r.t_CH).total_seconds()/3600))
 save(pd.DataFrame(events),'population_corrections.csv');save(pd.DataFrame(lagrows),'matched_state_timing.csv')
 # Price values remain the originals. Calculate the same return/premium/volatility definitions.
 pr=pd.read_csv(S/'02_combined/price_history.csv',dtype={'Sample_ID':str});pr=pr[pr.Sample_ID.isin(mm.Sample_ID)]
 pr['date']=pd.to_datetime(pr.date_utc,utc=True).dt.tz_localize(None);p=pr.pivot(index=['Sample_ID','date'],columns='series',values='value').reset_index().sort_values(['Sample_ID','date'])
 for short,col in [('raw','raw_price'),('9','psa_9_price'),('10','psa_10_price')]:
  p['log_'+short]=np.log(p[col].where(p[col]>0));extra=[]
  for sid,g in p[p[col].notna()].groupby('Sample_ID'):
   g=g.sort_values('date').copy();gap=g.date.diff().dt.days;g['ret_'+short]=(100*g['log_'+short].diff()).where(gap.eq(1)&g[col].gt(0)&g[col].shift().gt(0));g=g.set_index('date');g['vol30_'+short]=g['ret_'+short].rolling('30D',min_periods=15).std(ddof=1);extra.append(g[['Sample_ID','ret_'+short,'vol30_'+short]].reset_index())
  p=p.merge(pd.concat(extra),on=['Sample_ID','date'],how='left',validate='one_to_one')
 for grade in ['9','10']:
  p['prem'+grade]=p['log_'+grade]-p.log_raw;p['d_prem'+grade]=(100*p.groupby('Sample_ID')['prem'+grade].diff()).where(p.groupby('Sample_ID').date.diff().dt.days.eq(1))
 for h in [1,7,30]:
  fut=p[['Sample_ID','date','psa_9_price','psa_10_price']].copy();fut.date-=pd.Timedelta(days=h);fut=fut.rename(columns={k:f'f{h}_{k}' for k in ['psa_9_price','psa_10_price']});p=p.merge(fut,on=['Sample_ID','date'],how='left',validate='one_to_one')
  for g in ['9','10']:
   valid=p[f'f{h}_psa_{g}_price'].gt(0)&p[f'psa_{g}_price'].gt(0)&p.date.add(pd.Timedelta(days=h)).le(pd.Timestamp('2026-10-31'))
   p[f'return{h}_{g}']=100*np.log((p[f'f{h}_psa_{g}_price']/p[f'psa_{g}_price']).where(valid))
 panel=comparison.copy();panel['date']=panel.observation_date+pd.Timedelta(days=1)
 panel=panel.merge(p,on=['Sample_ID','date'],how='inner',validate='one_to_one');panel=panel[panel.date.le(pd.Timestamp('2026-10-31'))]
 assert panel.recorded_utc.lt(panel.date).all()
 for source,col in [('PD_numeric18','pd_total'),('CH_numeric18','ch_total_regular'),('CH_reported_total','ch_total_reported')]:
  panel['log_'+source]=np.log(panel[col].where(panel[col]>0));panel['growth_'+source]=(100*np.log(panel[col]/panel['lag1_'+col])).where(panel[col].gt(0)&panel['lag1_'+col].gt(0))
 save(panel,'Matched_Price_POP_Panel.csv','');save(p[p.date.between('2026-03-01','2026-10-31')],'actual_price_metrics.csv','data')
 # Compare rebuilt volatility to the original at actual overlapping dates.
 oldp=pd.read_csv(W/'outputs/pokemon_empirical_2026-11-14/data/panel_exact_observed_utc_dates.csv',usecols=['Sample_ID','date','vol30_9','vol30_10']);oldp.date=pd.to_datetime(oldp.date)
 vv=oldp.merge(p[['Sample_ID','date','vol30_9','vol30_10']],on=['Sample_ID','date'],suffixes=('_old','_new'))
 ve={g:float((vv[f'vol30_{g}_old']-vv[f'vol30_{g}_new']).abs().max()) for g in ['9','10']}
 # Rolling variance can retain tiny rounding residue after a large earlier return.
 # The original values are never edited. Both new POP-source regressions share the identical rebuilt price metric.
 assert max(ve.values())<1e-5,ve
 dump(dict(original_external_rows=len(x),external_specs=len(u),external_request_rows=x.request_row.nunique(),first_date=x.date.min(),last_date=x.date.max(),matched_cards=len(mm),unmatched_final=200-len(mm),unused_external=len(u)-len(mm),native_total_identity_all_rows=True,qualified_sum_identity_all_rows=True,comparison_rows=len(comparison),comparison_rows_in_PD_window=int(comparison.pd_total.notna().sum()),exact_population_timestamp_matches=int(comparison.exact_timestamp_match.sum()),price_panel_rows=len(panel),price_panel_cards=panel.Sample_ID.nunique(),price_first=panel.date.min(),price_last=panel.date.max(),no_CH_POP_interpolation=True,all_population_information_before_price=True,volatility_reproduction_max_abs_error=ve),'preparation_audit.json')
 print('Prepared panel',len(panel),'cards',panel.Sample_ID.nunique(),flush=True)
