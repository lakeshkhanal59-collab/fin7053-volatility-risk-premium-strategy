# FIN 7053 - VRP Study and Q&A Guide
Lakesh Khanal | December 8, 2026

## The argument to understand
We expected sellers of crash protection to receive compensation because losses arrive in bad states and require scarce risk-bearing capital. We used SVXY as an imperfect tradable short-volatility instrument, tested 13 fixed timing rules, selected hist_vrp on validation and rejected real-capital deployment after the final test. A good economic idea is different from a successful implementation.

## 1. Economic rationale and instrument
**Why should anyone pay us?** Portfolio hedgers value protection against joint equity and volatility shocks. Sellers bear concentrated losses when funding is difficult. Their expected compensation may persist because it is costly to supply unlimited protection. This is a hypothesis about risk compensation, not guaranteed excess returns or a measured explanation of every observed return.

**What is VIX?** A constant 30-day options-implied annualized volatility measure based on SPX options. VIX 20 means roughly 20% annualized volatility, not an expected 20% market decline. The index itself cannot be held like an ETF.

**Volatility versus variance?** Volatility is the square root of variance. At 20% annual volatility, decimal variance is 0.20 squared =0.04. A gap of 5 volatility points between 20% and 15% is a variance gap of 0.04-0.0225=0.0175, not 0.05.

**What did the empirical gap show?** VIX exceeded subsequent realized SPY volatility on 84.25% of 2,718 daily observations, with mean 3.81 volatility points. This is retrospective proxy evidence. It uses overlapping forward windows, daily sampling and SPY rather than the underlying SPX option payoff. The annual decimal-squared variance gap averaged 0.00863 with HAC t 2.13. Neither statistic equals a tradable return or independently identifies an economic premium.

**What are VIX futures?** Contracts linked to future VIX settlement, with their own prices, maturities and risk premia. A futures curve can differ from current spot VIX. Contango means later futures exceed nearer futures. Backwardation reverses that relation. Convergence and rolling can favor inverse exposure in a stable curve, but a moving curve and shocks can overwhelm it.

**What exactly does SVXY do?** It targets minus 0.5 times the DAILY return of a short-term VIX futures index before fees. It is different from short spot VIX, selling puts or selling variance swaps. Daily compounding makes longer-period exposure path dependent. Primary backtest starts March 2018 after the objective changed from minus 1.0 times. February 2018 is a separate old-product stress illustration.

## 2. Forecasts, signals and construction
**How does selected hist_vrp work?** Compute sample variance (ddof 1) of the latest 21 SPY log-total-return observations. Multiply by actual future exchange sessions within 30 calendar days and by 365/30 to annualize. Subtract from (VIX/100) squared. Positive: target 20% SVXY. Otherwise:0%. No curve or stress filter in this selected strategy.

**What are EWMA and GARCH?** EWMA puts more weight on recent squared returns using lambda 0.94. GARCH(1,1) models conditional variance from a constant, the latest squared shock and preceding variance. Original GARCH uses monthly rolling refits with up to 756 observations and minimum 252. Failed or unsuitable fits fall back to EWMA and are logged. These models extend the supplied lectures.

**Why might forecast accuracy fail to improve trading?** The forecast target is variance, while SVXY returns also depend on futures repricing, daily compounding, costs and gap timing. A better average loss score need not improve a threshold trading decision, especially during rare shocks.

**What were the alternatives?** Thirteen registered active rules include volatility targeting, contango, HV/EWMA/GARCH gaps, stress filters and combined or dynamic specifications. Curve: F2>F1. Stress: VIX<=30, five-session VIX rise<=25%, RV5<=1.5 timesRV63. Dynamic size:4% portfolio volatility target divided by SVXY volatility, capped 20%. These alternatives remain separate from selected hist_vrp.

**How do trades occur?** Signals use information published after the close. Historical trades occur next open with adverse cost. Existing shares retain overnight PnL before rebalance. Splits change share quantities, not wealth mechanically. Remaining cash earns the historical lagged Treasury-yield proxy. No leverage or shorts in the strategy. A20% allocation suffering a 50% ETF loss loses about 10% of portfolio value before other effects. The cap cannot guarantee a maximum drawdown.

## 3. Research design and statistical defense
**How did you avoid looking ahead?** Sequential inputs, a one-session execution lag, monthly GARCH refits using past observations, repaired SPY dividends and explicit splits. Forward forecast labels crossing split boundaries are purged. Development was March 2018-2022, validation 2023-2024, final testJanuary 2025-November 24,2026. Prior raw coverage inspection means the holdout is retrospective, not a prospective experiment.

**Why hist_vrp?** Eligibility required positive validation net excess mean, maximum drawdown<=15% and at least 30 invested days. We used validation net Sharpe, choosing the least complex candidate within 0.10 of the best. The selected model was not simply the highest-return rule, and static 20% was a benchmark rather than an active selection candidate. No final-test reselection.

**Did you do walk-forward validation?** We used sequential monthly GARCH refits, chronological splits and yearly fixed-rule slices. We did not run a repeated rolling hyperparameter search and cannot claim that procedure.

**What is statistical significance?** A p-value describes how unusual a statistic is under its null and assumptions. It is not the probability the strategy is profitable. Dependence, model misspecification and selection affect interpretation. HAC 22-lag standard errors address serial dependence; they do not cure poor data or economic misspecification.

**Why BH, BY and Bonferroni?** Trying many related rules inflates false discoveries. Bonferroni controls family-wise error. BH controls expected false-discovery share under its assumptions. BY adds a harmonic correction for arbitrary dependence with valid individual p-values. BY 5% was primary. Three original families each contain 13 tests: A net mean above cash, B two-sided difference versus validation-risk-matched curve+stress, C market-plus-downside intercept. None is silently omitted.

**What passed?** A and B had zero corrected discoveries. Some nonlinear C intercepts were significant, including 5/13 under BY. Those depend on an ex-post nontraded downside-market payoff proxy. They do not override failed deployment criteria or establish investable alpha. Selected A raw p 0.531; B p 0.693. Bootstrap selected annual excess mean 95% interval: -8.27% to+6.73%, from 1,000 circular 22-session blocks. It conditions on selection and omits some selection uncertainty.

**Are supplementary tests independent confirmation?** No. STR035 was added after the original holdout had been opened. Exposure-matched static weights use ex-post period averages and are attribution diagnostics. All 13 full-period timing contributions were negative, without adjusted significance. Original selected timing contribution was about-0.91 percentage point/year versus that control. Overlapping earlier research cannot count as a new independent sample.

## 4. Performance, factor attribution and tail risk
**What should I remember numerically?** Final-test CAGR: selected 3.58%, static 20%4.57%, cash 4.15%. Selected annual volatility 6.89%, maximum drawdown 5.66%, excess Sharpe-0.044 and annualized arithmetic excess mean-0.30%. Full-period selected drawdown 14.44% is a different sample statistic. CAGR is compounded growth; annualized arithmetic excess mean averages daily return differences and multiplies by 252.

**What is CAPM beta?** Sensitivity of portfolio excess return to market excess return. Full-period selected beta 0.26 and static 20% beta 0.31. The 100% SVXY portfolio beta 1.55 does not mean its payoff replicates leveraged SPY or that all tail risk is captured by a linear coefficient.

**What is alpha?** A regression intercept conditional on specified factors. Selected CAPM annualized arithmetic alpha-1.70% (HAC t-1.13), FF5+momentum-1.32% (t-0.88). These do not show significant positive alpha. CAPM runs throughNov 24, FF throughSep 30,2026 and uses French RF. Compare within models. Insignificance does not prove exact zero or that equity beta causally explains every return.

**What are the six factors?** Market, size (SMB), value (HML), profitability (RMW), investment (CMA) and momentum (UMD). Factors explain common exposures. A positive raw return above cash can reflect factor compensation. A VIX-change regression intercept is a projection, not identified roll carry or investable alpha.

**Why did timing fail?** The selected variance gap stayed positive entering the worst COVID, August 2024 and April 2025 sessions. VIX may jump while historical variance responds with delay. Other filters can reduce exposure but can also miss recoveries. Our evidence supports no reliable incremental value for these tested rules. It does not prove a universal cause, that all gates were always exposed or that timing can never work.

**What about February 2018?** Old minus 1 times product. Separate simulations show large losses for static 20% and hist_vrp. Do not combine those returns with the current-product backtest. Multiplying individual futures shocks by minus 0.5 does not reconstruct the current constant-maturity index or its actual ETF fill. We use a generic 50% ETF loss example rather than a precise claim of current-product historical losses.

**What did mean-variance optimization add?** A supplementary class illustration, not strategy construction. Development long-only risky tangency and minimum-variance mixes choose 100% SPY,0% SVXY. The unconstrained minimum-variance solution is 128.17% SPY,-28.17% SVXY. Bootstrap tangency puts 64.7% of samples at 0% SVXY and 12.1% at 100%, illustrating unstable input estimates. Including unrestricted cash makes minimum variance trivially cash unless a return constraint is imposed.

## 5. Execution, implementation and warranted conclusion
**What are transaction costs?** Spread crossing, fees, execution delay, market impact and opportunity cost can reduce theoretical returns. The baseline uses 5 bps one-way plus an illustrative volume-based impact term calibrated only in the development period. Fees and roll already inside ETF prices are not subtracted again. No actual fill-based implementation-shortfall estimate exists.

**What is implementation shortfall?** The difference between realized trading outcome and the value achievable at a chosen decision benchmark, including unexecuted opportunity costs. Our backtest applies modeled adverse open costs. Future paper fills can be compared with decision and auction prices, but no fills were observed in preparation.

**Can it scale?** $100 k orders are small relative to historical dollar volume, with maximum approximately 0.041% ADV. At$10 m some orders exceed the 1% screen. The square-root impact assumption is illustrative, not causally fitted. VWAP, TWAP and POV are possible execution frameworks from class, not implemented proof of capacity.

**What was actually tested at Alpaca?** Authentication, tradability, completedDecember 2 SPY/SVXY SIP data, corporate-action consistency and same-session Cboe VIX. Latest signal target 0%. Read-only live preview passed. Seventeen synthetic tests cover research accounting and paper safeguards. The mock order path is different from actual broker acceptance. No order, fill or unattended scheduler was enabled.

**How does paper execution differ?** Fractional orders use DAY, which cannot guarantee the opening auction. The adapter uses whole shares, buy limit-on-open with a ceiling 110% of signal close and conservative quantity, and market-on-open sells of owned shares only. It can underinvest or miss fills. Missed windows never trigger a silent intraday substitute. Existing unowned SVXY blocks trading; unrelated positions remain untouched. Durable client IDs and fill reconciliation reduce duplicate risk. Submission requires explicit manual authorization and stays disabled by default. Cash interest assumed in this adapter is zero.

**Is the package fully reproducible?** Public saved-result checks verify frozen statistics. All eight notebooks and 18 portfolio ledgers were numerically replayed with authorized private inputs. Full market-data reconstruction additionally needs SIP entitlements, snapshots, issuer evidence and original factor data. The public package excludes licensed raw data and price-containing ledgers. Fresh kernels were tested in the verified Anaconda environment, not a complete independent reinstall.

**Why present a failed strategy?** The grading guidance prioritizes rationale, class mastery and warranted conclusions. We connected an economic hypothesis to instrument mechanics, constrained construction, bias-aware testing and execution. A negative result with preserved methodology is a valid research finding. We recommend no real-capital deployment. A short academic paper demonstration cannot establish profitability or significance.

## Delivery rehearsal
The 12 core slides have 1,071 spoken-note words and a 9 minute 15 second allocation, leaving 45 seconds for transitions. Speak naturally, spend extra time on economic rationale, and keep the 10 appendices for questions. Rehearse once aloud; slide timings are estimates, not a measured live delivery. Every metric traces to saved results and speaker-note sources. Before class, open the PPTX locally and confirm fonts and charts on the presentation computer.
