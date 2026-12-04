"""Rebuild all original sequential forecasts from authorized frozen market/curve inputs.

The original forecast.py runs in a temporary isolated project directory. No original
checkpoint, data file, result or research lock is overwritten. No network call.
"""
from pathlib import Path
import tempfile,subprocess,shutil,os,sys,json
import pandas as pd,numpy as np
from common import ROOT,writejson
from course_audit import inputs,OUT

def run():
    base,old,_=inputs()
    with tempfile.TemporaryDirectory(prefix='fin7053-forecast-') as td:
        p=Path(td)
        for d in ['src','results','checkpoints','data/clean','data/raw']:(p/d).mkdir(parents=True,exist_ok=True)
        for n in ['common.py','forecast.py']:shutil.copy2(ROOT/'src'/n,p/'src'/n)
        shutil.copy2(ROOT/'research_lock.json',p/'research_lock.json')
        for n in ['market.csv','curve.csv']:shutil.copy2(base/'data/clean'/n,p/'data/clean'/n)
        shutil.copy2(base/'data/raw/calendar.json',p/'data/raw/calendar.json')
        env=os.environ.copy();env['MPLCONFIGDIR']=str(p/'checkpoints/mpl');env['IPYTHONDIR']=str(p/'checkpoints/ipython')
        process=subprocess.run([sys.executable,str(p/'src/forecast.py')],env=env,capture_output=True,text=True)
        if process.returncode:raise RuntimeError('Sequential forecast reconstruction failed; inspect local environment dependencies')
        new=pd.read_csv(p/'data/clean/features.csv',index_col=0,parse_dates=True);checks=[]
        for col in ['hist_var','ewma_var','garch_var','hist_vrp','ewma_vrp','garch_vrp','rv5','rv63','svxy_vol63','adv63','horizon_sessions','realized_forward_var']:
            a=new[col].to_numpy();b=old[col].to_numpy();diff=float(np.nanmax(abs(a-b)));ok=bool(np.allclose(a,b,rtol=1e-8,atol=1e-10,equal_nan=True));checks.append({'column':col,'max_abs_difference':diff,'passed':ok})
        assert all(x['passed'] for x in checks),'Forecast reconstruction differs from original'
        assert np.array_equal(new.stress_ok.to_numpy(),old.stress_ok.to_numpy())
        log=pd.read_csv(p/'results/garch_fit_log.csv')
        # Metamorphic prefix check: removing later market observations cannot change earlier forecasts.
        for filename in ['market.csv','curve.csv']:
            z=pd.read_csv(p/'data/clean'/filename,index_col=0,parse_dates=True).loc[:'2022-12-31'];z.to_csv(p/'data/clean'/filename,index_label='date')
        (p/'checkpoints/02_forecasts_verified.json').unlink()
        process=subprocess.run([sys.executable,str(p/'src/forecast.py')],env=env,capture_output=True,text=True)
        if process.returncode:raise RuntimeError('Prefix forecast reconstruction failed')
        prefix=pd.read_csv(p/'data/clean/features.csv',index_col=0,parse_dates=True)
        for col in ['hist_var','ewma_var','garch_var','hist_vrp','ewma_vrp','garch_vrp']:
            assert np.allclose(prefix[col],new.loc[prefix.index,col],rtol=1e-8,atol=1e-10,equal_nan=True),'Future market data altered prefix forecast'
        writejson(OUT/'forecast_reconstruction.json',{'checks':checks,'monthly_GARCH_fits':len(log),'fallbacks':int(log.fallback.sum()),'original_sequential_source_used_unchanged':True,'network_calls':0,'original_files_overwritten':0,'new_forecasting_specifications':0,'truncated_market_history_prefix_check':True,'calendar_limitation':'Both reconstructions condition on the frozen exchange calendar. Historical as-of calendar revisions/publication times are not independently established.','scope':'Rebuild from frozen cleaned market, curve and exchange calendar; independent source-market reacquisition not claimed.'})
    print('All sequential forecasts rebuilt and matched; original outputs unchanged')
if __name__=='__main__':run()
