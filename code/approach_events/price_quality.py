"""Report price observation and value-change coverage after the feasibility gate."""
import numpy as np
import pandas as pd

from approach import OUT, START, END, H, INPUTS, digest, read_prices, save, support


def main():
    audit = pd.read_csv(OUT / "Approach_Match_Audit.csv", parse_dates=["date"])
    gates = pd.read_csv(OUT / "Approach_Match_Support.csv")
    assert gates.fee_multiple.eq(1).all() and not gates.supported.any()
    before = digest(INPUTS[0])
    prices = read_prices()
    windows = pd.date_range(START, END)
    daily = {}
    for card, block in prices.groupby(level="Sample_ID"):
        frame = block.droplevel("Sample_ID").reindex(windows)
        for grade in (9, 10):
            price = frame[f"psa_{grade}_price"]
            prev = price.shift()
            observed = price.notna() & prev.notna()
            changed = price.sub(prev).abs().gt(1e-10 * prev.abs().clip(lower=1))
            daily[card, grade] = (price.notna(), observed, observed & changed)

    observations = []
    for idx, event in audit.iterrows():
        for role in ("event", "control"):
            card = event[role + "_card"]
            if pd.isna(card):
                continue
            observed, compared, changed = daily[card, event.grade]
            for window, start, end in [
                ("historical_28d_through_event", event.date - pd.Timedelta(days=H-1), event.date),
                ("subsequent_28d", event.date + pd.Timedelta(days=1), event.date + pd.Timedelta(days=H)),
            ]:
                observations.append({
                    "pair_index": idx, "grade": event.grade, "role": role, "window": window,
                    "matched": pd.notna(event.control_card),
                    "observed_dates": int(observed.loc[start:end].sum()),
                    "valid_adjacent_comparisons": int(compared.loc[start:end].sum()),
                    "price_value_changes": int(changed.loc[start:end].sum()),
                })
    d = pd.DataFrame(observations)
    save(d, "Approach_Price_Update_Windows.csv")
    results = []
    for group, frame in {
        "all_event_candidates": d[d.role.eq("event")],
        "matched_only": d[d.matched],
    }.items():
        for (grade, role, window), z in frame.groupby(["grade", "role", "window"]):
            complete = z.valid_adjacent_comparisons.eq(H)
            results.append({"group": group, "grade": grade, "role": role, "window": window,
                            "observations": len(z), "complete": int(complete.sum()),
                            "observed_dates": int(z.observed_dates.sum()),
                            "valid_adjacent_comparisons": int(z.valid_adjacent_comparisons.sum()),
                            "value_changes": int(z.price_value_changes.sum()),
                            "change_fraction": z.price_value_changes.sum() / z.valid_adjacent_comparisons.sum(),
                            "median_value_changes_complete": z.loc[complete, "price_value_changes"].median(),
                            "zero_updates_complete": int((complete & z.price_value_changes.eq(0)).sum())})
    save(pd.DataFrame(results), "Approach_Price_Update_Summary.csv")
    statuses = []
    for row in gates.itertuples():
        for result in ("main_drawdown_28d", "drawdown_14d", "placebo_0.5F",
                       "placebo_1.5F", "local_trough", "update_restricted_sensitivity"):
            statuses.append({"grade": row.grade, "result": result, "classification": "D",
                             "status": "not_estimated_comparability_gate_failed",
                             "failed_gates": row.failed, "estimate": np.nan,
                             "p_value": np.nan, "ci95_low": np.nan, "ci95_high": np.nan})
    save(pd.DataFrame(statuses), "Approach_Result_Status.csv")
    assert digest(INPUTS[0]) == before
    print("Completed price observation and change counts only. Failed grades were not reopened.")


if __name__ == "__main__":
    main()
