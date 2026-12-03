import unittest,sys,json,hashlib
from pathlib import Path
import pandas as pd,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from engine import backtest,signals
class ResearchTests(unittest.TestCase):
    def test_entry_gap_and_split_accounting(self):
        i=pd.bdate_range('2020-01-01',periods=3)
        f=pd.DataFrame({'svxy_open':[100,110,55],'svxy_close':[100,110,55],'split_ratio':[1,1,2],'adv63':1e9,'cash_rate':0},index=i)
        l=backtest(f,pd.Series(.2,index=i),0,impact=False)
        np.testing.assert_allclose(l.wealth,100000)
        self.assertEqual(l.shares.iloc[2],2*l.shares.iloc[1])
    def test_selected_gate_has_no_curve_filter(self):
        f=pd.DataFrame({'slope':[-1,-1],'stress_ok':[False,False],'hist_vrp':[.01,-.01],'ewma_vrp':0.,'garch_vrp':0.,'svxy_vol63':.5})
        np.testing.assert_allclose(signals(f).hist_vrp,[.2,0])
    def test_original_lock_and_engine_bytes(self):
        m=json.loads((ROOT/'research/original_source_sha256.json').read_text())
        for p in ['research_lock.json','src/engine.py','src/forecast.py','src/analyze.py','src/robustness.py']:
            self.assertEqual(hashlib.sha256((ROOT/p).read_bytes()).hexdigest(),m[p])
if __name__=='__main__':unittest.main()
