# STR035 analysis plan (committed before the STR035 analyses are run)

Date: 2026-12-03. Strategy: regime-conditional SVXY volatility-risk-premium harvesting (lakesh's uploaded v0 package).
No new trading specifications are added. The 13 registered timing rules, the 20% cap, 5 bps + impact costs, next-open
execution, lagged DGS3MO cash proxy and the locked v0 selection (hist_vrp) stay exactly as in `research_lock.json`.
All STR035 work is descriptive/diagnostic and is labelled **post-hoc** where the v0 holdout was already opened.

## Contamination disclosure
- The v0 final test (2025-01-01..2026-11-24) was opened by the v0 author on 2026-11-25 and by the reviewer on 2026-12-03.
- The reviewer already saw, before this plan: hist_vrp vs scaled passive and vs SVXY_20 HAC differences per period,
  cost/delay sensitivities, stress-window exposures, capacity, yearly slices. Nothing below is an independent test.
- STR016 (2016-03..2026-11, synthetic SVXY), STR016B (same) and STR022 (same) overlap this sample almost completely.
  They are cited as consistent evidence on the same history, never as independent confirmations.

## Analyses
1. **Theoretical VRP (no trading):** VIX^2 (risk-neutral 30-day variance) minus subsequent realized 30-calendar-day
   SPY variance (`realized_forward_var`), 2016-2026 and per v0 period. Report mean in variance and vol points, share of
   days positive, HAC t (lags 22). Overlapping labels; HAC is the only inference.
2. **From VRP to SVXY:** SVXY tracks -0.5x the daily return of a constant-maturity VIX-futures index, not VIX itself.
   (a) Share of days in contango (F2>F1), mean slope. (b) Regress daily SVXY return (post 2018-02-28 objective) on the
   daily log change of spot VIX; intercept = return when spot VIX is unchanged (roll/carry proxy), slope = VIX
   exposure. (c) Correlation of the theoretical VRP state with subsequent SVXY returns is already in v0
   `signal_predictive_tests.csv` (exploratory) and is reused, not re-specified.
3. **Static vs timing, identical inputs:** every series from the same `engine.backtest` with identical periods, 5 bps +
   impact, lag 1, same cash proxy. (a) Each of 13 rules minus SVXY_20 (fixed 20%). (b) Timing contribution = rule minus
   a constant-weight SVXY sleeve with the rule's own average target weight in that period (exposure-matched static;
   weight is ex post by construction, so this is an attribution, not a strategy). HAC mean difference per period
   (development, validation, test, full); BH, BY and Bonferroni across the 13 rules within each period.
4. **Factor attribution on the actual portfolios:** daily excess returns of (i) SVXY (100%, post-change),
   (ii) static 20% SVXY portfolio, (iii) selected hist_vrp portfolio. Models: CAPM on SPY excess;
   CAPM + downside (min(mkt,0)); Fama-French 5 + momentum (Ken French daily, available to 2026-09-30); FF5+UMD + daily
   change in VIX. HAC(22). Samples: full 2018-03-01..end of factor data, and per v0 period.
5. **February 2018 and tail risk:** SVXY returns 2018-02-01..02-28 under the old -1x objective; leverage change to -0.5x
   effective 2018-02-28 (ProShares). Scale the 5-6 Feb 2018 index shock to the current -0.5x design and a 20% sleeve.
   Read (not re-tune) the v0 gate states on 2018-02-02 and 2018-02-05 from features already computed sequentially.
   Exposure on the worst days of COVID-2020, Aug-2024, Apr-2025 for each registered rule.
6. **Course application (portfolio construction, estimation risk):** development period only (2018-03..2022): long-only
   mean-variance (tangency, no leverage) and minimum-variance weights for SPY/SVXY/cash, plus a 1,000-draw block
   bootstrap of the tangency SVXY weight. Illustration of estimation error; not used to choose or change any rule.
7. **Re-use without change:** costs, capacity, multiple testing families A/B/C, walk-forward (monthly GARCH refits,
   chronological splits, yearly slices) from v0, after re-running the v0 pipeline from clean data.

## Verdict language fixed in advance
- Do not claim the VRP exists or was captured because static SVXY beat cash.
- Conclude only whether the tested timing methods showed reliable incremental value over static exposure.
