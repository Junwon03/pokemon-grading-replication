"""Recheck the delivered event outcomes independently of the analysis code."""
from pathlib import Path
import json

import numpy as np
import pandas as pd
from PIL import Image

OUT = Path(__file__).resolve().parent
previous = OUT.parent / "Pokemon_Cost_Approach_2026-11-19"
root = Path.home() / "Desktop/pokedata_research"
events = pd.read_csv(OUT/"Event_Stability_Results.csv", parse_dates=["date", "pop_asof", "pop_lag28_asof",
                                                                  "first_min_date", "future_pop_asof"])
original = pd.read_csv(previous/"Approach_Match_Audit.csv", parse_dates=["date"])
old_keys = set(original[original.fee_multiple.eq(1)][["event_card","grade","date"]].itertuples(index=False, name=None))
new_keys = set(events[["Sample_ID", "grade", "date"]].itertuples(index=False, name=None))
assert old_keys == new_keys and len(new_keys) == len(events) == 276
assert events.date.ge(events.pop_asof).all()
assert (events.date - pd.Timedelta(days=28)).ge(events.pop_lag28_asof).all()
assert (events.date + pd.Timedelta(days=28)).ge(events.future_pop_asof).all()

p = pd.read_csv(root/"PokeDATA_200_History_2026-11-13/02_combined/price_history.csv",
                usecols=["Sample_ID", "series", "date_utc", "value"])
p = p[p.Sample_ID.isin(events.Sample_ID) & p.series.isin(["psa_9_price","psa_10_price"])]
p["date"] = pd.to_datetime(p.date_utc, utc=True).dt.tz_convert(None)
v = p.set_index(["Sample_ID", "series", "date"]).value
assert v.index.is_unique
for row in events.itertuples():
    key = row.Sample_ID, f"psa_{row.grade}_price"
    daily = [v[key + (row.date+pd.Timedelta(days=j),)] for j in range(29)]
    after = daily[1:]
    assert min(daily)>0
    assert np.isclose(row.drawdown, max(0, 100*(daily[0]-min(after))/daily[0]))
    assert np.isclose(row.return28, 100*(daily[-1]-daily[0])/daily[0])
    assert row.first_min_date == row.date+pd.Timedelta(days=after.index(min(after))+1)
    assert row.follow_updates == sum(abs(b-a)>1e-10*max(1,a) for a,b in zip(daily,daily[1:]))

cards = pd.read_csv(OUT/"Card_Stability_Summary.csv")
assert len(cards)==400 and cards.Sample_ID.nunique()==200 and cards.events.sum()==len(events)
case = pd.read_csv(OUT/"Representative_Cards.csv")
assert case.Sample_ID.nunique()==len(case)==4
assert case.case.nunique()==4
figs = list((OUT/"figures").glob("*.png"))
assert len(figs)==5
for f in figs:
    with Image.open(f) as picture:
        picture.verify()
assert json.loads((OUT/"Validation.json").read_text())["preserved_d"]
print("PASS: unchanged 276 candidate keys; all event drawdowns, terminal returns, low dates, value changes and POP time bounds match; 400 summary rows; 4 distinct case cards and 5 readable figures.")
