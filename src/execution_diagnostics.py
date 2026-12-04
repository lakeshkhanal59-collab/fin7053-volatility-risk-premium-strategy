"""Development-date execution replay, not a strategy backtest or observed fills.

Uses original SIP NBBO samples and optional newly acquired 1Min SIP bars.
Simulated immediate crossing and 5-child TWAP illustrate execution measurements.
Neither changes research execution nor enables the prospective paper adapter.
"""
from pathlib import Path
import sys,argparse
import pandas as pd,numpy as np
from common import ROOT,session,alpaca_get,writejson
from course_audit import inputs,OUT
sys.path.insert(0,str(ROOT))
from paper_trading.execution_metrics import measure_execution

def run(fetch=False):
    OUT.mkdir(parents=True,exist_ok=True);base,f,_=inputs();raw=base/'data/raw/execution_bars';raw.mkdir(parents=True,exist_ok=True)
    samples=sorted((base/'data/raw/cost_quotes').glob('*.csv'));details=[];coverage=[];s=session() if fetch else None
    private=base/'checkpoints/execution_diagnostic';private.mkdir(parents=True,exist_ok=True)
    for path in samples:
        day=path.stem;start=pd.Timestamp(day+' 09:30',tz='America/New_York');end=start+pd.Timedelta(minutes=5)
        q=pd.read_csv(path);q['timestamp']=pd.to_datetime(q.t,utc=True);q=q[(q.ap>q.bp)&(q.bp>0)&(q.bs>0)&(q['as']>0)&(q.timestamp>=start)&(q.timestamp<end)].sort_values('timestamp')
        if q.empty:coverage.append({'date':day,'status':'missing_valid_quotes'});continue
        bp=raw/(day+'.csv')
        if fetch and not bp.exists():
            try:
                data=alpaca_get(s,'/v2/stocks/SVXY/bars',{'timeframe':'1Min','start':start.isoformat(),'end':end.isoformat(),'feed':'sip','adjustment':'raw','limit':1000})
                if data.get('next_page_token'):raise ValueError('Unexpected pagination')
                pd.DataFrame(data.get('bars') or []).to_csv(bp,index=False)
            except Exception as e:coverage.append({'date':day,'status':'bar_fetch_failed','error_class':type(e).__name__});continue
        vwap=None;volume=None
        if bp.exists():
            b=pd.read_csv(bp)
            if len(b) and all(k in b for k in ['t','v','vw']):
                b['time']=pd.to_datetime(b.t,utc=True);b=b[(b.time>=start)&(b.time<end)].sort_values('time')
                expected=pd.date_range(start,end-pd.Timedelta(minutes=1),freq='min')
                if list(b.time)==list(expected) and (b.v>0).all() and (b.vw>0).all():vwap=float(np.average(b.vw,weights=b.v));volume=float(b.v.sum())
        arrival=q.iloc[0];delay=(arrival.timestamp-start).total_seconds()
        if delay>5:coverage.append({'date':day,'status':'arrival_quote_delayed_gt5sec'});continue
        mid=(arrival.bp+arrival.ap)/2;adv=float(f.adv63.shift(1).loc[day]);records=[]
        for dollars in [20000,200000,2000000]:
            target=dollars/mid
            for side in ['buy','sell']:
                for policy in ['immediate_crossing','five_minute_TWAP_simulation']:
                    times=[start] if policy=='immediate_crossing' else [start+pd.Timedelta(minutes=i) for i in range(5)]
                    fills=[];spread_component=[];missing=False
                    for i,t in enumerate(times):
                        options=q[q.timestamp>=t]
                        if options.empty or (options.iloc[0].timestamp-t).total_seconds()>5:missing=True;break
                        quote=options.iloc[0];qty=target/len(times);impact=min(100.,np.sqrt((dollars/len(times))/(.001*adv)));sgn=1 if side=='buy' else -1
                        price=(quote.ap if side=='buy' else quote.bp)*(1+sgn*(2+impact)/10000)
                        fills.append({'fill_id':f'{day}-{side}-{dollars}-{policy}-{i}','time':quote.timestamp.isoformat(),'qty':qty,'price':price})
                        spread_component.append((quote.ap-quote.bp)/((quote.ap+quote.bp)/2)*10000/2)
                    if missing:continue
                    result=measure_execution(side=side,target_qty=target,arrival_bid=float(arrival.bp),arrival_ask=float(arrival.ap),arrival_time=arrival.timestamp,fills=fills,market_vwap=vwap if policy!='immediate_crossing' else None,evidence_type='SIMULATED',explicit_fees=0.)
                    # Public tables contain costs/participation aggregates, not quote or trade prices.
                    rec={'date':day,'side':side,'policy':policy,'order_dollars':dollars,'implementation_shortfall_bps':result['implementation_shortfall_bps'],'VWAP_slippage_bps':result['VWAP_slippage_bps'],'mean_half_spread_bps':np.mean(spread_component),'ADV_fraction':dollars/adv,'interval_volume_fraction':target/volume if volume else np.nan,'quote_delay_seconds':delay,'evidence_type':'SIMULATED_ON_OBSERVED_QUOTES','fees_assumed_dollars':0.,'market_VWAP_available':vwap is not None,'status':'illustrative_full_fills_assumed_not_verified'}
                    details.append(rec);records.append({'metadata':rec,'arrival_bid':float(arrival.bp),'arrival_ask':float(arrival.ap),'arrival_timestamp':arrival.timestamp.isoformat(),'execution_window_start':start.isoformat(),'execution_window_end':end.isoformat(),'fills':fills,'metrics':result})
        writejson(private/(day+'.json'),records)
        coverage.append({'date':day,'status':'PASS' if vwap is not None and len(records)==12 else 'PARTIAL_WINDOW','valid_quotes':len(q),'five_minute_market_VWAP_available':vwap is not None,'simulated_orders':len(records),'parents_expected':12,'parents_skipped_missing_child_quotes':12-len(records)})
    d=pd.DataFrame(details);d.to_csv(OUT/'execution_simulation_costs.csv',index=False);pd.DataFrame(coverage).to_csv(OUT/'execution_data_coverage.csv',index=False)
    summary=[]
    for (policy,side,size),g in d.groupby(['policy','side','order_dollars']):
        summary.append({'policy':policy,'side':side,'order_dollars':size,'n_days':len(g),'mean_IS_bps':g.implementation_shortfall_bps.mean(),'median_IS_bps':g.implementation_shortfall_bps.median(),'p95_IS_bps':g.implementation_shortfall_bps.quantile(.95),'mean_VWAP_slippage_bps':g.VWAP_slippage_bps.mean(),'mean_ADV_fraction':g.ADV_fraction.mean(),'max_interval_volume_fraction':g.interval_volume_fraction.max(),'actual_broker_fills':0})
    pd.DataFrame(summary).to_csv(OUT/'execution_summary.csv',index=False)
    writejson(OUT/'execution_scope.json',{'orders_submitted':0,'actual_broker_fills':0,'quote_days':len(samples),'complete_market_VWAP_days':sum(x.get('five_minute_market_VWAP_available',False) for x in coverage),'arrival_reference':'first valid SIP NBBO at/after09:30, delay<=5sec','IS':'signed average simulated execution minus arrival mid, / arrival mid','VS':'signed average simulated TWAP execution minus observed09:30–09:35 SIP bar-volume-weighted VWAP, / VWAP','immediate_VS':'not calculated: immediate parent has no meaningful five-minute execution interval','fill_model':'ask/bid crossing +2bps adverse buffer + original size/ADV square-root impact on each child, cap100bps','fees':'zero explicit fees illustrative assumption, not verified all-in fee schedule','limitations':['No order submission, auction queue, actual fills, depth or counterfactual price impact observed.','Quotes filtered positive/noncrossed/sizes only; condition codes not exhaustively interpreted.','Full child fills assumed even for sizes exceeding displayed liquidity or plausible participation.','New minute bars may contain revisions relative to frozen quote snapshots.','TWAP is execution diagnostic only; original next-open backtest and paper auction policy unchanged.','Market VWAP uses vendor eligible trades, not unfiltered tape reconstruction.','No capacity or superiority conclusion from simulated IS or VS.','March16,2020 stress window lacks complete five-minute bars/child quotes. Missing replay is disclosed, not imputed or evidence of liquidity.']})
    print('Execution replay PASS:',len(d),'simulated parents; zero actual orders')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--fetch',action='store_true');run(a.parse_args().fetch)
