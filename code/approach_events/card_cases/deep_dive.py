"""Build card-level descriptive results from the frozen 276 approach events."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = Path.home() / "Desktop/pokedata_research"
COLL = ROOT / "PokeDATA_200_History_2026-11-13"
COST = ROOT / "Pokemon_Cost_Floor_Analysis_2026-11-14"
HET = OUT.parent / "Pokemon_Heterogeneity_Analysis"
APP = OUT.parent / "Pokemon_Cost_Approach_2026-11-19"
PRICE = COLL / "02_combined/price_history.csv"
POP = COST / "data/pop_state_events.csv"
MANIFEST = COLL / "00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv"
REF = pd.Timestamp("2026-04-30")
LABELS = {
    "stable": "안정·표시값 변경 확인", "large": "큰 추가 하락", "repeat_stable": "동일 등급 반복 안정",
    "mixed": "같은 카드·등급의 상반된 경로", "below_cost": "지원일의 공식 원가선 하회",
    "sparse": "안정·희소 갱신", "pop_large": "POP 고성장·큰 하락",
    "pop_stable": "POP 고성장·안정 반례",
}
ORDER = list(LABELS)
EVENT_KEY = ["Sample_ID","grade","date"]
SORT = ["Sample_ID","grade","date"]


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save(frame, name):
    frame.to_csv(OUT/name, index=False, encoding="utf-8-sig")


def fmt(value, digits=2):
    return "미관측" if pd.isna(value) else f"{value:,.{digits}f}"


def day(value):
    return "미관측" if pd.isna(value) else str(pd.Timestamp(value).date())


def same(a, b):
    assert np.isclose(a, b, rtol=1e-10, atol=1e-9, equal_nan=True), (a,b)


def sorted_by(d, columns, ascending):
    suffix = [k for k in SORT if k not in columns]
    return d.sort_values(columns+suffix, ascending=ascending+[True]*len(suffix), kind="stable")


def load():
    m = pd.read_csv(MANIFEST, dtype=str).set_index("Sample_ID")
    assert m.index.is_unique
    events = pd.read_csv(HET/"Event_Stability_Results.csv",
                         parse_dates=["date","first_min_date","pop_asof","pop_lag28_asof","future_pop_asof"],
                         dtype={"PSA_Spec_ID":str})
    old = pd.read_csv(APP/"Approach_Match_Audit.csv",parse_dates=["date"])
    assert events.grade.value_counts().to_dict()=={9:86,10:190}
    assert not events.duplicated(EVENT_KEY).any()
    assert set(events[EVENT_KEY].itertuples(index=False,name=None))==set(
        old.loc[old.fee_multiple.eq(1),["event_card","grade","date"]].itertuples(index=False,name=None))
    for column in ["PSA_Spec_ID","Card_Title","Category","Language","Pair_ID"]:
        check = events.Sample_ID.map(m[column]).fillna("")
        assert events[column].fillna("").eq(check).all(), column
    s = pd.read_csv(HET/"Card_Stability_Summary.csv")
    assert len(m)==200 and len(s)==400 and set(m.index)==set(s.Sample_ID)
    check = events.groupby(["Sample_ID","grade"]).size().reindex(s.set_index(["Sample_ID","grade"]).index,fill_value=0)
    assert check.to_numpy().tolist()==s.events.tolist()
    p = pd.read_csv(PRICE,usecols=["Sample_ID","PSA_Spec_ID","series","date_utc","value"],dtype={"PSA_Spec_ID":str})
    assert p.PSA_Spec_ID.eq(p.Sample_ID.map(m.PSA_Spec_ID)).all()
    p["date"] = pd.to_datetime(p.date_utc,utc=True).dt.tz_localize(None)
    assert p.date.eq(p.date.dt.normalize()).all()
    p = p[p.date.between("2022-01-01","2026-10-31")]
    p["value"] = p.value.where(p.value.gt(0) & np.isfinite(p.value))
    wide = p.pivot(index=["Sample_ID","date"],columns="series",values="value")
    prices = {sid: g.droplevel("Sample_ID").sort_index() for sid,g in wide.groupby(level="Sample_ID")}
    state = pd.read_csv(POP,parse_dates=["pop_event_utc"])
    states = {cid:g.set_index("pop_event_utc").sort_index() for cid,g in state[state.initialized_grades.eq(18)].groupby("Sample_ID")}
    f = pd.read_csv(APP/"Strict_Daily_Fee_Support.csv",parse_dates=["date"])
    fee = f[f.service.eq("Value Bulk")].set_index("date").official_fee_usd
    assert fee.index.is_unique
    return m, events, prices, states, fee


def pop_at(state, date):
    if state is None or not state.index.min()<=date<=state.index.max():
        return np.nan, np.nan, pd.NaT
    at = state.index.searchsorted(date,side="right")-1
    item = state.iloc[at]
    return item.psa_9_pop,item.psa_10_pop,state.index[at]


def pct(before, after):
    return 100*(after/before-1) if pd.notna(before) and before>0 else np.nan


def raw_vol(series):
    return np.log(series).diff().dropna().std(ddof=1)*100 if series.notna().all() else np.nan


def enrich(events, prices, states, fee):
    out = []
    for row in events.to_dict("records"):
        sid, grade, t = (row[k] for k in EVENT_KEY)
        dates = pd.date_range(t-pd.Timedelta(days=28),t+pd.Timedelta(days=28))
        p = prices[sid].reindex(dates)
        line = p.raw_price + fee.reindex(dates)
        this = p[f"psa_{grade}_price"]
        fwd = this.iloc[29:]
        assert len(fwd)==28 and fwd.notna().all() and row["follow_price_days"]==28
        same(row["official_fee"],fee.at[t])
        same(row["grade_price"],this.at[t])
        same(row["raw_price"],p.raw_price.at[t])
        same(row["psa_9_price"],p.psa_9_price.at[t])
        same(row["psa_10_price"],p.psa_10_price.at[t])
        same(row["distance"],(this.at[t]-line.at[t])/fee.at[t])
        same(row["distance_lag"],(this.iloc[27]-line.iloc[27])/fee.at[dates[27]])
        same(row["drawdown"],max(0,-pct(this.at[t],fwd.min())))
        same(row["return28"],pct(this.at[t],fwd.iloc[-1]))
        assert row["first_min_date"]==fwd.idxmin()
        consecutive = this.iloc[28:]
        same(row["follow_updates"],(consecutive.diff().abs()>1e-10*consecutive.shift().abs().clip(lower=1)).sum())
        same(row["raw_volatility"],raw_vol(p.raw_price.iloc[:29]))
        for date, fields in [
            (dates[0], ("psa_9_pop_lag28","psa_10_pop_lag28","pop_lag28_asof")),
            (t, ("psa_9_pop","psa_10_pop","pop_asof")),
            (dates[-1], ("future_psa_9_pop","future_psa_10_pop","future_pop_asof")),
        ]:
            a,b,stamp = pop_at(states.get(sid),date)
            same(a,row[fields[0]])
            same(b,row[fields[1]])
            assert (pd.isna(stamp) and pd.isna(row[fields[2]])) or stamp==row[fields[2]]
        cost_rel = fwd.div(line).sub(1).mul(100).dropna()
        under = cost_rel[cost_rel.lt(0)]
        same(row["known_days_below_cost"],len(under))
        row.update({"cost_line_at_event":line.at[t],"cost_supported_follow_days":len(cost_rel),
                    "first_below_cost_date":under.index.min(),"max_under_cost_pct":-under.min() if len(under) else np.nan,
                    "deepest_below_cost_date":under.idxmin() if len(under) else pd.NaT,
                    "raw_event_delta_usd":p.raw_price.at[t]-p.raw_price.iloc[27]})
        for field in ["raw_price","psa_9_price","psa_10_price"]:
            row[field+"_t_plus28"] = p[field].iloc[-1]
            row[field+"_return28"] = pct(p[field].at[t],p[field].iloc[-1])
            row[field+"_return_pre28"] = pct(p[field].iloc[0],p[field].at[t])
        for g in [9,10]:
            level = row[f"psa_{g}_pop"]
            lag = row[f"psa_{g}_pop_lag28"]
            endpoint = row[f"future_psa_{g}_pop"]
            row[f"psa_{g}_pre_pop_pct"] = pct(lag,level)
            row[f"psa_{g}_follow_pop_delta"] = endpoint-level
        g = row["grade"]
        row["focal_pre_pop_delta"] = row[f"psa_{g}_pop_delta28"]
        row["focal_pre_pop_pct"] = row[f"psa_{g}_pre_pop_pct"]
        row["focal_follow_pop_delta"] = row[f"psa_{g}_follow_pop_delta"]
        out.append(row)
    return pd.DataFrame(out).sort_values(EVENT_KEY).reset_index(drop=True)


def summarize(g, prefix):
    dd = g.drawdown
    record = {"approach_events":len(g),"drawdown_mean":dd.mean(),"drawdown_median":dd.median(),
              "drawdown_min":dd.min(),"drawdown_max":dd.max(),"stable_le_5":int(dd.le(5).sum()),
              "large_gt_15":int(dd.gt(15).sum()),"stable_sparse_events":int((dd.le(5)&g.sparse_updates).sum()),
              "below_cost_observed_events":int(g.known_days_below_cost.gt(0).sum()),
              "cost_line_follow_supported_days":int(g.cost_supported_follow_days.sum()),
              "median_follow_updates":g.follow_updates.median(),
              "sufficiency":"no_events" if not len(g) else "one_event" if len(g)==1 else "repeated_descriptive_only"}
    for name in ["psa_9_pop","psa_10_pop","psa_9_pop_delta28","psa_10_pop_delta28",
                 "psa_9_pre_pop_pct","psa_10_pre_pop_pct","raw_volatility","raw_price",
                 "premium_9","premium_10","grade_r28"]:
        record["median_"+name] = g[name].median()
    return {prefix+k:v for k,v in record.items()}


def master(m,e,prices,states):
    records = []
    for sid, identity in m.iterrows():
        g = e[e.Sample_ID.eq(sid)]
        now9,now10,stamp = pop_at(states.get(sid),REF)
        start = REF-pd.Timedelta(days=28)
        lag9,lag10,lag_stamp = pop_at(states.get(sid),start)
        raw = prices[sid].raw_price.reindex(pd.date_range(start,REF))
        records.append({"Sample_ID":sid, **identity[["Card_Title","Language","Category","Set","Card_Number","PSA_Spec_ID","Pair_ID","PokeDATA_URL"]].to_dict(),
                        **summarize(g,"all_"), **summarize(g[g.grade.eq(9)],"psa9_"),
                        **summarize(g[g.grade.eq(10)],"psa10_"),
                        "reference_date_utc":REF,"reference_pop_asof_utc":stamp,"reference_pop_lag28_asof_utc":lag_stamp,
                        "reference_psa9_pop":now9,"reference_psa10_pop":now10,
                        "reference_psa9_pop_delta28":now9-lag9,"reference_psa10_pop_delta28":now10-lag10,
                        "reference_psa9_pop_pct28":pct(lag9,now9),"reference_psa10_pop_pct28":pct(lag10,now10),
                        "reference_raw_price":raw.iloc[-1],"reference_raw_volatility28":raw_vol(raw)})
    return pd.DataFrame(records)


def rank(e):
    dd = e.drawdown
    all_rank = {
        "stable":sorted_by(e[dd.le(5)&e.follow_updates.ge(2)],["drawdown","follow_updates"],[True,False]),
        "large":sorted_by(e[dd.gt(15)],["drawdown"],[False]),
        "below_cost":sorted_by(e[e.known_days_below_cost.gt(0)],["max_under_cost_pct"],[False]),
        "sparse":sorted_by(e[dd.le(5)&e.follow_updates.le(1)],["follow_updates","drawdown"],[True,True]),
    }
    repeated, mixed = [], []
    for (_, _), g in e.groupby(["Sample_ID","grade"],sort=True):
        if len(g)<2:
            continue
        high = sorted_by(g,["drawdown"],[False]).iloc[0].to_dict()
        low = sorted_by(g,["drawdown"],[True]).iloc[0]
        high.update({"same_card_grade_events":len(g),"same_card_grade_dd_range":g.drawdown.max()-g.drawdown.min()})
        if g.drawdown.max()<=5:
            repeated.append(high)
        if g.drawdown.max()>15 and g.drawdown.min()<=5:
            mixed.append(high|{"counterpart_stable_date":low.date,"counterpart_stable_dd":low.drawdown})
    all_rank["repeat_stable"] = sorted_by(pd.DataFrame(repeated),["same_card_grade_events","drawdown"],[False,True])
    all_rank["mixed"] = sorted_by(pd.DataFrame(mixed),["same_card_grade_dd_range"],[False])
    q = e.groupby("grade").grade_pop_growth.quantile(.75)
    high = e[e.grade_pop_growth.ge(e.grade.map(q))]
    all_rank["pop_large"] = sorted_by(high[high.drawdown.gt(15)],["grade_pop_growth"],[False])
    all_rank["pop_stable"] = sorted_by(high[high.drawdown.le(5)&high.follow_updates.ge(2)],["grade_pop_growth"],[False])
    displayed = []
    for key in ORDER:
        x = all_rank[key]
        if key.startswith("pop_"):
            chunks = []
            chosen = set()
            for grade in (9,10):
                block = x[x.grade.eq(grade) & ~x.Sample_ID.isin(chosen)].drop_duplicates("Sample_ID").head(2)
                chunks.append(block)
                chosen.update(block.Sample_ID)
            head = pd.concat(chunks)
            head = pd.concat([head,x[~x.Sample_ID.isin(chosen)].drop_duplicates("Sample_ID").head(4-len(head))])
        else:
            head = x.drop_duplicates("Sample_ID").head(8)
        for ix,row in enumerate(head.to_dict("records"),1):
            displayed.append(row|{"type":key,"selection_rule":LABELS[key],"display_rank_in_type":ix,"event_role":"focal"})
            if key=="mixed":
                opposite = e[e.Sample_ID.eq(row["Sample_ID"]) & e.grade.eq(row["grade"]) & e.date.eq(row["counterpart_stable_date"])]
                assert len(opposite)==1
                displayed.append(opposite.iloc[0].to_dict()|{"type":key,"selection_rule":LABELS[key],
                                 "display_rank_in_type":ix,"event_role":"stable_counterpart"})
    return all_rank,pd.DataFrame(displayed),q


def select_cases(e, ranks):
    prior = pd.read_csv(HET/"Representative_Cards.csv",parse_dates=["date"])
    assert set(prior.Sample_ID)=={"EN-016","JP-034","JP-064","JP-069"}
    uses = []
    reasons = {"EN-016":"갱신이 있었던 기존 안정 사례","JP-034":"기존 큰 추가 하락 사례",
               "JP-064":"기존 반복 접근 사례","JP-069":"중간 급락과 양의 종점 수익률이 함께 나타난 기존 반례"}
    for x in prior.itertuples():
        hit = e[e.Sample_ID.eq(x.Sample_ID)&e.grade.eq(x.grade)&e.date.eq(x.date)]
        assert len(hit)==1
        uses.append({"key":"prior_"+x.Sample_ID,"reason":reasons[x.Sample_ID],**hit.iloc[0].to_dict()})
    chosen = set(prior.Sample_ID)
    for name in ORDER:
        pool = ranks[name][~ranks[name].Sample_ID.isin(chosen)]
        assert len(pool)>0, name
        row = pool.iloc[0].to_dict()
        chosen.add(row["Sample_ID"])
        uses.append({"key":name,"reason":LABELS[name]+" 유형의 첫 미선정 카드",**row})
    return pd.DataFrame(uses)


def main():
    sources = [MANIFEST,PRICE,POP, HET/"Card_Stability_Summary.csv",HET/"Event_Stability_Results.csv",
               HET/"Representative_Cards.csv",HET/"Representative_Cards.md",HET/"Heterogeneity_Results.md",
               HET/"Characteristic_Comparison.csv",HET/"Adjusted_Exploratory_Results.csv",
               HET/"Transaction_Field_Audit.csv", APP/"Approach_Match_Audit.csv",
               APP/"Strict_Daily_Fee_Support.csv",APP/"Approach_Result_Status.csv",
               COST/"Analysis_Protocol.md",COST/"tables/primary_regression_results.csv"]
    before = {str(p):digest(p) for p in sources}
    assert pd.read_csv(APP/"Approach_Result_Status.csv").classification.eq("D").all()
    assert len(pd.read_csv(COST/"tables/primary_regression_results.csv"))==144
    m,old,prices,states,fee = load()
    events = enrich(old,prices,states,fee)
    entire = master(m,events,prices,states)
    ranks, notable, cutoffs = rank(events)
    cases = select_cases(events,ranks)
    save(events,"Deep_Dive_Events.csv")
    save(entire,"All_200_Cards_Detailed.csv")
    save(notable,"Notable_Cards_Ranking.csv")
    save(cases,"Deep_Dive_Case_Selection.csv")
    from write_reports import reports
    reports(entire,events,notable,cases,prices,fee,cutoffs)
    assert before == {str(p):digest(p) for p in sources}
    assert len(entire)==200 and entire.all_approach_events.sum()==276
    assert len(cases)==cases.Sample_ID.nunique()==12
    print("PASS: 200 cards and 276 exact event keys; prices, fees, drawdowns, prior/future POP independently verified.")
    print("PASS: 144 baseline tests, D decision, and 16 input file digests preserved.")
    (OUT/"Validation.json").write_text(json.dumps({"hashes_before_and_after":before,"verified_events":len(events),
        "verified_cards":len(entire),"case_cards":len(cases),"regressions_run":0},ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    main()
