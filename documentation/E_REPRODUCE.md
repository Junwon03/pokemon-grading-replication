# Reproducing the E follow-up

## Public verification and exhibits

Use Python 3.12. The release checker verifies the public tree, including the original 144 Strict tests and C outputs. The E checker verifies the manuscript's saved results, derived scenario consistency, source fingerprints and both protocol seals. The two smoke tests use invented observations.

~~~sh
python -B validation/check_release.py
python -B validation/check_e_public.py
python -m pip install -r requirements.txt
python -B examples/smoke_test.py
python -B examples/smoke_test_e.py
python -B code/tables_figures/export_public_tables.py --out local_output/legacy_tables
python -B code/tables_figures/export_e_exhibits.py --out local_output/e_exhibits
~~~

The last command exports the manuscript's preserved table cells, selected figures and archived E plot inputs. Here Table S27–S31 and Figure S4 refer to SSRN v3. The optional `--render` flag redraws the E1 ECDF and Figure S4 from saved summary files with the original exhibit routines. To include Figure S4 in the redraw, specify `--regular-font` and `--bold-font` pointing to local Times New Roman files. Fonts, rendering libraries and graphics back ends can change image bytes. No fitting or historical model execution is performed by the public commands. Figures S2 and S3 from SSRN v3 contain historical provider price levels and are excluded from this package. The legacy public Table S26 exporter reproduces formatted inputs from saved output rather than re-fitting the paired analysis.

## Authorized archive workflow

The original E and selling-cost scripts are under [code](../code/). Use scratch directories and keep any private input and output outside the tracked tree. The path arguments replace the researcher's private machine paths. Historical output may contain the excluded columns, so keep it separate from this package.

1. Place `analyze.py` and `verify.py` from `code/follow_up_E/`, the Markdown protocol and `.sha256` seal from `protocols/follow_up_E/`, and `exhibits.py` in one scratch folder. See `prepare_inputs()` for the archived subpaths and `read()` calls for field schemas.
2. Obtain the archived PokeDATA monthly and observed-date price and population histories (including the 200 original population responses, reconstructed totals and exact anchors), archived Strict/Sensitivity fee panel and cost-coverage rows, the final variant manifest, the approved CollectHolo daily grade snapshots with the 182/173 crosswalks, PSA fee records and change history, and the earlier frozen break-even reference. Use the historical source vintages, not new market snapshots. Keep the baseline protocol and its seal with the baseline analysis. The analytical code also checks paths for the English v1.1 manuscript and SI, Master Dossier and the pinned v1.0.0 public ZIP.
3. From the scratch folder, run `python analyze.py --archive /path/to/authorized/archive --manuscript-dir /path/to/manuscript-parent --reference /path/to/BreakEven_Card_Month.csv --dossier /path/to/dossier.docx --public-zip /path/to/v1.0.0.zip`. The manuscript parent must contain `English_Manuscript_v1.0/` with the historical v1.1 Word files. Run `python exhibits.py` and then `python verify.py`. The verification script reads the private input ledger produced in that directory. Save the verified E output with its SHA256SUMS.txt before attempting the cost stage. Its format is one SHA-256 digest and relative filename per line, separated by two spaces. The original public record of E input and output fingerprints is under [validation](../validation/follow_up_E/).
4. Copy `analyze_sensitivity.py` and the amendment and seal from `protocols/cost_sensitivity/` to a clean second scratch folder. Run `python analyze_sensitivity.py --parent /path/to/verified/E/output --regular-font /path/to/regular.ttf --bold-font /path/to/bold.ttf`. This stage reads the original mixed E files, uses their original input and output ledgers to check integrity, and writes private results locally. Public projections are insufficient for this invocation.

The original code and protocols describe the frozen exploratory calculations. Verification of the public results requires no provider account. Exact upstream reproduction requires authorized access to the contemporaneous sources, original file identities and local validation records. The repository's research-use permissions do not transfer source access to downstream users.
