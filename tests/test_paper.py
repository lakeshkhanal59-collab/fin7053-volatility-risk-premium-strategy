"""Synthetic tests only: no credentials, network, or actual orders."""
import unittest,tempfile,sys
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from paper_trading.trader import *
class FakeBroker:
    def __init__(self):self.sent=[];self.paper_verified=True;self.orders={}
    def get(self,path,params=None,**kwargs):return self.orders.get(params['client_order_id']) if params else None
    def submit(self,payload):self.sent.append(payload);return {'status':'accepted'}
class Tests(unittest.TestCase):
    def test_signal_matches_locked_units(self):
        r=np.linspace(-.01,.01,21);x=signal(r,20,21)
        self.assertAlmostEqual(x['forecast_annual_variance'],np.var(r,ddof=1)*21*365/30);self.assertEqual(x['target_weight'],.2)
        self.assertEqual(signal(r,1,21)['target_weight'],0)
    def test_bad_data_blocked(self):
        for r,v,h in [([0]*20,20,21),([float('nan')]*21,20,21),([0]*21,-1,21),([0]*21,20,0)]:
            with self.assertRaises(SafetyError):signal(r,v,h)
    def test_unrelated_SVXY_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            t=Trader(FakeBroker(),d)
            with self.assertRaises(SafetyError):t.reconcile([{'symbol':'SVXY','qty':'10'}])
            self.assertEqual(t.reconcile([{'symbol':'SPY','qty':'10'}]),0)
    def test_real_endpoint_blocked(self):
        with patch.dict(os.environ,{'APCA_API_BASE_URL':'https://api.alpaca.markets'}):
            with self.assertRaises(SafetyError):Broker()
    def test_explicit_authorization_before_preview(self):
        with tempfile.TemporaryDirectory() as d:
            t=Trader(FakeBroker(),d)
            with self.assertRaises(SafetyError):t.run(True)
    def test_preview_never_submits(self):
        with tempfile.TemporaryDirectory() as d:
            b=FakeBroker();t=Trader(b,d)
            with patch.object(t,'preview',return_value={'mode':'PREVIEW_ONLY'}):self.assertEqual(t.run()['mode'],'PREVIEW_ONLY')
            self.assertEqual(b.sent,[])
    def test_mock_order_and_duplicate_prevention(self):
        p={'eligible_window':True,'order':{'symbol':'SVXY','client_order_id':'vrp-test','qty':'2','side':'buy','type':'limit','time_in_force':'opg','limit_price':'100'}}
        with tempfile.TemporaryDirectory() as d:
            b=FakeBroker();t=Trader(b,d)
            with patch.object(t,'preview',return_value=p):
                self.assertEqual(t.run(True,AUTHORIZATION)['orders_submitted'],1)
                with self.assertRaises(SafetyError):t.run(True,AUTHORIZATION)
            self.assertEqual(len(b.sent),1)
    def test_missed_window_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            t=Trader(FakeBroker(),d)
            with patch.object(t,'preview',return_value={'eligible_window':False}):
                with self.assertRaises(SafetyError):t.run(True,AUTHORIZATION)
    def test_fill_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            b=FakeBroker();t=Trader(b,d);t.state.update(last_client_id='x',seen_fill=0)
            b.orders['x']={'filled_qty':'3','filled_avg_price':'100','side':'buy','status':'filled'}
            self.assertEqual(t.reconcile([{'symbol':'SVXY','qty':'3'}]),3)
            self.assertEqual(t.reconcile([{'symbol':'SVXY','qty':'3'}]),3)
    def test_session_weekend_and_early_close(self):
        class Cal:
            def get(self,*args):return [{'date':'2026-11-27','open':'09:30','close':'13:00'},{'date':'2026-11-30','open':'09:30','close':'16:00'}]+[{'date':f'2026-12-{i:02}','open':'09:30','close':'16:00'} for i in range(1,24)]
        _,day,opening,_=sessions(Cal(),datetime(2026,11,28,12,tzinfo=ET));self.assertEqual(day,'2026-11-27');self.assertEqual(opening.day,30)

class DataGuardTests(unittest.TestCase):
    def test_missing_bar_blocks(self):
        class Empty:
            def get(self,*a,**kw):return {'bars':[]}
        with self.assertRaises(SafetyError):latest_inputs(Empty(),datetime(2026,12,3,tzinfo=ET),[],'2026-12-02',21)
    def test_stale_vix_blocks(self):
        day='2026-12-02';now=datetime(2026,12,3,1,tzinfo=ET)
        dates=pd.bdate_range('2026-09-18',day);cal=[{'date':str(d.date()),'open':'09:30','close':'16:00'} for d in dates]
        bars=[{'t':str(d.date())+'T05:00:00Z','c':100+i*.01} for i,d in enumerate(dates)]
        class Data:
            def get(self,path,*a,**kw):return {'corporate_actions':{}} if 'corporate-actions' in path else {'bars':bars}
        class Reply:
            text='DATE,OPEN,HIGH,LOW,CLOSE\n12/01/2026,20,20,20,20\n'
            def raise_for_status(self):pass
        with patch('paper_trading.trader.requests.get',return_value=Reply()):
            with self.assertRaisesRegex(SafetyError,'Stale'):latest_inputs(Data(),now,cal,day,21)
    def test_unknown_ack_never_retried(self):
        class Lost(FakeBroker):
            def submit(self,p):raise SafetyError('Unknown acknowledgement')
        p={'eligible_window':True,'order':{'client_order_id':'lost'}}
        with tempfile.TemporaryDirectory() as d:
            t=Trader(Lost(),d)
            with patch.object(t,'preview',return_value=p):
                with self.assertRaises(SafetyError):t.run(True,AUTHORIZATION)
                with self.assertRaisesRegex(SafetyError,'Duplicate'):t.run(True,AUTHORIZATION)
    def test_pending_fill_blocks_new_trade(self):
        with tempfile.TemporaryDirectory() as d:
            b=FakeBroker();t=Trader(b,d);t.state.update(last_client_id='pending',seen_fill=0)
            b.orders['pending']={'filled_qty':'1','side':'buy','status':'partially_filled','filled_avg_price':'100'}
            with self.assertRaisesRegex(SafetyError,'pending'):t.reconcile([{'symbol':'SVXY','qty':'1'}])

if __name__=='__main__':unittest.main()
