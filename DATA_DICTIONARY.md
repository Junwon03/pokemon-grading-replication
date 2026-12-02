# Data dictionary

Complete per-file column order and row counts are in [the schema index](documentation/csv_schema_index.csv). The [source provenance](documentation/source_provenance.csv) gives the original content hash and any omitted columns. CSV fields preserve original units, spelling, dates, row order, and missing fields unless the provenance indicates otherwise.

| Family | Field and interpretation |
|---|---|
| Identity and time | Sample_ID identifies the study card edition; PSA_Spec_ID identifies the recorded PSA specification; Pair_ID is a study counterpart key. Grade is the PSA grade. Date fields use the stage's frozen UTC convention; month is a calendar month. The manifest is a purposeful set of 200 card editions. |
| Fees | fee_usd and official_fee_usd are USD per card; source_id and fee_source_record_id link to coded evidence. Apply dates, submitted-value bounds and availability status as recorded. Empty fee cells or validity dates indicate unavailable or unverified information, not zero fees. |
| Coverage | CCR = (graded indicator − raw indicator) / applicable official fee; Margin is the USD premium less the fee. under_fee/short* are grade-level benchmark flags. The month-end result requires a confirmed price and fee support under the benchmark rule. |
| Break-even | break_even_min_psa10_probability and qstar fields are proportions conditional on the two-grade scenario; blank cells are outside the conditional case. A reported group q_*_pct uses percent. A grade price order reversal has a distinct case code. |
| Events and diagnostics | distance is fee-normalized distance; drawdown is the maximum subsequent additional decline in percent; return28 is the percent change at the 28-day endpoint. follow_updates counts recorded changes. Candidate counts and standardized differences are support statistics, not effect estimates. |
| Monthly tests | coefficient, cluster_se, ci95_low/hi, p_value and p_holm are stored model statistics. Transformations and outcomes follow the corresponding protocol, including log percentage-point units where specified. n/cards/months identify sample support. Missing and failed states retain their original status. |
| External POP | Released summaries provide comparison support, eligible dates, differences or agreement measures from the original provider pairing. Individual provider levels and direct transforms remain restricted. |
| C follow-up | obs_psa9 and obs_psa10 are percentages within a side, and percentage-point differences on the EN−JP row. obs_gap and equal_gap are percentage-point gaps, with empirically saved 95% block percentile intervals. Leave-one-month records show the estimate conditional on excluding one named calendar month. |

Stage protocols retain intermediate field definitions, boundary rules, and previously reported exceptions. [Protocols](protocols/) · [Execution guide](documentation/REPRODUCE.md)
