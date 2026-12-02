"""Build the frozen approach-event audit, then estimate eligible comparisons."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd


OUT = Path(__file__).resolve().parent
ROOT = Path.home() / "Desktop/pokedata_research"
OLD = ROOT / "Pokemon_Cost_Floor_Analysis_2026-11-14"
PRICE = ROOT / "PokeDATA_200_History_2026-11-13/02_combined/price_history.csv"
END = pd.Timestamp("2026-10-31")
START = pd.Timestamp("2022-01-01")
H = 28
SERVICE = "Value Bulk"
FEATURES = ["log_price", "r1", "r7", "r28", "raw_r1", "raw_r7", "pre_updates"]
CALIPERS = np.array([.50, .08, .15, .25, .08, .15, 8.])
INPUTS = [PRICE, OLD / "reproducibility/card_manifest.csv",
          OLD / "PSA_Service_Cost_Panel.csv", OLD / "Analysis_Protocol.md",
          OLD / "reproducibility/protocol_freeze.json"]


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify(path, seal):
    assert digest(path) == seal.read_text().split()[0], path


def save(frame, name):
    frame.to_csv(OUT / name, index=False, encoding="utf-8-sig")


def audited_inputs():
    return {str(path): digest(path) for path in INPUTS}


def read_prices():
    manifest = pd.read_csv(INPUTS[1], dtype={"PSA_Spec_ID": str})
    prices = pd.read_csv(PRICE, usecols=["Sample_ID", "PSA_Spec_ID", "date_utc", "series", "value"],
                         dtype={"PSA_Spec_ID": str})
    assert len(manifest) == manifest.Sample_ID.nunique() == 200
    assert set(prices.Sample_ID) == set(manifest.Sample_ID)
    assert prices.PSA_Spec_ID.eq(prices.Sample_ID.map(manifest.set_index("Sample_ID").PSA_Spec_ID)).all()
    dates = pd.to_datetime(prices.date_utc, utc=True).dt.tz_localize(None)
    assert dates.eq(dates.dt.normalize()).all()
    prices["date"] = dates
    prices = prices[dates.between(START, END)]
    assert not prices.duplicated(["Sample_ID", "date", "series"]).any()
    prices["value"] = prices.value.where(prices.value.gt(0) & np.isfinite(prices.value))
    return prices.pivot(index=["Sample_ID", "date"], columns="series", values="value")


def read_fees():
    fee = pd.read_csv(INPUTS[2], low_memory=False, parse_dates=["date", "fee_source_time",
                      "original_effective_start", "original_effective_end"])
    fee = fee[fee.benchmark.eq("Strict") & fee.offer_type.eq("standard")].copy()
    excluded = fee.offer_name.fillna("").str.contains(
        "sports|vintage|nfl|star wars|one piece|1950", case=False, regex=True)
    excluded &= ~fee.offer_name.fillna("").str.contains("non-sports|tcg", case=False)
    restrictions = fee.eligibility.fillna("") + " " + fee.offer_name.fillna("")
    restricted = restrictions.str.contains(
        r"(?:199[7-9]|20\d{2})\s*(?:-|–|to)\s*(?:present|202\d)|2022\s*(?:&|and)\s*2023|1996\s*[-–]\s*2022",
        case=False, regex=True)
    fee["valid"] = (fee.benchmark_usable & fee.official_fee_usd.gt(0)
                    & fee.fee_basis.eq("per_card") & (fee.max_value_usd.notna() | fee.value_floor_usd.notna())
                    & fee.fee_source_time.le(fee.date)
                    & fee.original_effective_start.le(fee.date) & fee.original_effective_end.ge(fee.date)
                    & ~excluded & ~restricted)
    signature = ["interval_source_record_id", "official_fee_usd", "max_value_usd",
                 "value_floor_usd", "membership", "min_cards", "minimum_condition",
                 "eligibility", "exclusions", "value_term", "fee_basis"]
    dates = []
    for _, anchors in fee.groupby("service", sort=True):
        anchors = anchors.sort_values("date").reset_index(drop=True)
        assert anchors.date.is_unique
        for row, item in anchors.iterrows():
            if not item.valid:
                continue
            last = item.date
            if row + 1 < len(anchors):
                next_item = anchors.iloc[row + 1]
                same = all((pd.isna(item[k]) and pd.isna(next_item[k])) or
                           item[k] == next_item[k] for k in signature)
                if next_item.valid and same and (next_item.date - item.date).days <= 17:
                    last = next_item.date - pd.Timedelta(days=1)
            for t in pd.date_range(item.date, last):
                dates.append({"date": t, **item[["service", "official_fee_usd", "max_value_usd",
                                                "value_floor_usd", "interval_source_record_id"]].to_dict()})
    good = pd.DataFrame(dates)
    assert not good.duplicated(["service", "date"]).any()
    return good, sorted(fee.service.unique())


def past_panel(prices):
    dates = pd.date_range(START, END)
    pieces = []
    for card, values in prices.groupby(level="Sample_ID", sort=True):
        values = values.droplevel("Sample_ID").reindex(dates)
        raw = values.raw_price
        for grade in (9, 10):
            price = values[f"psa_{grade}_price"]
            previous = price.shift()
            changed = price.sub(previous).abs().gt(1e-10 * previous.abs().clip(lower=1))
            changed = changed.where(price.notna() & previous.notna())
            pieces.append(pd.DataFrame({
                "Sample_ID": card, "grade": grade, "date": dates, "price": price,
                "prev_price": previous, "raw": raw, "prev_raw": raw.shift(),
                "log_price": np.log(price), "r1": np.log(price / previous),
                "r7": np.log(price / price.shift(7)), "r28": np.log(price / price.shift(28)),
                "raw_r1": np.log(raw / raw.shift()), "raw_r7": np.log(raw / raw.shift(7)),
                "pre_updates": changed.rolling(28, min_periods=28).sum(),
                "down": price.sub(previous).lt(-1e-10 * previous.abs().clip(lower=1)),
            }).reset_index(drop=True))
    return pd.concat(pieces, ignore_index=True)


def eligible_days(panel, fee):
    now = fee.rename(columns={"official_fee_usd": "F"})
    prev = now[["date", "F", "max_value_usd", "value_floor_usd"]].copy()
    prev["date"] += pd.Timedelta(days=1)
    prev = prev.rename(columns={k: "prev_" + k for k in prev if k != "date"})
    both = now.merge(prev, on="date", validate="one_to_one")
    d = panel.merge(both, on="date")
    keep = d[["price", "prev_price", "raw", "prev_raw"]].notna().all(axis=1)
    for prefix in ("", "prev_"):
        keep &= (d[prefix + "max_value_usd"].isna() |
                 d[prefix + "price"].le(d[prefix + "max_value_usd"]))
        keep &= (d[prefix + "value_floor_usd"].isna() |
                 d[prefix + "price"].ge(d[prefix + "value_floor_usd"]))
    d = d.loc[keep].copy()
    d["grade_component"] = d.price - d.prev_price
    d["raw_component"] = d.prev_raw - d.raw
    d["fee_component"] = d.prev_F - d.F
    return d


def with_distance(days, multiplier=1.):
    d = days.copy()
    d["margin"] = d.price - d.raw - multiplier * d.F
    d["prev_margin"] = d.prev_price - d.prev_raw - multiplier * d.prev_F
    d["distance"] = d.margin / d.F
    d["prev_distance"] = d.prev_margin / d.prev_F
    assert np.allclose(d.margin - d.prev_margin,
                       d.grade_component + d.raw_component + multiplier * d.fee_component, atol=1e-8)
    d["closer"] = d.distance.abs().lt(d.prev_distance.abs() - 1e-10)
    upper = d.prev_distance.gt(0) & d.distance.ge(0)
    lower = d.prev_distance.lt(0) & d.distance.le(0)
    cross = d.prev_distance.mul(d.distance).lt(0)
    d["trajectory"] = np.select(
        [cross & d.prev_distance.gt(0), cross & d.prev_distance.lt(0), upper & d.closer, lower & d.closer],
        ["cross_down", "cross_up", "upper_closer", "lower_closer"], default="other")
    toward = -np.sign(d.prev_margin.to_numpy())
    components = d[["grade_component", "raw_component", "fee_component"]].to_numpy(copy=True)
    components[:, 2] *= multiplier
    components *= toward[:, None]
    d["largest_toward_component"] = np.array(["grade", "raw", "fee"])[components.argmax(axis=1)]
    d.loc[components.max(axis=1) <= 1e-10, "largest_toward_component"] = "none"
    d["entry"] = d.down & d.prev_distance.gt(.5) & d.distance.between(0, .5)
    d["control"] = d.down & d.prev_distance.gt(.5) & d.distance.gt(.5)
    return d


def thin_events(events):
    indices = []
    for _, rows in events.sort_values(["Sample_ID", "date"]).groupby("Sample_ID", sort=True):
        last = None
        for row in rows.itertuples():
            if last is None or (row.date - last).days > H:
                indices.append(row.Index)
                last = row.date
    return events.loc[indices].sort_values(["date", "Sample_ID"])


def match(days):
    known = days[days.date.le(END - pd.Timedelta(days=H))].dropna(subset=FEATURES)
    events = thin_events(known[known.entry])
    control_by_day = dict(tuple(known[known.control].sort_values("Sample_ID").groupby("date")))
    records = []
    for date, event_day in events.groupby("date", sort=True):
        pool = control_by_day.get(date)
        for _, event in event_day.iterrows():
            row = {"date": date, "grade": int(event.grade), "event_card": event.Sample_ID,
                   "service": event.service, "control_card": None, "eligible_controls": 0}
            columns = FEATURES + ["distance", "prev_distance", "grade_component", "raw_component",
                                  "fee_component", "closer", "F", "largest_toward_component", "price"]
            row.update({"event_" + k: event[k] for k in columns})
            if pool is not None:
                diffs = (pool[FEATURES].to_numpy(float) - event[FEATURES].to_numpy(float)) / CALIPERS
                valid = (np.abs(diffs) <= 1).all(axis=1) & pool.Sample_ID.ne(event.Sample_ID).to_numpy()
                row["eligible_controls"] = int(valid.sum())
                if valid.any():
                    score = np.where(valid, np.square(diffs).sum(axis=1), np.inf)
                    choice = pool.iloc[score.argmin()]
                    row.update({"control_" + k: choice[k] for k in columns})
                    row.update(control_card=choice.Sample_ID, score=score.min())
            records.append(row)
    columns = ["date", "grade", "service", "event_card", "control_card", "eligible_controls"]
    matched = pd.DataFrame(records) if records else pd.DataFrame(columns=columns)
    return matched, len(known[known.control]), int(known.entry.sum())


def support(pairs, candidate_n):
    pairs = pairs[pairs.control_card.notna()].copy()
    n = len(pairs)
    months = pairs.date.dt.to_period("M").value_counts() if n else pd.Series(dtype=int)
    balance = {}
    for feature in FEATURES:
        a = pairs.get("event_" + feature, pd.Series(dtype=float)).astype(float)
        b = pairs.get("control_" + feature, pd.Series(dtype=float)).astype(float)
        scale = np.sqrt((a.var() + b.var()) / 2)
        diff = a.mean() - b.mean()
        balance[feature] = float(diff / scale) if scale > 0 else (0. if diff == 0 else None)
    metrics = {
        "event_candidates": candidate_n, "matched_pairs": n, "event_cards": pairs.event_card.nunique(),
        "control_cards": pairs.control_card.nunique(), "months": len(months),
        "match_rate": n / candidate_n if candidate_n else 0.,
        "max_month_share": float(months.max() / n) if n else 1.,
        "max_abs_smd": max((abs(x) if x is not None else float("inf") for x in balance.values())),
    }
    gates = {
        "pairs": n >= 30, "event_cards": metrics["event_cards"] >= 20,
        "control_cards": metrics["control_cards"] >= 15, "months": len(months) >= 8,
        "month_share": metrics["max_month_share"] <= .30,
        "match_rate": metrics["match_rate"] >= .50,
        "balance": metrics["max_abs_smd"] <= .25,
    }
    return metrics | {"supported": all(gates.values()), "failed": ",".join(k for k in gates if not gates[k])}, balance


def feasibility():
    verify(OUT / "Approach_Feasibility_Rules.md", OUT / "Feasibility_Freeze.sha256")
    before = audited_inputs()
    original_seal = json.loads(INPUTS[4].read_text())["sha256"]
    assert before[str(INPUTS[3])] == original_seal
    fees, services = read_fees()
    save(fees, "Strict_Daily_Fee_Support.csv")
    prices = read_prices()
    panel = past_panel(prices)
    rows, monthly, card, matches, support_rows, balance_rows = [], [], [], [], [], []
    for service in services:
        fee = fees[fees.service.eq(service)]
        if fee.empty:
            for grade in (9, 10):
                rows.append({"service": service, "grade": grade, "fee_days": 0, "eligible_days": 0})
            continue
        source = eligible_days(panel, fee)
        for grade, group in source.groupby("grade"):
            d = with_distance(group)
            d["month"] = d.date.dt.strftime("%Y-%m")
            for scope, mask in {"all": d.date.notna(), "negative_update": d.down,
                                "no_negative_update": ~d.down}.items():
                sub = d[mask]
                rows.append({"service": service, "grade": grade, "scope": scope, "fee_days": len(fee),
                             "eligible_days": len(sub), "cards": sub.Sample_ID.nunique(),
                             "months": sub.month.nunique(), "closer": int(sub.closer.sum()),
                             "upper_closer": int(sub.trajectory.eq("upper_closer").sum()),
                             "lower_closer": int(sub.trajectory.eq("lower_closer").sum()),
                             "cross_down": int(sub.trajectory.eq("cross_down").sum()),
                             "cross_up": int(sub.trajectory.eq("cross_up").sum()),
                             "cross_and_closer": int((sub.trajectory.str.startswith("cross") & sub.closer).sum()),
                             "band_entries": int(sub.entry.sum()),
                             "fee_moved": int(sub.fee_component.ne(0).sum()),
                             **{f"closer_leading_{key}": int((sub.closer & sub.largest_toward_component.eq(key)).sum())
                                for key in ["grade", "raw", "fee", "none"]}})
            month_table = d.groupby("month").agg(eligible_days=("down", "size"),
                                                declines=("down", "sum"), band_entries=("entry", "sum")).reset_index()
            month_table["service"], month_table["grade"] = service, grade
            monthly.append(month_table)
            card_table = d.groupby("Sample_ID").agg(eligible_days=("down", "size"),
                                                  declines=("down", "sum"), band_entries=("entry", "sum")).reset_index()
            card_table["service"], card_table["grade"] = service, grade
            card.append(card_table)
            if service != SERVICE:
                continue
            real, control_n, entries = match(d)
            stats, smd = support(real, len(real))
            print("Official support", int(grade), stats, flush=True)
            thresholds = [(1., real, control_n, entries, stats, smd)]
            if stats["supported"]:
                for mult in (.5, 1.5):
                    p, c, e = match(with_distance(group, mult))
                    x, b = support(p, len(p))
                    thresholds.append((mult, p, c, e, x, b))
            for mult, pairs, control_n, entries, stats, smd in thresholds:
                support_rows.append({"grade": grade, "fee_multiple": mult,
                                     "pre_thinning_entries": entries, "candidate_control_days": control_n} | stats)
                balance_rows.extend({"grade": grade, "fee_multiple": mult, "feature": k, "smd": v}
                                    for k, v in smd.items())
                matches.append(pairs.assign(fee_multiple=mult))
    save(pd.DataFrame(rows), "Approach_Events_by_Service_Grade.csv")
    save(pd.concat(monthly), "Approach_Events_by_Month.csv")
    save(pd.concat(card), "Approach_Events_by_Card.csv")
    save(pd.DataFrame(support_rows), "Approach_Match_Support.csv")
    save(pd.DataFrame(balance_rows), "Approach_Match_Balance.csv")
    save(pd.concat(matches), "Approach_Match_Audit.csv")
    assert audited_inputs() == before
    (OUT / "Input_SHA256.json").write_text(json.dumps(before, indent=2) + "\n")
    print("Feasibility complete. Outcome linkage has not run. Source digests agree.", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["feasibility"]:
        feasibility()
    else:
        raise SystemExit("usage: approach.py feasibility")
