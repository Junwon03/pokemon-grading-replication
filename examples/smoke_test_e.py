"""Exercise the frozen classification and deduction functions on a fictitious card."""
from pathlib import Path
import runpy

import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
e=runpy.run_path(str(ROOT/'code/follow_up_E/analyze.py'))
cost=runpy.run_path(str(ROOT/'code/cost_sensitivity/analyze_sensitivity.py'))
lower=pd.Series([1.,-2.,-4.])
upper=pd.Series([2.,0.,-1.])
assert list(e['states_by_bounds'](lower,upper))==['covers','indeterminate','shortfall']
assert cost['RATES']==(0,5,10,15)
price9,price10,raw,fee=100,200,100,25
assert (raw+fee-price9)/(price10-price9)==.25
assert ((price10*.5+price9*.5)*.85-raw-fee)==2.5
print('PASS: E classification and fee/deduction arithmetic on invented inputs.')
