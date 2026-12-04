"""Meaningful synthetic diagnostics. No market-data download or broker calls."""
import unittest,sys
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
from course_audit import active_statistics,regression
from walk_forward import windows,wfe
from paper_trading.execution_metrics import measure_execution
from paper_trading.trader import validate_liquidity,SafetyError
class Tests(unittest.TestCase):
    def test_active_risk_definition(self):
        x=pd.Series([.01,-.02,.03,.04]);b=pd.Series([.005,-.01,.02,.03]);m=active_statistics(x,b);a=x-b
        self.assertAlmostEqual(m['tracking_error'],a.std()*np.sqrt(252));self.assertAlmostEqual(m['benchmark_relative_IR'],a.mean()/a.std()*np.sqrt(252))
        self.assertTrue(np.isnan(active_statistics(x,x)['benchmark_relative_IR']))
    def test_lecture_ratio_differs_from_active_IR(self):
        rng=np.random.default_rng(1);m=pd.Series(rng.normal(0,.01,300));y=.0003+.4*m+pd.Series(rng.normal(0,.002,300));f,d=regression(y,m.rename('market').to_frame())
        self.assertAlmostEqual(f.params['market'],.4,delta=.04);self.assertEqual(len(d),300)
    def test_folds_exclude_holdout(self):
        for mode in ['standard','rolling','anchored']:
            w=list(windows(mode));self.assertGreater(len(w),3)
            for a,b,c in w:self.assertLess(a,b);self.assertLess(b,c);self.assertLessEqual(c,pd.Timestamp('2025-01-01'))
            for old,new in zip(w,w[1:]):self.assertLessEqual(old[2],new[1])
        self.assertTrue(all(a==pd.Timestamp('2018-03-01') for a,b,c in windows('anchored')))
    def test_WFE_handles_sign_and_small_denominators(self):
        self.assertTrue(np.isnan(wfe(-1,2)[0]));self.assertTrue(np.isnan(wfe(0,2)[0]));self.assertEqual(wfe(.05,1)[1],'unstable_small_positive_IS');self.assertEqual(wfe(2,1)[0],.5)
    def test_liquidity_guard(self):
        self.assertEqual(validate_liquidity(100,10000),.01)
        for size,adv in [(101,10000),(0,0),(-1,1),(10,float('nan'))]:
            with self.assertRaises(SafetyError):validate_liquidity(size,adv)
    def setup_order(self,side='buy',price=50.04):
        return dict(side=side,target_qty=400,arrival_bid=49.99,arrival_ask=50.01,arrival_time='2026-01-02T14:30:00Z',fills=[{'qty':400,'price':price,'time':'2026-01-02T14:31:00Z','fill_id':'one'}],market_vwap=50.02)
    def test_buy_sell_IS_signs(self):
        buy=measure_execution(**self.setup_order());sell=measure_execution(**self.setup_order('sell',49.96))
        self.assertAlmostEqual(buy['implementation_shortfall_bps'],8);self.assertAlmostEqual(sell['implementation_shortfall_bps'],8);self.assertAlmostEqual(buy['price_shortfall_dollars'],16)
        self.assertAlmostEqual(buy['VWAP_slippage_bps'],(50.04-50.02)/50.02*10000)
    def test_weighted_partial_fills_and_opportunity(self):
        kw=self.setup_order();kw['fills'][0]['qty']=100
        x=measure_execution(**kw);self.assertEqual(x['remaining_qty'],300);self.assertIsNone(x['total_shortfall_dollars'])
        x=measure_execution(**kw,end_mark=50.1,explicit_fees=1);self.assertAlmostEqual(x['total_shortfall_dollars'],35)
    def test_duplicate_and_prearrival_fill_blocked(self):
        kw=self.setup_order();kw['fills']*=2
        with self.assertRaises(ValueError):measure_execution(**kw)
        kw=self.setup_order();kw['fills'][0]['time']='2026-01-02T14:29:00Z'
        with self.assertRaises(ValueError):measure_execution(**kw)
    def test_no_VWAP_invented(self):
        kw=self.setup_order();kw['market_vwap']=None;self.assertIsNone(measure_execution(**kw)['VWAP_slippage_bps'])
    def test_no_fill_no_price_measurement(self):
        kw=self.setup_order();kw['fills']=[];x=measure_execution(**kw);self.assertEqual(x['executed_qty'],0);self.assertIsNone(x['implementation_shortfall_bps'])

class LeakageTests(unittest.TestCase):
    def test_future_holdout_returns_cannot_change_preholdout_windows(self):
        import tempfile
        from unittest.mock import patch
        import walk_forward as wf
        idx=pd.bdate_range('2018-03-01','2026-11-24');r=pd.Series(np.sin(np.arange(len(idx)))*.005+.0001,index=idx)
        f=pd.DataFrame({'spy_return':r,'cash_rate':.02},index=idx)
        led={'hist_vrp':pd.DataFrame({'return':r},index=idx)}
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            with patch.object(wf,'inputs',return_value=(None,f,led)),patch.object(wf,'OUT',Path(a)):wf.run()
            poisoned=f.copy();poisoned.loc['2025-01-01':,'spy_return']=.8;alter={'hist_vrp':led['hist_vrp'].copy()};alter['hist_vrp'].loc['2025-01-01':,'return']=-.8
            with patch.object(wf,'inputs',return_value=(None,poisoned,alter)),patch.object(wf,'OUT',Path(b)):wf.run()
            for name in ['walk_forward_windows.csv','walk_forward_summary.csv']:
                pd.testing.assert_frame_equal(pd.read_csv(Path(a)/name),pd.read_csv(Path(b)/name))

if __name__=='__main__':unittest.main()
