from pathlib import Path
import sys, json, hashlib, csv, math, shutil, re
from collections import Counter
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
import pandas as pd
import numpy as np

ROOT=Path('@DESKTOP@/Pokemon_Paper_Preparation_2026-11-15')
SRC=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
COST=Path('@DESKTOP@/Pokemon_Cost_Floor_Analysis_2026-11-14')
FEES=Path('@DESKTOP@/PSA_Historical_Grading_Fees_2022_2026')
CWD=Path('@WORKSPACE@')
INPUTS=[SRC,FEES,COST,CWD/'outputs/pokemon_empirical_2026-11-14',CWD/'outputs/pokemon_robustness_2026-11-14']
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(4*1024*1024),b''):h.update(x)
 return h.hexdigest()
def snapshot(name):
 rows=[]
 for base in INPUTS:
  for p in sorted(base.rglob('*')):
   if p.is_file():rows.append(dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)))
 df=pd.DataFrame(rows);df.to_csv(ROOT/'audit'/name,index=False);return df
def save(df,name):df.to_csv(ROOT/'tables'/name,index=False,encoding='utf-8-sig')
def write_json(obj,name):
 (ROOT/'audit'/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=lambda x:x.item() if hasattr(x,'item') else str(x)))

if __name__=='__main__':
 before=snapshot('input_hashes_before.csv');print('Hashed',len(before),'input files',flush=True)
 sealed=pd.read_csv(COST/'reproducibility/output_file_manifest.csv')
 sealed_check=[]
 for r in sealed.to_dict('records'):
  p=COST/r['file'];sealed_check.append(dict(file=r['file'],match=p.exists() and sha(p)==r['sha256']))
 pd.DataFrame(sealed_check).to_csv(ROOT/'audit/cost_seal_check.csv',index=False)
 assert all(x['match'] for x in sealed_check)
 price=pd.read_csv(SRC/'02_combined/price_history.csv',dtype={'Sample_ID':str,'PSA_Spec_ID':str})
 price['date']=pd.to_datetime(price.date_utc,utc=True)
 cmp={sid:g for sid,g in price.groupby('Sample_ID')}
 raw_schema=Counter();root_schema=Counter();vol=Counter();totals=Counter();dates_cache={}; raw_checks=[];pop_audit=[]
 for card in sorted((SRC/'01_cards').iterdir()):
  if not card.is_dir():continue
  val=json.loads((card/'validation.json').read_text());sid=val['Sample_ID'];target=cmp[sid]
  mapping={(r.series,r.date_utc):r.value for r in target.itertuples()}
  nr=0;diff=0;files=0;volume_n=Counter();source_hash_ok=True
  saved_hash={x['file']:x['sha256'] for x in val['raw_files']}
  for p in sorted((card/'raw').glob('price_page*.json')):
   files+=1;totals['price_files']+=1
   j=json.loads(p.read_text());root_schema.update(['|'.join(sorted(j))]);source_hash_ok&=sha(p)==saved_hash.get(p.name)
   if not j.get('ebay_avg'):totals['empty_price_files']+=1
   for r in j.get('ebay_avg',[]):
    grade=r.get('psa_grade');series={0:'raw_price',9:'psa_9_price',10:'psa_10_price'}.get(grade)
    if series is None:continue
    raw_schema.update(['|'.join(sorted(r))]);nr+=1;totals[series]+=1
    key=(series,'present' if 'volume'in r else 'absent','nonnull' if r.get('volume') is not None else 'null')
    vol[key]+=1
    dt=dates_cache.get(r['date_sold'])
    if dt is None:
     dt=parsedate_to_datetime(r['date_sold']).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ');dates_cache[r['date_sold']]=dt
    x=mapping.get((series,dt));v=r['sold_price']
    if x is None or not math.isclose(x,v,rel_tol=1e-12,abs_tol=1e-10):diff+=1
  pp=card/'raw/population_page_00.json';pj=json.loads(pp.read_text());source_hash_ok&=sha(pp)==saved_hash.get(pp.name)
  po=pd.DataFrame(pj['pop_data']);po['dt']=pd.to_datetime(po.date,utc=True,format='mixed');po=po.sort_values(['grade','dt'])
  d=po.groupby('grade')['pop'].diff()
  pop_audit.append(dict(Sample_ID=sid,records=len(po),grades=po.grade.nunique(),first=str(po.dt.min()),last=str(po.dt.max()),decreases=int(d.lt(0).sum()),non_midnight=int((po.dt!=po.dt.dt.normalize()).sum()),all18_at_baseline=val['population_all_18_grades_at_baseline']))
  raw_checks.append(dict(Sample_ID=sid,price_files=files,raw_selected_rows=nr,combined_rows=len(target),value_mismatches=diff,raw_hashes_match=source_hash_ok))
  totals['pop_files']+=1;totals['pop_records']+=len(po)
 rawdf=pd.DataFrame(raw_checks);rawdf.to_csv(ROOT/'audit/raw_combined_reconciliation.csv',index=False)
 assert rawdf.value_mismatches.sum()==0 and (rawdf.raw_selected_rows==rawdf.combined_rows).all() and rawdf.raw_hashes_match.all()
 save(pd.DataFrame(pop_audit),'population_response_audit.csv')
 save(pd.DataFrame([dict(series=k[0],volume_field=k[1],availability=k[2],rows=n) for k,n in vol.items()]),'volume_field_availability_only.csv')
 # Descriptive price-curve diagnostics; no imputation and no regression estimation.
 diagnostics=[];longruns=[]
 periods=[('full_source',None,None),('study_2022_2026','2022-01-01','2026-10-31'),('strict_core_2025_2026','2025-01-01','2026-10-31')]
 for label,start,end in periods:
  pp=price.copy()
  if start:pp=pp[pp.date.ge(pd.Timestamp(start,tz='UTC')) & pp.date.le(pd.Timestamp(end,tz='UTC'))]
  for (sid,series),g in pp.groupby(['Sample_ID','series']):
   g=g.sort_values('date');prev=g.value.shift();gap=g.date.diff().dt.total_seconds().div(86400)
   valid=g.value.gt(0)&prev.gt(0)&gap.eq(1);change=g.value.sub(prev).abs().gt(1e-10*np.maximum(1,prev.abs()))&valid;flat=valid&~change
   # A constant-price spell requires consecutive daily observations; missing dates/nonpositive values break it.
   breaks=(~flat).cumsum();good=g.value.gt(0)
   runs=g[good].assign(run=breaks[good]).groupby('run').agg(start=('date','min'),end=('date','max'),days=('date','size'),price=('value','first'))
   long=runs[runs.days.ge(30)]
   diagnostics.append(dict(period=label,Sample_ID=sid,series=series,rows=len(g),positive_rows=int(good.sum()),nonpositive_rows=int((~good).sum()),valid_adjacent_days=int(valid.sum()),changed_days=int(change.sum()),unchanged_days=int(flat.sum()),gap_pairs=int(gap.gt(1).sum()),long_constant_run_rows=int(long.days.sum()),longest_constant_run_days=int(runs.days.max()),constant_runs_30plus=len(long),first=g.date.min().strftime('%Y-%m-%d'),last=g.date.max().strftime('%Y-%m-%d')))
   for r in long.reset_index().to_dict('records'):longruns.append(dict(period=label,Sample_ID=sid,series=series,**r))
 diag=pd.DataFrame(diagnostics);save(diag,'price_update_by_card.csv');save(pd.DataFrame(longruns),'constant_price_runs_30plus_days.csv')
 agg=diag.groupby(['period','series']).agg(rows=('rows','sum'),positive_rows=('positive_rows','sum'),nonpositive_rows=('nonpositive_rows','sum'),cards=('Sample_ID','nunique'),valid_adjacent_days=('valid_adjacent_days','sum'),changed_days=('changed_days','sum'),unchanged_days=('unchanged_days','sum'),gap_pairs=('gap_pairs','sum'),long_constant_run_rows=('long_constant_run_rows','sum'),longest_constant_run_days=('longest_constant_run_days','max'),constant_runs_30plus=('constant_runs_30plus','sum')).reset_index()
 agg['changed_fraction']=agg.changed_days/agg.valid_adjacent_days;agg['unchanged_fraction']=agg.unchanged_days/agg.valid_adjacent_days;agg['rows_in_30plus_run_fraction']=agg.long_constant_run_rows/agg.positive_rows
 save(agg,'price_update_summary.csv')
 # Read existing conditional comparisons once; same-card-month overlap is a requested descriptive check.
 cols=['Sample_ID','date','anchor','grade','service_offer_id','service','offer_type','benchmark','analysis_eligible','CCR','under_fee','official_fee_usd']
 cov=pd.read_csv(COST/'Price_Cost_Coverage.csv',usecols=cols);cov=cov[(cov.anchor=='month_end')&(cov.analysis_eligible==True)&(cov.offer_type=='standard')]
 overlaps=[]
 for (mode,offer,service),g in cov.groupby(['benchmark','service_offer_id','service']):
  a=g[g.grade==9].set_index(['Sample_ID','date']);b=g[g.grade==10].set_index(['Sample_ID','date']);assert a.index.is_unique and b.index.is_unique
  common=a.index.intersection(b.index);aa=a.loc[common];bb=b.loc[common]
  overlaps.append(dict(benchmark=mode,service_offer_id=offer,service=service,PSA9_N=len(a),PSA10_N=len(b),common_card_months=len(common),common_cards=common.get_level_values(0).nunique(),common_first=min(common.get_level_values(1)) if len(common) else None,common_last=max(common.get_level_values(1)) if len(common) else None,PSA9_only=len(a)-len(common),PSA10_only=len(b)-len(common),common_PSA9_under_fraction=aa.under_fee.mean(),common_PSA10_under_fraction=bb.under_fee.mean()))
 save(pd.DataFrame(overlaps),'same_card_month_grade_overlap.csv')
 monthly=pd.read_csv(COST/'data/monthly_actual_price_pop.csv',dtype={'PSA_Spec_ID':str});m=monthly[monthly.anchor=='month_end']
 sample=[]
 for col in ['raw_price','psa_9_price','psa_10_price','total_pop','psa_9_pop','psa_10_pop']:
  g=m[m[col].notna()];sample.append(dict(series=col,n=len(g),cards=g.Sample_ID.nunique(),first=g.date.min(),last=g.date.max(),definition='source actual month-end quote' if 'price' in col else 'as-of cumulative state within observed POP window'))
 save(pd.DataFrame(sample),'table1_sample.csv')
 standard=pd.read_csv(COST/'tables/all_standard_service_comparison.csv');t1=standard[(standard.benchmark=='Strict')&(standard.weight=='observation')]
 save(t1,'table1_all_standard_services.csv')
 primary=pd.read_csv(COST/'tables/primary_regression_results.csv');robust=pd.read_csv(COST/'Robustness_Results.csv');focal=pd.read_csv(COST/'tables/regression_focal_coefficients.csv')
 corekeys=['service_offer_id','grade','model','outcome','horizon_months','term']
 trend=robust[(robust.benchmark=='Strict')&(robust.variant=='card_trends')&(robust.anchor=='month_end')].merge(primary[corekeys],on=corekeys,how='inner',validate='one_to_one')
 assert len(primary)==144 and len(trend)==144
 t2=pd.concat([primary.assign(panel='baseline_primary'),trend.assign(panel='card_trends')],ignore_index=True).sort_values(['service','grade','outcome','horizon_months','model','panel'])
 save(t2,'table2_complete_primary_and_trends.csv')
 # Supplementary exact extracts include all status flags, not only significant coefficients.
 shutil.copy2(COST/'tables/primary_regression_results.csv',ROOT/'tables/primary_regression_results_unchanged.csv')
 shutil.copy2(COST/'Robustness_Results.csv',ROOT/'tables/Robustness_Results_unchanged.csv')
 shutil.copy2(COST/'tables/all_standard_service_comparison.csv',ROOT/'tables/all_standard_service_comparison_unchanged.csv')
 shutil.copy2(COST/'tables/coverage_service_summary.csv',ROOT/'tables/all_services_and_promotions_unchanged.csv')
 # Main Table 2 is mechanically selected: all six services, both grades, both outcomes, h=3, both main models, baseline+trends.
 main=t2[t2.horizon_months==3].copy();assert len(main)==96
 save(main,'table2_h3_all_services_grades_models.csv')
 extra=focal[(focal.benchmark=='Strict')&(focal.variant=='base')&(focal.model=='AdjustedState')&(focal.outcome.isin(['decline','downside','delta_total_pop','delta_psa_9_pop','delta_psa_10_pop']))]
 save(extra,'supplement_strict_downside_pop_counts_all_horizons.csv')
 sig=focal[focal.p_holm.lt(.05)];save(sig,'all_corrected_significant_focal_results.csv')
 # Workbook transfer uses full native float precision, not pandas to_json's default rounding.
 def tab(df,columns):
  z=df.reindex(columns=columns).astype(object);z=z.where(pd.notna(z),None)
  return dict(columns=columns,data=z.to_numpy().tolist())
 maincols=['service','grade','outcome','model','panel','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','months','date_first','date_last','model_id','holm_family']
 allcols=['service','grade','horizon_months','outcome','model','panel','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','months','date_first','date_last','model_id','holm_family']
 data={'표본':tab(pd.DataFrame(sample),['series','n','cards','first','last','definition']),
 'Table1':tab(t1,['service','grade','n_card_months','cards','first_date','last_date','fraction_CCR_le1','CCR_median','Margin_median','comparison_status']),
 '등급공통표본':tab(pd.DataFrame(overlaps),list(pd.DataFrame(overlaps).columns)),
 'Table2_3개월':tab(main,maincols),
 '전체주검정':tab(t2,allcols)}
 (ROOT/'audit/workbook_data.json').write_text(json.dumps(data,ensure_ascii=False,allow_nan=False))
 write_json(dict(source_counts=totals,price_root_schemas=dict(root_schema),price_record_schemas=dict(raw_schema),all_raw_hashes_match=bool(rawdf.raw_hashes_match.all()),raw_combined_all_selected_prices_match=True,all_price_dates_midnight_utc=bool(price.date.eq(price.date.dt.normalize()).all()),pop_decreases=sum(x['decreases'] for x in pop_audit),pop_non_midnight=sum(x['non_midnight'] for x in pop_audit),input_files=len(before),sealed_cost_files=len(sealed_check),new_regressions_run=0),'measurement_audit.json')
 print(agg.to_string(index=False));print(pd.DataFrame(overlaps).query("benchmark=='Strict' and service=='Value Bulk'").to_string(index=False));print('Audits and exact result extracts saved',flush=True)
