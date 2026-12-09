# Regime-Conditional Volatility Risk Premium Harvesting

**December4 course-mastery audit:** research/implementation audit updated and independently checked. The presentation directory still contains the unchanged December3draft. No slides have been rebuilt. Start with `research/COURSE_MASTERY_AUDIT.md`, the40concept matrix and `research/COURSE_CONCEPT_INDEX.md`.
FIN 7053 final project · Lakesh Khanal · presentation December 8, 2026.

**Conclusion: do not deploy real capital under the tested specifications.** A plausible compensation for bearing crash risk did not establish a reliable timing edge in our SVXY implementation. Profitability is not assumed from economic theory or API feasibility.

## Economic hypothesis and instrument
Portfolio hedgers may pay for protection against losses in bad states. Limited risk-bearing capacity can sustain compensation for selling volatility exposure. We investigate whether options-implied versus forecast variance, futures term structure and stress information improve timing of that exposure. SVXY targets −0.5 times a short-term VIX futures index's **daily** return before fees. It is not inverse spot VIX or a direct variance swap. Daily compounding, futures repricing, fees and tail risk matter. Primary performance starts March 1, 2018 after the objective change. February 2018 is a separate old-product stress illustration.

## Frozen research
Reference portfolio $100,000. The selected `hist_vrp` uses 21-session sample variance of SPY log total returns, multiplied by actual upcoming exchange sessions within 30 calendar days and by 365/30. Estimated VRP = (VIX/100)² − forecast annual variance. Positive means target20% SVXY, otherwise0%, with the remainder in cash. No curve or stress filter applies to the selected rule. The 13-rule registry also evaluates EWMA(λ=.94), rolling monthly GARCH(1,1), curve/stress filters and capped dynamic sizing. See the unchanged research_lock.json and results/selection_lock.json.

Initialization: 2016–February2018. Development: March2018–2022. Validation: 2023–2024. Final test: January2025–November24,2026. Selection used eligibility and validation net Sharpe, favoring simplicity within0.10 of the best. This was a retrospective chronological holdout: prior technical audits inspected raw coverage. No new winner, signal, sample or selection criterion was chosen for submission.

Signals use completed close/settlement information and trade next open. Raw-price cash/share accounting handles splits, overnight PnL before rebalance and costs. Cash accrues a lagged FRED DGS3MO ACT/365 proxy, not a promised broker interest rate. One-way cost5bps plus illustrative square-root impact uses development SIP quotes. A preserved methodology clarification explains equal-date quote weighting and symmetric validation-risk matching. Controls are never levered up; matching may therefore be imperfect.

## Main findings
| Final test, identical dates and conventions | Selected hist_vrp | Static20% SVXY | Cash proxy |
|---|---:|---:|---:|
| Net CAGR | 3.58% | 4.57% | 4.15% |
| Annual volatility | 6.89% | 7.33% | 0.16% |
| Excess Sharpe | −0.044 | 0.092 | n/a |
| Maximum drawdown | 5.66% | 7.30% | 0.00% |

Selected annualized arithmetic excess mean −0.30%, bootstrap95% interval [−8.27%, +6.73%]. No discoveries in original familiesA/B after BY5%, BH or Bonferroni. Nonlinear familyC intercepts depend on a nontraded downside payoff regressor and do not establish investable alpha. Supplementary CAPM and FF5+momentum on actual portfolios do not show significant positive alpha. CAPM ends Nov24, FF ends Sep30,2026, with different RF conventions.

Supplementary diagnostics are retrospective, not independently confirmed tests. VIX exceeded subsequent realized SPY volatility on84.25% of2,718 observations, average3.81 volatility points. A volatility gap differs from an annualized variance gap. SPX option-implied variance and daily SPY realized variance are imperfect proxies. All13 full-period timing contributions relative to ex-post average-target-weight static sleeves were negative, without corrected significance. Those matches are attribution controls known only after the sample. Mean-variance and bootstrap diagnostics illustrate estimation uncertainty and did not set strategy weights. The original unconstrained minimum-variance risky mix allows short SVXY; the constrained risky mix is shown separately. Cash needs an additional constraint for a nontrivial minimum-variance allocation.

## Installation
Use a new Anaconda environment with Python3.13, then:
```bash
python -m pip install -r requirements.txt
python src/verify_saved.py
python -m unittest discover -s tests -v
```
Versions match the verified Anaconda environment for core numerical packages. Fresh Jupyter kernels executed all8 notebooks with private authorized inputs. The preparation did not independently reinstall every dependency in a fully isolated environment. OS-specific kernel-shutdown process-enumeration warnings occurred after successful cells; no notebook cell errors remained.

## Reproduction
There are distinct levels: public saved-result checks, private numerical replay from frozen inputs, and source reconstruction requiring permissions. The public repository intentionally excludes licensed SIP data and dense price-containing ledgers. See [data/README.md](data/README.md). With the original authorized archive:
```bash
export FIN7053_ORIGINAL_ARCHIVE=/path/to/FIN7053_Complete_Volatility_Research_Project.zip
python src/stage_authorized_data.py
python src/reproduce.py
python src/execute_notebooks.py
```
Install the Ken French original daily factor files in data/external before notebook07. Use the original factor snapshot through2026-09-30. A successful `reproduce.py` verifies18 cash/SVXY ledgers, original family adjustments and selected HAC test without network access. It does not rebuild all source forecasts or reacquire market data. Source reconstruction and full pipeline modules require the documented snapshots, issuer dividend evidence and data licenses; vendor revisions can prevent bit-identical new downloads.

Notebook order: 00 environment/design; 01 data/contracts; 02 forecasts; 03 backtest/selection verification; 04 inference; 05 robustness/stress/capacity; 06 preserved historical preview/final audit; 07 retrospective supplementary analyses. Original seven code cells are retained. Source and figure paths are relative to repository root. Keep code, research lock, aggregate results and documentation together. Do not rerun selection to improve the reported outcome.

## December 7 signal demonstration

Completed December 7 inputs produced a negative expected VRP of −0.0170324307: forecast volatility 26.6712% versus VIX 23.26. The unchanged selected rule targets **0% SVXY for December 8**. The successful retrieval was executed by the user locally; no order was submitted. See [calculations and reproduction instructions](research/SIGNAL_2026-12-07.md) and [aggregate evidence](results/signal_2026-12-07.json). This is separate from the frozen historical test.

## Prospective paper demonstration
```bash
python -m paper_trading.trader
```
Set APCA_API_KEY_ID and APCA_API_SECRET_KEY privately. `.env.example` contains no values and is not automatically loaded. Only the exact paper endpoint is accepted. The adapter uses separate latest-session data, never appends to historical research, and defaults to read-only preview. See [paper_trading/README.md](paper_trading/README.md) for signal, safeguards, explicit authorization, opening-auction rounding/limit differences and recovery. Do not enable submission without Lakesh's authorization. No orders or unattended execution occurred during preparation. Account IDs, private positions and credentials are absent from deliverables. Existing unrelated positions/orders are not modified.

Live read-only evidence: December3 authentication passed, completed December2 SIP SPY/SVXY and Cboe VIX passed, target0%. Synthetic tests verify the transport and safety paths. Actual paper order acceptance and fills remain untested, and the historical fractional opening fills are not exactly reproducible with current auction order constraints. No real-money endpoint exists. A few paper days cannot establish significance.

## Organization and provenance
- `research/`: unchanged design, selection checkpoints, source hashes, reconciliation, original source references and supplementary plan.
- `src/`: original analytical engine plus documented portability and verification adapters.
- `notebooks/`: original seven and supplementary07, with executed outputs cleared for public distribution.
- `results/`: aggregated frozen findings, replay evidence and sanitized paper evidence.
- `paper_trading/`: separate prospective implementation.
- `presentation/`: final deck, editable content, notes, study guide and claim sources.
- `tests/`: synthetic research and paper safeguards.
- `data/`: reconstruction instructions only.

Original and STR035 archives remain separate and unchanged. Reconciliation found277 identical shared files, including engine, forecasts, lock and results. STR035 changed README, requirements, .gitignore, audit log and the common-module environment path only. Submission portability changes affect paths/credentials and notebook execution, not engine/forecast logic. Supplementary corrections and data omissions are documented. This package includes one VRP project. Other overlapping research is not independent confirmation.

## Limits, references and AI assistance
Tail jumps, equity beta, imperfect volatility proxies, historical selection, noisy parameters, data revisions, subscription restrictions, assumed impact and paper-fill differences limit conclusions. No large-capacity or production-readiness claim. No fitted VWAP/POV execution algorithm, pairs model or CVXPY allocation is claimed. See research/course_concept_inventory.csv for the five-lecture mapping and presentation appendixA9.

Academic references and URLs: [research/references.csv](research/references.csv). Core sources: Bollerslev, Tauchen & Zhou(2009); Van Tassel, NYFed Staff Report867 revised2022; Patton(2011); Benjamini & Yekutieli(2001); Cboe VIX/VX and ProShares SVXY documentation. Daily factor data: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html . Operational sources accessed December3,2026: https://docs.alpaca.markets/us/reference/postorder and https://docs.alpaca.markets/us/v1.1/docs/fractional-trading .

AI assisted original research code, supplementary analysis, reconciliation, tests and presentation preparation. The presenter must understand and defend every result. No claim is made that the student has already completed an independent review of this final package. Local Git commits document actual preparation, not a backdated research history. Public publication awaits the user's authorization.


## December4 course-mastery reproduction
The original research lock, engine, forecast source, selection and historical results remain unchanged. New outputs live in `results/course_mastery/`. The original notebook cells remain, with clearly labeled supplements appended to06/07. The selected strategy remains hist_vrp and no new strategy is selected.

With authorized frozen inputs staged in the repository, run:
```bash
python src/course_audit.py
python src/walk_forward.py
python src/verify_forecasts.py
python src/execution_diagnostics.py
python -m unittest discover -s tests -v
```
If inputs are held separately, set `FIN7053_AUDIT_INPUT_ROOT=/path/to/authorized_project`. The input root contains data/clean/features.csv, raw market/curve/calendar files, original ledgers, and the original French factor snapshot in data/external. `course_audit.py` compares the original aggregate results in this package, not an alternate selection.

`execution_diagnostics.py` uses the original21 development quote snapshots in `data/raw/cost_quotes/` and optional matching1minute SIP bars in `data/raw/execution_bars/`. `--fetch` explicitly permits GET-only bar acquisition using private environment credentials. It never submits orders. Archived raw quotes and new minute bars are not redistributed. Without interval bars, IS can still be computed from available quotes but VS is unavailable. Missing quote-child coverage yields a partial replay, not invented fills. Public aggregate results permit reviewing the diagnostics without vendor-data access.

For full acquisition/reconstruction and license limitations see data/README.md. New notebook outputs are cleared in the public package to avoid redistributing prices. See `results/course_mastery/notebook_reexecution.json` for execution evidence. The course diagnostic WFE is repeated fixed-policy evaluation; it does not claim an optimize-then-test WFO or a new holdout. All data end before2025for these windows. The actual statistical deployment decision is unchanged.

STR035 is the only Claude supplement in scope. It is analytical support for the original VRP project, not a separate selected strategy. No other strategy was added. No public GitHub action or paper order has been authorized or performed.
