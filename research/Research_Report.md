# Regime-Conditional Volatility Risk Premium Harvesting

FIN 7053 Algorithmic Trading final project. Lakesh Khanal. Research cutoff: November 24, 2026. All investment results below are hypothetical backtests on actual historical prices. No live or paper orders were submitted.

## Executive decision

**Do not allocate actual capital on the current evidence.** The validation-selected historical-volatility VRP rule earned 3.58% annualized net in the final chronological test, versus 4.15% for a Treasury-rate cash proxy. Its excess-return Sharpe was -0.044, with a 5.66% maximum drawdown. No active specification survived the 5% BH or BY tests for positive net excess returns or incremental improvement over the simpler curve-and-stress control. The research supports a disciplined rejection of the allocation thesis, not a claim that volatility premia never exist.

Validation selected a 21-session historical forecast over the competing active rules under the locked simplicity rule. Passive 20% SVXY was a benchmark, not eligible for active-model selection, and had a higher validation Sharpe. GARCH's stronger forecasting losses did not translate into a superior selected trading strategy. We do not switch to a better-looking final-test model after seeing outcomes.

The main practical contribution is a reproducible, audited pipeline that separates option variance-premium intuition from traded VIX futures exposure, includes real corporate actions and delayed execution, and produces an honest capital-allocation decision.

## 1. Investment thesis and market structure

Investors may pay for protection against adverse equity-market and volatility shocks. An estimated premium is implied variance minus a physical variance forecast. This is a hypothesis about compensation for risk. It is neither a guaranteed arbitrage nor a directly tradable spread in this implementation. Academic support for variance-premium and term-structure information exists, but it uses different instruments, horizons and models [R2-R4]. A primary counterpoint reports weak economic predictability in VIX futures [R14, abstract only]. Our own recent holdout provides additional counterevidence to this implementation.

SVXY seeks one-half the inverse of a short-term VIX futures index's daily return, before fund expenses. It holds derivative exposure through a daily-reset fund structure. The underlying index rolls monthly futures and is not spot VIX [R1]. A positive F2/F1 slope can indicate favorable short-volatility carry, but changes in expected volatility, risk premia and the curve can overwhelm that carry. We test the signal against actual SVXY returns instead of assuming a mechanical payoff equal to VIX squared minus realized variance.

Daily reset matters. Even if the futures benchmark returns to its starting value, compounding inverse daily returns can produce a loss. Price history already includes the fund's expense drag, rolling and internal rebalancing. We do not subtract these a second time. Brokerage execution costs are separate.

## 2. Preregistered chronological design

Initialization uses 2016 through February 2018. Development is March 2018 through December 2022, validation is 2023-2024, and the final test is January 2025 through November 24, 2026. The main sample has 2,197 sessions; the final test has 476. SVXY changed its objective effective at the close of February 27, 2018 [R1]. We start March 1 for a clean operational boundary and never concatenate the old -1x regime with the primary -0.5x backtest.

The research_lock.json file fixes forecasts, gates, hypotheses, costs, sample splits and selection criteria. It was hashed before strategy results. Validation selection was separately hashed and saved before final-test evaluation. A pre-holdout amendment clarifies equal-date quote-cost weighting and symmetric risk matching using actual holdings ledgers. It leaves candidate selection unchanged. Logs and the dated pre-holdout backup preserve this sequence.

Technical feasibility audits previously inspected raw market coverage and sample quotes, including dates in the test period. Therefore this is a retrospective chronological holdout, not a truly prospective blind experiment. Strategy return rankings were not examined before the locks. Final-test outcomes were evaluated once, and subsequent work reproduces or describes those fixed results.

## 3. Data, adjustments and provenance

Alpaca SIP supplied 2,740 daily SPY and SVXY bars from January 4, 2016 to the cutoff, with no missing NYSE-calendar sessions. IEX had substantial gaps in older history and is excluded from the research price series. Cboe supplied VIX, VVIX and 133 individual monthly VX contract files, covering January 2016 through January 2027 maturities. FRED DGS3MO supplies a lagged short-rate proxy. VVIX is retained for provenance but not added as another optimized gate.

SVXY trades use raw open/close prices and explicit share-count changes for three split events. An independent return check confirms equivalence to split-corrected passive returns. SPY's corporate-action feed omitted its March 18, 2016 and June 15, 2018 distributions. Issuer USD distribution amounts of $1.04960 and $1.24557 repair these gaps [R10]. The issuer page reports Australian CDI dates as well, so those dates are not imported into US history. The repaired US series contains one distribution per quarter, 43 total through 2026Q3. Rounded USD amounts have immaterial per-share precision limits.

SPY total return equals (current close plus ex-date distribution)/previous close minus one. The benchmark recognizes a dividend receivable on ex-date and assumes close reinvestment. It is a conventional frictionless total-return series, not literal same-day cash payment. The same log total-return series removes mechanical dividend-price gaps from volatility measurement. Historical prices and corporate actions are not a fully archived point-in-time vendor database; effective-date facts are assumed available by that day's close.

## 4. Monthly VIX futures coverage and transitions

The pipeline derives standard monthly expirations from the next month's third options Friday minus 30 calendar days, with holiday handling, and checks each completed contract's actual final file date. Only monthly labels are accepted. Weekly contracts never enter F1/F2. At the signal-time close on expiry day, the morning-expiring contract is excluded, and the next two unexpired monthly contracts become F1 and F2. The primary term structure has zero missing observations on all 2,197 equity sessions. No back-adjusted continuous series is used for slope.

This verifies usable coverage for the requested post-change sample, not every VX contract since launch in 2004. Raw files, an inventory and the complete transition ledger preserve expiry and mapping decisions. CFE-only sessions not shared with the equity calendar are not trade decisions for this ETF strategy. A signal requires the same equity-session date for all inputs; no forward-filled curve is traded.

## 5. Volatility forecasting and horizon alignment

F1 is the 21-session sample variance of SPY log total returns. F2 is EWMA with lambda=0.94. F3 is zero-mean Gaussian GARCH(1,1), estimated on up to 756 sessions and refit monthly, using at least 252 observations. Between refits, variance updates recursively with each newly observed return. Monthly fitting uses data through the signal date only. There are 119 fits and 2 logged EWMA fallbacks for unsuitable fits.

VIX refers to approximately 30 calendar days. For each signal date, we count actual future exchange sessions in the next 30 calendar days, sum the forecast daily variances, and annualize that total by 365/30. GARCH's h-step variance follows its analytical recursion [R12]. Thus the comparison is between consistent annual variance units over a matched calendar horizon, not a one-day forecast versus a 30-day quote. SPY remains an imperfect proxy for SPX and close-to-close variance is noisier than intraday realized variance.

Forecast labels sum subsequently realized squared daily log returns. Labels crossing development/validation boundaries are purged. QLIKE, variance MAE/RMSE, bias and correlation are reported. HAC loss-difference tests accommodate overlapping targets; they are exploratory. QLIKE can be negative under the log(v)+y/v convention, and lower is better [R5]. HAR-RV is not added because a genuine intraday RV input was not collected.

| period | model | n | RMSE_variance | QLIKE |
| --- | --- | --- | --- | --- |
| development | hist | 1199 | 0.1061 | -1.9384 |
| development | ewma | 1199 | 0.0947 | -2.0350 |
| development | garch | 1199 | 0.0841 | -2.1983 |
| validation | hist | 481 | 0.0109 | -2.9544 |
| validation | ewma | 481 | 0.0099 | -3.0535 |
| validation | garch | 481 | 0.0111 | -3.0719 |
| test | hist | 454 | 0.0661 | -2.4831 |
| test | ewma | 454 | 0.0592 | -2.5049 |
| test | garch | 454 | 0.0538 | -2.5955 |

!FIG forecast_paths.png

## 6. Signals and the registered strategy family

Estimated expected VRP = (VIX/100)^2 - forecast annual variance. Curve slope = F2/F1 - 1. The stress gate requires VIX at most 30, a five-session VIX increase at most 25%, and five-day realized volatility at most 1.5 times 63-day realized volatility. Thresholds are fixed rather than optimized full-sample percentiles. The initial framework includes separate VRP-only, contango-only, stress-only, combined, and volatility-sized variants, 13 active specifications in total.

Fixed exposure is 20% SVXY when a model's gate passes, otherwise zero. Dynamic variants target 4% annual portfolio volatility using trailing 63-session SVXY volatility, capped at 20%. Remaining capital earns the modeled cash proxy. There is no borrowing, direct futures position, uncovered option or short stock position. Controls include passive 100% and 20% SVXY, cash, SPY total return, contango-plus-stress, and validation-scaled risk controls. The simpler controls are essential: smaller exposure alone can reduce drawdowns without establishing predictive skill.

Development/validation signal quantiles and HAC predictive regressions precede selection. Their forward-return outcomes begin at the following open. These exploratory diagnostics are not recycled as confirmatory discoveries. The complete model registry includes every unsuccessful primary specification and separate sensitivity variants.

## 7. Portfolio accounting, execution and cash

Signals use completed daily closes and futures settlements, assumed processed overnight after publication, with a nominal 18:00 Eastern signal cutoff. Execution is the next eligible session's raw open with adverse cost. The precise historical publication time of each downloaded daily CSV is not archived. The overnight buffer and additional-session sensitivity address this limitation, but cannot prove exact historical operational availability.

The ledger accrues cash interest for elapsed calendar days, changes existing shares for effective splits, marks existing holdings at the next open, trades to the target after costs, and then marks to that day's close. Existing holdings bear overnight gaps before the strategy can rebalance. No return is credited before an entry. Fractional-share execution is assumed. Reentry is simply the next day the same gates pass, with no discretionary override or hidden drawdown reset.

Unused capital earns previous-available DGS3MO annual yield times elapsed days/365. This is an opportunity-cost cash proxy, not an investable T-bill total-return index, not actual interest promised by Alpaca and not a zero-risk mark-to-market bond portfolio. Negative rates are floored at zero. A zero-cash-yield sensitivity shows the importance of the assumption. An investable BIL sleeve would require distributions, prices, fees and trading costs of its own; this is not silently substituted.

Engine tests cover split neutrality, entry timing, preserved overnight PnL on exit, cash-only behavior and nonnegative cash. Further audit examples reconstruct crisis/split trades, match after-cost target weights, reproduce passive corrected returns and verify prefix invariance. Trade ledgers expose signal dates, orders in dollars/shares, costs, cash, positions and wealth reconciliation.

## 8. Transaction costs and capacity

SIP bid/ask quotes from deterministic quarterly development dates plus March 16, 2020 calibrate execution costs. The 09:30-09:35 Eastern samples exclude nonpositive, one-sided, locked and crossed quotes. Equal-date averaging prevents high-update-intensity days dominating calibration. The one-way baseline is max(5bps, mean daily 75th-percentile full spread /2 +2bps), which equals 5.00bps. There are 21 sample days and 236,704 valid quotes.

A separate illustrative impact term is 1bp times sqrt(order dollars/(0.001 times lagged 63-session ADV dollars)), capped at 100bps. The square-root shape is a scenario assumption, not a calibrated causal impact model. Historical top-of-book quotes do not prove fillability or depth, and quote-condition handling is incomplete. Stress spreads can exceed a constant baseline. We report half/double/triple cost and delayed-entry cases. Gross test CAGR was about 3.72%, still below the cash proxy, so fees alone do not explain failure.

Capacity scenarios at $100k, $1m, $10m and $100m show rising impact and compare orders with a 1% ADV ceiling. This is an operational screen, not a claim that the economic edge scales. At $10m and above some modeled orders exceed that ceiling; splitting and a participation algorithm would be needed. AUM scenarios that exceed the ceiling are not presented as demonstrated executable portfolios.

## 9. Validation selection and final-test returns

Candidates need positive validation excess mean, at most 15% maximum drawdown and at least 30 invested days. Among eligible active models, the rule picks the least complex within 0.10 Sharpe of the best. This selects hist_vrp: buy 20% SVXY when VIX squared exceeds the historical variance forecast. This is the best registered research candidate under that rule, not a claim that it beats all benchmarks in validation. The combined thesis is not forcibly retained when it adds complexity without sufficient evidence.

| model | CAGR | ann_vol | Sharpe | max_drawdown |
| --- | --- | --- | --- | --- |
| cash | 4.15% | 0.16% | 0.000 | 0.00% |
| SVXY_20 | 4.57% | 7.33% | 0.092 | 7.30% |
| hist_vrp | 3.58% | 6.89% | -0.044 | 5.66% |
| curve_stress | 3.15% | 4.27% | -0.204 | 3.92% |
| ewma_curve_stress | 4.17% | 4.00% | 0.026 | 3.92% |
| garch_curve_stress | 3.48% | 4.15% | -0.134 | 3.92% |
| SPY_total_return | 12.56% | 17.68% | 0.527 | 18.76% |

!FIG final_test.png

The selected rule's final-test total return is 6.88% over 476 sessions; annualized arithmetic excess mean is -0.30%. Its 22-session moving-block bootstrap 95% interval for annualized excess mean is [-8.27%, 6.73%]. This wide interval contains zero. CAGR differences and arithmetic excess means are different statistics and are not interchanged.

## 10. Statistical evidence and factor attribution

Family A tests positive mean net excess returns, one-sided. Family B tests two-sided incremental net returns against the curve-and-stress control. Higher-validation-volatility legs are scaled down to a common validation risk level and rerun through the actual cost ledger; scaling is frozen before test outcomes. Realized test risk can still differ. Family C tests the intercept in a HAC regression on SPY excess returns and the negative part of SPY excess returns. All 13 active models remain in each family. Newey-West uses 22 lags. BY is primary at 5%, with BH, Bonferroni and 1%/10% sensitivity [R7].

| family | mean | t | p | BY_p |
| --- | --- | --- | --- | --- |
| A | -1.21e-05 | -0.0790 | 0.5315 | 1.0000 |
| B | 2.51e-05 | 0.3948 | 0.6930 | 1.0000 |
| C | 0.0006 | 4.5493 | 5.38e-06 | 7.66e-05 |

Families A and B have zero BH/BY discoveries. Family C has significant intercepts for some specifications, including the selected rule. This does not contradict the negative cash-relative result. Its daily intercept annualizes to roughly 14.8% arithmetically, conditional on that nonlinear regression specification. The negative-market regressor is an ex-post payoff proxy, not a freely tradable hedge. Missing volatility-risk factors, state-dependent exposures, tail compensation and model specification can generate a large intercept without a profitable investable alpha. We do not call it risk-free excess return.

BY controls an expected fraction of false discoveries across a family under valid individual tests. It does not guarantee that any particular model is genuine, repair an invalid backtest, or become a daily signal. Family-wise correction is not applied across all exploratory sensitivity outputs as if they were newly confirmed strategies. Those outputs are disclosed but do not change selection or the deployment gate.

!FIG multiple_testing.png

## 11. Drawdowns, stress and robustness

The selected rule lost about 12.65% over the February 19-April 30, 2020 COVID window, with a 14.17% within-window drawdown. It entered that window near a 20% SVXY allocation. The stress gate in other variants can reduce later exposure, but no gate can eliminate overnight or first-shock losses. Full-sample selected maximum drawdown is about 14.44%. Separate old-objective February 2018 history is contextual only, explicitly not reconstructed current-objective performance.

!FIG covid_exposure.png

Cost/delay and 10%/30% allocation sensitivities use the locked selected rule without reselection. Historical/EWMA windows, stress levels, curve thresholds, VRP thresholds and weekly trading variants are exploratory development/validation diagnostics. Monthly GARCH coefficients and fallback frequency document estimation stability; alternative GARCH estimation-window grids were not exhaustively searched. Fixed-rule yearly forward slices report stability rather than pretending to be newly optimized walk-forward tests.

If SVXY suddenly loses 30%, 50% or 80%, a 20% sleeve loses approximately 6%, 10% or 16% instantly before any exit, with cash unchanged. Those hypothetical shocks exceed ordinary historical risk-budget expectations and make a 20% allocation a limit, not a guaranteed maximum-loss mechanism. Capacity and data/broker outage scenarios remain model/operational risks.

## 12. Paper implementation and subscription constraints

The read-only paper preview authenticated the active account, confirmed SVXY tradability, checked the latest completed SIP session, independently rechecked Cboe VIX and both monthly futures settlements, and computed a target for a reference sleeve. It was outside the pre-open order window and correctly generated no orders. The code includes no order-submission function. This is deliberate because the capital-allocation gate failed, not evidence of a successfully traded paper strategy.

Historical SIP access works but recent SIP returns a subscription restriction. Inputs use at least a 20-minute buffer and completed daily data. IEX availability is not used to pretend we have consolidated live quotes. The frozen research snapshot fails safely when a later completed session makes it stale; a separately audited forward-input refresh is required to extend paper previews. Duplicate preview keys, allocation caps, positive prices, active assets, paper-only host checks and missing-data failures are implemented. Actual continuous operation, fill reconciliation, shutdown recovery in a live broker session and order routing have not been demonstrated.

## 13. Limitations and final recommendation

This retrospective sample has relatively few independent volatility crises, noisy daily realized-variance proxies and only about two years in the final test. Gaussian GARCH understates distributional richness. Corporate-action archives are imperfect and required explicit repairs. Public Cboe CSV publication times are not point-in-time archived. Opening-price fills, fractional shares, cash yields, commissions, spread samples and impact assumptions simplify actual implementation. Model and dataset choices can induce broader research bias beyond the 13 registered tests. No test removes short-volatility jump risk.

The evidence does not establish that expected VRP plus curve and stress signals creates an investable edge in SVXY after realistic controls. Keep the work as a research and paper-preview framework. Do not allocate real capital on these results. Future work could use genuine intraday variance, option-based VRP measures, a longer current-objective history and prospective paper observations, but it would be a new registered experiment rather than a revision of this failed holdout.

## 14. AI-use disclosure

OpenAI Codex assisted with source review, research design, data acquisition, coding, debugging, backtesting, statistical analysis, documentation and artifact preparation. The numerical results were produced by executed code, not invented. The student should independently review the methods and conclusions, comply with the course's AI-use rules, and use the learning guide to defend the work. No separate course AI-use policy was supplied in the materials.

## References and verified scope

**[R1] ProShares, SVXY fund objective and change of exposure.** Primary fund documentation; objective is -0.5x daily VIX short-term futures index, not inverse spot VIX. Pre-February 28, 2018 returns reflect the old objective. [Source](https://www.proshares.com/our-etfs/strategic/svxy)

**[R2] Bollerslev, Tauchen and Zhou (2009), Expected Stock Returns and Variance Risk Premia.** Academic support for variance-premium information in stock returns; their high-frequency variance estimates and quarterly equity-return tests are not a replication of this daily SVXY strategy. [Source](https://public.econ.duke.edu/~get/wpapers/btz.pdf)

**[R3] Travis L. Johnson, Risk Premia and the VIX Term Structure.** Publisher abstract supports predictive information in term-structure slope. This project uses a simpler two-contract slope, not the paper's principal component. [Source](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/abs/risk-premia-and-the-vix-term-structure/56572D1F060448571BD8F597C732D9C3)

**[R4] Van Tassel, Equity Volatility Term Premia, NY Fed Staff Report 867, revised April 2022.** Distinguishes realized-variance and implied-volatility risk premia. Supports keeping expected option VRP separate from actual VIX futures returns. [Source](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr867.pdf?sc_lang=en)

**[R5] Patton (2011), Volatility forecast comparison using imperfect volatility proxies.** Shows that proxy noise can distort forecast comparisons and motivates appropriate losses. We use QLIKE and squared daily-return proxies, without claiming intraday RV accuracy. [Source](https://public.econ.duke.edu/~ap172/Patton_vol_proxies_JoE_2011.pdf)

**[R6] Moreira and Muir (2017), Volatility-Managed Portfolios.** Supports investigating volatility scaling in other asset/factor settings. It does not establish that scaling SVXY is profitable. [Source](https://onlinelibrary.wiley.com/doi/10.1111/jofi.12513)

**[R7] Benjamini and Yekutieli (2001), false discovery rate under dependency.** BY harmonic adjustment is conservative under arbitrary dependence when individual p-values are valid. Bibliographic/abstract and implementation verified; publisher full-text retrieval limited. [Source](https://doi.org/10.1214/aos/1013699998)

**[R8] Bailey, Borwein, Salehipour, Lopez de Prado and Zhu (2016), Backtest overfitting in financial markets.** Explains why trying many variations creates attractive but unstable historical results. Motivates the model registry and held-out final evaluation. [Source](https://escholarship.org/content/qt4hn4t174/qt4hn4t174_noSplash_2bb6c5b6dbbb66bcadbc3d0a05e3af6b.pdf)

**[R9] Cboe, VX specifications and historical data.** Primary monthly contract mechanics; settlement and expiry differ from a stock close. Actual file ending dates were checked. Weekly maturities are excluded. [Source](https://www.cboe.com/tradable-products/vix/vix-futures/specifications)

**[R10] State Street, SPY distribution history (USD distributions on Australian CDI page).** Issuer USD amounts repair missing March 2016 and June 2018 distributions, rounded to five decimals. Australian CDI dates are not substituted for US ex-dates. [Source](https://www.ssga.com/au/en_gb/individual/etfs/state-street-spdr-sp-500-etf-spy)

**[R11] Alpaca, historical bars, quotes and data-plan documentation.** Actual entitlement probes, rather than advertised plans, establish historical SIP access and restricted recent SIP. Raw/split/dividend/all adjustment modes were tested. [Source](https://docs.alpaca.markets/us/docs/about-market-data-api)

**[R12] arch, analytical multi-period forecasting documentation.** GARCH forecasts aggregate daily conditional variances. Installed arch version is recorded separately. [Source](https://arch.readthedocs.io/en/latest/univariate/forecasting.html)

**[R13] Cboe, VIX and daily timing FAQ.** VIX observations extend beyond the stock close; VX settlement times have changed historically. An overnight signal-to-execution buffer avoids assumed same-close fills. [Source](https://www.cboe.com/tradable_products/vix/faqs)

**[R14] Konstantinidi and Skiadopoulos, Are VIX futures prices predictable?.** Publisher abstract reports weak statistical patterns and no economic trading profits in its sample. Abstract reviewed; full text unavailable. Included as counterevidence, not replicated. [Source](https://doi.org/10.1016/j.ijforecast.2009.11.004)
