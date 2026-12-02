"""Reproduce the frozen descriptive analysis and sparse adjusted comparisons."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
from scipy.stats import t as student_t
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.sandwich_covariance import cov_cluster_2groups

OUT = Path(__file__).resolve().parent
ROOT = Path.home() / "Desktop/pokedata_research"
COLLECTION = ROOT / "PokeDATA_200_History_2026-11-13"
OLD = ROOT / "Pokemon_Cost_Floor_Analysis_2026-11-14"
ATTEMPT = OUT.parent / "Pokemon_Cost_Approach_2026-11-19"
BREAK_EVEN = OUT.parent / "Pokemon_PSA10_Breakeven_2026-11-19/BreakEven_PSA10_Report.md"
PRICE = COLLECTION / "02_combined/price_history.csv"
POP = OLD / "data/pop_state_events.csv"
MANIFEST = OLD / "reproducibility/card_manifest.csv"
YEARS_JSON = ROOT / "PokeDATA_Link_Verification/codex_state/official_psa_evidence.json"
YEARS_CSV = ROOT / "PokeDATA_Link_Verification/codex_state/printing_spec_review.csv"
YEARS_AUDIT = ROOT.parent / "CollectHolo_PokeDATA_Identity_POP_Audit_2026-11-17/Official_and_Provider_Evidence.csv"
EVENTS = ATTEMPT / "Approach_Match_Audit.csv"
FEES = ATTEMPT / "Strict_Daily_Fee_Support.csv"
H = 28
MODEL = ["log_grade_price", "grade_r1", "grade_r28", "raw_volatility", "grade_log_pop", "grade_pop_growth"]


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def save(data, name):
    pd.DataFrame(data).to_csv(OUT / name, encoding="utf-8-sig", index=False)


def check_seal(name):
    for line in (OUT / name).read_text().splitlines():
        expected, file = line.split(maxsplit=1)
        assert digest(OUT / file) == expected, file


def manifest():
    m = pd.read_csv(MANIFEST, dtype={"PSA_Spec_ID": str})
    assert len(m) == m.Sample_ID.nunique() == 200
    groups = m[m.Category.eq("General")].dropna(subset=["Pair_ID"]).groupby("Pair_ID")
    pairs = {key for key, g in groups if len(g) == 2 and set(g.Language) == {"EN", "JP"}}
    assert len(pairs) == 85
    m["paired"] = m.Category.eq("General") & m.Pair_ID.isin(pairs)
    year_values = defaultdict(set)
    evidence = defaultdict(set)
    files = [("official_psa_evidence", pd.read_json(YEARS_JSON, dtype={"psa_spec_id": str}), "psa_spec_id", "official_label"),
             ("printing_spec_review", pd.read_csv(YEARS_CSV, dtype={"psa_spec_id": str}, low_memory=False), "psa_spec_id", "official_psa_label")]
    official = pd.read_csv(YEARS_AUDIT, dtype={"spec_id_shown": str})
    files.append(("identity_audit", official[official.kind.eq("O")], "spec_id_shown", "official_label"))
    for source, table, spec, label in files:
        for sid, text in table[[spec, label]].dropna().itertuples(index=False, name=None):
            year = re.match(r"^(19\d{2}|20\d{2})\b", str(text).strip())
            if year:
                year_values[str(sid)].add(int(year.group()))
                evidence[str(sid)].add(source)
    m["release_year_proxy"] = m.PSA_Spec_ID.map(
        {spec: next(iter(years)) for spec, years in year_values.items() if len(years) == 1})
    m["year_evidence"] = m.PSA_Spec_ID.map({spec: "|".join(sorted(sources)) for spec, sources in evidence.items()})
    m["year_conflict"] = m.PSA_Spec_ID.map({spec: len(years) > 1 for spec, years in year_values.items()}).fillna(False).astype(bool)
    save(m[["Sample_ID", "PSA_Spec_ID", "Pair_ID", "paired", "release_year_proxy", "year_evidence", "year_conflict"]],
         "Metadata_Support.csv")
    return m


def audit_sales():
    files = sorted((COLLECTION / "01_cards").glob("*/raw/price_page_*.json"))
    records = defaultdict(Counter)
    product_dates = defaultdict(set)
    transaction_ids = defaultdict(set)
    volume_by_day = {}
    transaction_days = Counter()
    raw_hashes = {}
    for path in files:
        card = path.parent.parent.name.split("_")[-1]
        blob = path.read_bytes()
        raw_hashes[str(path)] = hashlib.sha256(blob).hexdigest()
        payload = json.loads(blob)
        grade_groups = {"ebay_avg": payload.get("ebay_avg", []), "transactions": payload.get("transactions", []),
                        "tcgplayer": payload.get("tcgplayer", [])}
        for series, rows in grade_groups.items():
            for row in rows:
                grade = row.get("psa_grade", "unknown")
                if series != "tcgplayer" and grade not in (0, 9, 10):
                    continue
                meter = records[card, series, grade]
                meter["rows"] += 1
                for field in ("saleCount", "volume", "date_sold"):
                    meter[field + "_field"] += int(field in row)
                    meter[field + "_nonmissing"] += int(row.get(field) is not None)
                if series == "ebay_avg" and row.get("date_sold"):
                    date = row["date_sold"]
                    seen = product_dates[card, grade]
                    meter["duplicate_date_keys"] += int(date in seen)
                    meter["non_midnight_timestamp"] += int("00:00:00 GMT" not in date)
                    seen.add(date)
                    value = row.get("volume")
                    if isinstance(value, (int, float)) and np.isfinite(value):
                        volume_by_day[card, grade, date[5:16]] = value
                        meter["negative_volume"] += int(value < 0)
                        meter["non_integer_volume"] += int(value != int(value))
                if series == "transactions":
                    ident = row.get("id")
                    seen = transaction_ids[card, grade]
                    meter["transaction_id_missing"] += int(ident is None)
                    meter["duplicate_transaction_ids"] += int(ident is not None and ident in seen)
                    if ident is not None:
                        if ident not in seen and row.get("date_sold"):
                            transaction_days[card, grade, row["date_sold"][5:16]] += 1
                        seen.add(ident)
        for field in ("saleCount", "volume"):
            if field in payload:
                records[card, "top_level", "unknown"][field + "_field"] += 1
    for (card, grade, day), value in volume_by_day.items():
        n = transaction_days[card, grade, day]
        meter = records[card, "ebay_avg", grade]
        meter["numeric_volume_dates"] += 1
        meter["numeric_volume_plus_transaction_date"] += int(n > 0)
        meter["equal_to_saved_transaction_count"] += int(n == value)
        meter["equal_on_dates_with_transactions"] += int(n > 0 and n == value)
    d = pd.DataFrame([{"Sample_ID": c, "array": s, "grade": g} | dict(metrics)
                      for (c, s, g), metrics in records.items()]).fillna(0)
    save(d, "Transaction_Field_Audit_By_Card.csv")
    summary = d.drop(columns="Sample_ID").groupby(["array", "grade"]).sum(numeric_only=True).reset_index()
    save(summary, "Transaction_Field_Audit.csv")
    (OUT / "Raw_Price_JSON_SHA256.json").write_text(json.dumps(raw_hashes, indent=2) + "\n")
    print("Audited price JSON pages", len(files), "cards", d.Sample_ID.nunique(), flush=True)
    return raw_hashes


def input_data(m):
    p = pd.read_csv(PRICE, usecols=["Sample_ID", "PSA_Spec_ID", "date_utc", "series", "value"],
                    dtype={"PSA_Spec_ID": str})
    assert p.PSA_Spec_ID.eq(p.Sample_ID.map(m.set_index("Sample_ID").PSA_Spec_ID)).all()
    p["date"] = pd.to_datetime(p.date_utc, utc=True).dt.tz_localize(None)
    assert p.date.eq(p.date.dt.normalize()).all()
    assert not p.duplicated(["Sample_ID", "date", "series"]).any()
    p["value"] = p.value.where(np.isfinite(p.value) & p.value.gt(0))
    wide = p.pivot(index=["Sample_ID", "date"], columns="series", values="value")
    daily_index = pd.date_range("2022-01-01", "2026-10-31", freq="D")
    prices = {key: g.droplevel("Sample_ID").reindex(daily_index)
              for key, g in wide.groupby(level="Sample_ID")}
    state = pd.read_csv(POP, parse_dates=["pop_event_utc"]).sort_values("pop_event_utc")
    assert not state.duplicated(["Sample_ID", "pop_event_utc"]).any()
    skipped = int(state.initialized_grades.ne(18).sum())
    state = state[state.initialized_grades.eq(18)]
    print("Excluded pre-window partial POP states under original rule:", skipped, flush=True)
    states = {key: g.set_index("pop_event_utc") for key, g in state.groupby("Sample_ID")}
    fees = pd.read_csv(FEES, parse_dates=["date"])
    fees = fees[fees.service.eq("Value Bulk")].set_index("date").official_fee_usd
    assert fees.index.is_unique
    return prices, states, fees


def pop_at(state, date):
    if state is None or not state.index.min() <= date <= state.index.max():
        return np.nan, np.nan, pd.NaT
    pos = state.index.searchsorted(date, side="right") - 1
    row = state.iloc[pos]
    return row.psa_9_pop, row.psa_10_pop, state.index[pos]


def change_flags(price):
    prev = price.shift(1)
    return price.sub(prev).abs().gt(1e-10 * prev.abs().clip(lower=1))


def event_table(m, prices, states, fees):
    a = pd.read_csv(EVENTS, parse_dates=["date"])
    a = a[a.fee_multiple.eq(1) & a.service.eq("Value Bulk")]
    assert a.grade.value_counts().to_dict() == {10:190, 9:86}
    assert not a.duplicated(["event_card", "grade", "date"]).any()
    meta = m.set_index("Sample_ID")
    records = []
    for x in a.itertuples():
        card, t, grade = x.event_card, x.date, x.grade
        p = prices[card]
        state = states.get(card)
        span = pd.date_range(t - pd.Timedelta(days=H), t + pd.Timedelta(days=H))
        start, end = span[0], span[-1]
        history = p.loc[start:t]
        current, prev = history.loc[t], history.iloc[-2]
        price = p[f"psa_{grade}_price"]
        forward = price.loc[t:end]
        p0 = price[t]
        f = fees[t]
        assert np.isclose(f, x.event_F) and np.isclose(p0, x.event_price)
        assert np.isclose((p0 - current.raw_price - f) / f, x.event_distance)
        assert np.isclose((prev[f"psa_{grade}_price"] - prev.raw_price - fees[history.index[-2]]) /
                          fees[history.index[-2]], x.event_prev_distance)
        assert x.event_prev_distance > .5 and 0 <= x.event_distance <= .5
        assert price[t] < price[history.index[-2]]
        grade_delta, raw_delta = p0 - price[history.index[-2]], current.raw_price - prev.raw_price
        fee_delta = f - fees[history.index[-2]]
        assert np.allclose([grade_delta, -raw_delta, -fee_delta],
                           [x.event_grade_component, x.event_raw_component, x.event_fee_component])
        driver = ("fee_changed" if abs(fee_delta) > 1e-10 else
                  "grade_decline_only_toward_line" if raw_delta <= 1e-10 else
                  "both_raw_larger" if raw_delta > -grade_delta else "both_grade_at_least_as_large")
        p9, p10, pop_utc = pop_at(state, t)
        lag9, lag10, lag_utc = pop_at(state, start)
        end9, end10, end_utc = pop_at(state, end)
        assert pd.isna(pop_utc) or pop_utc <= t
        assert pd.isna(lag_utc) or lag_utc <= start
        raw = history.raw_price
        raw_vol = 100 * np.log(raw).diff().dropna().std(ddof=1) if raw.notna().all() else np.nan
        prior_updates = change_flags(history[f"psa_{grade}_price"]).sum()
        assert prior_updates == x.event_pre_updates
        eligible = len(forward) == H + 1 and forward.notna().all()
        dd, terminal, first_low, end_low, rebound, min_value, count, crossing = (
            np.nan, np.nan, pd.NaT, pd.NaT, np.nan, np.nan, np.nan, np.nan)
        if eligible:
            min_value = forward.iloc[1:].min()
            dd = 100 * max(0, 1 - min_value / p0)
            terminal = 100 * (forward.iloc[-1] / p0 - 1)
            first_low = forward.iloc[1:].idxmin()
            end_low = first_low
            while end_low < end and np.isclose(forward[end_low + pd.Timedelta(days=1)], min_value, rtol=1e-10, atol=1e-10):
                end_low += pd.Timedelta(days=1)
            rebound = 100 * (forward.loc[forward.index > end_low].max() / min_value - 1)
            count = int(change_flags(forward).sum())
            supported_cost = p.raw_price.add(fees.reindex(p.index)).reindex(forward.index[1:])
            crossing = int((forward.iloc[1:] < supported_cost).sum())
        attributes = meta.loc[card, ["PSA_Spec_ID", "Card_Title", "Language", "Category", "Pair_ID",
                                     "paired", "release_year_proxy", "year_evidence"]].to_dict()
        row = {"Sample_ID": card, "grade": grade, "date": t, "month": t.strftime("%Y-%m"), **attributes,
               "official_fee": f, "raw_price": current.raw_price, "psa_9_price": current.psa_9_price,
               "psa_10_price": current.psa_10_price, "grade_price": p0, "log_grade_price": np.log(p0),
               "premium_9": current.psa_9_price-current.raw_price, "premium_10": current.psa_10_price-current.raw_price,
               "spread_10_minus_9": current.psa_10_price-current.psa_9_price, "distance": x.event_distance,
               "distance_lag": x.event_prev_distance, "grade_change": grade_delta, "raw_change": raw_delta,
               "fee_change": fee_delta, "approach_driver": driver, "pre_updates": int(prior_updates),
               "grade_r1": 100*x.event_r1, "grade_r7": 100*x.event_r7, "grade_r28": 100*x.event_r28,
               "raw_r1": 100*x.event_raw_r1, "raw_r7": 100*x.event_raw_r7, "raw_r28": 100*np.log(raw[t]/raw[start]),
               "raw_volatility": raw_vol, "psa_9_pop": p9, "psa_10_pop": p10, "pop_asof": pop_utc,
               "psa_9_pop_lag28": lag9, "psa_10_pop_lag28": lag10, "pop_lag28_asof": lag_utc,
               "psa_9_pop_delta28": p9-lag9, "psa_10_pop_delta28": p10-lag10,
               "grade_log_pop": np.log1p(p9 if grade==9 else p10),
               "grade_pop_growth": np.log1p(p9)-np.log1p(lag9) if grade==9 else np.log1p(p10)-np.log1p(lag10),
               "follow_price_days": int(forward.iloc[1:].notna().sum()), "drawdown": dd,
               "return28": terminal, "future_min_price": min_value, "first_min_date": first_low,
               "first_min_day": (first_low-t).days if pd.notna(first_low) else np.nan,
               "first_min_plateau_end": end_low, "max_rebound_after_first_low_pct": rebound,
               "follow_updates": count, "sparse_updates": count <= 1, "known_days_below_cost": crossing,
               "future_psa_9_pop": end9, "future_psa_10_pop": end10, "future_pop_asof": end_utc}
        records.append(row)
    d = pd.DataFrame(records).sort_values(["grade", "date", "Sample_ID"])
    d["stability"] = np.select([d.drawdown.isna(), d.drawdown.le(5), d.drawdown.gt(15)],
                               ["incomplete", "stable_le_5", "large_gt_15"], default="middle")
    d["is_en"] = d.Language.eq("EN").astype(int)
    d["is_promo"] = d.Category.eq("Promo").astype(int)
    save(d, "Event_Stability_Results.csv")
    return d


def stats(d):
    y = d.drawdown.dropna()
    return {"events": len(d), "complete": len(y), "cards": d.Sample_ID.nunique(), "months": d.month.nunique(),
            "mean_dd": y.mean(), "p10": y.quantile(.1), "p25": y.quantile(.25), "median_dd": y.median(),
            "p75": y.quantile(.75), "p90": y.quantile(.9), "max_dd": y.max(),
            "no_drawdown": int(y.eq(0).sum()), "stable": int(y.le(5).sum()),
            "middle": int((y.gt(5) & y.le(15)).sum()), "large": int(y.gt(15).sum()),
            "sparse": int(d.sparse_updates.sum()), "median_28d_return": d.return28.median(),
            "median_follow_updates": d.follow_updates.median()}


def descriptive(d, m):
    distributions, subgroup, comparisons, summaries, pair_rows = [], [], [], [], []
    variables = ["raw_volatility", "raw_r1", "raw_r7", "raw_r28", "raw_price", "grade_price",
                 "grade_r1", "grade_r7", "grade_r28", "pre_updates", "psa_9_pop", "psa_10_pop",
                 "psa_9_pop_delta28", "psa_10_pop_delta28", "grade_log_pop", "grade_pop_growth",
                 "premium_9", "premium_10", "spread_10_minus_9", "is_en", "is_promo",
                 "release_year_proxy", "paired", "follow_updates", "sparse_updates"]
    pristine = d[d.drawdown.notna()]
    for grade, g in pristine.groupby("grade"):
        for label, z in [("all", g), ("at_least_two_future_updates_selection", g[g.follow_updates.ge(2)])]:
            distributions.append({"grade": grade, "scope": label, **stats(z)})
        for field in ["Language", "Category", "paired", "approach_driver", "release_year_proxy"]:
            for value, z in g.groupby(field, dropna=False):
                subgroup.append({"grade": grade, "field": field, "value": value, **stats(z)})
        for var in variables:
            a = g.loc[g.stability.eq("stable_le_5"), var].dropna().astype(float)
            b = g.loc[g.stability.eq("large_gt_15"), var].dropna().astype(float)
            denominator = np.sqrt((a.var() + b.var())/2)
            comparisons.append({"grade": grade, "variable": var,
                                "stable_n": len(a), "large_n": len(b),
                                "stable_mean": a.mean(), "large_mean": b.mean(),
                                "stable_median": a.median(), "large_median": b.median(),
                                "smd_stable_minus_large": (a.mean()-b.mean()) / denominator if denominator > 0 else np.nan,
                                "future_quality_only": var in ["follow_updates", "sparse_updates"]})
        grouped = {k: z for k,z in g.groupby("Sample_ID")}
        grouped_all = {k: z for k,z in d[d.grade.eq(grade)].groupby("Sample_ID")}
        for item in m.itertuples():
            sid = item.Sample_ID
            z = grouped.get(sid, g.iloc[:0])
            all_events = grouped_all.get(sid, g.iloc[:0])
            summaries.append({"grade": grade, "Sample_ID": sid, "PSA_Spec_ID": item.PSA_Spec_ID,
                              "Card_Title": item.Card_Title, "Language": item.Language, "Category": item.Category,
                              "Pair_ID": item.Pair_ID, "paired": item.paired, "release_year_proxy": item.release_year_proxy,
                              **stats(z), "candidate_events": len(all_events),
                              "within_card_dd_range": z.drawdown.max()-z.drawdown.min() if len(z)>=2 else np.nan})
        for (pair, month), z in g[g.paired].groupby(["Pair_ID","month"]):
            if set(z.Language) != {"EN","JP"}:
                continue
            a, b = (z[z.Language.eq(lang)] for lang in ["EN","JP"])
            pair_rows.append({"grade": grade, "Pair_ID": pair, "month": month, "EN_n": len(a), "JP_n": len(b),
                              "EN_dd": a.drawdown.mean(), "JP_dd": b.drawdown.mean(),
                              "EN_minus_JP_dd": a.drawdown.mean()-b.drawdown.mean()})
    save(distributions, "Drawdown_Distribution.csv")
    save(subgroup, "Subgroup_Distributions.csv")
    save(comparisons, "Characteristic_Comparison.csv")
    save(summaries, "Card_Stability_Summary.csv")
    save(pd.DataFrame(pair_rows, columns=["grade","Pair_ID","month","EN_n","JP_n","EN_dd","JP_dd","EN_minus_JP_dd"]),
         "Matched_EN_JP_Descriptive.csv")


def adjusted(d):
    estimates, support = [], []
    for grade, g in d.groupby("grade"):
        v = g.dropna(subset=["drawdown", *MODEL]).copy()
        cards = v.Sample_ID.nunique()
        months = v.month.nunique()
        max_share = v.month.value_counts(normalize=True).max()
        s = {"grade": grade, "eligible_events": len(g), "n": len(v), "cards": cards,
             "months": months, "max_month_share": max_share}
        if len(v)<60 or cards<30 or months<10 or max_share>.3:
            support.append(s | {"status":"not_estimated_support"})
            continue
        x = (v[MODEL]-v[MODEL].mean())/v[MODEL].std(ddof=0)
        f = pd.get_dummies(v.month, drop_first=True, dtype=float)
        x = sm.add_constant(pd.concat([x,f], axis=1))
        if not np.isfinite(x.to_numpy()).all() or np.linalg.matrix_rank(x) != x.shape[1]:
            support.append(s | {"status":"not_estimated_rank"})
            continue
        fit = sm.OLS(v.drawdown, x).fit()
        cv = cov_cluster_2groups(fit, pd.factorize(v.Sample_ID)[0], pd.factorize(v.month)[0])[0]
        df = min(cards, months)-1
        support.append(s | {"status":"estimated", "df":df, "r2":fit.rsquared})
        for k in MODEL:
            value = fit.params[k]
            var = cv[x.columns.get_loc(k), x.columns.get_loc(k)]
            se = np.sqrt(var) if var>=0 else np.nan
            extent = student_t.ppf(.975, df)*se
            estimates.append(s | {"variable":k, "coefficient_pp_per_sd":value, "se":se,
                                  "ci_low":value-extent, "ci_high":value+extent,
                                  "p":2*student_t.sf(abs(value/se),df) if se>0 else np.nan,
                                  "focal":k in MODEL[-3:], "negative_variance":var<0, "df":df})
    x = pd.DataFrame(estimates)
    if not x.empty:
        x["p_holm"] = np.nan
        valid = x.focal & x.p.notna()
        if valid.any():
            # The planned family is always six; missing focal p values count as 1 in Holm.
            x.loc[valid, "p_holm"] = multipletests(list(x.loc[valid, "p"])+[1.]*(6-int(valid.sum())), method="holm")[1][:valid.sum()]
    save(pd.DataFrame(support), "Adjusted_Model_Support.csv")
    save(x, "Adjusted_Exploratory_Results.csv")


def main():
    check_seal("Protocol.sha256")
    check_seal("Code.sha256")
    sources = [PRICE, POP, MANIFEST, YEARS_JSON, YEARS_CSV, YEARS_AUDIT, EVENTS, FEES, BREAK_EVEN,
               ATTEMPT / "Approach_Event_Feasibility.md", ATTEMPT / "Approach_Result_Status.csv",
               ATTEMPT / "Approach_Feasibility_Rules.md", OLD / "Analysis_Protocol.md",
               OLD / "reproducibility/protocol_freeze.json", OLD / "PSA_Service_Cost_Panel.csv",
               OLD / "Price_Cost_Coverage.csv", OLD / "tables/primary_regression_results.csv"]
    hashes = {str(p):digest(p) for p in sources}
    assert hashes[str(OLD / "Analysis_Protocol.md")] == json.loads(
        (OLD / "reproducibility/protocol_freeze.json").read_text())["sha256"]
    assert pd.read_csv(ATTEMPT / "Approach_Result_Status.csv").classification.eq("D").all()
    assert len(pd.read_csv(OLD / "tables/primary_regression_results.csv"))==144
    raw_hashes = audit_sales()
    m = manifest()
    prices, states, fees = input_data(m)
    e = event_table(m, prices, states, fees)
    descriptive(e, m)
    adjusted(e)
    from figures_and_cases import render_all
    render_all(e, prices, fees)
    assert hashes == {str(p):digest(p) for p in sources}
    assert raw_hashes == {p:digest(Path(p)) for p in raw_hashes}
    (OUT / "Validation.json").write_text(json.dumps({
        "candidate_counts":e.grade.value_counts().to_dict(), "complete_counts":e[e.drawdown.notna()].grade.value_counts().to_dict(),
        "verified_original_sha256":hashes, "verified_raw_json_hashes":len(raw_hashes),
        "price_spec_ids":True, "no_future_pop_predictors":True, "preserved_d":True, "preserved_144":True,
    }, indent=2)+"\n")
    print("Completed event summaries and frozen small model grid.", e.grade.value_counts().to_dict(), flush=True)


if __name__ == "__main__":
    main()
