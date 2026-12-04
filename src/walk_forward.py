"""Repeated chronological FIXED-SPECIFICATION diagnostics, pre-holdout only.

No optimized parameters or strategy winners are selected. This is not the lecture's
full optimize-then-test WFO experiment. Same fixed policy across train/test windows.
Rolling and anchored share test windows and therefore identical OOS returns here.
"""
from pathlib import Path
import pandas as pd,numpy as np
from common import ROOT,CONFIG,writejson
from course_audit import inputs,OUT
from engine import metrics
from analyze import rf_returns

def windows(kind,start='2018-03-01',stop='2025-01-01',train_months=12,test_months=3):
    """Half-open calendar intervals; omit partial test windows beyond2024."""
    base=pd.Timestamp(start);limit=pd.Timestamp(stop);test_start=base+pd.DateOffset(months=train_months)
    step=train_months+test_months if kind=='standard' else test_months
    if kind not in ['rolling','anchored','standard']:raise ValueError('Unknown window method')
    while test_start+pd.DateOffset(months=test_months)<=limit:
        train_start=base if kind=='anchored' else test_start-pd.DateOffset(months=train_months)
        yield train_start,test_start,test_start+pd.DateOffset(months=test_months)
        test_start+=pd.DateOffset(months=step)

def wfe(train_sr,test_sr):
    """Never treat a negative/zero IS Sharpe as a meaningful WFE denominator."""
    if not np.isfinite(train_sr) or train_sr<=0:return np.nan,'undefined_nonpositive_IS'
    return test_sr/train_sr,'unstable_small_positive_IS' if train_sr<.10 else 'defined'

def run():
    OUT.mkdir(parents=True,exist_ok=True);base,f,led=inputs();rf=rf_returns(f)
    rs={n:l['return'].loc[:'2024-12-31'] for n,l in led.items()};rs['SPY_total_return']=f.spy_return.loc['2018-03-01':'2024-12-31']
    rows=[]
    for method in ['standard','anchored','rolling']:
        for fold,(a,b,c) in enumerate(windows(method),1):
            for name,r in rs.items():
                tr=r[(r.index>=a)&(r.index<b)];te=r[(r.index>=b)&(r.index<c)]
                assert tr.index.max()<te.index.min() and te.index.max()<pd.Timestamp('2025-01-01')
                tm=metrics(tr,rf);om=metrics(te,rf);ratio,status=wfe(tm['Sharpe'],om['Sharpe'])
                rows.append({'method':method,'fold':fold,'model':name,'train_start':str(tr.index.min().date()),'train_end':str(tr.index.max().date()),'test_start':str(te.index.min().date()),'test_end':str(te.index.max().date()),'train_n':len(tr),'test_n':len(te),'train_excess_Sharpe':tm['Sharpe'],'test_excess_Sharpe':om['Sharpe'],'train_ann_excess_mean':tm['ann_excess_mean'],'test_ann_excess_mean':om['ann_excess_mean'],'test_CAGR':om['CAGR'],'WFE':ratio,'WFE_status':status,'successful_OOS_window':bool(om['ann_excess_mean']>1e-12),'parameters_reselected':False,'boundary_accounting':'Continuous original policy ledger retains existing shares, costs, cash and one-session lag; no strategy switches.'})
    d=pd.DataFrame(rows);d.to_csv(OUT/'walk_forward_windows.csv',index=False);summary=[]
    for (method,name),g in d.groupby(['method','model'],sort=False):
        summary.append({'method':method,'model':name,'n_windows':len(g),'positive_excess_windows':int(g.successful_OOS_window.sum()),'consistency_ratio':g.successful_OOS_window.mean(),'average_OOS_Sharpe':g.test_excess_Sharpe.mean(),'average_OOS_ann_excess_mean':g.test_ann_excess_mean.mean(),'mean_WFE_defined':g.WFE.mean(),'median_WFE_defined':g.WFE.median(),'n_WFE_defined':g.WFE.notna().sum(),'n_WFE_nonpositive_IS':(g.WFE_status=='undefined_nonpositive_IS').sum(),'n_WFE_small_positive_IS':(g.WFE_status=='unstable_small_positive_IS').sum(),'status':'Retrospective fixed-spec diagnostic, no independent inference or selection'})
    pd.DataFrame(summary).to_csv(OUT/'walk_forward_summary.csv',index=False)
    log=pd.read_csv(ROOT/'results/garch_fit_log.csv');log['date']=pd.to_datetime(log.date);log=log[log.date<'2025-01-01'];stability=[]
    for year,g in log.groupby(log.date.dt.year):
        for parameter in ['omega','alpha','beta','persistence']:
            z=g[parameter].dropna();stability.append({'year':year,'parameter':parameter,'n':len(z),'mean':z.mean(),'std':z.std(),'min':z.min(),'max':z.max(),'fallback_count':int(g.fallback.sum()),'role':'Existing sequential monthly GARCH parameters, no refit or model tuning'})
    pd.DataFrame(stability).to_csv(OUT/'garch_parameter_stability.csv',index=False)
    writejson(OUT/'walk_forward_scope.json',{'holdout_used':False,'rule_selection_performed':False,'optimization_performed':False,'new_strategy_created':False,'original_full_selection_WFO_existed':False,'procedures':'12month train,3month test; rolling3month step; anchored growing train; standard15month step','successful_window':'positive net mean excess return over original cash proxy, tolerance1e-12','WFE':'ratio of excess Sharpe, NA if IS<=0; positiveIS<0.10 flagged; report mean and median with denominator counts','fold_independence':'Not assumed; market and training dependence remain','comparison_warning':'Anchored and rolling OOS windows identical because rules never reselected. Training statistics and WFE differ only.','scope_limitation':'Demonstrates repeated sequential evaluation of fixed specifications. Does not claim the lecture optimize-then-test parameter search was conducted.','contamination':'All history already examined; original hist_vrp choice used2023–2024validation, later than many diagnostic windows. OOS means chronologically after the paired training window, not selection-unbiased fresh evidence.','parameters':'All gate/window/sizing constants unchanged. GARCH parameter stability summarized from original log.'})
    print('Pre-holdout fixed-spec windows written:',len(d),'rows; no new selection')
if __name__=='__main__':run()
