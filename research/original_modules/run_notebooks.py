from common import *
import nbformat
from nbclient import NotebookClient

BOOT='''from pathlib import Path
import sys, json
ROOT=Path.cwd()
if ROOT.name=='notebooks': ROOT=ROOT.parent
sys.path.insert(0,str(ROOT/'src'))
from common import ROOT, CONFIG, readjson
import pandas as pd, numpy as np
'''
def run():
 specs=[
 ('00_environment_and_design','Environment and locked research design',[
  "import pandas, numpy, scipy, statsmodels, arch, alpaca\nprint('Required analytics imports verified')\nprint(CONFIG['sample'])\nprint(readjson(ROOT/'checkpoints/00_methodology_lock.json'))",
  "print('Retrospective chronological holdout; raw market coverage was inspected in technical audits.')\nprint('All performance is hypothetical. No orders submitted.')"]),
 ('01_data_and_contract_audit','Data, dividends and individual futures contracts',[
  "market=pd.read_csv(ROOT/'data/clean/market.csv',index_col=0,parse_dates=True)\ncurve=pd.read_csv(ROOT/'data/clean/curve.csv',index_col=0,parse_dates=True)\nprimary=curve.loc['2018-03-01':]\nassert primary[['F1','F2']].notna().all().all()\nassert (pd.to_datetime(primary.expiry1)>primary.index).all()\nprint(readjson(ROOT/'results/data_quality.json'))",
  "div=pd.read_csv(ROOT/'data/clean/spy_dividends_reconciled.csv')\nassert len(div)==43\nprint(readjson(ROOT/'results/dividend_reconciliation.json'))\nprint(pd.read_csv(ROOT/'results/futures_transitions.csv').head(6).to_string(index=False))"]),
 ('02_forecasts_and_signal_diagnostics','Sequential forecasts and exploratory signal evidence',[
  "from forecast import ewma\nf=pd.read_csv(ROOT/'data/clean/features.csv',index_col=0,parse_dates=True)\nr=f.spy_logreturn.to_numpy();recomputed=ewma(r)*f.horizon_sessions*365/30\nassert np.allclose(recomputed[1:],f.ewma_var.iloc[1:],equal_nan=True)\n# Prefix check: future appended returns cannot change earlier EWMA values.\nassert np.allclose(ewma(r[:800]),ewma(r)[:800],equal_nan=True)\nprint(pd.read_csv(ROOT/'results/forecast_comparison.csv').round(5).to_string(index=False))",
  "print(pd.read_csv(ROOT/'results/garch_fit_log.csv').tail(4).to_string(index=False))\nprint(pd.read_csv(ROOT/'results/signal_predictive_tests.csv').head(10).round(4).to_string(index=False))\nprint('Forward labels crossing split boundaries are purged. Signal tests are exploratory.')"]),
 ('03_portfolio_backtest_and_selection','Raw-price ledger and locked validation selection',[
  "from engine import backtest,signals,engine_tests\nengine_tests()\nf=pd.read_csv(ROOT/'data/clean/features.csv',index_col=0,parse_dates=True).loc['2018-03-01':]\nchoice=readjson(ROOT/'results/selection_lock.json');model=choice['model']\ncomputed=backtest(f,signals(f)[model],choice['cost_bps'])\nsaved=pd.read_csv(ROOT/'results'/('ledger_'+model+'.csv'),index_col=0,parse_dates=True)\nassert np.max(abs(computed.wealth-saved.wealth))<1e-7\nprint('Selected model:',model,'; ledger replay verified')\nprint(computed.loc['2020-03-12':'2020-03-17',['return','trade_notional','cost','cash','shares','wealth']].round(4).to_string())",
  "print(pd.read_csv(ROOT/'results/performance.csv').query(\"period=='test'\")[['model','CAGR','ann_vol','Sharpe','max_drawdown']].round(4).to_string(index=False))\nprint('Selection was locked on validation; no final-test reselection.')"]),
 ('04_inference_and_multiple_testing','HAC, BH/BY and uncertainty',[
  "from analyze import hac_mean,rf_returns\nfrom statsmodels.stats.multitest import multipletests\nf=pd.read_csv(ROOT/'data/clean/features.csv',index_col=0,parse_dates=True).loc['2018-03-01':]\nmodel=readjson(ROOT/'results/selection_lock.json')['model']\nl=pd.read_csv(ROOT/'results'/('ledger_'+model+'.csv'),index_col=0,parse_dates=True)\ntests=pd.read_csv(ROOT/'results/confirmatory_tests.csv')\na=hac_mean((l['return']-rf_returns(f)).loc['2025-01-01':],'greater')\nassert np.isclose(a['p'],tests.query(\"family=='A' and model==@model\").iloc[0].p)\nfor family,g in tests.groupby('family'):\n assert np.allclose(multipletests(g.p,method='fdr_by')[1],g.BY_p)\nprint(tests[tests.model==model][['family','mean','t','p','BH_p','BY_p']].round(6).to_string(index=False))",
  "print(readjson(ROOT/'results/final_conclusion.json'))\nprint('Significant nonlinear regression intercepts do not establish investable alpha. No family A/B discoveries.')"]),
 ('05_robustness_stress_and_capacity','Fixed robustness and tail-risk evaluations',[
  "s=pd.read_csv(ROOT/'results/cost_delay_sensitivity.csv')\nprint(s[s.period=='test'][['scenario','CAGR','Sharpe','max_drawdown','ann_excess_mean']].round(4).to_string(index=False))\nprint(pd.read_csv(ROOT/'results/historical_stress.csv')[['event','total_return','max_drawdown','exposure_before_event']].round(4).to_string(index=False))",
  "g=pd.read_csv(ROOT/'results/hypothetical_gaps.csv')\nassert np.allclose(g.instant_portfolio_loss,g.SVXY_allocation*g.instant_SVXY_loss)\nprint(g.to_string(index=False))\nprint(pd.read_csv(ROOT/'results/capacity.csv')[['AUM','CAGR','max_order_ADV_fraction','execution_conclusion']].round(4).to_string(index=False))"]),
 ('06_paper_preview_and_final_audit','Authenticated read-only paper preview and final conclusion',[
  "p=readjson(ROOT/'results/paper_dry_run.json')\nassert p['mode']=='DRY_RUN_ONLY' and p['orders_submitted']==0\nassert p['paper_endpoint_verified'] and p['snapshot_and_public_source_freshness_verified']\n# Do not expose even simulated account holdings in a portable notebook.\nprint({k:p[k] for k in ['mode','signal_date','model','target_weight','status','orders_submitted']})\nprint('Preview becomes stale after the next completed session; no order function enabled.')",
  "from reproduce import run as reproduce\nreproduce()\nprint('Full frozen numerical replay verified. No network or credentials needed.')\nprint(readjson(ROOT/'results/final_conclusion.json')['recommendation'])"])]
 kernel=ROOT/'checkpoints/jupyter_data/kernels/fin7053-project';kernel.mkdir(parents=True,exist_ok=True)
 writejson(kernel/'kernel.json',{'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],'display_name':'FIN7053 project','language':'python','env':{'PYTHONPATH':str(WORKSPACE/'outputs/feasibility_audit/python_packages'),'MPLCONFIGDIR':str(ROOT/'checkpoints/mpl'),'IPYTHONDIR':str(ROOT/'checkpoints/ipython')}})
 os.environ['JUPYTER_PATH']=str(ROOT/'checkpoints/jupyter_data')
 receipts=[]
 for stem,title,codes in specs:
  cells=[nbformat.v4.new_markdown_cell('# '+title+'\n\nExecuted on actual saved research outputs. Hypothetical investment performance; no orders. Source code lives in src/.')]+[nbformat.v4.new_code_cell(BOOT)]+[nbformat.v4.new_code_cell(code) for code in codes]
  nb=nbformat.v4.new_notebook(cells=cells,metadata={'kernelspec':{'name':'fin7053-project','display_name':'FIN7053 project','language':'python'}})
  NotebookClient(nb,timeout=180,kernel_name='fin7053-project',shutdown_kernel='immediate',resources={'metadata':{'path':str(ROOT/'notebooks')}}).execute()
  p=ROOT/'notebooks'/(stem+'.ipynb');nbformat.write(nb,p);again=nbformat.read(p,as_version=4);nbformat.validate(again)
  assert not any(o.get('output_type')=='error' for c in again.cells if c.cell_type=='code' for o in c.get('outputs',[]))
  receipts.append({'notebook':p.name,'code_cells':sum(c.cell_type=='code' for c in nb.cells),'executed':True,'reopened_and_validated':True,'error_outputs':0})
  log('Notebook executed and verified: '+stem)
 writejson(ROOT/'results/notebook_execution_audit.json',receipts)
 checkpoint('09_notebooks_verified',{'executed_notebooks':len(receipts),'errors':0})

if __name__=='__main__':run()
