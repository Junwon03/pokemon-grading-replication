# E follow-up and selling-cost data

The [E protocol](../protocols/follow_up_E/E_Analysis_Protocol_Frozen.md) and [selling-cost amendment](../protocols/cost_sensitivity/E_Cost_Sensitivity_Amendment_Frozen.md) define eligibility, historical timing, weighting and interpretation. Blank fields denote unavailable or undefined derived quantities. Public variant IDs join to the [sample manifest](../data_public/sample/card_manifest_public_identifiers.csv).

| Fields | Meaning |
| --- | --- |
| Sample_ID, PSA_Spec_ID, date | Public variant identifiers and analytical anchor date |
| official_fee_usd, fee_source_record_id, value_floor_usd, max_value_usd | Documented official service terms and analytical eligibility fields |
| C, spread, under9, under10 | Raw plus official fee benchmark, grade price spread, and fee coverage flags |
| q_unbounded, q_star, q_case | Algebraic two-grade threshold, valid conditional threshold, and case code |
| p9, p10, lower_share, D | Research-computed fractions for observed grades and other numeric grades, and threshold minus observed PSA 10 fraction |
| Fmax_lower, Fmax_upper, L, U, width | Conditional fee ceilings, conditional lower and upper net-value scenarios and interval width in USD |
| state | covers when the lower bound is nonnegative, shortfall when the upper bound is negative, or indeterminate |
| signed_delta_total, signed_delta_pop9, signed_delta_pop10 | Research-computed signed interval changes in counts. Source levels and exact endpoint timestamps are excluded |
| window_status, pop_status, negative_update_dates | Recent-window or population eligibility diagnostics and count of dates with a negative grade update |
| e1_valid, e2_valid | Included in the threshold or bounds calculations |
| before and after fields | E3 values for fixed prices and historical shares under the two official fees |
| selling_deduction_pct, L_usd, U_usd | Hypothetical haircut to graded proceeds (in percent) and conditional net-value bounds (in dollars) |
| weight_card_month, weight_card | Row weights for equal card-months and equal cards |
| share_pct and fields ending in rate or share | Percent for share_pct; original output fractions for other plain shares/rates unless the accompanying label specifies percent |
| fields ending in pp | Percentage points |
| p9_PD/p10_PD and p9_CH/p10_CH | Research-computed grade fractions from the respective source. Reported POP counts are excluded |

Tables in [results](../results/) retain their frozen identifiers, counts, proportions, comparison groups and weighting. `drop_month` and `drop_card` identify stored leave-one-out sensitivities. The official-fee switch changes fees mechanically, at fixed prices and grade distribution. Coverage can differ with the chosen historical reference distribution, and neither those shares nor the bounds represent expected outcomes for individual current submissions.

The manuscript exports associate each result with its original Result ID. `Source_SHA256` identifies the frozen primary artifact. `Public_Source_SHA256` identifies its public equivalent or projection where available. An `NA` public source means only the research result is included. [Public result map](../manuscript_exhibits/Manuscript_Number_Map_v3.csv)
