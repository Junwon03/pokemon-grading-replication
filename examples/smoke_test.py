"""Exercise the archived classifier on invented inputs without loading a study file."""
from pathlib import Path
import runpy

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
module = runpy.run_path(str(ROOT/'code/breakeven/calculate_breakeven.py'),run_name='historical_classifier')
frame = pd.read_csv(ROOT/'examples/synthetic_breakeven.csv')
reverse = frame[frame.case_input.eq('price_reversal')]
frame = pd.concat([frame] + [reverse]*51,ignore_index=True)
for grade in (9,10):
    price = frame[f'grade_price_{grade}']
    frame[f'Margin_{grade}'] = price-frame.raw_price-frame.official_fee_usd
    frame[f'CCR_{grade}'] = (price-frame.raw_price)/frame.official_fee_usd
classified = module['classify'](frame).iloc[:4]
assert list(classified.case)==['probability_dependent','psa9_covers','even_psa10_short','nonincreasing_grade_price']
q = classified.break_even_min_psa10_probability
assert np.isclose(q.iloc[0],1/3) and q.iloc[1:].isna().all()
print('PASS: four invented cases using the original grading classifier. No historical inputs used.')
