from common import *
from engine import *
from forecast import ewma
from analyze import PERIODS,rf_returns
import pandas as pd,numpy as np

def run():
 f=pd.read_csv(ROOT/'data/clean/features.csv',index_col=0,parse_dates=True).loc['2018-03-01':]
 choice=readjson(ROOT/'results/selection_lock.json');name=choice['model'];cost=choice['cost_bps'];w=signals(f);target=w[name];rf=rf_returns(f)
 rows=[]
 # These scenarios were fixed before opening the test; none change model selection.
 scenarios=[('gross',0,1,False,True,target),('base',cost,1,True,True,target),('half_cost',.5*cost,1,True,True,target),('double_cost',2*cost,1,True,True,target),('triple_cost',3*cost,1,True,True,target),('extra_session_delay',cost,2,True,True,target),('zero_cash_yield',cost,1,True,False,target),('10pct_cap',cost,1,True,True,target*.5),('30pct_cap',cost,1,True,True,target*1.5)]
 for label,bps,lag,impact,cy,t in scenarios:
  x=backtest(f,t,bps,lag=lag,impact=impact,cash_yield=cy)
  for period,(start,end) in {**PERIODS,'full':('2018-03-01',CONFIG['cutoff'])}.items():
   r=x.loc[start:end];rows.append({'scenario':label,'model':name,'period':period,**metrics(r['return'],rf,r.ending_weight),'total_cost':r.cost.sum()})
  if label in ['gross','base']:x.to_csv(ROOT/'results'/('selected_'+label+'_ledger.csv'),index_label='date')
 sens=pd.DataFrame(rows);sens.to_csv(ROOT/'results/cost_delay_sensitivity.csv',index=False)
 # Parameter diagnostics only on development/validation, no post-holdout optimization.
 pre=f.loc[:'2024-12-31'];extra=[]
 variants={}
 for window in [10,63]:variants['hist_window_'+str(window)]=((pre.vix/100)**2>pre.spy_logreturn.rolling(window).var()*pre.horizon_sessions*365/30).astype(float)*.2
 for lam in [.90,.97]:variants['EWMA_lambda_'+str(lam)]=(((pre.vix/100)**2>ewma(pre.spy_logreturn.to_numpy(),lam)*pre.horizon_sessions*365/30)&(pre.slope>0)&pre.stress_ok.astype(bool)).astype(float)*.2
 variants['hist_VRP_threshold_0.005']=(pre.hist_vrp>.005).astype(float)*.2
 variants['combined_slope_threshold_1pct']=((pre.ewma_vrp>0)&(pre.slope>.01)&pre.stress_ok.astype(bool)).astype(float)*.2
 for level in [25,35]:
  stress=(pre.vix<=level)&(pre.vix/pre.vix.shift(5)-1<=.25)&(pre.rv5<=1.5*pre.rv63)
  variants['combined_VIX_limit_'+str(level)]=((pre.ewma_vrp>0)&(pre.slope>0)&stress).astype(float)*.2
 weekly=target.reindex(pre.index).copy();first=pd.Series(pre.index.to_period('W'),index=pre.index).ne(pd.Series(pre.index.to_period('W'),index=pre.index).shift())
 variants['selected_weekly_rebalance']=weekly.where(first).ffill().fillna(0)
 variants['hist_21_trading_session_annualization']=((pre.vix/100)**2>pre.spy_logreturn.rolling(21).var()*252).astype(float)*.2
 for label,t in variants.items():
  l=backtest(pre,t,cost)
  for period,(start,end) in list(PERIODS.items())[:2]:
   r=l.loc[start:end];extra.append({'variant':label,'period':period,**metrics(r['return'],rf,r.ending_weight),'research_only_not_reselected':True})
 pd.DataFrame(extra).to_csv(ROOT/'results/parameter_sensitivity.csv',index=False)
 # Event windows use the selected fixed strategy; drawdowns are descriptive, not new tests.
 ledger=pd.read_csv(ROOT/'results'/('ledger_'+name+'.csv'),index_col=0,parse_dates=True)
 events={'2018_Q4':('2018-10-01','2018-12-31'),'COVID':('2020-02-19','2020-04-30'),'2022_tightening':('2022-01-01','2022-12-31'),'2024_August':('2024-08-01','2024-08-15'),'2025_April':('2025-04-01','2025-04-30')}
 eventrows=[]
 for event,(start,end) in events.items():
  x=ledger.loc[start:end];m=metrics(x['return'],rf,x.ending_weight)
  previous=ledger.loc[ledger.index<x.index[0]].iloc[-1]
  highwater=ledger.wealth.loc[:x.index[0]].max();after=ledger.wealth.loc[x.index[-1]:];recovery=after[after>=highwater]
  eventrows.append({'event':event,'start':start,'end':end,**m,'exposure_before_event':previous.ending_weight,'exposure_before_worst_day':float(ledger.ending_weight.shift().loc[x['return'].idxmin()]),'buys':int((x.trade_notional>.01).sum()),'sells':int((x.trade_notional<-.01).sum()),'first_postwindow_highwater_recovery':str(recovery.index[0].date()) if len(recovery) else 'Not recovered by cutoff'})
 pd.DataFrame(eventrows).to_csv(ROOT/'results/historical_stress.csv',index=False)
 gaps=[{'SVXY_allocation':weight,'instant_SVXY_loss':loss,'instant_portfolio_loss':weight*loss,'interpretation':'No gap exit assumed; cash unchanged.'} for weight in [.1,.2,.3] for loss in [.3,.5,.8]]
 pd.DataFrame(gaps).to_csv(ROOT/'results/hypothetical_gaps.csv',index=False)
 capacity=[]
 for capital in [1e5,1e6,1e7,1e8]:
  x=backtest(f,target,cost,capital=capital)
  capacity.append({'AUM':capital,**metrics(x['return'],rf,x.ending_weight),'max_order_ADV_fraction':x.participation_ADV.max(),'fraction_orders_above_1pct_ADV':float((x.participation_ADV>.01).mean()),'total_cost':x.cost.sum(),'daily_participation_ceiling':.01,'execution_conclusion':'Split orders/participation control needed' if x.participation_ADV.max()>.01 else 'Within illustrative participation ceiling'})
 pd.DataFrame(capacity).to_csv(ROOT/'results/capacity.csv',index=False)
 premarket=pd.read_csv(ROOT/'data/clean/market.csv',index_col=0,parse_dates=True)
 precrash=premarket.loc['2018-02-01':'2018-02-27','svxy_return']
 writejson(ROOT/'results/prechange_2018_context.json',{'period':'2018-02-01 to2018-02-27','actual_old_objective_SVXY_return':float((1+precrash).prod()-1),'worst_actual_old_objective_day':float(precrash.min()),'not_in_primary_backtest':True,'not_synthetic_current_objective':True,'reason':'ProShares objective changed effective close 2018-02-27; prior history was -1x, not current -0.5x.'})
 conclusion=readjson(ROOT/'results/final_conclusion.json')
 relevant=sens[(sens.period=='test')&sens.scenario.isin(['double_cost','triple_cost','extra_session_delay'])]
 stable=bool((relevant.ann_excess_mean>0).all() and (relevant.max_drawdown<=.15).all())
 conclusion['cost_delay_stability_gate_passed']=stable
 conclusion['capital_allocation_supported']=bool(conclusion['preliminary_deployment_gate_passed'] and stable)
 if not conclusion['capital_allocation_supported']:conclusion['recommendation']='Do not allocate actual capital on this evidence. Retain the validation-selected rule as a research/paper candidate; statistically robust incremental advantage over simpler short-volatility controls is unproven.'
 writejson(ROOT/'results/final_conclusion.json',conclusion)
 checkpoint('06_robustness_verified',{'historical_events':len(events),'sensitivity_scenarios':len(scenarios),'parameter_variants':len(variants),'capacity_scenarios':4,'capital_allocation_supported':conclusion['capital_allocation_supported']})
 log('Stress, costs, delay, parameter and capacity evaluations completed without reselection')

if __name__=='__main__':run()
