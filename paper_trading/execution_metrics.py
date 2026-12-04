"""Signed arrival-mid implementation shortfall and execution-window VWAP slippage.

Pure calculations. This module never connects to a broker or places an order.
Observed fills and simulated execution must be explicitly labeled by the caller.
"""
from __future__ import annotations
import math
import pandas as pd

def measure_execution(*,side,target_qty,arrival_bid,arrival_ask,arrival_time,fills,market_vwap=None,explicit_fees=0.,evidence_type='SIMULATED',end_mark=None):
    """Measure executed-price costs; separate fees and remaining opportunity cost.

    fills: list of {qty,price,time,fill_id}; timestamps must be timezone-aware.
    Positive bps = worse execution for either side. VWAP must match the declared
    parent execution window. Quote freshness and benchmark provenance are caller duties.
    """
    if side not in ['buy','sell']:raise ValueError('Side must be buy or sell')
    if evidence_type not in ['SIMULATED','OBSERVED_BROKER_FILL']:raise ValueError('Evidence class required')
    nums=[target_qty,arrival_bid,arrival_ask,explicit_fees]
    if not all(math.isfinite(float(x)) for x in nums) or target_qty<=0 or arrival_bid<=0 or arrival_ask<arrival_bid or explicit_fees<0:raise ValueError('Invalid order or quote')
    t=pd.Timestamp(arrival_time)
    if t.tzinfo is None:raise ValueError('Arrival time needs timezone')
    seen=set();qty=notional=0.
    for f in fills:
        fid=f['fill_id'];ft=pd.Timestamp(f['time'])
        if fid in seen:raise ValueError('Duplicate fill ID')
        seen.add(fid)
        if ft.tzinfo is None or ft<t:raise ValueError('Fill precedes arrival or lacks timezone')
        if not all(math.isfinite(float(f[k])) and f[k]>0 for k in ['qty','price']):raise ValueError('Invalid fill')
        qty+=float(f['qty']);notional+=float(f['qty'])*float(f['price'])
    if qty>target_qty+1e-8:raise ValueError('Overfill')
    mid=(arrival_bid+arrival_ask)/2;sign=1 if side=='buy' else -1;avg=notional/qty if qty else None;remaining=max(0.,target_qty-qty)
    if market_vwap is not None and (not math.isfinite(float(market_vwap)) or market_vwap<=0):raise ValueError('Invalid VWAP')
    if end_mark is not None and (not math.isfinite(float(end_mark)) or end_mark<=0):raise ValueError('Invalid ending mark')
    price_cost=sign*(avg-mid)*qty if qty else 0.
    opportunity=sign*(end_mark-mid)*remaining if end_mark is not None else 0. if remaining==0 else None
    return {'evidence_type':evidence_type,'side':side,'target_qty':target_qty,'executed_qty':qty,'remaining_qty':remaining,'fill_fraction':qty/target_qty,'average_fill_price':avg,'arrival_mid':mid,'implementation_shortfall_bps':sign*(avg-mid)/mid*10000 if qty else None,'VWAP_slippage_bps':sign*(avg-market_vwap)/market_vwap*10000 if qty and market_vwap is not None else None,'price_shortfall_dollars':price_cost,'explicit_fees_dollars':explicit_fees,'remaining_opportunity_cost_dollars':opportunity,'total_shortfall_dollars':price_cost+explicit_fees+opportunity if opportunity is not None else None,'note':'Price IS differs from total parent-order cost. Missing opportunity benchmark remains unmeasured.'}
