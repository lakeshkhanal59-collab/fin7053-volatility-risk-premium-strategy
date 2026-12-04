"""Prospective hist_vrp paper adapter. Preview by default; no live-money endpoint.

Operational differences: whole-share limit-on-open buys with a 10% price ceiling,
market-on-open sells, no borrowing, no assumed cash interest. The buy ceiling can
cause underinvestment or no fill; it does not replicate the research opening fill.
Only strategy-owned SVXY positions may be traded. HTTP responses stay private.
"""
from __future__ import annotations
import argparse,hashlib,io,json,math,os,sqlite3,time
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import requests
ET=ZoneInfo('America/New_York')
PAPER='https://paper-api.alpaca.markets'
DATA='https://data.alpaca.markets'
AUTHORIZATION='I_AUTHORIZE_THIS_ONE_PAPER_ORDER'

class SafetyError(RuntimeError):pass

def atomic(path:Path,obj:dict):
    """Durably replace private state without emitting account or credential fields."""
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,indent=2,default=str));os.chmod(tmp,0o600)
    with tmp.open('rb') as f:os.fsync(f.fileno())
    os.replace(tmp,path)

class Broker:
    """HTTPS paper-only transport. Errors omit response bodies and request headers."""
    def __init__(self):
        endpoint=os.environ.get('APCA_API_BASE_URL',PAPER).rstrip('/')
        if endpoint!=PAPER:raise SafetyError('Only the exact Alpaca paper endpoint is permitted')
        key=os.environ.get('APCA_API_KEY_ID');secret=os.environ.get('APCA_API_SECRET_KEY')
        if not key or not secret:raise SafetyError('Set private API credential environment variables')
        self.http=requests.Session();self.http.headers.update({'APCA-API-KEY-ID':key,'APCA-API-SECRET-KEY':secret})
        self.paper_verified=False
    def get(self,path,params=None,data=False,missing_ok=False):
        for attempt in range(3):
            try:r=self.http.get((DATA if data else PAPER)+path,params=params,timeout=35,allow_redirects=False)
            except requests.RequestException:raise SafetyError('Read request failed; retry the preview later') from None
            if r.status_code==404 and missing_ok:return None
            if r.status_code==429:time.sleep(2*(attempt+1));continue
            if r.status_code!=200:raise SafetyError(f'Read request rejected: HTTP {r.status_code}')
            return r.json()
        raise SafetyError('Rate limit persisted')
    def verify(self):
        a=self.get('/v2/account')
        if a.get('status')!='ACTIVE' or a.get('trading_blocked') or a.get('account_blocked'):raise SafetyError('Paper account unavailable or blocked')
        self.paper_verified=True;return a
    def submit(self,payload):
        if not self.paper_verified:raise SafetyError('Paper endpoint/account not verified')
        # Never retry POST: a lost acknowledgement is resolved by client-order-ID GET.
        try:r=self.http.post(PAPER+'/v2/orders',json=payload,timeout=35,allow_redirects=False)
        except requests.RequestException:raise SafetyError('Submission outcome unknown; reconcile client ID before retry') from None
        if r.status_code not in (200,201):raise SafetyError(f'Paper order rejected: HTTP {r.status_code}')
        return r.json()

def signal(log_returns, vix, horizon_sessions):
    """Original HV21 ddof=1; annualized variance = var * actual sessions *365/30."""
    r=np.asarray(log_returns,dtype=float)
    if len(r)<21 or not np.isfinite(r[-21:]).all() or not np.isfinite(vix) or vix<=0 or not 15<=horizon_sessions<=25:raise SafetyError('Incomplete signal inputs')
    variance=float(np.var(r[-21:],ddof=1)*horizon_sessions*365/30)
    vrp=(vix/100)**2-variance
    return {'forecast_annual_variance':variance,'vix_annual_variance':(vix/100)**2,'vrp':vrp,'target_weight':.2 if vrp>0 else 0.}

def sessions(broker,now):
    cal=broker.get('/v2/calendar',{'start':str((now-timedelta(days=180)).date()),'end':str((now+timedelta(days=65)).date())})
    done=[c for c in cal if datetime.fromisoformat(c['date']+'T'+c['close']).replace(tzinfo=ET)+timedelta(minutes=20)<now]
    if not done:raise SafetyError('No completed session')
    day=done[-1]['date'];future=[c for c in cal if c['date']>day]
    if not future:raise SafetyError('No future exchange calendar')
    row=future[0];opening=datetime.fromisoformat(row['date']+'T'+row['open']).replace(tzinfo=ET)
    horizon=sum(day<c['date']<=str(datetime.fromisoformat(day).date()+timedelta(days=30)) for c in cal)
    return cal,day,opening,horizon

def latest_inputs(broker,now,cal,day,horizon):
    """Retrieve completed SIP bars, raw SPY plus ex-date cash actions, and dated Cboe VIX.

    Missing action API, bar, session, split-adjustment, or VIX observations block trading.
    Annualization agrees with the historical model; no future outcomes enter the signal.
    """
    start=str(datetime.fromisoformat(day).date()-timedelta(days=120));out={}
    for symbol in ['SPY','SVXY']:
        bars=broker.get(f'/v2/stocks/{symbol}/bars',{'timeframe':'1Day','start':start,'end':(now-timedelta(minutes=20)).isoformat(),'feed':'sip','adjustment':'raw','limit':1000},data=True)
        if bars.get('next_page_token'):raise SafetyError('Unexpected bar pagination')
        df=pd.DataFrame(bars.get('bars') or [])
        if df.empty:raise SafetyError('Missing SIP daily bars')
        df.index=pd.to_datetime(df.t,utc=True).dt.tz_convert(ET).dt.strftime('%Y-%m-%d');df=df.loc[df.index<=day].sort_index()
        expected=[c['date'] for c in cal if start<=c['date']<=day]
        if df.index.has_duplicates or list(df.index)!=expected or (df.c<=0).any():raise SafetyError('Missing or invalid session bars')
        out[symbol]=df
    actions=broker.get('/v1/corporate-actions',{'symbols':'SPY','types':'cash_dividend,forward_split,reverse_split','start':start,'end':day,'limit':1000},data=True)
    if actions.get('next_page_token'):raise SafetyError('Corporate action pagination requires manual review')
    acts=actions.get('corporate_actions',{});spy=out['SPY'];div=pd.Series(0.,index=spy.index);split=pd.Series(1.,index=spy.index)
    for a in acts.get('cash_dividends',[]):
        if a['symbol']=='SPY' and a['ex_date'] in div.index:div.loc[a['ex_date']]+=float(a['rate'])
    for kind in ['forward_splits','reverse_splits']:
        for a in acts.get(kind,[]):
            if a['symbol']=='SPY' and a['ex_date'] in split.index:split.loc[a['ex_date']]*=float(a['new_rate'])/float(a['old_rate'])
    # Cross-check vendor all-adjusted returns; fail rather than silently accept missing actions.
    adjusted=broker.get('/v2/stocks/SPY/bars',{'timeframe':'1Day','start':start,'end':(now-timedelta(minutes=20)).isoformat(),'feed':'sip','adjustment':'all','limit':1000},data=True)
    ab=pd.DataFrame(adjusted.get('bars') or [])
    if ab.empty:raise SafetyError('Missing adjustment cross-check')
    ab.index=pd.to_datetime(ab.t,utc=True).dt.tz_convert(ET).dt.strftime('%Y-%m-%d');ab=ab.loc[ab.index<=day].sort_index()
    if not ab.index.equals(spy.index):raise SafetyError('Adjustment dates disagree')
    tr=(spy.c*split+div)/spy.c.shift(1)-1
    # Vendor dividend convention is approximately equal; >2bps daily discrepancy blocks preview.
    if np.nanmax(abs(tr.to_numpy()-ab.c.pct_change().to_numpy()))>.0002:raise SafetyError('Corporate action reconciliation failed')
    try:
        r=requests.get('https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv',timeout=35);r.raise_for_status()
        v=pd.read_csv(io.StringIO(r.text));v.columns=v.columns.str.strip().str.upper();d=pd.to_datetime(v.DATE).dt.strftime('%Y-%m-%d');rows=v.loc[d==day]
    except Exception:raise SafetyError('Cboe dated VIX retrieval failed') from None
    if len(rows)!=1:raise SafetyError('Stale or duplicate VIX observation')
    svxy=out['SVXY']
    if len(svxy)<63 or 'v' not in svxy or not np.isfinite(svxy[['c','v']].tail(63).to_numpy()).all() or (svxy.v.tail(63)<=0).any():raise SafetyError('Missing63-session dollar-volume history')
    adv=float((svxy.c*svxy.v).tail(63).mean())
    sig=signal(np.log1p(tr.dropna()),float(rows.CLOSE.iloc[0]),horizon)
    sig['SVXY_ADV63_dollars']=adv
    sig.update({'signal_date':day,'reference_price':float(out['SVXY'].c.iloc[-1]),'SPY_SVXY_SIP_complete':True,'SPY_corporate_action_crosscheck':True,'VIX_same_session':True})
    return sig

def validate_liquidity(order_dollars,adv_dollars,maximum_fraction=.01):
    """Prospective1% ADV order guard; a screen, not a guarantee of auction liquidity."""
    if not all(math.isfinite(float(v)) for v in [order_dollars,adv_dollars,maximum_fraction]) or order_dollars<0 or adv_dollars<=0 or maximum_fraction<=0:raise SafetyError('Invalid liquidity inputs')
    if order_dollars/adv_dollars>maximum_fraction:raise SafetyError('Order exceeds1% ADV auction screen; manual execution review required')
    return order_dollars/adv_dollars

class Trader:
    """Explicit position ownership and durable client-ID claims prevent unintended trades."""
    def __init__(self,broker,state_dir):
        self.b=broker;self.path=Path(state_dir);self.path.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.statefile=self.path/'state.json';self.state=json.loads(self.statefile.read_text()) if self.statefile.exists() else {'owned_qty':0.,'last_client_id':None}
    def event(self,kind,**safe):
        with (self.path/'events.jsonl').open('a') as f:f.write(json.dumps({'time':datetime.now(ET).isoformat(),'event':kind,**safe},default=str)+'\n');f.flush();os.fsync(f.fileno())
        os.chmod(self.path/'events.jsonl',0o600)
    def reconcile(self,positions):
        """Reconcile cumulative fills after interruptions; unknown external SVXY blocks trading."""
        cid=self.state.get('last_client_id')
        if cid:
            order=self.b.get('/v2/orders:by_client_order_id',{'client_order_id':cid},missing_ok=True)
            if order:
                filled=float(order.get('filled_qty') or 0);old=float(self.state.get('seen_fill',0));delta=filled-old
                self.state['owned_qty']+=delta*(1 if order['side']=='buy' else -1);self.state['seen_fill']=filled
                self.event('fill_reconciliation',client_order_id=cid,status=order['status'],new_filled_qty=delta,cumulative_filled_qty=filled,cumulative_avg_fill_price=order.get('filled_avg_price'),broker_submitted_at=order.get('submitted_at'))
                atomic(self.statefile,self.state)
                if order['status'] not in ['filled','canceled','expired','rejected']:raise SafetyError('Strategy order still pending; wait and reconcile')
        actual=sum(float(p['qty']) for p in positions if p['symbol']=='SVXY')
        if abs(actual-self.state['owned_qty'])>1e-7:raise SafetyError('Unowned or externally changed SVXY position; do not adopt or liquidate')
        if actual<0:raise SafetyError('Short position disallowed')
        return actual
    def preview(self):
        account=self.b.verify();clock=self.b.get('/v2/clock');now=datetime.fromisoformat(clock['timestamp'].replace('Z','+00:00')).astimezone(ET)
        cal,day,opening,h=sessions(self.b,now)
        asset=self.b.get('/v2/assets/SVXY')
        if not asset.get('tradable') or asset.get('status')!='active':raise SafetyError('SVXY not tradable')
        positions=self.b.get('/v2/positions');qty=self.reconcile(positions)
        orders=self.b.get('/v2/orders',{'status':'open','limit':500})
        if len(orders)>=500:raise SafetyError('Open-order pagination limit reached')
        if any(o['symbol']=='SVXY' for o in orders):raise SafetyError('Existing SVXY order blocks strategy')
        sig=latest_inputs(self.b,now,cal,day,h)
        cash=float(account['cash']);equity=float(account['equity']);available=float(account.get('non_marginable_buying_power',cash))
        if min(cash,equity,available)<0:raise SafetyError('Negative resources disallowed')
        sleeve=min(100000.,cash+qty*sig['reference_price'],equity)
        limit=round(sig['reference_price']*1.10,2)
        target=math.floor(sleeve*sig['target_weight']/limit)
        if abs(qty-round(qty))>1e-7:raise SafetyError('Fractional residual cannot use opening auction')
        delta=target-int(round(qty));validate_liquidity(abs(delta)*limit,sig['SVXY_ADV63_dollars']);side='buy' if delta>0 else 'sell';size=abs(delta)
        if delta>0 and size*limit*1.001>min(cash,available):raise SafetyError('Insufficient unborrowed resources')
        # Auction orders accepted after 19:00 prior evening or before 09:28 execution date.
        earliest=(opening-timedelta(days=1)).replace(hour=19,minute=0)
        eligible=earliest<=now<opening-timedelta(minutes=3) and now.date()<=opening.date()
        if now<datetime.fromisoformat(day+'T18:00').replace(tzinfo=ET):eligible=False
        cid='vrp-'+hashlib.sha256((day+'|hist_vrp').encode()).hexdigest()[:28]
        payload={'symbol':'SVXY','qty':str(size),'side':side,'type':'limit' if side=='buy' else 'market','time_in_force':'opg','client_order_id':cid}
        if side=='buy':payload['limit_price']=str(limit)
        preview={'decision_timestamp':now.isoformat(),'reference_price_type':'Completed signal-session close, not arrival midquote','liquidity_guard_max_ADV_fraction':.01,'estimated_order_ADV_fraction':abs(delta)*limit/sig['SVXY_ADV63_dollars'],'mode':'PREVIEW_ONLY','paper_endpoint_verified':True,**sig,'execution_session':opening.date().isoformat(),'eligible_window':eligible,'reference_sleeve':sleeve,'owned_qty':qty,'estimated_target_whole_shares':target,'order':payload if size else None,'orders_submitted':0,'operational_difference':'Whole-share LOO buys with 10% price ceiling: underinvestment/no-fill possible; MOO sells; not exact research fills.','cash_interest_assumed':0}
        atomic(self.path/'latest_preview.json',preview);self.event('signal_account_preview',signal_date=day,target_weight=sig['target_weight'],sleeve_dollars=sleeve,owned_qty=qty,eligible_window=eligible)
        return preview
    def run(self,submit=False,authorization=None):
        if submit and authorization!=AUTHORIZATION:raise SafetyError('Explicit one-order paper authorization required')
        p=self.preview()
        if not submit:return p
        if not p['eligible_window']:raise SafetyError('Outside intended opening-auction window; no time substitution')
        order=p['order']
        if not order:return p
        cid=order['client_order_id']
        # SQLite PRIMARY KEY creates an atomic durable claim, even for concurrent processes.
        db=sqlite3.connect(self.path/'claims.sqlite');db.execute('CREATE TABLE IF NOT EXISTS claims (id TEXT PRIMARY KEY, status TEXT)')
        try:db.execute('INSERT INTO claims VALUES (?,?)',(cid,'claimed'));db.commit()
        except sqlite3.IntegrityError:raise SafetyError('Duplicate or unresolved order claim; reconcile without resubmitting') from None
        finally:db.close()
        if self.b.get('/v2/orders:by_client_order_id',{'client_order_id':cid},missing_ok=True):raise SafetyError('Broker already knows this client ID')
        self.state.update(last_client_id=cid,seen_fill=0);atomic(self.statefile,self.state)
        response=self.b.submit(order);self.event('paper_order_ack',client_order_id=cid,status=response.get('status'),broker_submitted_at=response.get('submitted_at'))
        p['mode']='PAPER_ORDER_ACKNOWLEDGED';p['orders_submitted']=1;return p

def main():
    a=argparse.ArgumentParser();a.add_argument('--state-dir',default='.paper_state');a.add_argument('--submit-paper',action='store_true');a.add_argument('--authorization');args=a.parse_args()
    try:
        p=Trader(Broker(),args.state_dir).run(args.submit_paper,args.authorization)
        # Public console excludes exact holdings, account resources and order quantities.
        print(json.dumps({k:p[k] for k in ['mode','signal_date','target_weight','eligible_window','orders_submitted']},indent=2))
    except SafetyError as e:raise SystemExit(str(e))
if __name__=='__main__':main()
