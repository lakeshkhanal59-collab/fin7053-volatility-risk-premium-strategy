# FIN 7053 course-mastery audit

December 4, 2026. Research and implementation stage only. No presentation slides have been created or changed. The prior presentation is an unchanged draft pending a later rebuild.

## Scope and provenance

The audit maps all five supplied lecture PDFs (201 pages) and the two-page project brief to actual code, evidence and remaining limitations. The full 40-concept matrix is in COURSE_MASTERY_MATRIX.csv and COURSE_MASTERY_MATRIX.md. Each row includes lecture PDF pages, relevance, implementation, supporting results, current and planned presentation placement, unresolved gaps, corrective action, rationale and a Q&A prompt.

Three evidence layers remain distinct: the original locked VRP experiment; the verified retrospective STR035 diagnostics; and this new course-mastery supplement. STR035 is the Claude work the user clarified. It is not another selected trading strategy. No other Claude strategy is incorporated.

## Completed implementation and evidence

| Lecture | Evidence now available | What the eventual presentation must explain |
|---|---|---|
| Week 1 | Five-source economic map, participant roles, variance/volatility gap evidence, signal registry, quote costs and paper preview | Risk compensation is the hypothesis. The ETF payoff differs from the theoretical premium. |
| Week 2 | All-portfolio skewness, risk, active IR/TE, lecture alpha/residual-risk ratio, complete CAPM/FF uncertainty, covariance, risky-mix curve and independently verified optimization | Returns above cash differ from independent alpha. Asymmetric risk and exposure matching matter. |
| Week 3 | Independent reconstruction of the original sequential forecasts, constrained/unconstrained MVO checks, 1,000 reproduced bootstrap draws, accounting identities and prospective liquidity guard | Forecast quality differs from investment value. The cap is a risk constraint, not an optimized allocation or guaranteed loss ceiling. |
| Week 4 | All 39 original hypotheses rechecked with three corrections and SE/CI, repeated pre-holdout fixed-spec windows, WFE/CR and parameter-stability tables, gross/net turnover checks | Specify the null, correction family and economic gate. Do not call fixed-rule evaluation a new optimize-then-test strategy search. |
| Week 5 | Signed IS/VS/partial-fill calculator, historical quote/VWAP replay, execution alternatives and read-only paper validation | Modeled fills are different from observed broker fills. Small-size feasibility does not establish large-size capacity. |

## Original final-test result remains unchanged

January 2025–November 24, 2026. Same dates, original cash treatment and costs. Skewness is the new comparable descriptive statistic; the original return series are unchanged.

| Portfolio | CAGR | Annual volatility | Skewness | MDD |
|---|---:|---:|---:|---:|
| Selected hist_vrp | 3.58% | 6.89% | -1.387 | 5.66% |
| Static 20% SVXY | 4.57% | 7.33% | -1.292 | 7.30% |
| Cash proxy | 4.15% | 0.16% | 1.563 | 0.00% |

Cash skew/volatility reflects rate and calendar-accrual variation, not a Treasury mark-to-market risk model. Original no-real-capital-deployment conclusion remains in force.

| Original family | Tests | Raw p < 5% | Bonferroni | BH | BY |
|---|---:|---:|---:|---:|---:|
| A | 13 | 0 | 0 | 0 | 0 |
| B | 13 | 0 | 0 | 0 | 0 |
| C | 13 | 12 | 5 | 12 | 5 |

A tests mean excess return above cash. B tests the risk-matched difference versus curve+stress. C tests a market-plus-nontraded-downside intercept. C significance is not proof of investable alpha. New descriptive regressions and diagnostics do not become additional confirmatory discoveries.

## Walk-forward scope and limits

The original project did not perform repeated optimization/selection followed by testing. It used chronological splits, monthly GARCH updates and yearly fixed-rule slices. The supplement evaluates every existing rule separately with 12-month training and 3-month testing windows ending before 2025. No parameters or winning strategy are reselected.

| Fixed hist_vrp window arrangement | Windows | Positive net-excess windows | CR | Median defined WFE | Nonpositive-IS WFE omitted | Small positive-IS flags |
|---|---:|---:|---:|---:|---:|---:|
| standard | 5 | 3 | 60.0% | 0.61 | 2 | 1 |
| anchored | 23 | 14 | 60.9% | 4.75 | 9 | 6 |
| rolling | 23 | 14 | 60.9% | 1.05 | 8 | 3 |

CR counts positive excess-return windows, not statistically significant tests. WFE is undefined for nonpositive training Sharpe. Small positive denominators can produce huge ratios, so neither the large average nor a positive median establishes robustness. Anchored and rolling OOS returns are identical because the policy never changes; their training comparisons differ. Windows are not assumed independent. All history was already inspected, and the original hist_vrp selection used 2023–2024 validation, later than many diagnostic windows. These conditional historical evaluations create no selection-unbiased fresh confirmation.

## Execution evidence and remaining gaps

The replay uses the original 21 development opening-quote dates. It produces 246 explicitly simulated parent orders across buy/sell, three sizes and immediate versus five-child TWAP demonstrations. Twenty dates have complete matching five-minute market VWAP data. March 16, 2020 is partial: child quotes/minute bars do not support a full five-minute replay. No missing stress-day fill is invented.

Immediate modeled 20,000-dollar buys have mean arrival-mid price IS of about 4.90 bps across these quote dates. That is not observed broker slippage and is not a new calibration of the locked 5-bp research cost floor. Larger hypothetical sizes can exceed the whole five-minute observed volume, making full modeled fills implausible. No scalable-capacity conclusion is drawn.

The prospective adapter now has an explicit 1% ADV order screen and logs decision time separately from cumulative fill quantities/prices. December 4 read-only authentication and preview passed using December 3 completed data, with a 0% target. Actual order acceptance, fills and live arrival-mid measurements remain untested because no order was authorized. Submission and unattended operation remain disabled by default.

## What remains limited or deliberately omitted

- The lecture optimize-then-test WFO is not claimed. We retained fixed specifications to avoid a new selection procedure.

- Actual broker fills, auction depth, full quote-condition interpretation and counterfactual impact are unavailable. IS/VS examples are simulated.

- Forecasts condition on the frozen exchange calendar. Historical as-of calendar revisions/publication timing were not independently reconstructed. The prefix check holds that calendar fixed.

- The holdout remains retrospective and SVXY product survival/sample choice remains a limitation. The post-change sample does not include the old minus-one-times February 2018 collapse as current-product PnL.

- No CVXPY, Lasso/Ridge, 130/30, pairs/cointegration or AR(1) trading strategy was added merely to repeat a class exercise.

- Source market reconstruction requires authorized vendor inputs. Public aggregate verification differs from private full replay. Raw SIP quotes, bars, dense price panels and account state are excluded.

## Reproduction and presentation handoff

See README for commands, COURSE_CONCEPT_INDEX.md for the professor-facing navigation, EXECUTION_POLICY.md for benchmarks/safeguards, and COURSE_AUDIT_LOCK.json for final file hashes. Original notebook cells remain unchanged with labeled additions to 06/07. Public notebook outputs are cleared to avoid price redistribution; execution receipts document the private run.

The eventual main presentation should visibly include economic rationale, the forecast/profit distinction, mathematical target constraints, actual raw-versus-adjusted significance counts, Sharpe/skew/MDD, factor attribution and honest execution evidence. Detailed metrics, windows, covariance, optimization, bootstrap and IS/VS tables can remain in the appendix. The matrix records these as planned placements, not completed slides.
