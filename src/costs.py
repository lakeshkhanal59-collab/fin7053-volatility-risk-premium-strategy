from common import *
import pandas as pd,numpy as np
from zoneinfo import ZoneInfo
from datetime import datetime,timedelta

def run():
 path=ROOT/'results/cost_calibration.json'
 if path.exists():log('Reusing development-only SIP cost calibration');return
 dates=pd.DatetimeIndex(pd.to_datetime([x['date'] for x in readjson(ROOT/'data/raw/calendar.json')]))
 dates=dates[(dates>='2018-03-01')&(dates<='2022-12-31')]
 # Quarterly first session, all locked development years, plus the specified shock day.
 selected=pd.Series(dates,index=dates).groupby(dates.to_period('Q')).first().tolist()+[pd.Timestamp('2020-03-16')]
 selected=sorted(set(selected));s=session();folder=ROOT/'data/raw/cost_quotes';folder.mkdir(exist_ok=True);summary=[]
 for day in selected:
  path=folder/(str(day.date())+'.csv')
  truncated=False;pages=0
  if path.exists():f=pd.read_csv(path)
  else:
   start=datetime(day.year,day.month,day.day,9,30,tzinfo=ZoneInfo('America/New_York'))
   params={'start':start.isoformat(),'end':(start+timedelta(minutes=5)).isoformat(),'feed':'sip','limit':10000,'sort':'asc'}
   quotes=[]
   while True:
    d=alpaca_get(s,'/v2/stocks/SVXY/quotes',params);quotes.extend(d.get('quotes') or []);pages+=1
    token=d.get('next_page_token')
    if not token:break
    if pages>=10:truncated=True;break
    params['page_token']=token
   f=pd.DataFrame(quotes);f.to_csv(path,index=False)
  assert not f.empty
  # Quote-condition interpretation is not inferred; filter clearly invalid/one-sided/crossed observations.
  f=f.drop_duplicates(subset=[x for x in ['t','bx','ax','bp','ap','bs','as'] if x in f])
  valid=f[(f.bp>0)&(f.ap>f.bp)&(f.bs>0)&(f['as']>0)].copy()
  valid['spread_bps']=(valid.ap-valid.bp)/((valid.ap+valid.bp)/2)*10000
  # Retain only plausible, positive spreads; extreme valid quotes remain in the tail, not silently removed.
  summary.append({'date':str(day.date()),'quotes':len(f),'valid':len(valid),'pages':pages,'truncated':truncated,'median_full_spread_bps':valid.spread_bps.median(),'p75_full_spread_bps':valid.spread_bps.quantile(.75),'p95_full_spread_bps':valid.spread_bps.quantile(.95)})
  log('Development quote calibration '+str(day.date())+' valid='+str(len(valid)))
 frame=pd.DataFrame(summary);frame.to_csv(ROOT/'results/development_quote_costs.csv',index=False)
 # Equal-date averaging prevents a heavily updated quote day dominating calibration.
 baseline=max(5.,float(frame.p75_full_spread_bps.mean())/2+2.)
 writejson(ROOT/'results/cost_calibration.json',{'one_way_base_bps':baseline,'mean_daily_p75_full_spread_bps':float(frame.p75_full_spread_bps.mean()),'sample_days':len(frame),'valid_quotes':int(frame.valid.sum()),'period_end':'2022-12-31','feed':'sip','window_ET':'09:30–09:35','formula':'max(5bps, equal-date mean p75 full spread / 2 + 2bps execution buffer), plus separately modeled ADV-based impact. Pre-lock pooled p75 clarified to equal-date averaging before any return ranking; avoids quote-intensity weighting.','limitation':'Historical top-of-book quotes cannot guarantee achievable fills or depth. Filter does not fully interpret all quote condition codes. No causal impact calibration. Sampling is quarterly plus one stress day, not every historical execution.'})
 checkpoint('03_costs_verified',{'base_bps':baseline,'quote_days':len(frame),'development_only':True})
 log('Cost calibration PASS; base one-way bps='+str(round(baseline,3)))

if __name__=='__main__':run()
