# C follow-up: English guide

Version 1.0.0 retains the original Korean [sealed protocol](../protocols/heterogeneity/c_final/C_Analysis_Protocol_Frozen.md) and [analysis source](../code/heterogeneity/c_final/analyze.py). The guide explains the design and result labels in English. The [freeze record](../validation/c_freeze.json) identifies the original hashes and 17 input roles.

C is an exploratory descriptive follow-up on the Strict Value Bulk sample of 170 variants and 1,982 card-months. Among 85 general-card English–Japanese counterparts, 68 pairs have 819 common pair-months with both variants eligible under the same date and fee evidence. The study uses observed support; sample lengths vary by card and pair.

Define fee non-coverage for grade g as the indicator that the grade's displayed price is below the Raw indicator plus the official fee. The grade gap is PSA 9 non-coverage minus PSA 10 non-coverage. The paired difference subtracts the Japanese grade gap from the English grade gap within the same supported pair-month. Equal-pair weighting first averages the differences within each pair, then gives each pair equal weight.

The saved intervals are 95% percentile intervals from 2,000 block bootstrap draws with PCG64 seed 20261201. A card block includes all observed months for that card. A pair block includes both language versions and all common months. Leave-one-month sensitivity omits each of the 13 supported months in turn. These statistics summarize this selected sample. The design supports no causal language-version or grading-cost effect.

## Table S26 labels

| Stored label | English label |
| --- | --- |
| 전체 | Full Strict common sample |
| 일반 | General cards |
| 프로모 | Promotional cards |
| 영어판 | English-language cards |
| 일본판 | Japanese-language cards |
| 대응쌍 영어판 | English side of the matched pairs |
| 대응쌍 일본판 | Japanese side of the matched pairs |
| 대응쌍 EN − JP | Within-pair English minus Japanese contrast |

`obs_psa9` and `obs_psa10` give either grade-level percentages or the English-minus-Japanese percentage-point contrast. `obs_gap` and `equal_gap` report grade gaps, or their difference for the contrast row, in percentage points. Suffixes `_lo` and `_hi` mark interval bounds. On the contrast row, `units` is the number of pairs and `rows` counts pair-months.

The pair-month-weighted difference is +5.01 percentage points (95% interval −3.81 to +12.08), and the equal-pair-weighted difference is +2.94 (−5.77 to +10.27). The pair-month-weighted estimate ranges from +3.97 to +5.70 percentage points when months are omitted one at a time. The conditional break-even threshold has its own denominator and is available in a separate output. [Table S26](../results/heterogeneity/c_final/manuscript_table.csv) · [Paired coverage](../results/heterogeneity/c_final/paired_coverage.csv) · [Monthly sensitivity](../results/heterogeneity/c_final/leave_one_month_out.csv) · [Conditional thresholds](../results/heterogeneity/c_final/conditional_qstar.csv)
