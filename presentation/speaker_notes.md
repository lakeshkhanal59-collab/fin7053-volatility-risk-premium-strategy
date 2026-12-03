## 1. Regime-Conditional Volatility Risk Premium Harvesting

Our project investigates whether compensation for bearing volatility risk can support a systematic SVXY strategy. We tested whether deciding when to hold that exposure improved on a simple static allocation. I will explain the economic hypothesis, the test design, and why the evidence led us to reject real-capital deployment.

Source: Original research_lock.json and final_conclusion.json

## 2. Why sellers might receive compensation

The rationale comes before the backtest. Investors with equity exposure may value protection especially in crashes. A seller accepts losses precisely when the rest of the portfolio may also be losing. That bad-state exposure can command compensation. It is an economic risk premium rather than risk-free arbitrage. Funding constraints and sudden jumps make unlimited selling unrealistic. Our additional hypothesis was that the attractiveness of bearing that risk varies through time. Whether our chosen forecasts and ETF can monetize that variation is a separate empirical question.

Source: Economic interpretation. Bollerslev, Tauchen & Zhou (2009), R2; Van Tassel (2022), R4. Institutional examples motivate the hypothesis, not measured demand in our sample.

## 3. Implied volatility usually exceeded what followed

The chart shows annual averages of VIX and volatility realized over the subsequent thirty calendar days. Across daily observations, VIX exceeded that realized measure on about eighty-four percent of days, by an average three point eight volatility points. That difference is not a variance premium. The variance comparison squares VIX in decimal units and subtracts subsequent annualized squared returns. It is a proxy: VIX uses SPX options, while our realized measure uses daily SPY returns and misses intraday variation. Overlapping windows also require dependence-aware uncertainty. This evidence motivates the hypothesis without establishing a tradable return.

Source: results/supplementary/theoretical_vrp.csv; features.csv private; Cboe VIX FAQ (R13). Chart annual means, daily gap statistics.

## 4. SVXY trades VIX futures exposure

SVXY does not directly sell SPX options or variance swaps. It targets minus one-half of a daily VIX futures index return. The index rolls exposure between near monthly contracts. Contango means the second contract is above the first, and a stable curve can favor the short side through convergence. But contango is not guaranteed profit, and a volatility shock can dominate carry. Daily compounding also makes a long holding-period return different from minus one-half of the index cumulative return. We begin the main backtest after the old minus-one-times objective ended.

Source: ProShares SVXY objective R1; SEC 2018 announcement; Cboe VX specifications R9. Primary backtest starts March 1, 2018.

## 5. Forecasting the variance gap

We compared a simple historical sample variance, an exponentially weighted forecast, and GARCH. All forecasts use information available through the signal day. The historical forecast multiplies daily sample variance by the actual upcoming exchange sessions in thirty calendar days and then by three hundred sixty-five over thirty. EWMA uses lambda point nine four. GARCH refits monthly on a rolling sample and has a logged fallback if fitting fails. Better variance prediction does not guarantee better ETF timing because the ETF payoff also depends on futures repricing and execution.

Source: Original src/forecast.py, research_lock.json; results/forecast_comparison.csv. EWMA/GARCH are extensions beyond the five lecture PDFs.

## 6. Selected rule: hist_vrp

The selected strategy uses only the historical-variance gap. Positive means a twenty-percent SVXY target, otherwise cash. It does not add a curve or stress filter. For example, VIX at twenty corresponds to point zero four variance. A forecast volatility of fifteen percent corresponds to point zero two two five. Their positive difference turns the signal on. The target is twenty thousand dollars in SVXY for the reference portfolio, before costs. The next opening price determines the historical share adjustment. The cap limits concentration but cannot prevent an overnight loss. Other registered specifications test filters or dynamic sizing separately.

Source: Original src/engine.py signals(), research_lock.json; numerical example is illustrative, not an observed trading signal.

## 7. Research design and statistical validation

We developed rules on the earliest period and selected on twenty twenty-three and twenty-four. Eligibility required positive excess return, drawdown no greater than fifteen percent, and enough invested days. Among eligible models we favored simplicity within point one Sharpe of the best. We then retained that selection in the final period. Thirteen tests per family require multiple-testing correction. HAC errors and block bootstrap address dependence, while BY is our conservative primary correction. The holdout is historical and retrospective because raw coverage had already been inspected. Monthly model refits are sequential, but we did not conduct a rolling search for a new winning strategy.

Source: Original research_lock.json, results/selection_lock.json, methodology_amendment_01.json. Cost clarification preserved. Original 2016–Feb 2018 initialization excluded from primary performance.

## 8. The selected rule lagged cash in the final test

These are final-test results only, on consistent dates and assumptions. The selected strategy earned three point five eight percent annualized, versus four point one five for the cash proxy and four point five seven for static twenty-percent SVXY. Its drawdown was lower than the static sleeve, but its excess Sharpe was slightly negative. CAGR compounds wealth. The annualized arithmetic excess mean is a different statistic and was negative point three percent. The historical cash return is a lagged Treasury-rate proxy, not an interest rate promised by an Alpaca paper account.

Source: results/supplementary/static_selected_cash_same_inputs.csv; original results/performance.csv. Cash Sharpe is n/a when excess returns are identically zero.

## 9. Timing did not show reliable incremental value

To distinguish timing from exposure, the supplementary comparison uses each strategy’s own average target weight as a constant sleeve. All thirteen full-period differences were negative. For the selected rule the difference was about minus point nine one percentage point annually, with a HAC t statistic near minus one point one. These average weights are known only afterward, so this is a retrospective attribution rather than an investable holdout benchmark. Negative point estimates do not prove every timing rule is harmful. The original confirmatory tests also found no reliable excess-return or incremental discoveries after correction.

Source: results/supplementary/static_vs_timing.csv full rows; results/confirmatory_tests.csv A/B. Ex-post target exposure differs slightly from realized ending exposure.

## 10. Equity exposure and crash losses remain

SVXY has substantial equity-market exposure. The selected portfolio’s CAPM beta is about point two six, and neither its CAPM nor its six-factor intercept provides significant positive alpha. CAPM and Fama-French use different available end dates, so compare within each model. The selected rule also lost in COVID and the later volatility shocks. Its overnight holdings remained exposed on the worst days. A significant intercept in the original nonlinear downside regression depends on a nontraded payoff proxy. It does not overturn the negative deployment conclusion or prove that the theoretical premium was captured.

Source: results/supplementary/factor_attribution.csv; results/historical_stress.csv. CAPM SPY/lagged Treasury RF; FF uses French market/RF. Alphas annualized arithmetic intercepts, not CAGR.

## 11. Execution and paper implementation

The cost model uses development opening quotes and a five-basis-point floor plus a stylized impact term. It is not a fitted execution simulator or proof of scalable capacity. For implementation we authenticated the paper endpoint and retrieved completed December second inputs without submitting any order. The selected signal targeted cash. The adapter checks ownership, resources, session dates and duplicate IDs, and can reconcile fills after interruption. Mock tests exercised submission and recovery. Actual broker order acceptance and fills remain untested. Whole-share limit-on-open buys differ from the research’s fractional opening fills and may underinvest or fail to fill.

Source: results/cost_calibration.json, capacity.csv, paper_implementation_evidence.json; paper_trading/trader.py and tests/test_paper.py. Alpaca order API and fractional trading docs accessed Dec 3, 2026.

## 12. Conclusion: no supported timing edge

Our economic rationale was credible: sellers may receive compensation for absorbing crash risk. But that does not mean any particular ETF or timing algorithm will capture it reliably. Our selected rule lagged cash in the final test, and the tests did not establish incremental value over simpler exposure. We can demonstrate a guarded paper implementation, but a few days of paper trading could not establish profitability. The warranted conclusion is to reject real-capital deployment under these specifications. The contribution is the disciplined connection from hypothesis to instrument, test and decision.

Source: Original results/final_conclusion.json; supplementary verification and live read-only evidence. No changes to original deployment gate.

## 13. A1 · Complete specification registry

All thirteen active rules remain in the original registry. The selected hist_vrp has no curve or stress filter. Dynamic variants use four-percent portfolio volatility targeting capped at twenty percent. Benchmarks do not participate as active candidates in selection.

Source: results/strategy_definitions.csv; src/engine.py signals(); research_lock.json

## 14. A2 · Forecast accuracy and trading performance

Targets crossing sample boundaries were purged. QLIKE here uses an additive-constant convention and may be negative. Lower loss is better within this convention. GARCH has better test forecast loss but was not the validation-selected trading strategy.

Source: results/forecast_comparison.csv, garch_fit_log.csv; src/forecast.py

## 15. A3 · Results by period

Do not combine full-sample risk metrics with holdout performance without labels. The original full sample starts March2018. Cash proxy has no mark-to-market Treasury-price risk in this simple historical treatment.

Source: results/supplementary/static_selected_cash_same_inputs.csv

## 16. A4 · Multiple testing and uncertainty

Bonferroni controls family-wise error; BH controls false discovery rate under its dependence assumptions; BY adds a harmonic factor for arbitrary dependence. Corrections do not repair poor data or guarantee economically meaningful returns. Bootstrap conditions on the selected rule and does not capture all selection uncertainty.

Source: results/confirmatory_tests.csv; results/final_conclusion.json. Bootstrap: 1,000 circular blocks, 22 sessions, seed7053.

## 17. A5 · Mean-variance diagnostics

The supplementary script originally labeled the minimum-variance weights without making the unconstrained short explicit. We preserve that result and add the constrained risky solution. These are risky-asset mixes, not an optimized SPY/SVXY/cash allocation. If cash has zero excess variance and no required return, pure cash minimizes variance.

Source: results/supplementary/mean_variance_dev.json; research/supplementary_verification.json. Original STR035 unconstrained weights relabeled correctly.

## 18. A6 · Costs, delay and capacity

A delay or cost sensitivity is not a new opportunity to select a winning parameter. Capacity is an operational screen based on lagged volume and an assumed impact function. VWAP, TWAP and participation algorithms were discussed in class, but none was fitted or executed in this backtest.

Source: results/cost_delay_sensitivity.csv; capacity.csv; research_lock.json. Exact scenarios retained in source results.

## 19. A7 · Exposure during market shocks

Exposure means the position carried into the session, not a claim that the filter held that weight all day. These observations show exposure at specific shocks, not a causal explanation of all strategy underperformance. The mean return after backwardation is retrospective and mixes exceptional recovery episodes.

Source: results/supplementary/crash_exposure.csv; original private ledgers and features. Event windows: Feb19–Apr30 2020, Aug1–15 2024, Apr1–30 2025.

## 20. A8 · February 2018 stress illustration

These February2018 rule simulations are supplementary historical illustrations using the old fund. Do not concatenate them into the primary current-objective backtest or advertise a precise hypothetical current-fund loss from individual futures changes. The objective changed after the February27 close.

Source: results/supplementary/feb2018_rules.csv; ProShares R1, SEC announcement https://www.sec.gov/Archives/edgar/data/1415311/000119312518059052/d503117dex991.htm

## 21. A9 · Course mastery and reproducibility

GARCH, QLIKE, HAC and block bootstrap extend the supplied lectures. Pairs trading, cointegration and CVXPY are not claimed as implemented. Source reconstruction requires data permissions and may differ after vendor revisions. Public saved-statistic checks are distinct from private numerical replay.

Source: research/course_concept_inventory.csv, original five lecture PDFs and project brief; research/reconciliation.json.

## 22. A10 · References and AI assistance

Full bibliographic details and links are in research/references.csv and README. The original archive, lock and results remain preserved. This submission excludes the separate volatility-managed-SPY project. We make no claim that overlapping earlier studies independently confirm these results. AI assistance does not replace the student’s responsibility to understand and verify the work.

Source: research/references.csv; supplemental primary-source URLs in README. No unrelated strategy included.