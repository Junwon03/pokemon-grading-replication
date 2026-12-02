"""Read-only audit of frozen PokeDATA snapshots and 276 recorded events."""
from collections import Counter, defaultdict
from datetime import timezone
from email.utils import parsedate_to_datetime
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math
import re
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
PROJECT = OUT.parent.parent
RESEARCH = Path.home() / "Desktop/pokedata_research"
COL = RESEARCH / "PokeDATA_200_History_2026-11-13"
COST = RESEARCH / "Pokemon_Cost_Floor_Analysis_2026-11-14"
DEEP = PROJECT / "outputs/Pokemon_Card_Level_Deep_Dive"
HET = PROJECT / "outputs/Pokemon_Heterogeneity_Analysis"
APP = PROJECT / "outputs/Pokemon_Cost_Approach_2026-11-19"
MAN = COL / "00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv"
POP = COST / "data/pop_state_events.csv"
G = (0, 9, 10)
POINTS = {"JP-099":10, "JP-076":10, "JP-092":9, "JP-043":10, "EN-043":9,
          "JP-034":10, "JP-064":10, "EN-090":9, "JP-045":10, "EN-083":9,
          "EN-022":9, "EN-069":10}
INPUTS = [MAN, POP, DEEP/"Deep_Dive_Events.csv", DEEP/"All_200_Cards_Detailed.csv",
          HET/"Adjusted_Exploratory_Results.csv", HET/"Heterogeneity_Results.md",
          DEEP/"Card_Case_Studies.md", DEEP/"Card_Level_Research_Insights.md",
          APP/"Approach_Match_Support.csv", APP/"Approach_Result_Status.csv",
          APP/"Strict_Daily_Fee_Support.csv", COL/"02_combined/price_history.csv",
          Path.home()/"Desktop/Pokemon_Research_Master_Dossier_2026-11-19_REVISED.docx"]

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def save(x, filename):
    pd.DataFrame(x).to_csv(OUT/filename,index=False,encoding="utf-8-sig")

@lru_cache(maxsize=131072)
def ordinal(x):
    return parsedate_to_datetime(x).astimezone(timezone.utc).date().toordinal()

def iso(n):
    return pd.Timestamp.fromordinal(n).date().isoformat() if n else None

def finite(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)

def valid_volume(x):
    return finite(x) and x>=0 and x==int(x)

def positive(x):
    return finite(x) and x>0

def changed(previous, current):
    return positive(previous) and positive(current) and abs(current-previous)>1e-10*max(1,abs(previous))

def price_stats(prices):
    longest=run=updates=pairs=0
    last_d=None
    last_x=None
    for day,x in sorted(prices.items()):
        if not positive(x):
            last_d=None
            run=0
            continue
        contiguous=last_d == day-1
        differ=contiguous and changed(last_x,x)
        pairs+=contiguous
        updates+=differ
        run=(run+1) if contiguous and not differ else 1
        longest=max(longest,run)
        last_d,last_x=day,x
    return dict(price_adjacent_valid_pairs=pairs, price_update_pairs=updates,
                price_unchanged_pairs=pairs-updates, longest_unchanged_price_calendar_values=longest)

def lag_pop(states, date):
    if states.empty or date<states.index[0] or date>states.index[-1]:
        return None
    return states.iloc[states.index.searchsorted(date,side="right")-1]

def card_data(files, hashes):
    price={g:{} for g in G}
    vol={g:{} for g in G}
    trades={g:{} for g in G}
    issues={g:Counter() for g in G}
    markets=Counter()
    for path in files:
        raw=path.read_bytes()
        hashes[str(path)]=hashlib.sha256(raw).hexdigest()
        payload=json.loads(raw)
        for x in payload["ebay_avg"]:
            g=x.get("psa_grade")
            if g not in G:
                continue
            day=ordinal(x["date_sold"])
            if day in price[g]:
                issues[g]["price_duplicate_dates"]+=1
                if price[g][day]!=x.get("sold_price") or vol[g][day]!=("volume" in x,x.get("volume")):
                    issues[g]["price_conflicting_dates"]+=1
                    raise ValueError(f"Ambiguous price-date {path}, grade {g}, day {day}")
            price[g][day]=x.get("sold_price")
            vol[g][day]=("volume" in x,x.get("volume"))
        for x in payload["transactions"]:
            g=x.get("psa_grade")
            if g not in G:
                continue
            ident=x.get("id")
            venue=str(x.get("marketplace") or "").strip().lower()
            label="ebay" if venue=="ebay" else venue or "unknown"
            markets[label]+=1
            if not x.get("date_sold") or ident is None:
                issues[g]["trades_missing_date_or_provider_id"]+=1
                continue
            day=ordinal(x["date_sold"])
            item=x.get("ebay_item_id")
            values=(day,label,str(item) if item else None,x.get("sold_price"))
            if ident in trades[g]:
                issues[g]["repeated_provider_id"]+=1
                if trades[g][ident]!=values:
                    issues[g]["conflicting_provider_id"]+=1
                continue
            trades[g][ident]=values
    return price,vol,trades,issues,markets

def audit_grade(meta, g, prices, volume, tx, issues):
    days=tuple(sorted(prices))
    all_tx=Counter()
    ebay_tx=Counter()
    ebay_item_dates=defaultdict(set)
    ebay_item_count=Counter()
    ebay_price=defaultdict(list)
    item_event_dates=set()
    for day,market,item,price in tx.values():
        all_tx[day]+=1
        if market!="ebay":
            continue
        ebay_tx[day]+=1
        if item:
            ebay_item_count[item]+=1
            ebay_item_dates[item].add(day)
            item_event_dates.add((item,day))
        if positive(price):
            ebay_price[day].append(price)
        else:
            issues["ebay_trade_price_invalid"]+=1
    repeated={i for i,n in ebay_item_count.items() if n>1}
    ambiguity={d for i in repeated for d in ebay_item_dates[i]}
    stats=Counter(issues)
    stats.update({
        "price_dates":len(days), "ebay_saved_provider_ids":sum(ebay_tx.values()), "all_saved_provider_ids":len(tx),
        "ebay_saved_trade_days":len(ebay_tx),
        "ebay_distinct_item_ids":len(ebay_item_count),
        "ebay_additional_rows_repeated_itemid":sum(ebay_item_count[i]-1 for i in repeated),
        "ebay_multiday_item_ids":sum(len(v)>1 for v in ebay_item_dates.values()),
        "ebay_same_day_itemid_repeats":sum(ebay_item_count.values())-len(item_event_dates),
        "ebay_rows_missing_itemid":sum(ebay_tx.values())-sum(ebay_item_count.values()),
        "ebay_trade_days_outside_price_dates":sum(d not in prices for d in ebay_tx),
    })
    matched={}
    for day,(present,x) in volume.items():
        n=ebay_tx[day]
        stats["ebay_days_with_trade_and_price"]+=int(n>0)
        if not present:
            stats["volume_absent_dates"]+=1
        elif x is None:
            stats["volume_null_dates"]+=1
        elif not valid_volume(x):
            stats["volume_invalid_dates"]+=1
        else:
            matched[day]=int(x)==n and day not in ambiguity and not issues["conflicting_provider_id"]
            stats["volume_numeric_dates"]+=1
            stats["volume_zero_dates" if x==0 else "volume_positive_dates"]+=1
            stats["vol_eq_ebay_records"]+=int(x==n)
            stats["vol_eq_all_records"]+=int(x==all_tx[day])
            stats["volume_numeric_with_ebay"]+=int(n>0)
            stats["volume_numeric_without_ebay"]+=int(n==0)
            stats["vol_eq_ebay_on_ebay_trade_date"]+=int(n>0 and x==n)
            stats["vol_positive_equals_ebay"]+=int(x>0 and x==n)
            stats["vol_positive_equals_all"]+=int(x>0 and x==all_tx[day])
            stats["vol_positive_equals_7d_ebay"]+=int(x>0 and x==sum(ebay_tx[day-k] for k in range(7)))
            stats["vol_positive_without_ebay"]+=int(x>0 and n==0)
    trade_days=sorted(ebay_tx)
    stats["max_no_saved_ebay_between_trade_days"]=max((b-a-1 for a,b in zip(trade_days,trade_days[1:])),default=None)
    stats.update(price_stats(prices))
    num=sorted(matched)
    pmin,pmax=(min(days),max(days)) if days else (None,None)
    output={**meta,"grade":g,**stats, "price_first_utc":iso(pmin),"price_last_utc":iso(pmax),
            "volume_numeric_first_utc":iso(min(num,default=None)),"volume_numeric_last_utc":iso(max(num,default=None)),
            "ebay_first_saved_utc":iso(min(trade_days,default=None)),"ebay_last_saved_utc":iso(max(trade_days,default=None))}
    return output,ebay_tx,ebay_price,matched,all_tx

def window(dates, vol, trades, trade_prices, matched, all_tx):
    numeric={d:vol[d][1] for d in dates if d in vol and valid_volume(vol[d][1])}
    counts=[trades[d] for d in dates]
    prices=[p for d in dates for p in trade_prices.get(d,[])]
    exact=sum(bool(matched.get(d)) for d in dates)
    return {
        "volume_numeric_days":len(numeric),"volume_explicit_zero_days":sum(v==0 for v in numeric.values()),
        "volume_missing_or_invalid_days":len(dates)-len(numeric),
        "all_saved_market_records":sum(all_tx[d] for d in dates),
        "all_saved_market_trade_days":sum(all_tx[d]>0 for d in dates),
        "volume_and_all_market_count_exact_days":sum(value==all_tx[d] for d,value in numeric.items()),
        "saved_ebay_records":sum(counts),"saved_ebay_trade_days":sum(c>0 for c in counts),
        "saved_ebay_positive_price_records":len(prices),
        "saved_ebay_price_median_as_recorded":float(np.median(prices)) if prices else np.nan,
        "volume_and_ebay_count_exact_unambiguous_days":exact,
        "reconciled_28d_saved_ebay_records":sum(counts) if exact==len(dates) else np.nan,
    }

def safe_pct(before, after):
    return 100*(after/before-1) if before>0 else np.nan

def event_features(events, daily, popdata, fees):
    out=[]
    for row in events.to_dict("records"):
        sid=row["Sample_ID"]
        g=row["grade"]
        when=row["date"]
        t=when.toordinal()
        price,vol,trades,trade_prices,matched,all_tx=daily[sid,g]
        pre=window(range(t-28,t),vol,trades,trade_prices,matched,all_tx)
        post=window(range(t+1,t+29),vol,trades,trade_prices,matched,all_tx)
        fs={f"pre_{k}":v for k,v in pre.items()} | {f"post_{k}":v for k,v in post.items()}
        fs["any_post_trade_records"] = post["saved_ebay_trade_days"]>0
        fs["post_data_quality_class"]=None
        fs["post_display_updates_recalculated"]=sum(changed(price.get(d-1),price.get(d)) for d in range(t+1,t+29))
        assert fs["post_display_updates_recalculated"]==row["follow_updates"]
        fs["pre_display_updates_recalculated"]=sum(changed(price.get(d-1),price.get(d)) for d in range(t-27,t+1))
        assert fs["pre_display_updates_recalculated"]==row["pre_updates"]
        assert math.isclose(100*max(0,1-min(price[d] for d in range(t+1,t+29))/price[t]),row["drawdown"],abs_tol=1e-10)
        assert 28==sum(positive(price.get(d)) for d in range(t+1,t+29))
        assert math.isclose(price[t],row["grade_price"],rel_tol=1e-10)
        assert math.isclose(fees.loc[when], row["official_fee"], rel_tol=1e-10)
        assert math.isclose(row["raw_price"]+row["official_fee"],row["cost_line_at_event"],rel_tol=1e-10)
        if row["drawdown"]<=5:
            if row["follow_updates"]<=1:
                label="C3_sparse_display_updates"
            elif post["saved_ebay_trade_days"]>=2:
                label="C1_multiple_saved_trade_days_and_updates"
            elif post["saved_ebay_trade_days"]==1 or post["volume_numeric_days"]>0:
                label="C2_limited_saved_trades_and_updates"
            else:
                label="C4_no_trade_or_numeric_volume_evidence"
            fs["post_data_quality_class"]=label
        state=popdata[sid]
        now=lag_pop(state,when)
        before=lag_pop(state,when-pd.Timedelta(days=28))
        for rowname,x,existing in [("at",now,row["pop_asof"]),("lag",before,row["pop_lag28_asof"])]:
            if x is not None:
                assert x.name==existing,(sid,when,rowname,x.name,existing)
            else:
                assert pd.isna(existing),(sid,when,rowname,existing)
        for k in ["total_pop","psa_9_pop","psa_10_pop"]:
            x=float(now[k]) if now is not None else np.nan
            y=float(before[k]) if before is not None else np.nan
            fs[f"{k}_at_t"]=x
            fs[f"{k}_pre28"]=y
            fs[f"{k}_pre_delta"]=x-y
            fs[f"{k}_pre_growth_pct"]=safe_pct(y,x)
        if np.isfinite(fs["psa_9_pop_at_t"]):
            assert math.isclose(fs["psa_9_pop_at_t"],row["psa_9_pop"]) and math.isclose(fs["psa_10_pop_at_t"],row["psa_10_pop"])
        for k in ["psa_9_pop","psa_10_pop"]:
            q=fs[f"{k}_at_t"]
            fs[f"{k}_share_of_total_pct"]=100*q/fs["total_pop_at_t"] if fs["total_pop_at_t"]>0 else np.nan
            tot910=fs["psa_9_pop_at_t"]+fs["psa_10_pop_at_t"]
            fs[f"{k}_share_of_9_10_pct"]=100*q/tot910 if tot910>0 else np.nan
        own=f"psa_{g}_pop"
        fs["focal_pop_at_t"]=fs[own+"_at_t"]
        fs["focal_pop_pre_delta"]=fs[own+"_pre_delta"]
        fs["focal_pop_pre_growth_pct"]=fs[own+"_pre_growth_pct"]
        growth=np.log1p(fs[own+"_at_t"])-np.log1p(fs[own+"_pre28"])
        assert np.isclose(growth,row["grade_pop_growth"],equal_nan=True)
        fs["demand_observation"]="not_measured"
        fs["official_rarity_use_in_inference"]="not_available_for_uniform_sample"
        out.append(row | fs)
    return pd.DataFrame(out)

def safe_rate(a,b):
    return a/b if b else np.nan

def model_audit(events, audit):
    foci=["log_archived_tx","log_total_pop","grade_pop_growth"]
    controls=["log_grade_price","grade_r1","grade_r28","raw_volatility"]
    features=foci+controls
    support=[]
    fits=[]
    for grade, subset in events.groupby("grade"):
        sub=subset.assign(log_archived_tx=np.log1p(subset.pre_reconciled_28d_saved_ebay_records),
                          log_total_pop=np.log1p(subset.total_pop_at_t))
        v=sub.dropna(subset=features+["drawdown"])
        n=len(v)
        nc=v.Sample_ID.nunique()
        nm=v.month.nunique()
        max_month=float(v.month.value_counts(normalize=True).max()) if nm else np.nan
        agr=audit.loc[audit.grade.eq(grade)].sum(numeric_only=True)
        positive_exact=safe_rate(agr.vol_positive_equals_ebay,agr.volume_positive_dates)
        failures=[]
        for good, label in [(n/len(sub)>=.75,"complete_share"),(n>=60,"events"),(nc>=30,"cards"),(nm>=10,"months"),
                            (max_month<=.30,"max_month_share"),(positive_exact>=.99,"positive_volume_agreement")]:
            if not good:
                failures.append(label)
        meta={"grade":grade,"all_events":len(sub),"joint_complete":n,"share_complete":n/len(sub),
              "cards":nc,"months":nm,"max_month_share":max_month,"positive_volume_same_utc_count_agreement":positive_exact}
        if not failures:
            import statsmodels.api as sm
            from statsmodels.stats.sandwich_covariance import cov_cluster_2groups
            from scipy.stats import t
            dev=v[features].std(ddof=0)
            xx=sm.add_constant(pd.concat([(v[features]-v[features].mean())/dev,
                                           pd.get_dummies(v.month,drop_first=True,dtype=float)],axis=1))
            if (dev<=0).any() or not np.isfinite(xx.to_numpy()).all() or np.linalg.matrix_rank(xx)!=xx.shape[1]:
                failures.append("matrix_rank_or_zero_variance")
            else:
                mod=sm.OLS(v.drawdown,xx).fit()
                vcov=cov_cluster_2groups(mod,pd.factorize(v.Sample_ID)[0],pd.factorize(v.month)[0])[0]
                df=min(nc,nm)-1
                for x in features:
                    coeff=float(mod.params[x])
                    index=xx.columns.get_loc(x)
                    vv=vcov[index,index]
                    se=np.sqrt(vv) if vv>=0 else np.nan
                    fits.append(meta | {"variable":x,"focal":x in foci,"beta_pp_per_sd":coeff,"se":se,
                                         "ci_low":coeff-t.ppf(.975,df)*se,"ci_high":coeff+t.ppf(.975,df)*se,
                                         "p":2*t.sf(abs(coeff/se),df) if se>0 else np.nan,"df":df,"r2":mod.rsquared})
        support.append(meta | {"status":"not_estimated" if failures else "estimated","failures":"|".join(failures)})
    fit=pd.DataFrame(fits)
    if len(fit):
        from statsmodels.stats.multitest import multipletests
        fit["p_holm_exploratory"]=np.nan
        keep=fit.focal & fit.p.notna()
        if keep.any():
            fit.loc[keep,"p_holm_exploratory"]=multipletests(fit.loc[keep,"p"].tolist()+[1.]*(6-int(keep.sum())),method="holm")[1][:int(keep.sum())]
    return pd.DataFrame(support),fit

def comparisons(e):
    cols=["pre_reconciled_28d_saved_ebay_records","pre_saved_ebay_records","pre_volume_numeric_days","pre_updates",
          "focal_pop_at_t","total_pop_at_t","focal_pop_pre_delta","focal_pop_pre_growth_pct",
          "total_pop_pre_growth_pct","grade_pop_growth","grade_r28","raw_volatility","grade_price"]
    records=[]
    for grade,g in e.groupby("grade"):
        for k in cols:
            s=g.dropna(subset=[k])
            q1,q3=s[k].quantile([.25,.75]) if len(s) else (np.nan,np.nan)
            low=s[s[k]<=q1]
            high=s[s[k]>=q3]
            summary={"grade":grade,"feature":k,"total_events":len(g),"available":len(s),"available_cards":s.Sample_ID.nunique(),
                     "feature_q1":q1,"feature_q3":q3,"min_max_quantiles_can_compare":q1<q3 and min(len(low),len(high))>=10}
            for name,x in [("stable",s[s.drawdown.le(5)]),("large",s[s.drawdown.gt(15)])]:
                summary|={name+"_known_n":len(x),name+"_feature_median":x[k].median() if len(x) else np.nan}
            for group,x in [("low",low),("high",high)]:
                summary|={group+"_n":len(x),group+"_cards":x.Sample_ID.nunique()}
                if summary["min_max_quantiles_can_compare"]:
                    summary|={group+"_median_drawdown":x.drawdown.median(),
                              group+"_stable_share":x.drawdown.le(5).mean(),group+"_large_share":x.drawdown.gt(15).mean()}
            records.append(summary)
    return records

def input_checks():
    frozen=(OUT/"Analysis_Protocol.sha256").read_text().split()[0]
    assert digest(OUT/"Analysis_Protocol.md")==frozen
    src={str(p):digest(p) for p in INPUTS}
    app=pd.read_csv(APP/"Approach_Result_Status.csv")
    assert len(app)==12 and app.classification.eq("D").all() and app.estimate.isna().all()
    manifest=pd.read_csv(MAN,dtype={"PSA_Spec_ID":str})
    assert len(manifest)==200 and not manifest.Sample_ID.duplicated().any()
    event=pd.read_csv(DEEP/"Deep_Dive_Events.csv",parse_dates=["date","pop_asof","pop_lag28_asof"],dtype={"PSA_Spec_ID":str})
    assert len(event)==276 and event.grade.value_counts().to_dict()=={10:190,9:86}
    assert event.Sample_ID.nunique()==103 and not event.duplicated(["Sample_ID","grade","date"]).any()
    return src,manifest,event

def main():
    src,manifest,events=input_checks()
    raw={}
    coverage=[]
    markets=Counter()
    daily={}
    need=set(zip(events.Sample_ID,events.grade))
    dirs={p.name.split("_")[-1]:p for p in (COL/"01_cards").iterdir() if p.is_dir()}
    columns=["Sample_ID","Card_Title","Language","Category","Set","Card_Number","PSA_Spec_ID"]
    for meta in manifest[columns].to_dict("records"):
        sid=meta["Sample_ID"]
        files=sorted((dirs[sid]/"raw").glob("price_page_*.json"))
        assert files,sid
        prices,vol,trades,issues,m=card_data(files,raw)
        markets.update(m)
        for g in G:
            cov, ebay, trade_price, exact, all_tx=audit_grade(meta,g,prices[g],vol[g],trades[g],issues[g])
            coverage.append(cov)
            if (sid,g) in need:
                # Store only the event neighborhoods, rather than exporting the underlying transactions.
                card_events=events.loc[events.Sample_ID.eq(sid)&events.grade.eq(g),"date"]
                zone={t.toordinal()+k for t in card_events for k in range(-28,29)}
                keep=lambda d:{i:d[i] for i in zone if i in d}
                daily[sid,g]=(keep(prices[g]),keep(vol[g]),Counter(keep(ebay)),keep(trade_price),keep(exact),Counter(keep(all_tx)))
    assert len(raw)==1453
    cov=pd.DataFrame(coverage)
    # Populate the recorded count fields on card grades with no events for that counter.
    defaults=[c for c in cov.columns if c not in columns+["grade"] and not re.search(r"utc|between_trade_days",c)]
    cov[defaults]=cov[defaults].fillna(0)
    optional=["repeated_provider_id","conflicting_provider_id","trades_missing_date_or_provider_id","price_duplicate_dates",
              "price_conflicting_dates","volume_invalid_dates","volume_absent_dates","ebay_trade_price_invalid"]
    for x in optional:
        if x not in cov:cov[x]=0
    cov["volume_numeric_share"]=cov.volume_numeric_dates/cov.price_dates.replace(0,np.nan)
    cov["vol_ebay_exact_share"]=cov.vol_eq_ebay_records/cov.volume_numeric_dates.replace(0,np.nan)
    cov["vol_positive_ebay_exact_share"]=cov.vol_positive_equals_ebay/cov.volume_positive_dates.replace(0,np.nan)
    cov["unchanged_adjacent_share"]=cov.price_unchanged_pairs/cov.price_adjacent_valid_pairs.replace(0,np.nan)
    save(cov,"Transaction_Coverage_By_Card_Grade.csv")
    z=manifest[columns].copy()
    for g,label in [(0,"Raw"),(9,"PSA9"),(10,"PSA10")]:
        c=cov.loc[cov.grade.eq(g)].drop(columns=[x for x in columns if x!="Sample_ID"]+["grade"])
        z=z.merge(c.rename(columns={k:f"{label}_{k}" for k in c.columns if k!="Sample_ID"}),on="Sample_ID",validate="1:1")
    assert len(z)==200
    grade_totals=cov.groupby("grade").sum(numeric_only=True)
    grade_totals=grade_totals.drop(columns=[col for col in grade_totals if col.endswith("_share")])
    for col in [key for key in cov.columns if key.startswith(("max_", "longest_"))]:
        grade_totals[col]=cov.groupby("grade")[col].max()
    save(grade_totals.reset_index(),"Transaction_Coverage_By_Grade.csv")
    state=pd.read_csv(POP,parse_dates=["pop_event_utc"]).sort_values("pop_event_utc")
    assert not state.duplicated(["Sample_ID","pop_event_utc"]).any()
    popdata={k:g.set_index("pop_event_utc") for k,g in state[state.initialized_grades.eq(18)].groupby("Sample_ID")}
    fs=pd.read_csv(APP/"Strict_Daily_Fee_Support.csv",parse_dates=["date"])
    fs=fs.loc[fs.service.eq("Value Bulk")].set_index("date").official_fee_usd
    assert fs.index.is_unique
    e=event_features(events,daily,popdata,fs)
    subset=e.loc[e.Sample_ID.map(POINTS).eq(e.grade)]
    assert subset.Sample_ID.nunique()==12
    cs=e.groupby(["Sample_ID","grade"]).agg(approach_events=("date","size"),
        pre_28d_reconciled_events=("pre_reconciled_28d_saved_ebay_records","count"),
        pre_volume_numeric_days_sum=("pre_volume_numeric_days","sum"),
        pre_any_saved_trade_events=("pre_saved_ebay_trade_days",lambda x:x.gt(0).sum())).reset_index()
    for g,label in [(9,"PSA9"),(10,"PSA10")]:
        rr=cs[cs.grade.eq(g)].drop(columns="grade")
        names={k:f"{label}_{k}" for k in rr.columns if k!="Sample_ID"}
        z=z.merge(rr.rename(columns=names),on="Sample_ID",how="left",validate="1:1")
        fields=list(names.values())
        z[fields]=z[fields].fillna(0).astype(int)
    save(z,"Transaction_Coverage_By_Card.csv")
    save(e,"Event_Feature_Support.csv")
    save(subset,"Notable_Card_Events.csv")
    stable=e[e.drawdown.le(5)].copy()
    stableq=(stable.groupby(["grade","post_data_quality_class"]).agg(
        events=("date","size"),cards=("Sample_ID","nunique"),
        has_any_saved_ebay=("any_post_trade_records","sum"),
        no_numeric_volume=("post_volume_numeric_days",lambda x:x.eq(0).sum()),
        zero_updates=("follow_updates",lambda x:x.eq(0).sum())).reset_index())
    save(stableq,"Stable_Event_Quality.csv")
    save(comparisons(e),"Exploratory_Descriptive_Comparisons.csv")
    models, fits=model_audit(e,cov)
    save(models,"Model_Support_and_Status.csv")
    if len(fits):
        save(fits,"New_Exploratory_Models.csv")
    src.update(raw)
    for path,h in src.items():
        assert digest(Path(path))==h,path
    old=pd.read_csv(Path.home()/"Desktop/Pokemon_Research_Archive_2026-11-19/Archive_File_Map.csv",dtype=str)
    mapped=old.set_index("path").sha256.to_dict()
    historical={p:h for p,h in src.items() if p in mapped}
    assert all(mapped[p]==h for p,h in historical.items())
    (OUT/"Input_SHA256.json").write_text(json.dumps(src,ensure_ascii=False,indent=2)+"\n")
    model_records=models.astype(object).where(models.notna(), None).to_dict("records")
    summary={"raw_price_jsons":len(raw),"unchanged_input_hashes":len(src),"historical_manifest_hash_matches":len(historical),
             "events":len(e),"event_cards":e.Sample_ID.nunique(),"stable_by_grade":stable.grade.value_counts().to_dict(),
             "ebay_market_counts_before_dedup":dict(markets),"model_support":model_records,
             "case_event_n":len(subset),"presample_all_market_daily_match_28_for_diagnostic":e[e.pre_volume_and_all_market_count_exact_days.eq(28)].grade.value_counts().to_dict(),"python":sys.version.split()[0],"pandas":pd.__version__,"numpy":np.__version__}
    (OUT/"Validation.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2,default=str,allow_nan=False)+"\n")
    print(json.dumps(summary,ensure_ascii=False,default=str,allow_nan=False))

if __name__=="__main__":
    main()
