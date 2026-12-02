"""Describe the fee-coverage threshold for two hypothetical grading outcomes."""
import hashlib
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd


OUTPUT = Path(__file__).resolve().parent
RESEARCH = Path.home() / "Desktop/pokedata_research"
OLD = RESEARCH / "Pokemon_Cost_Floor_Analysis_2026-11-14"
COVERAGE = OLD / "Price_Cost_Coverage.csv"
FEE_PANEL = OLD / "PSA_Service_Cost_Panel.csv"
OVERLAP = RESEARCH / "Pokemon_Paper_Preparation_2026-11-15/tables/same_card_month_grade_overlap.csv"
APPROACH = OUTPUT.parent / "Pokemon_Cost_Approach_2026-11-19"
TOLERANCE = 1e-8
ORDER = ["psa9_covers", "probability_dependent", "even_psa10_short", "nonincreasing_grade_price"]
GROUP_LABEL = {
    "psa9_covers": "PSA 9만으로 충당",
    "probability_dependent": "PSA 10 확률에 따라 충당",
    "even_psa10_short": "PSA 10도 미충당",
    "nonincreasing_grade_price": "PSA 10 표시가격 ≤ PSA 9",
}
KEYS = ["Sample_ID", "PSA_Spec_ID", "date", "month", "Card_Title", "Language",
        "Category", "raw_price", "official_fee_usd", "fee_source_record_id"]


def hash_files(paths):
    results = {}
    for path in paths:
        with path.open("rb") as handle:
            results[str(path)] = hashlib.file_digest(handle, "sha256").hexdigest()
    return results


def save(frame, name):
    frame.to_csv(OUTPUT / name, index=False, encoding="utf-8-sig")


def source_sample():
    columns = KEYS + ["grade", "grade_price", "CCR", "Margin", "under_fee", "service_offer_id",
                      "benchmark", "anchor", "offer_type", "analysis_eligible"]
    pieces = []
    for chunk in pd.read_csv(COVERAGE, usecols=columns, dtype={"PSA_Spec_ID": str},
                             chunksize=150_000, low_memory=False):
        keep = (chunk.benchmark.eq("Strict") & chunk.anchor.eq("month_end")
                & chunk.service_offer_id.eq("STD_Value_Bulk") & chunk.offer_type.eq("standard")
                & chunk.analysis_eligible & chunk.grade.isin([9, 10]))
        pieces.append(chunk.loc[keep, KEYS + ["grade", "grade_price", "CCR", "Margin", "under_fee"]])
    selected = pd.concat(pieces, ignore_index=True)
    id_date = ["Sample_ID", "date"]
    a = selected[selected.grade.eq(9)].drop(columns="grade")
    b = selected[selected.grade.eq(10)].drop(columns="grade")
    assert not a.duplicated(id_date).any() and not b.duplicated(id_date).any()
    common = a.merge(b, on=id_date, suffixes=("_9", "_10"), validate="one_to_one")
    for key in set(KEYS) - set(id_date):
        assert common[key + "_9"].eq(common[key + "_10"]).all(), key
        common[key] = common.pop(key + "_9")
        common.pop(key + "_10")

    previous = pd.read_csv(OVERLAP)
    known, = previous[previous.benchmark.eq("Strict") & previous.service_offer_id.eq("STD_Value_Bulk")].to_dict("records")
    assert (len(a), len(b)) == (known["PSA9_N"], known["PSA10_N"])
    assert len(common) == known["common_card_months"] == 1982
    assert common.Sample_ID.nunique() == known["common_cards"] == 170
    assert common.date.min() == known["common_first"] and common.date.max() == known["common_last"]
    for grade in (9, 10):
        assert np.isclose(common[f"under_fee_{grade}"].mean(), known[f"common_PSA{grade}_under_fraction"])
    assert (common[["raw_price", "official_fee_usd", "grade_price_9", "grade_price_10"]] > 0).all().all()

    panel = pd.read_csv(FEE_PANEL, low_memory=False)
    fees = panel[panel.benchmark.eq("Strict") & panel.anchor.eq("month_end")
                 & panel.service_offer_id.eq("STD_Value_Bulk") & panel.benchmark_usable]
    paired = common.merge(fees[["date", "official_fee_usd", "fee_source_record_id"]],
                          on=["date", "official_fee_usd", "fee_source_record_id"],
                          validate="many_to_one")
    assert len(paired) == len(common)
    return common.sort_values(["date", "Sample_ID"]).reset_index(drop=True)


def classify(frame):
    d = frame.copy()
    d["gross_cost_benchmark_usd"] = d.raw_price + d.official_fee_usd
    for grade in (9, 10):
        margin = d[f"grade_price_{grade}"] - d.gross_cost_benchmark_usd
        assert np.allclose(margin, d[f"Margin_{grade}"], rtol=1e-12, atol=TOLERANCE)
        assert np.allclose(1 + margin / d.official_fee_usd, d[f"CCR_{grade}"], rtol=1e-12, atol=TOLERANCE)
        d[f"covers_{grade}"] = margin.ge(-TOLERANCE)
        d[f"at_benchmark_{grade}"] = margin.abs().le(TOLERANCE)

    d["grade_spread_usd"] = d.grade_price_10 - d.grade_price_9
    in_order = d.grade_spread_usd.gt(0)
    assert (~in_order).sum() == 52
    d["case"] = np.select(
        [~in_order, d.covers_9, d.covers_10],
        ["nonincreasing_grade_price", "psa9_covers", "probability_dependent"],
        default="even_psa10_short",
    )
    d["break_even_min_psa10_probability"] = np.nan
    needs_p = d.case.eq("probability_dependent")
    q = d.loc[needs_p]
    direct = (q.gross_cost_benchmark_usd - q.grade_price_9) / q.grade_spread_usd
    assert ((direct > 0) & (direct <= 1 + TOLERANCE / q.grade_spread_usd)).all()
    ccr = (1 - q.CCR_9) / (q.CCR_10 - q.CCR_9)
    assert np.allclose(direct, ccr, rtol=1e-10, atol=1e-10)
    d.loc[needs_p, "break_even_min_psa10_probability"] = direct.clip(upper=1)
    expected_price = q.grade_price_9 + d.loc[needs_p, "break_even_min_psa10_probability"] * q.grade_spread_usd
    assert np.allclose(expected_price, q.gross_cost_benchmark_usd, rtol=1e-12, atol=TOLERANCE)

    reverse = ~in_order
    assert not (reverse & ~d.covers_9 & d.covers_10).any()
    d["reversal_status"] = pd.NA
    d.loc[reverse & d.covers_10, "reversal_status"] = "all_mixtures_cover"
    d.loc[reverse & ~d.covers_9, "reversal_status"] = "no_mixture_covers"
    d.loc[reverse & d.covers_9 & ~d.covers_10, "reversal_status"] = "only_lower_psa10_probabilities_cover"
    assert d.loc[reverse, "reversal_status"].notna().all()
    assert d.break_even_min_psa10_probability.notna().sum() == needs_p.sum()
    return d


def summarize(d):
    p = d.break_even_min_psa10_probability.dropna()
    counts = d.case.value_counts()
    summary = {"card_months": len(d), "cards": d.Sample_ID.nunique(),
               "valid_thresholds": len(p), "cards_with_valid_threshold": d.loc[p.index, "Sample_ID"].nunique()}
    for case in ORDER:
        summary[case] = int(counts.get(case, 0))
    qs = p.quantile([0, .10, .25, .50, .75, .90, 1])
    for label, value in zip(("min", "p10", "p25", "median", "p75", "p90", "max"), qs):
        summary[f"threshold_{label}"] = value
    summary["threshold_mean"] = p.mean()
    return summary


def main():
    tracked = [
        COVERAGE, FEE_PANEL, OVERLAP, OLD / "Analysis_Protocol.md",
        OLD / "reproducibility/protocol_freeze.json", OLD / "tables/regression_focal_coefficients.csv",
        APPROACH / "Approach_Event_Feasibility.md", APPROACH / "Approach_Result_Status.csv",
        APPROACH / "Approach_Feasibility_Rules.md",
    ]
    before = hash_files(tracked)
    assert before[str(OLD / "Analysis_Protocol.md")] == json.loads(
        (OLD / "reproducibility/protocol_freeze.json").read_text())["sha256"]
    d = classify(source_sample())
    d["year"] = d.date.str[:4]
    save(d, "BreakEven_Card_Month.csv")
    save(d.loc[d.case.eq("nonincreasing_grade_price")], "BreakEven_Price_Reversals.csv")
    total = summarize(d)
    assert sum(total[k] for k in ORDER) == 1982
    for column, file in [
        ("Sample_ID", "BreakEven_By_Card.csv"), ("month", "BreakEven_By_Month.csv"),
        ("year", "BreakEven_By_Year.csv"), ("official_fee_usd", "BreakEven_By_Fee.csv"),
    ]:
        rows = [{column: key} | summarize(g) for key, g in d.groupby(column, sort=True)]
        save(pd.DataFrame(rows), file)

    table = pd.DataFrame([
        {"case": case, "label_ko": GROUP_LABEL[case], "card_months": total[case],
         "share_of_all": total[case] / len(d),
         "cards": d.loc[d.case.eq(case), "Sample_ID"].nunique()}
        for case in ORDER
    ])
    save(table, "BreakEven_Manuscript_Table.csv")
    card_medians = d.groupby("Sample_ID").break_even_min_psa10_probability.median().dropna()
    p = d.break_even_min_psa10_probability.dropna()
    results = {
        "sample_dates": [d.date.min(), d.date.max()],
        "total": total,
        "at_benchmark": {str(g): int(d[f"at_benchmark_{g}"].sum()) for g in (9, 10)},
        "old_under_fee": {str(g): int(d[f"under_fee_{g}"].sum()) for g in (9, 10)},
        "reverse_breakout": d.reversal_status.value_counts().to_dict(),
        "equal_grade_prices": int(d.grade_spread_usd.eq(0).sum()),
        "threshold_bands": {
            "le_0.10": int(p.le(.10).sum()), "le_0.25": int(p.le(.25).sum()),
            "gt_0.50": int(p.gt(.50).sum()), "eq_1": int(p.eq(1).sum()),
        },
        "card_median_quantiles": card_medians.quantile([0, .10, .25, .50, .75, .90, 1]).to_dict(),
        "periods": {key: summarize(g) for key, g in d.groupby("year")},
        "fee_levels": {str(float(key)): summarize(g) for key, g in d.groupby("official_fee_usd")},
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "numpy": np.__version__,
    }
    after = hash_files(tracked)
    assert before == after
    (OUTPUT / "BreakEven_Validation.json").write_text(
        json.dumps({"summary": results, "inputs_sha256_equal_before_and_after": before},
                   ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    print(json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False))
    print("Verified the 1,982-row prior intersection, price/fee keys, endpoint states, CCR identity, and 9 unchanged input hashes.")


if __name__ == "__main__":
    main()
