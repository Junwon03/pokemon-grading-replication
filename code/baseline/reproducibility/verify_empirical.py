from pathlib import Path
import json, hashlib, sys
import numpy as np
import pandas as pd
import scipy, statsmodels, linearmodels
import statsmodels.api as sm
from linearmodels.panel import PanelOLS
from pyhdfe import create

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'work/collection200').is_dir()); OUT=ROOT/'outputs/pokemon_empirical_2026-11-14'
d=pd.read_csv(OUT/'data/panel_exact_observed_utc_dates.csv',parse_dates=['date'],low_memory=False)
audit=json.loads((OUT/'reproducibility/audit.json').read_text())
ss=d.dropna(subset=['prem9','log_total_pop']).copy()
ids=sorted(ss.Sample_ID.unique())[:6]
ss=ss[ss.Sample_ID.isin(ids)&ss.date.ge('2025-01-01')&ss.date.le('2025-06-30')].sort_values(['Sample_ID','date'])
ss=ss.set_index(['Sample_ID','date']); ec=pd.factorize(ss.index.get_level_values(0))[0];tc=pd.factorize(ss.index.get_level_values(1))[0]
clusters=pd.DataFrame({'e':ec,'t':tc},index=ss.index)
res=PanelOLS(ss.prem9,ss[['log_total_pop']],entity_effects=True,time_effects=True).fit(cov_type='clustered',clusters=clusters,group_debias=True,debiased=True,low_memory=True)
# Independent explicit fixed-effect dummy OLS (no intercept, all card dummies and omit one date dummy).
dummy_e=pd.get_dummies(ec,dtype=float)
dummy_t=pd.get_dummies(tc,dtype=float).iloc[:,1:]
X=np.column_stack([ss.log_total_pop.values,dummy_e.values,dummy_t.values])
ols=sm.OLS(ss.prem9.values,X).fit()
err=float(abs(ols.params[0]-res.params.iloc[0]))
assert err<1e-9,(err,ols.params[0],res.params.iloc[0])
# Independent FE projection and two-way cluster score covariance, including small sample factors.
alg=create(np.column_stack([ec,tc]),drop_singletons=False)
xy=alg.residualize(np.column_stack([ss.log_total_pop,ss.prem9]))
x=xy[:,:1]; y=xy[:,1:]; b=np.linalg.lstsq(x,y,rcond=None)[0];u=y-x@b;scores=x*u;n=len(x)
def meat(c):
    sums=np.zeros((c.max()+1,1));np.add.at(sums,c,scores)
    G=len(sums);return sums.T@sums*G/(G-1)*(n-1)/n
M=meat(ec)+meat(tc)-meat(np.arange(n))
inv=np.linalg.inv(x.T@x)
cov=inv@M@inv*n/res.df_resid
se_err=float(abs(np.sqrt(cov[0,0])-res.std_errors.iloc[0]))
assert np.isclose(np.sqrt(cov[0,0]),res.std_errors.iloc[0],rtol=1e-7,atol=1e-10),(cov[0,0],res.cov.iloc[0,0],se_err)
# Original hashes unchanged after processing.
hashes=pd.read_csv(OUT/'reproducibility/source_sha256.csv')
for row in hashes.itertuples():assert hashlib.sha256(Path(row.file).read_bytes()).hexdigest()==row.sha256
SRC=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
raw_n=0;rawbytes=0
for p in sorted((SRC/'01_cards').glob('*/validation.json')):
    v=json.loads(p.read_text())
    for r in v['raw_files']:
        f=p.parent/'raw'/r['file'];bts=f.read_bytes()
        assert hashlib.sha256(bts).hexdigest()==r['sha256'],str(f)
        raw_n+=1;rawbytes+=len(bts)
complete=d[['raw_price','psa_9_price','psa_10_price','total_pop','psa_9_pop','psa_10_pop']].notna().all(axis=1)
date_n=d[complete].groupby('date').Sample_ID.nunique()
all200=date_n[date_n==200].index
audit['all_200_same_day_six_series_count']=len(all200)
audit['max_cards_on_one_complete_date']=int(date_n.max())
audit['all_200_same_day_first']=str(all200.min()) if len(all200) else None
audit['all_200_same_day_last']=str(all200.max()) if len(all200) else None
(OUT/'reproducibility/audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
checks={'explicit_dummy_ols_coefficient_abs_error':err,'independent_two_way_cluster_se_abs_error':se_err,'crosscheck_n':n,'source_csv_hashes_unchanged':True,'raw_json_hashes_verified_files':raw_n,'raw_json_verified_bytes':rawbytes,'all_200_same_day_complete_count':len(all200),'max_cards_on_one_complete_date':int(date_n.max()),'software':{'python':sys.version,'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__,'statsmodels':statsmodels.__version__,'linearmodels':linearmodels.__version__}}
(OUT/'reproducibility/verification.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
print(json.dumps(checks,ensure_ascii=False,indent=2))
