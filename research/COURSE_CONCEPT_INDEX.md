# Course concept index for the professor

Start with COURSE_MASTERY_MATRIX.csv for specific lecture PDF pages, relevance, code, evidence, remaining gaps and corrective actions. The matching Markdown matrix is for reading. Lecture PDFs are private references and are not redistributed.

## Three evidence layers
1. Original experiment: research_lock.json, original engine/forecasts, selected hist_vrp, original chronological test and its39registered hypotheses. These remain unchanged.
2. Verified STR035 supplement: static/exposure-matched comparisons, proxy premium evidence, factor attribution, crash and development MVO/bootstrap diagnostics. Retrospective, not an independently selected second strategy. User clarified STR035 only.
3. December4course audit: additional descriptive reporting, independent reconstruction, fixed-spec repeated windows, execution measurement and prospective safeguards. Output directory results/course_mastery. These cannot rescue a failed original deployment gate.

## Week1: economic opportunity and systematic implementation
The five excess-return sources in the lecture are risk premium, liquidity premium, funding constraints, predictable flows and informational advantage. Our primary hypothesis is risk compensation for bearing crash risk. Liquidity and funding constraints provide context for risk-bearing limits. Predictable flows and forecasting public data do not establish independently measured edges here. The economic thesis is not risk-free arbitrage.

Hedgers demand protection, dealers facilitate risk transfer and manage inventory, funds package futures exposure, brokers provide access and our algorithm allocates between an ETF and cash. These connected markets do not mean buying SVXY directly writes an insurance policy to a particular institution. VIX uses SPX options; our ex-post realized proxy uses daily SPY returns. VIX decimal squared minus forecast annualized variance is different from a volatility-point gap and from realized ETF returns. SVXY's daily inverse futures-index exposure introduces compounding, term structure and tracking effects.

Notebook00 provides design;01 covers data and contracts;02 covers forecast and predictive diagnostics;03 turns signals into a ledger;06 demonstrates the separate paper/measurement interface. Research uses hist21,EWMA.94,GARCH; selected hist_vrp uses only its positive variance-gap gate, without curve/stress additions.

## Week2: what do returns and risk mean?
`src/course_audit.py: risk_and_factors` exports all-portfolio risk metrics and factor coefficient uncertainty. `active_statistics` exports annual active mean, tracking error and conventional benchmark-relative IR. The lecture's alpha/residual-volatility IR is exported separately. They are not interchangeable. Undefined self-benchmark ratios remain NA.

Cash-proxy volatility/skewness reflect changing yield and calendar-day accrual, not mark-to-market Treasury-price risk. High-water marks include starting wealth. CAGR, arithmetic annual excess mean and annual alpha have different meanings. Skewness and worst losses matter for short volatility because symmetric standard deviation can miss crash asymmetry. A positive market beta does not make SVXY a perfect leveraged-market replication. HAC confidence intervals do not identify all underlying economic risks.

`src/course_audit.py: sizing_mvo_costs` verifies covariance, constrained/unconstrained risky mixes and1,000bootstrap draws. This is supplementary portfolio diagnosis. Cash needs an additional return/risk constraint for a nontrivial minimum-variance split. Our20percent cap was not chosen by this optimizer.

## Week3: estimation, constraints and integrity
`src/verify_forecasts.py` reruns the unchanged sequential forecast source in a temporary project using frozen market/curve/calendar inputs and compares every forecast. It does not download revised market data or overwrite originals. `src/course_audit.py` independently checks MVO with a one-dimensional continuous optimizer. CVXPY is optional tooling rather than necessary economics here. No130/30portfolio was added.

Target constraints are wSVXY+wcash=1,0<=wSVXY<=0.20,wcash>=0.80. Existing positions can drift between rebalances; a gap is not prevented by a target cap. Long SVXY shares embed short futures exposure internally, without directly shorting ETF shares or borrowing at the portfolio level. A feasible-set restriction has a stabilizing motivation, but no Lasso/Ridge model was fitted. Under fully invested long-only weights, an L1norm penalty is constant and not extra regularization.

Point-in-time signals and next-open trades address look-ahead, not every bias. SVXY's survival and the decision to study it create product-selection limitations. March2018starts a consistent current objective but excludes the old-product February2018collapse from primary performance. The separate stress illustration is not current-product PnL. The historical holdout remains retrospective because raw coverage had been inspected. All original failed variants remain in the registry.

## Week4: tests and repeated evaluation
`src/course_audit.py: inference` reproduces original raw effects/t-statistics and all three correction families, adding SE/CI and raw-versus-adjusted counts. A: one-sided mean excess>0. B: two-sided difference vs validation-risk-matched curve+stress. C: two-sided intercept with market and a nontraded downside payoff. Motivating premium/tradability/timing questions do not replace that registry. No strategy was reselected.

`src/walk_forward.py` reports repeated12month/3month standard, anchored and rolling FIXED-SPECIFICATION diagnostics through2024only. It does not implement a new optimize-then-test selection rule. Anchored and rolling OOS returns match because the fixed policy does not change; WFE differs through the training denominator. Training windows can overlap, and even disjoint OOS windows need not be statistically independent. CR means positive net excess windows, not significant hypotheses. WFE is NA when IS Sharpe<=0 and flagged when0<IS<0.10. Large WFE is not evidence of robust profitability. The original hist_vrp selection used2023–2024validation, later than many of these windows. They are conditional historical evaluations, not selection-unbiased fresh OOS results. Original fixed-rule yearly slices are preserved separately.

`gross_net_turnover.csv` and `constraint_accounting_verification.csv` verify modeled costs and accounting. Proportional turnover costs plus the illustrative square-root impact term are the actual model. No quadratic execution optimizer is claimed. ETF internal costs/roll already affect prices and are not subtracted twice.

## Week5: execution is a separate decision
Read EXECUTION_POLICY.md. Notebook06 includes a signed synthetic IS/VS example; notebook07 reproduces historical quote/VWAP diagnostics. Both distinguish simulation from actual broker fills. The prospective adapter has paper-only endpoint checks, owned-position reconciliation, duplicate client IDs and an ADV order screen. No orders or continuous scheduler were enabled.

Fast liquidation trades impact/spread against reduced exposure to further shocks. VWAP/POV/TWAP can address larger orders but introduce delay, completion and signaling concerns. They are discussed as alternatives, not proof our strategy scaled. Pairs trading, cointegration, AR1signals, market-neutral hedges and dynamic-programming controllers are not claimed. Cash/share/mark-to-market principles from those class exercises apply directly to the ledger without importing their unrelated signals.
