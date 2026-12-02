"""Check the frozen within-card comparison design without outcome construction."""
import hashlib
import json
from collections import Counter
from itertools import combinations
from pathlib import Path
import runpy

import numpy as np
import pandas as pd

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
FROZEN = ROOT / "outputs/Pokemon_Cost_Approach_2026-11-19"
DESKTOP = Path.home() / "Desktop"
FEE_DAYS = FROZEN / "Strict_Daily_Fee_Support.csv"
EVENTS = FROZEN / "Approach_Match_Audit.csv"
PROTOCOL = WORK / "Protocol.md"
FEATURES = ["log_price", "r1", "r7", "r28", "raw_r1", "raw_r7", "pre_updates"]
CALIPERS = np.array([.50, .08, .15, .25, .08, .15, 8.])
HORIZON = 28
MAX_GAP = 56
MARKET_VARS = ["market_r1", "market_r7"]


def digest(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def load_sources():
    assert digest(PROTOCOL) == (WORK / "Protocol.sha256").read_text().split()[0]
    original = json.loads((FROZEN / "Input_SHA256.json").read_text())
    inputs = [Path(p) for p in original] + [
        FEE_DAYS, EVENTS, FROZEN / "approach.py",
        FROZEN / "Approach_Feasibility_Rules.md",
        FROZEN / "Approach_Event_Feasibility.md",
        FROZEN / "Approach_Match_Support.csv",
        DESKTOP / "Pokemon_JCE_Manuscript_v5/Pokemon_JCE_Short_Paper_KO_v5.docx",
        DESKTOP / "Pokemon_Research_Master_Dossier_2026-11-19_FINAL.docx",
    ]
    hashes = {str(path): digest(path) for path in inputs}
    assert all(hashes[p] == expected for p, expected in original.items())
    assert hashes[str(FROZEN / "approach.py")] == (
        FROZEN / "Feasibility_Code_Freeze.sha256"
    ).read_text().split()[0]
    assert hashes[str(FROZEN / "Approach_Feasibility_Rules.md")] == (
        FROZEN / "Feasibility_Freeze.sha256"
    ).read_text().split()[0]
    return hashes


def fee_runs(dates):
    fees = pd.read_csv(FEE_DAYS, parse_dates=["date"])
    fees = fees.loc[fees.service.eq("Value Bulk")].sort_values("date").copy()
    # The archived support rows preserve the original record ID and matching
    # membership, quantity and category conditions via the anchor construction.
    signature = ["interval_source_record_id", "official_fee_usd", "max_value_usd", "value_floor_usd"]
    conditions = fees[signature].astype("string").fillna("none")
    changes = conditions.ne(conditions.shift().fillna("none")).any(axis=1)
    fees["run"] = (changes | fees.date.diff().dt.days.ne(1)).cumsum()
    runs = fees.groupby("run").agg(
        start=("date", "min"), end=("date", "max"), days=("date", "size"),
        fee=("official_fee_usd", "first"), record=("interval_source_record_id", "first"),
    )
    assert runs.days.sum() == len(fees)
    continuity = fees.set_index("date").run
    same_run = continuity.eq(pd.Series(dates - pd.Timedelta(days=1), index=dates).map(continuity))
    return fees, runs, continuity, same_run.index[same_run]


def make_universe():
    frozen = runpy.run_path(str(FROZEN / "approach.py"))
    assert frozen["FEATURES"] == FEATURES and np.array_equal(frozen["CALIPERS"], CALIPERS)
    assert frozen["H"] == HORIZON and frozen["SERVICE"] == "Value Bulk"
    cutoff = frozen["END"] - pd.Timedelta(days=HORIZON)
    # Build dates and backward-looking features only at potential anchor dates.
    # No t+h raw or graded prices are joined to a record.
    prices = frozen["read_prices"]()
    prices = prices.loc[prices.index.get_level_values("date") <= cutoff]
    panel = frozen["past_panel"](prices)
    panel = panel.loc[panel.date.le(cutoff)]
    fees, runs, continuity, supported = fee_runs(pd.DatetimeIndex(
        pd.read_csv(FEE_DAYS, parse_dates=["date"]).query("service == 'Value Bulk'").date
    ))
    days = frozen["with_distance"](frozen["eligible_days"](panel, fees))
    days = days.dropna(subset=FEATURES)
    old = pd.read_csv(EVENTS, parse_dates=["date"], usecols=[
        "date", "grade", "event_card", "service", "fee_multiple",
        *["event_" + name for name in FEATURES]
    ])
    old = old.loc[(old.service == "Value Bulk") & (old.fee_multiple == 1)].rename(
        columns={"event_card": "Sample_ID"}
    )
    keys = ["Sample_ID", "grade", "date"]
    recovered = pd.concat([
        frozen["thin_events"](group) for _, group in days.loc[days.entry].groupby("grade")
    ])
    check = old.merge(recovered[keys + FEATURES], how="outer", on=keys, validate="one_to_one",
                      indicator=True)
    assert check._merge.eq("both").all()
    for name in FEATURES:
        assert np.allclose(check[name], check["event_" + name], atol=1e-10, rtol=0)
    assert old.groupby("grade").size().to_dict() == {9:86, 10:190}
    days["run"] = days.date.map(continuity)
    assert days.loc[days.entry].date.isin(supported).all()
    candidates = days.loc[days.control & days.date.isin(supported)].copy()
    manifest = pd.read_csv(frozen["INPUTS"][1], usecols=["Sample_ID","PSA_Spec_ID"],
                           dtype={"PSA_Spec_ID":str})
    return recovered, candidates, runs, supported, continuity, panel, manifest


def market_for(panel, records):
    estimates = {}
    dates = set(pd.to_datetime([r["date"] for r in records]))
    dates.update(r["control_date"] for r in records if r["control_date"] is not None)
    relevant = panel.loc[panel.date.isin(dates), ["grade","date","Sample_ID","r1","r7"]]
    by_day = dict(tuple(relevant.groupby(["grade","date"])))
    def median_others(grade, date, card):
        key = (grade,date,card)
        if key not in estimates:
            d = by_day[grade,date]
            v = d.loc[d.Sample_ID.ne(card), ["r1","r7"]]
            estimates[key] = {f"market_{k}": float(v[k].median()) if v[k].count() >= 30 else None
                              for k in v}
        return estimates[key]
    for row in records:
        if row["control_date"] is None:
            continue
        for arm, date in [("event", row["date"]), ("control", row["control_date"])]:
            for key,value in median_others(row["grade"], date, row["card"]).items():
                row[f"{arm}_{key}"] = value


def match_events(recovered, candidates, continuity, manifest):
    groups = dict(tuple(candidates.sort_values("date").groupby(["Sample_ID","grade","run"])))
    specs = manifest.set_index("Sample_ID").PSA_Spec_ID.to_dict()
    out = []
    for _, event in recovered.sort_values(["grade","date","Sample_ID"]).iterrows():
        card = event.Sample_ID
        day = event.date
        grade = int(event.grade)
        run = int(continuity.at[day])
        row = {
            "card":card, "spec":specs[card], "grade":grade, "date":day, "run":run,
            "same_run":0, "near":0, "caliper_near":0, "caliper_overlap":0,
            "caliper_clean":0, "caliper_prior":0, "control_date":None, "prior_date":None,
        }
        pool = groups.get((card,grade,run))
        if pool is not None:
            gap = (pool.date-day).dt.days.to_numpy()
            assert (gap != 0).all()
            abs_gap = np.abs(gap)
            near = abs_gap <= MAX_GAP
            diff = (pool[FEATURES].to_numpy(float)-event[FEATURES].to_numpy(float))/CALIPERS
            scores = np.square(diff).sum(axis=1)
            close = (np.abs(diff) <= 1).all(axis=1)
            usable = near & close & (abs_gap > HORIZON)
            prior = usable & (gap < 0)
            row.update(
                same_run=len(pool), near=int(near.sum()), caliper_near=int((near&close).sum()),
                caliper_overlap=int((near&close&(abs_gap<=HORIZON)).sum()),
                caliper_clean=int(usable.sum()), caliper_prior=int(prior.sum()),
            )

            def choice(mask):
                return min(np.flatnonzero(mask), key=lambda i:(scores[i], abs_gap[i], pool.date.iloc[i]))

            if prior.any():
                row["prior_date"] = pool.date.iloc[choice(prior)]
            if usable.any():
                i = choice(usable)
                control = pool.iloc[i]
                row.update(control_date=control.date, gap=int(gap[i]), score=float(scores[i]),
                           cross_prehistory_days=max(0, 2*HORIZON+1-int(abs_gap[i])),
                           control_towards=bool(control.closer))
                assert continuity.at[control.date] == continuity.at[day]
                assert abs_gap[i] > HORIZON
                for name in FEATURES:
                    row[f"event_{name}"] = float(event[name])
                    row[f"control_{name}"] = float(control[name])
        out.append(row)
    assert len({(r["card"],r["grade"],r["date"]) for r in out})==len(out)==276
    return out


def distribution(values):
    return {key: int(v) for key,v in sorted(Counter(values).items())}


def smd(pairs, feature):
    a = pd.Series([r.get(f"event_{feature}") for r in pairs], dtype=float)
    b = pd.Series([r.get(f"control_{feature}") for r in pairs], dtype=float)
    if len(pairs) < 2 or not (a.notna() & b.notna()).all():
        return None
    scale = np.sqrt((a.var() + b.var())/2)
    delta = a.mean() - b.mean()
    return float(delta/scale) if scale > 0 else (0.0 if delta == 0 else None)


def conflicts(pairs):
    count = 0
    affected = set()
    for a,b in combinations(pairs,2):
        if a["card"] != b["card"]:
            continue
        dates_a = [a["date"],a["control_date"]]
        dates_b = [b["date"],b["control_date"]]
        if any(abs((da-db).days) <= HORIZON for da in dates_a for db in dates_b):
            count += 1
            affected.update([(a["card"],a["date"]),(b["card"],b["date"])])
    return count,len(affected)


def grade_summary(rows):
    pairs = [r for r in rows if r["control_date"] is not None]
    months = distribution(r["date"].strftime("%Y-%m") for r in pairs)
    control_months = distribution(r["control_date"].strftime("%Y-%m") for r in pairs)
    counts = Counter((r["card"],r["control_date"]) for r in pairs)
    gaps = [abs(r["gap"]) for r in pairs]
    balance = {v:smd(pairs,v) for v in FEATURES+MARKET_VARS}
    event_cards = len({r["card"] for r in pairs})
    gate = {
        "pairs_at_least_30":len(pairs)>=30,
        "cards_at_least_20":event_cards>=20,
        "match_rate_at_least_50_percent":len(pairs)/len(rows)>=.50,
        "event_months_at_least_8":len(months)>=8,
        "event_month_concentration_max_30_percent":bool(pairs) and max(months.values())/len(pairs)<=.30,
        "control_months_at_least_8":len(control_months)>=8,
        "control_month_concentration_max_30_percent":bool(pairs) and max(control_months.values())/len(pairs)<=.30,
        "all_seven_covariates_balanced":all(balance[v] is not None and abs(balance[v])<=.25 for v in FEATURES),
        "market_proxies_complete_and_balanced":all(balance[v] is not None and abs(balance[v])<=.25 for v in MARKET_VARS),
        "no_within_pair_overlap":all(x>HORIZON for x in gaps),
    }
    overlap_pairs, overlap_affected = conflicts(pairs)
    return {
        "events":len(rows), "event_cards":len({r["card"] for r in rows}), "n":len(pairs),
        "matched_cards":event_cards, "any_by_stage":{s:sum(r[s]>0 for r in rows)
            for s in ("same_run","near","caliper_near","caliper_clean","caliper_prior")},
        "candidate_count_each_stage":{s:sum(r[s] for r in rows)
            for s in ("same_run","near","caliper_near","caliper_overlap","caliper_clean","caliper_prior")},
        "counts_per_event_final":distribution(r["caliper_clean"] for r in rows),
        "months":months, "control_months":control_months,
        "all_event_months":distribution(r["date"].strftime("%Y-%m") for r in rows),
        "max_event_month_share":max(months.values(),default=0)/len(pairs) if pairs else None,
        "max_control_month_share":max(control_months.values(),default=0)/len(pairs) if pairs else None,
        "run_counts":distribution(r["run"] for r in pairs),
        "control_counts_unique":len(counts),
        "control_counts_reused":sum(c>1 for c in counts.values()),
        "control_max_reuse":max(counts.values(),default=0),
        "gap_min_median_max":[min(gaps),float(np.median(gaps)),max(gaps)] if gaps else [],
        "gap_prior":sum(r["gap"]<0 for r in pairs),
        "gap_same_month":sum(r["date"].to_period("M")==r["control_date"].to_period("M") for r in pairs),
        "last_market_support_counts":{v:sum(r.get(f"event_{v}") is not None and
            r.get(f"control_{v}") is not None for r in pairs) for v in MARKET_VARS},
        "market_features":{v: {"event_mean":float(np.mean([r[f"event_{v}"] for r in pairs])),
                               "control_mean":float(np.mean([r[f"control_{v}"] for r in pairs]))}
                           for v in MARKET_VARS if pairs and all(r.get(f"event_{v}") is not None and
                               r.get(f"control_{v}") is not None for r in pairs)},
        "controls_towards":sum(r["control_towards"] for r in pairs),
        "overlap_pairs_distinct":overlap_pairs, "overlap_pairs_affected":overlap_affected,
        "prehistory_overlap_n":sum(r["cross_prehistory_days"]>0 for r in pairs),
        "prehistory_overlap_median":float(np.median([r["cross_prehistory_days"] for r in pairs])) if pairs else None,
        "balance":balance, "gates":gate, "supported":all(gate.values()),
    }


def main():
    before = load_sources()
    recovered,candidates,runs,supported,continuity,panel,manifest = make_universe()
    records = match_events(recovered,candidates,continuity,manifest)
    market_for(panel,records)
    results = {grade:grade_summary([r for r in records if r["grade"]==grade]) for grade in (9,10)}
    assert before == load_sources()
    output = {
        "protocol_sha256":digest(PROTOCOL), "source_sha256":before,
        "fee_runs":runs.reset_index().to_dict("records"), "eligible_fee_days":len(supported),
        "candidate_universe_counts":candidates.groupby("grade").size().to_dict(),
        "results":results, "records":records,
    }
    (WORK/"support_audit.json").write_text(json.dumps(output,indent=2,default=str,allow_nan=False)+"\n")
    print(json.dumps({k:output[k] for k in ("fee_runs","eligible_fee_days","candidate_universe_counts","results")},
                     indent=2,default=str,allow_nan=False))


if __name__ == "__main__":
    main()
