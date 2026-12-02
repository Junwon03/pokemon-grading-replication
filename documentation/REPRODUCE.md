# Reproduction guide

Run the public checks from either the extracted package or a Git checkout. They do not contact a data provider.

~~~sh
python3 -B validation/check_release.py
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r environments/c_requirements.txt
python3 -B examples/smoke_test.py
python3 -B code/tables_figures/export_public_tables.py --out local_output/public_tables
~~~

The smoke test imports only the historical break-even module's function definitions, uses four invented cases and meets the legacy reversal-count assertion with repeated synthetic rows. The public export uses saved aggregate results. Set a new output path or clear your own generated export directory before repeating the export. For actual results, each stage requires its own data and original analysis context. Keep private inputs outside the public checkout. [Validation scope](../validation/PACKAGING_CHECKS.md)

## Stage map

| Stage | Preserved code | Inputs / outputs |
|---|---|---|
| Collection | [data_collection](../code/data_collection/) | Authorized PokeDATA access with the supported browser context. Existing saved provider responses for offline conversion. The public package has no authenticated session or live collection launcher. |
| Provider preprocessing | [data_collection](../code/data_collection/) and [baseline](../code/baseline/) | Original card manifests, raw responses, then normalized and validated price/POP files. The model basis uses the restricted prep outputs. |
| Official fees | [fee_reconstruction](../code/fee_reconstruction/) | Official snapshots, coded regime/eligibility boundaries, evidence ledger and sourced fee panel. The release includes fee CSVs and source links, with archived source document bodies retained separately. |
| Baseline and robustness | [baseline](../code/baseline/) and [robustness](../code/robustness/) | Normalized data, original POP support and panel choices. Stage-specific environment files are supplied. |
| Monthly cost and q* | [cost_coverage](../code/cost_coverage/) and [breakeven](../code/breakeven/) | Historical fee regime, authorized price and POP panel, raw and graded prices on the common cohort, and overlap reference. Inspect the legacy prepare → models → descriptive/verification order. Use a disposable path for output. |
| External POP | [external_validation](../code/external_validation/) | Original matched provider inputs and identity links. Published outputs include summary and model support records. |
| Approach, matching, feasibility | [approach_events](../code/approach_events/), [matching](../code/matching/) and [extension_feasibility](../code/extension_feasibility/) | All require the frozen event keys or inputs for rebuilding them. NO-GO cases record support or identification decisions without an estimated policy effect. |
| C | [heterogeneity](../code/heterogeneity/) | Original q* builder, coverage panel, fee panel, report prerequisites and the 17 frozen input roles. Seed 20261201, 2,000 block resamples and 13 month omissions. [English C guide](C_FOLLOWUP_GUIDE.md) |
| Paper tables and figures | [tables_figures](../code/tables_figures/) | Original figure routine and document integration scripts are separate from the public aggregate export. Word assembly also used earlier Word files, fonts and a local renderer. |

## English README figures

The three [README figures](../figures/) use saved results on fee coverage, drawdown bins, and the matched English–Japanese comparison. The figure script uses aggregate tables and performs no statistical estimation. The study archive retains the original Korean graphics.

~~~sh
python -m pip install matplotlib==3.10.8
python -B code/tables_figures/render_readme_figures.py --out local_output/english_figures
~~~

See the [figure script](../code/tables_figures/render_readme_figures.py) for the three input table paths. The public table export retains the legacy drawdown input filename `figure1_bins.csv` for compatibility. The README now displays that plot as Figure 2.

## Path templates for authorized inputs

Legacy source files retain their processing algorithms. Historical personal roots are represented using explicit path tokens. See [code changes](code_changes.csv) for copies whose byte hashes differ. Materialize a **new** code tree by supplying a JSON mapping from symbolic roots to authorized absolute locations. The helper rejects remaining tokens and leaves inputs intact.

~~~sh
python3 code/configure_paths.py --map /path/to/paths.json --out /path/to/new/configured-code
~~~

The mapping keys are WORKSPACE, DESKTOP, MANUSCRIPT, RESEARCH, ARCHIVE, C_FINAL, RUNTIME, RESEARCH_HOME, CODEX_PROJECTS, and TEMP_ARTIFACT where present. They correspond to the study root, private working desktop root, manuscript root, research data root, old internal archive, private C package, bundled tool root, configurable home, former project collection and optional rendering context, respectively. Use --phase to configure a subtree only or --list-tokens to inspect it. Scripts still using Path.home() require the documented equivalent desktop layout or a controlled HOME. Stage code can write to its own legacy output paths; use a separate staging copy with the expected folder structure.

The C script uses the source hash as a reproducibility gate. Use the original controlled work tree and the byte-matching canonical protocol, or materialize the public code in a separate controlled layout and verify its hash identity. Do not override the original hash by claiming that modified inputs were the sealed ones. Release artifacts sanitized for distribution cannot serve as private original inputs. No end-to-end run from the restricted input set was performed as part of packaging.

### Staging the sealed C runner

~~~sh
python3 code/heterogeneity/stage_c.py --out /path/to/new/private-staging-area
~~~

This helper installs only the public code, canonical protocol and frozen lock. Supply the original private role inputs separately. The staged `code/analyze.py` accepts `--workspace` and `--desktop` to identify that private layout and `--out` for a fresh results directory. Preserve original bytes, including older research manuscripts where they are hash inputs. The release's role-only C input ledger preserves those fingerprints without personal locations.

### Large saved CSVs

Logical tables listed in [the shard index](csv_shards.csv) are split into ordered parts instead of storing an oversized file. Each part starts with the same header. To restore the logical CSV, append rows in listed order and keep the header once. This is a file transformation and changes no model or data selection. The shard index defines exact row totals and hashes.
