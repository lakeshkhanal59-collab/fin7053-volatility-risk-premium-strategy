# Execution policy and measurement

The signal chooses a target exposure. Execution translates that target into orders. The original historical engine uses next-session-open prices, one-session signal lag, explicit spread/impact costs and overnight PnL on shares already owned. No new execution demonstration changes those returns.

For a100,000dollar reference sleeve, the maximum target SVXY position is20,000dollars. Historical volume screens and development quotes support studying a simple opening rebalance, but they do not establish actual auction fillability. A scheduled next-open policy avoids same-close look-ahead and makes the research timing reproducible. It does not solve an optimal-liquidation problem or guarantee the best execution price.

When short-vol exposure is dangerous, waiting can incur substantial market risk. Fast execution reduces time exposed but may cross spreads or move prices. Slow execution can reduce participation/impact but retains crash exposure and may never complete. The lecture's dynamic control problem formalizes this trade-off. We explain it without claiming to implement that controller.

VWAP schedules against an expected volume profile. POV responds to actual market volume, with completion risk in quiet markets. TWAP schedules equal quantities over time and can be predictable to order anticipators. None is automatically superior at the open or for urgent risk reduction. Orders representing a material volume fraction need an additional execution/depth study. A10milliondollar account is not validated just because sizing arithmetic works.

## Original research versus prospective adapter
The original engine enforces nonnegative cash/shares and capped active-strategy TARGETS, reports ADV participation and studies size/impact scenarios. It does not hard-reject every historical order exceeding1percent ADV. That is an explicit historical capacity screen, not a hidden retrospective constraint.

The prospective paper adapter now also rejects orders above1percent of63-session signal-date dollar ADV using a conservative reference notional. This is an operational safeguard, not a new research signal. It applies to both buys and sells; blocked risk reduction requires manual execution review. Its significance is limited because daily volume does not measure auction depth. Whole-share LOO buys with a10percent price ceiling can underinvest or miss fills. Owned-share MOO sells can fill at uncertain prices. Opening exposure can drift through gaps, and exact fractional research fills are not replicated. Subscription restrictions preclude assuming unrestricted live SIP arrival quotes. The separate measurement module avoids silently substituting an old close as an arrival midquote.

## Execution measurement
`paper_trading/execution_metrics.py` is a pure calculator. A buy's positive price IS equals (average execution price minus arrival mid)/arrival mid. A sell reverses the sign. VWAP slippage replaces the denominator/reference with the market VWAP over the declared parent-order period. Both use fill-quantity-weighted execution prices. Explicit fees and remaining opportunity costs stay separate. Missing ending marks leave opportunity cost unmeasured. Duplicate fills, overfills, invalid prices and pre-arrival timestamps are rejected.

`src/execution_diagnostics.py` replays the original21 development opening-quote dates. Immediate crossing and five-child TWAP fills are SIMULATED at bid/ask plus2bps and the original illustrative impact model. These are not actual orders and do not validate counterfactual fills. Raw NBBO/trade-bar data and private fill examples remain excluded from Git. Public outputs contain cost/participation aggregates only.

The09:30–09:35 parent-order VWAP uses volume-weighted1minute SIP bar VWAPs from the same interval, not daily VWAP. Twenty windows are complete. March16,2020 has incomplete bars/child quotes and remains PARTIAL; no TWAP fill/VWAP result is imputed for that stress window. Immediate crossing has no fabricated five-minute VS. Large modeled orders can exceed the interval's entire observed volume, so they are illustrative and not feasible-capacity evidence. Quote condition codes are not exhaustively interpreted and depth, queue priority, halts and market responses are not reconstructed.

## Actual verification
December4read-only preview passed with December3completed SPY/SVXY/VIX data and adequate ADV history. The target was0percent. No broker order POST, actual fill or unattended execution occurred. Synthetic tests cover submission barriers, fill reconciliation, unknown acknowledgement recovery, missing/stale inputs, liquidity limits, and signed IS/VS. No real-money endpoint exists. Actual paper orders require the user's separate explicit authorization.

Operational sources checked December4,2026: Alpaca historical bars, historical quotes, market-data FAQ, order API and OPG rules:
- https://docs.alpaca.markets/us/reference/stockbarsingle-1
- https://docs.alpaca.markets/us/reference/stockquotesingle-1
- https://docs.alpaca.markets/us/docs/market-data-faq
- https://docs.alpaca.markets/us/reference/postorder
