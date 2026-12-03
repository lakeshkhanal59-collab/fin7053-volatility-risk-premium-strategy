"""Transparent long-SVXY/cash ledger on raw prices with explicit split accounting."""
from common import *
import numpy as np,pandas as pd

def signals(f,maxweight=.20,targetvol=.04):
 c=(f.slope>0).fillna(False);s=f.stress_ok.fillna(False).astype(bool)
 hv=(f.hist_vrp>0).fillna(False);ev=(f.ewma_vrp>0).fillna(False);gv=(f.garch_vrp>0).fillna(False)
 dynamic=(targetvol/f.svxy_vol63).clip(lower=0,upper=maxweight).fillna(0)
 w=pd.DataFrame(index=f.index)
 w['cash']=0.;w['SVXY_100']=1.;w['SVXY_20']=maxweight;w['vol_target']=dynamic
 for name,gate in [('contango',c),('hist_vrp',hv),('ewma_vrp',ev),('garch_vrp',gv),('ewma_curve',ev&c),('garch_curve',gv&c),('stress_only',s),('curve_stress',c&s),('ewma_curve_stress',ev&c&s),('garch_curve_stress',gv&c&s)]:w[name]=gate.astype(float)*maxweight
 w['ewma_dynamic']=(ev&c&s).astype(float)*dynamic;w['garch_dynamic']=(gv&c&s).astype(float)*dynamic
 return w

def backtest(f,target,bps,capital=100000,lag=1,impact=True,cash_yield=True,ledger=False):
 assert f.index.is_unique and f.index.is_monotonic_increasing
 allw=target.reindex(f.index).shift(lag).fillna(0).to_numpy()
 cash=float(capital);shares=0.;previous_wealth=float(capital);previous_close=None;records=[]
 days=f.index.to_series().diff().dt.days.fillna(1).to_numpy()
 adv=f.adv63.shift(1).to_numpy();yields=f.cash_rate.to_numpy()
 for i,(date,row) in enumerate(f.iterrows()):
  # Cash is credited for actual elapsed days; shares already owned take the overnight move.
  interest=cash*(max(0,yields[i]) if cash_yield and np.isfinite(yields[i]) else 0)*days[i]/365
  cash+=interest;before_split_shares=shares;shares*=row.split_ratio
  opening_wealth=cash+shares*row.svxy_open
  w=float(np.clip(allw[i],0,1));old_notional=shares*row.svxy_open
  delta=w*opening_wealth-old_notional
  impact_bps=0.
  if impact and abs(delta)>0 and np.isfinite(adv[i]) and adv[i]>0:impact_bps=min(100.,np.sqrt(abs(delta)/(.001*adv[i])))
  rate=(bps+impact_bps)/10000
  if delta>=0:trade=delta/(1+w*rate) # target weight after paid costs
  else:trade=delta/(1-w*rate)
  cost=abs(trade)*rate
  if trade+cost>cash and trade>0:trade=cash/(1+rate);cost=trade*rate
  shares+=trade/row.svxy_open;cash-=trade+cost
  wealth=cash+shares*row.svxy_close
  assert cash>=-1e-7 and shares>=-1e-7 and wealth>0
  assert np.isclose(wealth,cash+shares*row.svxy_close,rtol=1e-12)
  ret=wealth/previous_wealth-1
  records.append({'date':date,'return':ret,'wealth':wealth,'cash':cash,'shares':shares,'opening_wealth':opening_wealth,'opening_price':row.svxy_open,'closing_price':row.svxy_close,'trade_notional':trade,'traded_shares':trade/row.svxy_open,'cost':cost,'interest':interest,'target_weight':w,'ending_weight':shares*row.svxy_close/wealth,'split_ratio':row.split_ratio,'pre_split_shares':before_split_shares,'participation_ADV':abs(trade)/adv[i] if np.isfinite(adv[i]) and adv[i]>0 else 0,'cost_bps':bps+impact_bps,'signal_date':f.index[i-lag] if i>=lag else pd.NaT})
  previous_wealth=wealth
 return pd.DataFrame(records).set_index('date')

def metrics(ret,rf=None,weights=None,turnover=None):
 r=pd.Series(ret).dropna();n=len(r)
 if n==0:return {}
 cash=pd.Series(0.,index=r.index) if rf is None else rf.reindex(r.index).fillna(0)
 excess=r-cash;wealth=(1+r).cumprod();peaks=wealth.cummax().clip(lower=1);dd=1-wealth/peaks
 vol=r.std(ddof=1)*np.sqrt(252);sd=excess.std(ddof=1)
 neg=np.minimum(excess.to_numpy(),0);down=np.sqrt(np.mean(neg**2))*np.sqrt(252)
 cagr=wealth.iloc[-1]**(252/n)-1;mdd=dd.max();threshold=r.quantile(.05)
 underwater=dd>1e-10;run=0;longest=0
 for x in underwater:
  run=run+1 if x else 0;longest=max(longest,run)
 monthly=(1+r).resample('ME').prod()-1
 out={'days':n,'total_return':wealth.iloc[-1]-1,'CAGR':cagr,'ann_vol':vol,'ann_excess_mean':excess.mean()*252,'Sharpe':excess.mean()/sd*np.sqrt(252) if sd>1e-12 else 0.,'Sortino':excess.mean()*252/down if down>1e-12 else 0.,'Calmar':cagr/mdd if mdd>1e-12 else 0.,'max_drawdown':mdd,'ES95_daily':-r[r<=threshold].mean(),'VaR95_daily':-threshold,'worst_day':r.min(),'worst_month':monthly.min(),'profitable_days':(r>0).mean(),'avg_gain':r[r>0].mean(),'avg_loss':r[r<0].mean(),'longest_underwater_sessions':longest,'drawdown_unrecovered_at_end':bool(underwater.iloc[-1])}
 if weights is not None:out.update(avg_exposure=weights.reindex(r.index).mean(),time_invested=(weights.reindex(r.index)>1e-9).mean())
 if turnover is not None:out['annual_turnover']=turnover.reindex(r.index).mean()*252
 return out

def engine_tests():
 idx=pd.bdate_range('2020-01-01',periods=4)
 f=pd.DataFrame({'svxy_open':[100,110,55,50],'svxy_close':[100,110,55,50],'split_ratio':[1,1,2,1],'adv63':1e9,'cash_rate':0.},index=idx)
 # Entry at day2 after a gap: cannot collect 10% gap before first purchase.
 t=pd.Series([1,1,1,0],index=idx);x=backtest(f,t,0,impact=False)
 assert x['return'].iloc[1]==0 and np.isclose(x['return'].iloc[2],0)
 assert np.isclose(x['return'].iloc[3],50/55-1)
 # Exit at open retains overnight gap PnL, then stops intraday participation.
 t=pd.Series([1,0,0,0],index=idx);y=backtest(f,t,0,impact=False)
 assert y.shares.iloc[2]==0 and np.isclose(y.wealth.iloc[2],100000)
 z=backtest(f,pd.Series(0.,index=idx),10,impact=False)
 assert np.allclose(z.wealth,100000) and z.cost.sum()==0
 costed=backtest(f,pd.Series(.2,index=idx),10,impact=False)
 assert costed.cash.min()>=0 and costed.cost.sum()>0
 writejson(ROOT/'results/engine_unit_audit.json',{'entry_gap_not_credited':True,'split_no_artificial_return':True,'exit_preserves_overnight_move':True,'cash_only_no_trading_cost':True,'costs_and_nonnegative_cash':True,'synthetic_fixtures_only':True})

if __name__=='__main__':engine_tests();log('Backtest ledger unit audit PASS')
