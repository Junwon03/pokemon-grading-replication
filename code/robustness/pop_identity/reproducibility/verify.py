from common import *
from statsmodels.stats.multitest import multipletests

if __name__=='__main__':
 assert json.loads((O/'reproducibility/model_run_complete.json').read_text())['complete']
 st=pd.read_csv(O/'tables/model_status.csv');r=pd.read_csv(O/'tables/all_new_coefficients.csv');parts=pd.read_csv(O/'tables/model_card_participation.csv')
 assert st.status.eq('estimated').all() and st.run_key.is_unique
 assert not parts[parts['sample'].isin([173,191])].Sample_ID.isin(HOLD).any()
 assert parts[parts['sample'].eq(182)].Sample_ID.nunique()==182
 assert parts[parts['sample'].eq(173)].Sample_ID.nunique()==173
 assert parts[parts['sample'].eq(200)].Sample_ID.nunique()==200
 assert parts[parts['sample'].eq(191)].Sample_ID.nunique()==191
 sums=parts.groupby('run_key').n.sum();assert st.set_index('run_key').n.eq(sums).all()
 ext=st[st.group.eq('external')]
 for col in ['sample_sha256','price_outcome_controls_sha256','n','cards','dates']:
  assert ext.groupby(['sample','variant','model'])[col].nunique().eq(1).all()
 x=pd.read_csv(E/'Matched_Price_POP_Panel.csv',parse_dates=['date','recorded_utc','pd_time'],low_memory=False)
 assert x.recorded_utc.lt(x.date).all()
 assert x.loc[x.pd_time.notna(),'pd_time'].le(x.loc[x.pd_time.notna(),'recorded_utc']).all()
 assert x.date.eq(pd.to_datetime(x.observation_date)+pd.Timedelta(days=1)).all()
 # Check each saved price cell against its unchanged original price-history row.
 prices=pd.read_csv(R/'PokeDATA_200_History_2026-11-13/02_combined/price_history.csv',usecols=['Sample_ID','date_utc','series','value'])
 prices['date']=pd.to_datetime(prices.date_utc,utc=True).dt.tz_localize(None)
 pv=prices.pivot(index=['Sample_ID','date'],columns='series',values='value').reset_index()
 z=x.merge(pv,on=['Sample_ID','date'],suffixes=('_panel','_raw'),how='left',validate='one_to_one')
 pricecheck=[]
 for k in ['raw_price','psa_9_price','psa_10_price']:
  aa=z[k+'_panel'].to_numpy();bb=z[k+'_raw'].to_numpy()
  assert np.isnan(aa).tolist()==np.isnan(bb).tolist()
  good=np.isfinite(aa)&np.isfinite(bb);diff=abs(aa[good]-bb[good]);scale=np.maximum(1.,np.maximum(abs(aa[good]),abs(bb[good])))
  # Original CSV numeric serializations can differ at the final float64 digit.
  # Keep the stored panel unchanged; test a floating-point precision bound,
  # not an economically meaningful price tolerance.
  bound=16*np.finfo(float).eps*scale
  assert np.all(diff<=bound),(k,diff.max(),(diff/bound).max())
  pricecheck.append(dict(series=k,cells=len(aa),missing_cells=int(np.isnan(aa).sum()),binary_roundtrip_differences=int((diff!=0).sum()),max_abs_difference=float(diff.max()),max_relative_to_scale=float((diff/scale).max()),precision_bound='16 * float64 epsilon * max(1, abs(panel), abs(original))',stored_panel_modified=False))
 save(pd.DataFrame(pricecheck),'reproducibility/raw_price_precision_check.csv')
 # Independently solve an actual173-card model with explicit card/date dummies
 # and the scalar two-way cluster score formula. This is estimator verification,
 # not a new economic specification or a subsample selected by results.
 cols=['prem9','log_PD_numeric18','log_CH_numeric18','log_CH_reported_total']
 a=x[~x.Sample_ID.isin(HOLD)].dropna(subset=cols).sort_values(['Sample_ID','date'])
 e=pd.factorize(a.Sample_ID,sort=True)[0];t=pd.factorize(a.date,sort=True)[0];nn=len(a);ne=e.max()+1;nt=t.max()+1
 design=np.column_stack([a.log_CH_numeric18.to_numpy(),np.eye(ne)[e],np.eye(nt)[t][:,1:]])
 yy=a.prem9.to_numpy();b=np.linalg.lstsq(design,yy,rcond=None)[0];u=yy-design@b
 bread=np.linalg.inv(design.T@design);influence=u*(design@bread[:,0]);dfres=nn-design.shape[1]
 score_e=np.bincount(e,weights=influence);score_t=np.bincount(t,weights=influence)
 var=(ne/(ne-1)*(nn-1)/dfres)*sum(score_e**2)+(nt/(nt-1)*(nn-1)/dfres)*sum(score_t**2)-(nn/dfres)*sum(influence**2)
 reference=r[(r.group=='external')&(r['sample']==173)&(r.variant=='daily')&(r.model=='L9')&(r.source=='CH_numeric18')&(r.term=='pop')].iloc[0]
 betaerr=float(abs(b[0]-reference.coefficient));seerr=float(abs(np.sqrt(var)-reference.cluster_se))
 assert betaerr<1e-8 and seerr<1e-8,(betaerr,seerr)
 dump(dict(actual_model='external173 daily L9 CH_numeric18',n=nn,cards=int(ne),dates=int(nt),explicit_dummy_columns=design.shape[1],coefficient_abs_error=betaerr,cluster_SE_abs_error=seerr,no_new_hypothesis=True),'reproducibility/independent_estimator_check.json')
 ee=pd.read_csv(O/'tables/external_full_66_by_sample.csv');ll=pd.read_csv(O/'tables/long_all_reestimated_coefficients.csv')
 for _,g in ee.groupby('sample'):
  assert len(g)==66 and np.allclose(g.p_holm,multipletests(g.p_value,method='holm')[1])
 for sam in [200,191]:
  g=ll[(ll['sample']==sam)&ll.variant.eq('event_baseline')];assert len(g)==15
  assert np.allclose(g.p_holm,multipletests(g.p_value,method='holm')[1])
 g=ll[(ll['sample']==191)&ll.holm_family.eq('long_original_additional_40')];assert len(g)==40
 assert np.allclose(g.p_holm,multipletests(g.p_value,method='holm')[1])
 g=ll[ll.holm_family.eq('requested_V9_trend_diagnostic_2_NOT_original')];assert len(g)==2
 assert np.allclose(g.p_holm,multipletests(g.p_value,method='holm')[1])
 before=pd.read_csv(O/'reproducibility/input_hashes_before.csv');after=snapshot();save(after,'reproducibility/input_hashes_after.csv')
 check=before.merge(after,on='path',how='outer',suffixes=('_before','_after'),indicator=True)
 check['unchanged']=check._merge.eq('both')&check.sha256_before.eq(check.sha256_after)&check.bytes_before.eq(check.bytes_after)
 save(check,'reproducibility/input_integrity_check.csv');assert check.unchanged.all()
 result=dict(models=len(st),all_estimated=True,external_same_samples_and_prices=True,held_cards_absent_from_173_and_191=True,unchanged_raw_price_cells=3*len(z),raw_price_check_scope='Exact missingness; numeric equality within16 float64 eps relative scale. Original stored panel reused without edits.',raw_price_max_binary_roundtrip_difference=max(v['max_abs_difference'] for v in pricecheck),independent_beta_error=betaerr,independent_SE_error=seerr,original_files_checked=len(check),original_files_changed=int((~check.unchanged).sum()),negative_non_nuisance_cluster_variances=int(r.negative_cluster_variance.sum()),Holm_families_verified=[66,15,40,2],no_cost_regressions_reestimated=True)
 dump(result,'reproducibility/final_validation.json');log('Independent estimator, price-cell, sample, Holm and source-integrity checks passed')
 print(json.dumps(result,indent=2,ensure_ascii=False))
