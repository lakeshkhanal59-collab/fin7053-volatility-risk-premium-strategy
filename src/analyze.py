from common import *
from engine import *
from forecast import ewma
import pandas as pd,numpy as np,statsmodels.api as sm
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests

PERIODS={'development':('2018-03-01','2022-12-31'),'validation':('2023-01-01','2024-12-31'),'test':('2025-01-01',CONFIG['cutoff'])}
def loadfeatures():return pd.read_csv(ROOT/'data/clean/features.csv',index_col=0,parse_dates=True)
def rf_returns(f,zero=False):
 return pd.Series(0.,index=f.index) if zero else f.cash_rate.clip(lower=0).fillna(0)*f.index.to_series().diff().dt.days.fillna(1)/365
def hac_mean(x,alternative='two-sided'):
 x=pd.Series(x).dropna().astype(float)
 if len(x)<30 or x.std()<1e-14:return {'mean':float(x.mean()),'t':0.,'p':1.,'n':len(x)}
 z=sm.OLS(x.to_numpy(),np.ones((len(x),1))).fit(cov_type='HAC',cov_kwds={'maxlags':min(22,len(x)//4)})
 t=float(z.tvalues[0]);p=float(norm.sf(t) if alternative=='greater' else 2*norm.sf(abs(t)))
 return {'mean':float(x.mean()),'t':t,'p':p,'n':len(x)}

def diagnostics(f):
 # No strategy selection or diagnostics inspect final-test return outcomes here.
 training=f.loc[:'2024-12-31'].copy();forecasts=[];comparisons=[];predictive=[];quantiles=[]
 for period,(start,end) in list(PERIODS.items())[:2]:
  x=training.loc[start:end];valid=x[pd.to_datetime(x.label_end)<=pd.Timestamp(end)].dropna(subset=['realized_forward_var'])
  for model in ['hist','ewma','garch']:
   y=valid.realized_forward_var.clip(lower=1e-12);v=valid[model+'_var'].clip(lower=1e-12)
   q=np.log(v)+y/v
   forecasts.append({'period':period,'model':model,'n':len(y),'RMSE_variance':np.sqrt(np.mean((v-y)**2)),'MAE_variance':np.mean(abs(v-y)),'QLIKE':q.mean(),'forecast_bias':(v-y).mean(),'correlation':v.corr(y)})
   if model!='hist':
    loss=(np.log(v)+y/v)-(np.log(valid.hist_var)+y/valid.hist_var)
    comparisons.append({'period':period,'model_vs_hist':model,**hac_mean(loss),'interpretation':'Negative mean means lower QLIKE than historical forecast; HAC accounts for overlap.'})
  # Signals dated t predict next-open intraday returns, or 21-session forward holdings.
  x=training.loc[start:end].copy();factor=x.split_ratio.cumprod();cc=x.svxy_close*factor;oo=x.svxy_open*factor
  for h in [1,21]:
   target=cc.shift(-h)/oo.shift(-1)-1
   for signal in ['hist_vrp','ewma_vrp','garch_vrp','slope','vix']:
    pair=pd.concat([x[signal],target.rename('future')],axis=1).dropna()
    fit=sm.OLS(pair.future,sm.add_constant(pair[[signal]])).fit(cov_type='HAC',cov_kwds={'maxlags':22})
    predictive.append({'period':period,'horizon_sessions':h,'signal':signal,'n':len(pair),'coefficient':fit.params[signal],'HAC_t':fit.tvalues[signal],'raw_p':fit.pvalues[signal],'correlation':pair[signal].corr(pair.future),'exploratory':True})
    # Quantile edges estimated on development data only, reused in validation.
    edges=np.unique(np.quantile(training.loc['2018-03-01':'2022-12-31',signal].dropna(),[0,.2,.4,.6,.8,1]));edges[0]=-np.inf;edges[-1]=np.inf
    pair['quantile']=pd.cut(pair[signal],edges,labels=False)
    for q,g in pair.groupby('quantile'):quantiles.append({'period':period,'horizon':h,'signal':signal,'quantile':int(q)+1,'n':len(g),'mean_forward_return':g.future.mean(),'median_forward_return':g.future.median(),'worst_forward_return':g.future.min()})
 pd.DataFrame(forecasts).to_csv(ROOT/'results/forecast_comparison.csv',index=False)
 pd.DataFrame(comparisons).to_csv(ROOT/'results/forecast_loss_tests.csv',index=False)
 pd.DataFrame(predictive).to_csv(ROOT/'results/signal_predictive_tests.csv',index=False)
 pd.DataFrame(quantiles).to_csv(ROOT/'results/signal_quantiles.csv',index=False)

def research():
 if (ROOT/'checkpoints/04_selection_locked.json').exists():log('Reusing locked validation selection');return
 engine_tests();f=loadfeatures().loc[:'2024-12-31'];diagnostics(f)
 cost=readjson(ROOT/'results/cost_calibration.json')['one_way_base_bps']
 w=signals(f);rf=rf_returns(f);ledgers={};summary=[]
 f=f.loc['2018-03-01':];w=w.reindex(f.index)
 for name in w:
  l=backtest(f,w[name],cost);ledgers[name]=l
  l.to_csv(ROOT/'results'/('pretest_ledger_'+name+'.csv'),index_label='date')
  for period,(start,end) in list(PERIODS.items())[:2]:
   x=l.loc[start:end];m=metrics(x['return'],rf,x.ending_weight,x.trade_notional.abs()/x.opening_wealth);m.update(model=name,period=period,total_cost=x.cost.sum(),trade_count=int((x.trade_notional.abs()>.01).sum()));summary.append(m)
 # Frictionless SPY total-return benchmark is clearly labeled.
 for period,(start,end) in list(PERIODS.items())[:2]:summary.append({**metrics(f.spy_return.loc[start:end],rf),'model':'SPY_total_return','period':period})
 table=pd.DataFrame(summary);table.to_csv(ROOT/'results/pretest_performance.csv',index=False)
 val=table[(table.period=='validation')&table.model.isin(CONFIG['active_models'])].copy()
 eligible=val[(val.ann_excess_mean>0)&(val.max_drawdown<=.15)&(val.time_invested*val.days>=30)]
 if eligible.empty:chosen='cash';reason='No eligible validation candidate.'
 else:
  top=eligible.Sharpe.max();near=eligible[eligible.Sharpe>=top-.10]
  complexity=['vol_target','contango','hist_vrp','ewma_vrp','garch_vrp','ewma_curve','garch_curve','stress_only','curve_stress','ewma_curve_stress','garch_curve_stress','ewma_dynamic','garch_dynamic']
  chosen=min(near.model,key=lambda n:complexity.index(n));reason='Least complex eligible model within 0.10 validation net Sharpe of best.'
 # Freeze every risk match before final-test outcomes are calculated.
 vstart,vend=PERIODS['validation'];control=ledgers['curve_stress'].loc[vstart:vend,'return'];passive=ledgers['SVXY_100'].loc[vstart:vend,'return']
 ratios={}
 for name in CONFIG['active_models']:
  vol=ledgers[name].loc[vstart:vend,'return'].std()
  ratios[name]={'curve_stress_scale':float(np.clip(vol/control.std(),0,1)) if control.std()>0 else 0.,'passive_scale':float(np.clip(vol/passive.std(),0,1)) if passive.std()>0 else 0.}
 # No strategy can increase the control beyond its predefined exposure; clipping explicitly disclosed.
 choice={'model':chosen,'reason':reason,'cost_bps':cost,'risk_match_scales':ratios,'validation_ranking':val.sort_values('Sharpe',ascending=False).to_dict('records'),'selection_period':'2023–2024 only','holdout_results_not_examined':True,'risk_match_note':'Scale is ratio of validation realized volatilities, bounded [0,1]. If control lower-risk than candidate, matching clips and is imperfect; test realized volatilities must be reported.'}
 writejson(ROOT/'results/selection_lock.json',choice)
 checkpoint('04_selection_locked',{'selected_model':chosen,'sha256':hashlib.sha256((ROOT/'results/selection_lock.json').read_bytes()).hexdigest(),'validation_only':True})
 log('VALIDATION SELECTION LOCKED: '+chosen+'; holdout remains unopened')

def confirmatory():
 assert (ROOT/'checkpoints/04_selection_locked.json').exists()
 if (ROOT/'checkpoints/05_holdout_evaluated.json').exists():log('Reusing completed one-time final test');return
 f=loadfeatures().loc['2018-03-01':];selection=readjson(ROOT/'results/selection_lock.json');cost=selection['cost_bps'];w=signals(f);rf=rf_returns(f)
 chosen=selection['model']
 if chosen!='cash':
  w['validation_scaled_passive']=selection['risk_match_scales'][chosen]['passive_scale']
  w['validation_scaled_curve_stress']=w['curve_stress']*selection['risk_match_scales'][chosen]['curve_stress_scale']
 ledgers={};summary=[]
 for name in w:
  l=backtest(f,w[name],cost);ledgers[name]=l;l.to_csv(ROOT/'results'/('ledger_'+name+'.csv'),index_label='date')
  for period,(start,end) in {**PERIODS,'full':('2018-03-01',CONFIG['cutoff'])}.items():
   x=l.loc[start:end];m=metrics(x['return'],rf,x.ending_weight,x.trade_notional.abs()/x.opening_wealth);m.update(model=name,period=period,total_cost=x.cost.sum(),trade_count=int((x.trade_notional.abs()>.01).sum()),max_ADV_participation=x.participation_ADV.max());summary.append(m)
 for period,(start,end) in {**PERIODS,'full':('2018-03-01',CONFIG['cutoff'])}.items():summary.append({**metrics(f.spy_return.loc[start:end],rf),'model':'SPY_total_return','period':period})
 pd.DataFrame(summary).to_csv(ROOT/'results/performance.csv',index=False)
 testidx=f.loc['2025-01-01':].index;tests=[];control=ledgers['curve_stress']['return'];cash=rf
 for name in CONFIG['active_models']:
  r=ledgers[name]['return'].reindex(testidx);cash_test=cash.reindex(testidx)
  a=hac_mean(r-cash_test,'greater');tests.append({'family':'A','model':name,**a,'direction':'greater'})
  vstart,vend=PERIODS['validation'];candidate_val_vol=ledgers[name].loc[vstart:vend,'return'].std();control_val_vol=ledgers['curve_stress'].loc[vstart:vend,'return'].std()
  scale=selection['risk_match_scales'][name]['curve_stress_scale'];candidate_scale=min(1.,control_val_vol/candidate_val_vol) if candidate_val_vol>0 else 0.
  controlr=backtest(f,w['curve_stress']*scale,cost)['return']
  candidatere=backtest(f,w[name]*candidate_scale,cost)['return']
  b=hac_mean(candidatere.reindex(testidx)-controlr.reindex(testidx));tests.append({'family':'B','model':name,**b,'direction':'two-sided','control_scale':scale,'candidate_scale':candidate_scale,'control_test_vol':controlr.reindex(testidx).std()*np.sqrt(252),'candidate_test_vol':candidatere.reindex(testidx).std()*np.sqrt(252)})
  market=f.spy_return.reindex(testidx)-cash_test;X=pd.DataFrame({'market':market,'downside':np.minimum(market,0)},index=testidx)
  fit=sm.OLS(r-cash_test,sm.add_constant(X)).fit(cov_type='HAC',cov_kwds={'maxlags':22})
  tests.append({'family':'C','model':name,'mean':fit.params['const'],'t':fit.tvalues['const'],'p':fit.pvalues['const'],'n':len(r),'market_beta':fit.params['market'],'downside_increment':fit.params['downside'],'direction':'two-sided'})
 t=pd.DataFrame(tests);corrected=[]
 for family,g in t.groupby('family'):
  g=g.copy();g['rank']=g.p.rank(method='min');m=len(g);harmonic=sum(1/k for k in range(1,m+1));g['BH_critical_5pct']=g['rank']*.05/m;g['BY_critical_5pct']=g['rank']*.05/(m*harmonic)
  for method,label in [('fdr_bh','BH'),('fdr_by','BY'),('bonferroni','Bonferroni')]:
   rej,padj,_,_=multipletests(g.p,alpha=.05,method=method);g[label+'_p']=padj;g[label+'_reject_5pct']=rej
   if label in ['BH','BY']:
    for level in [.01,.10]:g[label+'_reject_'+str(level)]=padj<=level
  corrected.append(g)
 t=pd.concat(corrected).sort_values(['family','p']);t.to_csv(ROOT/'results/confirmatory_tests.csv',index=False)
 chosen=selection['model'];r=ledgers[chosen]['return'].reindex(testidx);excess=(r-rf.reindex(testidx)).to_numpy()
 rng=np.random.default_rng(7053);n=len(excess);means=[]
 for _ in range(1000):
  starts=rng.integers(0,n,size=int(np.ceil(n/22)));sample=np.concatenate([excess[(np.arange(22)+i)%n] for i in starts])[:n];means.append(sample.mean()*252)
 ci=np.quantile(means,[.025,.975]);perf=pd.DataFrame(summary);p=perf[(perf.model==chosen)&(perf.period=='test')].iloc[0]
 b=t[(t.family=='B')&(t.model==chosen)]
 gate=chosen!='cash' and p.ann_excess_mean>0 and p.max_drawdown<=.15 and len(b)>0 and b.iloc[0]['mean']>0 and b.iloc[0].BY_p<=.05
 conclusion={'selected_model':chosen,'test_metrics':p.to_dict(),'annualized_excess_mean_bootstrap_95pct':ci.tolist(),'incremental_BY_p':float(b.iloc[0].BY_p) if len(b) else None,'preliminary_deployment_gate_passed':bool(gate),'recommendation':'Research/paper-trading candidate only; robust incremental edge not established.' if not gate else 'Statistical gate passed; cost/delay stress checks still required.','bootstrap':'1000 circular moving-block resamples, block 22 sessions, fixed seed7053; reflects sample variation, not all model-selection uncertainty.','holdout_note':'Retrospective historical holdout after validation-only model lock; raw market coverage previously viewed during technical audits.'}
 writejson(ROOT/'results/final_conclusion.json',conclusion)
 checkpoint('05_holdout_evaluated',{'selected_model':chosen,'once_only':True,'BY_incremental_p':conclusion['incremental_BY_p']})
 log('Final holdout evaluated once under locked selection; recommendation saved')

if __name__=='__main__':
 import sys
 research() if len(sys.argv)<2 or sys.argv[1]=='research' else confirmatory()
