from common import *
from analyze import *
import pandas as pd,numpy as np

def run():
 f=loadfeatures();valid=f.loc['2025-01-01':].dropna(subset=['realized_forward_var']);out=[]
 for model in ['hist','ewma','garch']:
  y=valid.realized_forward_var.clip(lower=1e-12);v=valid[model+'_var'].clip(lower=1e-12)
  out.append({'period':'test','model':model,'n':len(y),'RMSE_variance':np.sqrt(np.mean((v-y)**2)),'MAE_variance':np.mean(abs(v-y)),'QLIKE':(np.log(v)+y/v).mean(),'forecast_bias':(v-y).mean(),'correlation':v.corr(y)})
 old=pd.read_csv(ROOT/'results/forecast_comparison.csv');old=old[old.period!='test'];pd.concat([old,pd.DataFrame(out)]).to_csv(ROOT/'results/forecast_comparison.csv',index=False)
 choice=readjson(ROOT/'results/selection_lock.json')['model'];ledger=pd.read_csv(ROOT/'results'/('ledger_'+choice+'.csv'),index_col=0,parse_dates=True);rf=rf_returns(f)
 annual=[]
 for year,g in ledger.groupby(ledger.index.year):
  m=metrics(g['return'],rf,g.ending_weight)
  # Fixed-rule chronological stability, not another round of parameter optimization.
  prior=ledger.loc[ledger.index<pd.Timestamp(year,1,1)].tail(504)
  train_sr=metrics(prior['return'],rf).get('Sharpe',np.nan)
  m.update(year=year,previous_2yr_Sharpe=train_sr,WFE_Sharpe_ratio=m['Sharpe']/train_sr if np.isfinite(train_sr) and train_sr>0 else np.nan,interpretation='Fixed-rule yearly forward slice; selection uses 2023–2024, so validation slices are not an untouched selected-strategy test.')
  annual.append(m)
 pd.DataFrame(annual).to_csv(ROOT/'results/yearly_forward_stability.csv',index=False)
 # Correlation and skewness diagnostics do not create additional confirmatory discoveries.
 rows=[]
 for start,end,period in [('2018-03-01','2022-12-31','development'),('2023-01-01','2024-12-31','validation'),('2025-01-01',CONFIG['cutoff'],'test')]:
  x=ledger['return'].loc[start:end];m=f.spy_return.reindex(x.index);e=x-rf.reindex(x.index)
  rows.append({'period':period,'return_skewness':x.skew(),'excess_kurtosis':x.kurt(),'SPY_return_correlation':x.corr(m),'linear_market_beta':x.cov(m)/m.var(),'positive_market_beta':x[m>0].cov(m[m>0])/m[m>0].var(),'negative_market_beta':x[m<0].cov(m[m<0])/m[m<0].var(),'VIX_change_correlation':x.corr(f.vix.pct_change().reindex(x.index))})
 pd.DataFrame(rows).to_csv(ROOT/'results/exposure_diagnostics.csv',index=False)
 # Explicit design registry includes unsuccessful models and every sensitivity.
 definitions=[]
 descriptions={'cash':'Treasury-yield cash proxy, no SVXY','SVXY_100':'Daily 100% SVXY, tail-risk benchmark','SVXY_20':'Daily fixed 20% SVXY','vol_target':'4% annual volatility target, max20%, no predictive gate','contango':'20% if F2>F1','hist_vrp':'20% if VIX^2 exceeds HV21 expected30-day variance','ewma_vrp':'20% if EWMA VRP>0','garch_vrp':'20% if GARCH VRP>0','ewma_curve':'EWMA VRP>0 and contango','garch_curve':'GARCH VRP>0 and contango','stress_only':'20% if all stress limits pass','curve_stress':'20% if contango and stress limits pass','ewma_curve_stress':'EWMA VRP>0, contango, stress limits','garch_curve_stress':'GARCH VRP>0, contango, stress limits','ewma_dynamic':'EWMA combined gates and volatility sizing','garch_dynamic':'GARCH combined gates and volatility sizing','validation_scaled_passive':'Passive SVXY allocation scaled using selected validation volatility','validation_scaled_curve_stress':'Curve+stress allocation scaled using selected validation volatility','SPY_total_return':'Frictionless SPY total-return benchmark, dividends reinvested at ex-date close'}
 for model,description in descriptions.items():definitions.append({'model':model,'definition':description,'confirmatory_active':model in CONFIG['active_models'],'selected':model==choice,'decision':'Selected research candidate' if model==choice else 'Reported, not selected'})
 pd.DataFrame(definitions).to_csv(ROOT/'results/strategy_definitions.csv',index=False)
 dictionary=[('date','NYSE session date','Alpaca calendar','No future information in signals'),('spy_return','Decimal total return','Raw close + reconciled ex-date distribution','Benchmark assumes close reinvestment'),('spy_logreturn','Natural log(1+spy_return)','Derived','Used to avoid mechanical ex-dividend gaps'),('svxy_open/close','USD raw trade prices','Alpaca SIP','Split ledger updates share counts explicitly'),('svxy_volume','Shares/day','Alpaca SIP','Dollar ADV uses raw price times raw volume'),('split_ratio','New shares / old shares','Alpaca corporate actions','Known effective-date event, no artificial PnL'),('vix','Annualized percent volatility','Cboe daily index CSV','Convert to decimal before squaring'),('vvix','Index points','Cboe daily CSV','Exploratory unused auxiliary input'),('F1/F2','VX settlement in index points','Individual Cboe monthly futures contracts','Contemporaneous unadjusted settlements'),('expiry1/expiry2','Monthly expiration dates','Verified actual contract dates','Expiring morning contract excluded at close'),('slope','F2/F1-1','Derived','Carry proxy, not guaranteed return'),('cash_rate','Annual decimal yield','Lagged FRED DGS3MO','ACT/365 cash proxy, no broker-yield claim'),('hist/ewma/garch_var','Annual variance','Sequential forecasting','Sum forecast daily variances over30 calendar days times365/30'),('hist/ewma/garch_vrp','Annual variance difference','VIX^2 minus forecast variance','Estimated proxy; no direct option VRP trade'),('realized_forward_var','Ex-post annual variance','Forward sum of squared log returns','Evaluation label only, never a trading input'),('stress_ok','Boolean','Known VIX and trailing RV','No full-sample percentile thresholds'),('svxy_vol63','Annualized return std','Trailing63 corrected SVXY daily returns','Position sizing only'),('adv63','USD/day','Trailing63 raw dollar volume','Lagged one session in execution cost engine')]
 pd.DataFrame(dictionary,columns=['field','units','source','treatment']).to_csv(ROOT/'docs/data_dictionary.csv',index=False)
 checkpoint('08_analysis_complete',{'forecast_test_rows':len(valid),'yearly_slices':len(annual),'definitions':len(definitions)})

if __name__=='__main__':run()
