# Gotta Grade ’Em All? Grading Costs and Resale Prices in the Pokémon Card Market

**Replication Package v2.0.0** · Official release · Aligned with the frozen SSRN v3 master · [SSRN preprint](https://ssrn.com/abstract=7780079)

[![Release v1.0.0](https://img.shields.io/badge/release-v2.0.0-244a73)](CHANGELOG.md)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-376f9f)](documentation/REPRODUCE.md)
[![Data Availability](https://img.shields.io/badge/data-availability-347a67)](DATA_AVAILABILITY.md)
[![Code: MIT](https://img.shields.io/badge/code-MIT-526270)](LICENSES/MIT.txt)
[![Materials: CC BY 4.0](https://img.shields.io/badge/materials-CC_BY_4.0-526270)](LICENSES/CC-BY-4.0.txt)

**Junwon Lee**  
Independent Researcher, Dankook University, Republic of Korea  
[ORCID](https://orcid.org/0009-0008-7951-646X) · [Author email](mailto:herrang0311@dankook.ac.kr)

## Overview

To what extent does the cost benchmark for newly graded Pokémon cards remain economically relevant in the resale market for already graded cards? This study combines historical US Professional Sports Authenticator (PSA) fees with price indicators for ungraded, PSA 9 and PSA 10 cards. The benchmark is the contemporaneous ungraded (Raw) price indicator plus the official fee for the relevant service. The study compares the share of PSA 9 and PSA 10 card-months in which the graded price indicator reaches that benchmark and describes 28-day price paths after declines toward it.

Fee coverage differed substantially by grade, and the subsequent price paths varied across approach events. The comparative event design had insufficient support to estimate whether the official benchmark adds information about downside risk beyond that in similar price declines.

## Dataset at a glance

| Item | Count and unit | Availability |
| --- | ---: | --- |
| Pokémon card variants | 200 variants | Public identifiers |
| English-language sample | 100 variants | Public identifiers |
| Japanese-language sample | 100 variants | Public identifiers |
| Corresponding general-card pairs | 85 pairs in the full sample | Public identifiers |
| Promotional sample | 30 variants | Public identifiers |
| Archived PokeDATA price indicators | 1,133,054 price observations | Restricted source records |
| Archived PokeDATA population updates | 199,715 grade-level update records | Restricted source records |
| Historical PSA grading fees | 567 coded fee records | Public |
| Strict primary statistical tests | 144 tests | Public results |
| Cost-benchmark approach events | 276 decline events | Public derived results |

Price observations are vendor-displayed indicators. Population updates record grade-level cumulative states. The public sample is purposive and describes the selected card variants. [Card sample](data_public/sample/card_manifest_public_identifiers.csv) · [Official fee history](data_public/historical_psa_fees/) · [Archive count definitions](documentation/ARCHIVE_COUNTS.md)

## Key findings

| Result | Estimate | Sample |
| --- | ---: | --- |
| PSA 9 below the fee benchmark | 82.29% | 1,631 of 1,982 card-months |
| PSA 10 below the fee benchmark | 5.15% | 102 of 1,982 card-months |
| Fee non-coverage gap, PSA 9 minus PSA 10 | 77.14 percentage points | Same 170 cards and 1,982 card-months, Strict Value Bulk |
| Median conditional break-even PSA 10 probability | 22.93% | 1,551 eligible card-months under a two-grade scenario |
| Median additional 28-day drawdown, PSA 9 | 10.36% | 86 approach events |
| Median additional 28-day drawdown, PSA 10 | 4.33% | 190 approach events |
| Matched English–Japanese comparison | 68 pairs and 819 pair-months | Same month and published fee |

The break-even probability is a threshold implied by the observed grade prices and fee. Actual grading outcomes are outside that calculation. One of the 144 Strict primary tests survived Holm adjustment. In that result, greater fee coverage was associated with higher subsequent returns, opposite the hypothesized recovery near the benchmark. The primary tests offer no consistent evidence of downside support. The matched language-version results are exploratory, with both reported block-bootstrap intervals for the difference in fee non-coverage gaps spanning zero. [Primary tests](results/primary/primary_regression_results.csv) · [Break-even results](results/breakeven/) · [Table S26](results/heterogeneity/c_final/manuscript_table.csv)

## Follow-up results in the SSRN v3 master

The E1–E4 calculations and selling-cost amendment were frozen before their respective executions as exploratory follow-ups. The 1,930 bound-eligible card-months span 169 variants. The conditional lower bound covers the fee benchmark in 87.15% of those observations before selling costs and 74.30% under a hypothetical 15% deduction from graded-sale proceeds. On the same 1,399 E4 card-months, cumulative and recent 90-day grade shares give 89.64% and 81.34% lower-bound coverage without a deduction, and 76.48% and 62.97% after a 15% deduction. With variants flagged for uncertain population linkage omitted, the no-deduction lower-bound rate is 87.04%.

The calculations use observed historical grade shares and a stated range for lower grade values. They describe conditional coverage and do not estimate individual grading probabilities, realized returns or a causal price floor. The fee-only comparison holds other inputs fixed and pools no independent policy experiments.

[Tables, figures and manuscript number map](manuscript_exhibits/) · [E results](results/follow_up_E/) · [Selling-cost results](results/cost_sensitivity/) · [E reproduction](documentation/E_REPRODUCE.md)

## Research figures

![Figure 1. Fee coverage in the same 1,982 card-months. PSA 9 was below the benchmark in 82.29% of observations and PSA 10 in 5.15%.](figures/figure_1_fee_coverage.png)

*Figure 1. Fee coverage by grade in the Strict Value Bulk common sample of 170 cards and 1,982 card-months. The benchmark is the Raw price indicator plus the applicable official grading fee.* [Figure input table](results/heterogeneity/c_final/manuscript_table.csv)

![Figure 2. Shares of approach events in three bins of maximum additional 28-day drawdown, by grade, with event counts.](figures/figure_2_drawdown_bins.png)

*Figure 2. Additional declines in displayed prices after 276 benchmark-approach events. The bars describe the observed events by grade.* [Figure input table](results/approach_events/event_heterogeneity/drawdown_distribution.csv)

![Matched English–Japanese fee non-coverage contrasts with 95% pair-block percentile intervals.](figures/paired_grade_coverage_contrasts.png)

*Supplementary figure. Exploratory matched comparison. The paired estimates use the same month and fee for each English–Japanese comparison.* [Estimates and intervals](results/heterogeneity/c_final/paired_coverage.csv) · [C analysis in English](documentation/C_FOLLOWUP_GUIDE.md)

## Repository structure

~~~text
data_public/
  sample/                 Public card identifiers and pair keys
  historical_psa_fees/    Coded fee records and source evidence
  derived_data/           Coverage, break-even and approach-event records
code/                     Collection, preprocessing, models and validation
results/                  Primary, robustness, external POP and follow-up results
protocols/                Historical analysis rules and sealed C files
figures/                  Research figures
environments/             Stage-specific dependency records
examples/                 Invented inputs and a classifier smoke test
validation/               File inventory, SHA-256 and verification code
documentation/            Reproduction guide, source mapping and release setup
~~~

[Data dictionary](DATA_DICTIONARY.md) · [Analysis code](code/) · [Results](results/) · [Protocols](protocols/) · [Execution guide](documentation/REPRODUCE.md) · [Repository settings](documentation/REPOSITORY_RELEASE.md)

## Data availability

The release contains the research code, protocols, the coded PSA fee history and research-derived data and results. The historical PokeDATA price and POP observations, the CollectHolo source data and joins retaining provider values are outside the release. Full reproduction requires access to the contemporaneous archived sources and their original observation rules. [Data availability](DATA_AVAILABILITY.md) · [Provenance](documentation/source_provenance.csv)

## Reproduction

From the repository root, use Python 3.12. The first command checks saved findings, Python syntax, links, shard integrity and SHA-256. The second checks the preserved classifier with invented inputs. The last exports saved Table S26 and drawdown-bin inputs to a new directory.

~~~sh
python3 -B validation/check_release.py
python3 -B validation/check_e_public.py
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -B examples/smoke_test.py
python -B examples/smoke_test_e.py
python -B code/tables_figures/export_public_tables.py --out local_output/public_tables
python -B code/tables_figures/export_e_exhibits.py --out local_output/e_exhibits
~~~

These checks run on public files and do not use provider data. The [execution guide](documentation/REPRODUCE.md) documents the input conditions and sequence for analyses that require the archived sources.

## Citation

Version 2.0.0 accompanies the frozen SSRN v3 master manuscript, which has not yet been posted to SSRN. The SSRN link below leads to the existing preprint.

The SSRN preprint was first submitted on December 3, 2026 and approved on December 15, 2026. This research received no external funding. [Read the preprint](https://ssrn.com/abstract=7780079)

Lee, J. *Replication Materials for Gotta Grade ’Em All? Grading Costs and Resale Prices in the Pokémon Card Market* (Version 2.0.0) [Replication package]. [Zenodo version DOI](https://doi.org/10.5281/zenodo.25336777) · [CITATION.cff](CITATION.cff)

## License and acknowledgments

Research-owned code is available under MIT. Research materials for which Junwon Lee holds the rights are available under CC BY 4.0. Provider material and other third-party rights remain subject to their own terms. The SSRN manuscript is separately published with all rights reserved. [SSRN preprint](https://ssrn.com/abstract=7780079) [License scope](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)

Junwon Lee thanks PokeDATA for permitting data collection for research and Daniel Fliessbach of CollectHolo for providing the population history for the external comparison.

## AI use disclosure

OpenAI GPT-6.1 Sol, GPT-6.2 Sol, and Codex assisted with data extraction and preprocessing, analytical code development and review, statistical analysis and verification, and language editing of the Korean manuscript. The author takes responsibility for the research and the manuscript.
