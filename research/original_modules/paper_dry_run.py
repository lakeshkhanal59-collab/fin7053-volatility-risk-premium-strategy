"""Read-only paper portfolio preview. This module has no order submission function."""
from common import *
import pandas as pd,numpy as np,requests,io
from zoneinfo import ZoneInfo
from datetime import datetime,timedelta

def run():
 s=session();paper='https://paper-api.alpaca.markets';account=alpaca_get(s,'/v2/account',host=paper)
 assert account['status']=='ACTIVE' and not account['trading_blocked']
 asset=alpaca_get(s,'/v2/assets/SVXY',host=paper);assert asset['tradable'] and asset['status']=='active'
 clock=alpaca_get(s,'/v2/clock',host=paper);now=pd.Timestamp(clock['timestamp']).tz_convert('America/New_York')
 cal=alpaca_get(s,'/v2/calendar',{'start':str((now-pd.Timedelta(days=120)).date()),'end':str((now+pd.Timedelta(days=65)).date())},host=paper)
 days=pd.DatetimeIndex(pd.to_datetime([x['date'] for x in cal]))
 completed=[]
 for row in cal:
  end=pd.Timestamp(row['date']+' '+row['close'],tz='America/New_York')
  if end+pd.Timedelta(minutes=20)<now:completed.append(pd.Timestamp(row['date']))
 signaldate=max(completed);signalstr=str(signaldate.date())
 # This research archive is frozen; fail safely rather than automatically extending the locked test.
 f=pd.read_csv(ROOT/'data/clean/features.csv',index_col=0,parse_dates=True)
 if f.index[-1]!=signaldate:raise RuntimeError('Stored feature snapshot stale. Refresh forward paper inputs separately; do not extend/reselect the frozen research test.')
 # Independently verify most recent completed daily SIP bars exist.
 r=alpaca_get(s,'/v2/stocks/SPY/bars',{'timeframe':'1Day','start':str((signaldate-pd.Timedelta(days=7)).date()),'end':(now.tz_convert('UTC')-pd.Timedelta(minutes=20)).isoformat(),'feed':'sip','adjustment':'raw','limit':100})
 bars=pd.DataFrame(r.get('bars') or []);dates=pd.to_datetime(bars.t,utc=True).dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')
 assert signalstr in set(dates)
 # Fresh public closing index and individual futures files must reproduce the frozen signal date.
 v=requests.get('https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv',timeout=30);v.raise_for_status();v=pd.read_csv(io.StringIO(v.text));v['date']=pd.to_datetime(v.DATE);assert signaldate in set(v.date)
 row=f.loc[signaldate];assert abs(float(v.loc[v.date==signaldate,'CLOSE'].iloc[0])-row.vix)<.0001
 for key in ['expiry1','expiry2']:
  expiry=str(pd.Timestamp(row[key]).date());u='https://cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX/VX_'+expiry+'.csv';rr=requests.get(u,timeout=30);rr.raise_for_status();ff=pd.read_csv(io.StringIO(rr.text));ff['date']=pd.to_datetime(ff['Trade Date']);assert signaldate in set(ff.date)
  expected=row.F1 if key=='expiry1' else row.F2;assert np.isclose(float(ff.loc[ff.date==signaldate,'Settle'].iloc[0]),expected)
 choice=readjson(ROOT/'results/selection_lock.json')['model'];from engine import signals
 weight=float(signals(f)[choice].loc[signaldate]);assert 0<=weight<=.20
 holdings=alpaca_get(s,'/v2/positions',host=paper)
 svxy=next((x for x in holdings if x['symbol']=='SVXY'),None)
 current_qty=float(svxy['qty']) if svxy else 0.
 # A reference sleeve, not an instruction to rebalance the user's entire account.
 sleeve=min(100000.,float(account['cash'])+(float(svxy['market_value']) if svxy else 0.))
 assert sleeve>=0
 estimate_price=float(row.svxy_close);target_qty=sleeve*weight/estimate_price
 nextsession=days[days>signaldate][0];openrow=next(x for x in cal if x['date']==str(nextsession.date()))
 planned_open=pd.Timestamp(openrow['date']+' '+openrow['open'],tz='America/New_York')
 eligible_window=planned_open-pd.Timedelta(minutes=5)<=now<planned_open
 key=hashlib.sha256((signalstr+choice+str(weight)).encode()).hexdigest()
 statepath=ROOT/'checkpoints/paper_preview_state.json';previous=readjson(statepath) if statepath.exists() else {}
 preview={'mode':'DRY_RUN_ONLY','paper_endpoint_verified':True,'account_active':True,'asset_tradable':True,'signal_date':signalstr,'model':choice,'target_weight':weight,'reference_sleeve_dollars':sleeve,'reference_price_last_close':estimate_price,'current_SVXY_shares':current_qty,'estimated_target_shares':target_qty,'estimated_change_shares':target_qty-current_qty,'order_window_ET':str(planned_open),'in_preopen_window':bool(eligible_window),'status':'PREVIEW_READY_NO_ORDERS' if eligible_window else 'OUTSIDE_PREOPEN_WINDOW_NO_ORDERS','snapshot_and_public_source_freshness_verified':True,'duplicate_preview':previous.get('idempotency_key')==key,'orders_submitted':0,'capital_recommendation':'Unsupported by research gate; no automated order path enabled.','limitations':'Static verified research snapshot; a later completed session will trigger stale-data failure until a separately audited forward refresh. Quotes used for research are delayed SIP. Estimated share quantities use last close, not guaranteed next-open prices.'}
 writejson(ROOT/'results/paper_dry_run.json',preview);writejson(statepath,{'idempotency_key':key,'date':signalstr,'orders_submitted':0})
 checkpoint('07_paper_dry_run_verified',{'paper_only':True,'no_orders':True,'fresh_inputs':True,'window_status':preview['status']})
 log('Paper dry run verified; status='+preview['status']+'; orders=0')
 print(json.dumps(preview,indent=2))

if __name__=='__main__':run()
