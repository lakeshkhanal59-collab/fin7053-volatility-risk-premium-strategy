"""Replay the frozen experiment. No credentials or network required."""
from common import *
from engine import *
from analyze import hac_mean,rf_returns
import pandas as pd,numpy as np
from statsmodels.stats.multitest import multipletests

def run():
 f=pd.read_csv(ROOT/'data/clean/features.csv',index_col=0,parse_dates=True).loc['2018-03-01':]
 w=signals(f);choice=readjson(ROOT/'results/selection_lock.json');cost=choice['cost_bps'];rows=[]
 selected=choice['model']
 if selected!='cash':
  w['validation_scaled_passive']=choice['risk_match_scales'][selected]['passive_scale']
  w['validation_scaled_curve_stress']=w['curve_stress']*choice['risk_match_scales'][selected]['curve_stress_scale']
 engine_tests()
 for name in w:
  computed=backtest(f,w[name],cost);saved=pd.read_csv(ROOT/'results'/('ledger_'+name+'.csv'),index_col=0,parse_dates=True)
  diff=float(np.max(np.abs(computed.wealth-saved.wealth)));assert diff<1e-7
  rows.append({'model':name,'max_wealth_difference':diff,'passed':True})
 tests=pd.read_csv(ROOT/'results/confirmatory_tests.csv')
 for family,g in tests.groupby('family'):
  padj=multipletests(g.p,method='fdr_by')[1];assert np.allclose(padj,g.BY_p)
 selected=choice['model'];r=pd.read_csv(ROOT/'results'/('ledger_'+selected+'.csv'),index_col=0,parse_dates=True)['return'];rf=rf_returns(f)
 a=hac_mean((r-rf).loc['2025-01-01':],'greater');expected=tests[(tests.family=='A')&(tests.model==selected)].iloc[0];assert np.isclose(a['p'],expected.p)
 manifestpath=ROOT/'checkpoints/data_manifest.json'
 if manifestpath.exists():
  for item in readjson(manifestpath):assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()==item['sha256']
 writejson(ROOT/'results/reproduction_audit.json',{'all_ledgers_reproduced':rows,'BY_families_reproduced':3,'selected_HAC_p_reproduced':True,'network_required':False})
 log('OFFLINE REPRODUCTION PASS: all '+str(len(rows))+' cash/SVXY ledgers, BY families and selected excess-return test')

if __name__=='__main__':run()
