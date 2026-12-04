"""Retrospective FIN7053 course diagnostics; never modify original research results.

Set FIN7053_AUDIT_INPUT_ROOT to an authorized original data/ledger directory.
Outputs only aggregate tables under results/course_mastery. No selection takes place.
"""
from pathlib import Path
import os,json,hashlib
import pandas as pd,numpy as np,statsmodels.api as sm
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests
from common import ROOT,CONFIG,readjson,writejson
from engine import metrics,backtest,signals
from analyze import rf_returns,PERIODS
OUT=ROOT/'results/course_mastery'
PERIOD_MAP={**PERIODS,'full':('2018-03-01',CONFIG['cutoff'])}

def inputs():
    """Read licensed inputs from an explicitly supplied private directory."""
    base=Path(os.environ.get('FIN7053_AUDIT_INPUT_ROOT',str(ROOT))).expanduser()
    f=pd.read_csv(base/'data/clean/features.csv',index_col=0,parse_dates=True)
    assert f.index.is_unique and f.index.is_monotonic_increasing
    assert str(f.index[-1].date())==CONFIG['cutoff']
    led={n:pd.read_csv(base/f'results/ledger_{n}.csv',index_col=0,parse_dates=True) for n in CONFIG['active_models']+['cash','SVXY_20','SVXY_100']}
    return base,f,led

def active_statistics(r,b):
    """Conventional active IR and tracking error, both based on the same active returns."""
    z=pd.concat([r.rename('r'),b.rename('b')],axis=1).dropna();a=z.r-z.b;te=float(a.std(ddof=1)*np.sqrt(252))
    return {'ann_active_mean':float(a.mean()*252),'tracking_error':te,'benchmark_relative_IR':float(a.mean()*252/te) if te>1e-12 else np.nan,'n':len(z)}

def regression(y,X):
    """HAC(22) coefficient uncertainty. All inputs are decimal daily returns."""
    d=pd.concat([y.rename('y'),X],axis=1).dropna()
    fit=sm.OLS(d.y,sm.add_constant(d.drop(columns='y'),has_constant='add')).fit(cov_type='HAC',cov_kwds={'maxlags':22})
    return fit,d

def risk_and_factors(base,f,led):
    rf=rf_returns(f);returns={n:l['return'] for n,l in led.items()};returns['SPY_total_return']=f.spy_return.loc['2018-03-01':]
    risks=[];active=[];regs=[];residual=[];covariances=[]
    for period,(a,b) in PERIOD_MAP.items():
        market=(f.spy_return-rf).rename('market_excess').loc[a:b]
        for name,r0 in returns.items():
            r=r0.loc[a:b];m=metrics(r,rf);wealth=(1+r).cumprod();hwm=wealth.cummax().clip(lower=1)
            risks.append({'period':period,'model':name,**m,'skewness':r.skew(),'excess_kurtosis':r.kurt(),'HWM_end_rebased':hwm.iloc[-1],'sample_start':str(r.index[0].date()),'sample_end':str(r.index[-1].date())})
            for bench in ['SVXY_20','SPY_total_return','cash']:
                active.append({'period':period,'model':name,'benchmark':bench,**active_statistics(r,returns[bench].loc[a:b])})
            if name=='cash':continue # An excess-cash regression is degenerate, not an alpha claim.
            fit,d=regression(r-rf.reindex(r.index),market.to_frame())
            ci=fit.conf_int(alpha=.05)
            for term in fit.params.index:
                annual=252 if term=='const' else 1
                regs.append({'period':period,'portfolio':name,'factor_model':'CAPM_SPY','term':term,'estimate_daily_or_beta':fit.params[term],'estimate_annual_alpha_or_beta':fit.params[term]*annual,'HAC_SE':fit.bse[term],'HAC_t':fit.tvalues[term],'raw_p':fit.pvalues[term],'CI95_low':ci.loc[term,0]*annual,'CI95_high':ci.loc[term,1]*annual,'n':len(d),'R2':fit.rsquared,'sample_start':str(d.index[0].date()),'sample_end':str(d.index[-1].date()),'inference':'supplementary HAC22; no new corrected discoveries'})
            rv=float(fit.resid.std(ddof=int(fit.df_model)+1)*np.sqrt(252))
            residual.append({'period':period,'portfolio':name,'ann_CAPM_alpha':fit.params['const']*252,'ann_residual_volatility':rv,'lecture_alpha_over_residual_vol_IR':fit.params['const']*252/rv if rv>1e-12 else np.nan,'note':'Lecture Week2 p14 alpha/residual-risk convention; differs from benchmark-relative active IR.'})
        z=pd.DataFrame({'SPY':f.spy_return,'SVXY':f.svxy_return,'cash':rf}).loc[a:b].dropna()
        for x in z:
            for y in z:covariances.append({'period':period,'asset1':x,'asset2':y,'ann_covariance':z[x].cov(z[y])*252,'correlation':z[x].corr(z[y])})
    pd.DataFrame(risks).to_csv(OUT/'risk_metrics.csv',index=False)
    pd.DataFrame(active).to_csv(OUT/'active_metrics.csv',index=False)
    pd.DataFrame(regs).to_csv(OUT/'CAPM_coefficients.csv',index=False)
    pd.DataFrame(residual).to_csv(OUT/'residual_risk_and_lecture_IR.csv',index=False)
    pd.DataFrame(covariances).to_csv(OUT/'covariance_correlation.csv',index=False)
    # FF5 + UMD uncertainty for all actual portfolios, original available factor snapshot only.
    def parse(name,cols):
        rows=[]
        for line in (base/'data/external'/name).read_text().splitlines():
            v=line.split(',')
            if len(v)==len(cols)+1 and len(v[0].strip())==8 and v[0].strip().isdigit():rows.append([pd.to_datetime(v[0].strip(),format='%Y%m%d')]+[float(x)/100 for x in v[1:]])
        return pd.DataFrame(rows,columns=['date']+cols).set_index('date')
    ff=parse('F-F_Research_Data_5_Factors_2x3_daily.csv',['MKT','SMB','HML','RMW','CMA','RF']).join(parse('F-F_Momentum_Factor_daily.csv',['UMD']),how='inner').loc[:'2026-09-30']
    rows=[]
    for period,(a,b) in PERIOD_MAP.items():
        for name,r in returns.items():
            if name=='cash':continue
            y=(r-ff.RF.reindex(r.index)).loc[a:b];fit,d=regression(y,ff[['MKT','SMB','HML','RMW','CMA','UMD']].loc[a:b]);ci=fit.conf_int()
            for term in fit.params.index:
                scale=252 if term=='const' else 1
                rows.append({'period':period,'portfolio':name,'term':term,'estimate_annual_alpha_or_beta':fit.params[term]*scale,'HAC_SE_daily_or_beta':fit.bse[term],'HAC_t':fit.tvalues[term],'raw_p':fit.pvalues[term],'CI95_low':ci.loc[term,0]*scale,'CI95_high':ci.loc[term,1]*scale,'residual_ann_vol':fit.resid.std(ddof=int(fit.df_model)+1)*np.sqrt(252),'n':len(d),'R2':fit.rsquared,'sample_start':str(d.index[0].date()),'sample_end':str(d.index[-1].date()),'note':'Descriptive FF5+UMD, French RF; no alpha-based selection'})
    pd.DataFrame(rows).to_csv(OUT/'FF5_momentum_coefficients.csv',index=False)

def inference(f,led):
    """Verify original p-values, report previously omitted SE/CI without changing originals."""
    old=pd.read_csv(ROOT/'results/confirmatory_tests.csv');summ=[];detail=[];rf=rf_returns(f);w=signals(f.loc['2018-03-01':]);cost=readjson(ROOT/'results/selection_lock.json')['cost_bps']
    for fam,g in old.groupby('family'):
        for method,col in [('bonferroni','Bonferroni_p'),('fdr_bh','BH_p'),('fdr_by','BY_p')]:assert np.allclose(multipletests(g.p,method=method)[1],g[col])
        summ.append({'family':fam,'n_hypotheses':len(g),'raw_p_lt_05':int((g.p<.05).sum()),'Bonferroni':int((g.Bonferroni_p<=.05).sum()),'BH':int((g.BH_p<=.05).sum()),'BY':int((g.BY_p<=.05).sum()),'role':'Original locked holdout tests; not supplementary selection'})
    for row in old.itertuples():
        r=led[row.model]['return'].loc['2025-01-01':];ct=rf.reindex(r.index)
        if row.family=='A':y=r-ct;X=pd.DataFrame(index=y.index)
        elif row.family=='B':
            a=backtest(f.loc['2018-03-01':],w[row.model]*row.candidate_scale,cost)['return'];b=backtest(f.loc['2018-03-01':],w.curve_stress*row.control_scale,cost)['return'];y=(a-b).loc['2025-01-01':];X=pd.DataFrame(index=y.index)
        else:
            y=r-ct;m=(f.spy_return-rf).reindex(r.index);X=pd.DataFrame({'market':m,'downside':np.minimum(m,0)})
        if y.std()<1e-14:se=0.;low=high=float(y.mean());status='degenerate self-comparison'
        else:
            fit,_=regression(y,X);se=float(fit.bse['const']);low,high=fit.conf_int().loc['const'];assert np.isclose(fit.params['const'],row.mean)
            assert np.isclose(fit.tvalues['const'],row.t);status='PASS original effect and t reproduced'
        detail.append({'family':row.family,'model':row.model,'daily_effect':row.mean,'annual_arithmetic_effect':row.mean*252,'HAC_SE_daily':se,'HAC_t':row.t,'raw_p':row.p,'Bonferroni_p':row.Bonferroni_p,'BH_p':row.BH_p,'BY_p':row.BY_p,'CI95_annual_low':low*252,'CI95_annual_high':high*252,'CI_convention':'two-sided95%, including original one-sided familyA p','n':row.n,'status':status})
    pd.DataFrame(summ).to_csv(OUT/'multiple_testing_summary.csv',index=False);pd.DataFrame(detail).to_csv(OUT/'original_hypothesis_uncertainty.csv',index=False)

def sizing_mvo_costs(base,f,led):
    """Verify constraints, equity covariance diagnostics, MVO and cost accounting."""
    from scipy.optimize import minimize_scalar
    dev=f.loc['2018-03-01':'2022-12-31'];rf=rf_returns(f);ex=pd.DataFrame({'SPY':dev.spy_return,'SVXY':dev.svxy_return}).sub(rf,axis=0).dropna()
    mu=ex.mean().to_numpy()*252;S=ex.cov().to_numpy()*252
    def var(a):w=np.array([1-a,a]);return w@S@w
    def sr(a):w=np.array([1-a,a]);return (w@mu)/np.sqrt(var(a))
    mv=minimize_scalar(var,bounds=(0,1),method='bounded');ms=minimize_scalar(lambda a:-sr(a),bounds=(0,1),method='bounded')
    a_mv=min([0.,float(mv.x),1.],key=var);a_sr=max([0.,float(ms.x),1.],key=sr)
    inv=np.linalg.solve(S,np.ones(2));uncon=inv/inv.sum();ref=readjson(ROOT/'results/supplementary/mean_variance_dev.json')
    assert np.allclose(uncon,ref['min_variance_unconstrained_risky_weights_SPY_SVXY'])
    assert abs(a_sr-ref['tangency_long_only_SVXY_share_of_risky'])<.0051
    assert np.allclose([1-a_mv,a_mv],ref['min_variance_long_only_risky_weights_SPY_SVXY'],atol=1e-5)
    draws=np.loadtxt(ROOT/'results/supplementary/mv_bootstrap_draws.csv',delimiter=',')
    # Independently vectorized 201-weight search with original circular-block seed/order.
    rng=np.random.default_rng(7053);arr=ex.to_numpy();n=len(arr);grid=np.linspace(0,1,201);ws=np.column_stack([1-grid,grid]);rep=[]
    for _ in range(1000):
        starts=rng.integers(0,n,int(np.ceil(n/22)));idx=np.concatenate([(np.arange(22)+v)%n for v in starts])[:n];z=arr[idx];m=z.mean(axis=0)*252;cov=np.cov(z,rowvar=False)*252
        scores=(ws@m)/np.sqrt(np.einsum('ij,jk,ik->i',ws,cov,ws));rep.append(grid[int(np.argmax(scores))])
    assert np.allclose(rep,draws)
    writejson(OUT/'optimization_verification.json',{'sample':'development only','mean_vector':mu.tolist(),'covariance':S.tolist(),'max_Sharpe_risky_weights':[1-a_sr,a_sr],'min_variance_long_only_risky_weights':[1-a_mv,a_mv],'min_variance_unconstrained_risky_weights':uncon.tolist(),'independent_continuous_optimizer_matches_original_grid':True,'bootstrap_1000_draws_independently_reproduced':True,'cash_warning':'Unrestricted cash implies pure cash minimum variance absent required return; risky mixes only.','CVXPY':'Not necessary for a one-dimensional bounded quadratic; scipy optimizer independently checks solution.'})
    cov=[]
    z=dev[['spy_return','svxy_return']].dropna()
    for a in np.linspace(0,1,201):
        r=(1-a)*z.spy_return+a*z.svxy_return;cov.append({'SVXY_weight':a,'SPY_weight':1-a,'ann_excess_mean':(r-rf.reindex(r.index)).mean()*252,'ann_vol':r.std()*np.sqrt(252),'Sharpe':(r-rf.reindex(r.index)).mean()/(r-rf.reindex(r.index)).std()*np.sqrt(252)})
    pd.DataFrame(cov).to_csv(OUT/'development_risky_mix_frontier.csv',index=False)
    checks=[];f0=f.loc['2018-03-01':];weights=signals(f0)
    for name,l in led.items():
        if name in CONFIG['active_models']:
            assert weights[name].between(0,.2).all();assert l.target_weight.between(0,.2).all()
        assert (l.cash>=-1e-7).all() and (l.shares>=-1e-7).all();assert np.allclose(l.wealth,l.cash+l.shares*l.closing_price)
        assert np.allclose(l.cost,l.trade_notional.abs()*l.cost_bps/10000)
        checks.append({'model':name,'nonnegative_cash_shares':True,'mark_to_market_identity':True,'cost_turnover_identity':True,'target_cap_applies':name in CONFIG['active_models'],'max_ending_exposure':l.ending_weight.max(),'max_ADV_participation':l.participation_ADV.max(),'liquidity_role':'Historical1% ADV screen, not a hard engine trade rejection'})
    pd.DataFrame(checks).to_csv(OUT/'constraint_accounting_verification.csv',index=False)
    cost=[]
    for name in CONFIG['active_models']+['SVXY_20']:
        gross=backtest(f0,weights[name],0,impact=False)
        for period,(a,b) in PERIOD_MAP.items():
            net=led[name].loc[a:b];g=gross.loc[a:b]
            cost.append({'model':name,'period':period,'gross_CAGR':metrics(g['return'])['CAGR'],'net_CAGR':metrics(net['return'])['CAGR'],'annual_turnover':(net.trade_notional.abs()/net.opening_wealth).mean()*252,'total_cost_dollars_full_history_path':net.cost.sum(),'note':'Gross rerun has no trading costs; differences include wealth/rebalancing compounding. ETF internal fees already in prices.'})
    pd.DataFrame(cost).to_csv(OUT/'gross_net_turnover.csv',index=False)

def run():
    OUT.mkdir(parents=True,exist_ok=True);base,f,led=inputs();risk_and_factors(base,f,led);inference(f,led);sizing_mvo_costs(base,f,led)
    writejson(OUT/'core_audit_complete.json',{'original_selected':'hist_vrp','original_lock_sha256':hashlib.sha256((ROOT/'research_lock.json').read_bytes()).hexdigest(),'new_strategy_selection':False,'diagnostics_only':True})
    print('Course risk, factors, inference, optimization and accounting diagnostics PASS')
if __name__=='__main__':run()
