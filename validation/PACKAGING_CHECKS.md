# Release verification

Run `python3 -B validation/check_release.py` from this directory's repository root. Python 3.12 is sufficient for the standard-library checks. They verify file membership, sizes, SHA-256, local Markdown links, Python syntax, selected study figures and counts, the C analysis seal, and CSV shard integrity.

The release check ignores Git metadata, Python caches, and the documented local environment or output directories. Other unexpected files cause an error. Git attributes preserve the archived bytes, including CSV line endings and UTF-8 BOMs. Keep private inputs outside the checkout when running public validation.

The synthetic break-even check and public Table S26 and drawdown-bin exports are documented in the [reproduction guide](../documentation/REPRODUCE.md). They do not retrieve or use restricted provider inputs. See the [GitHub workflow](../.github/workflows/validate.yml) for the automated public checks.

## Version 2.0.0

Use the root release manifest and SHA256SUMS.txt for current validation. The two legacy integrity ledgers in this directory retain their v1.0.0 contents as historical records. The public E checker validates statement-level anchors, frozen rules, saved scenario records and variant, month and observation counts. The E exhibit command renders plots from archived summaries when supplied the plot dependencies and fonts.
