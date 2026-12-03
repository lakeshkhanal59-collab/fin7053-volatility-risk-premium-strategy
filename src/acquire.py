from common import *
import pandas as pd,numpy as np,requests,calendar,io,re,shutil
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import timedelta
RAW=ROOT/'data/raw';CLEAN=ROOT/'data/clean'
RAW.mkdir(parents=True,exist_ok=True);CLEAN.mkdir(parents=True,exist_ok=True)
if (ROOT/'checkpoints/01_data_verified.json').exists() and '--refresh' not in sys.argv:
 for required in ['market.csv','curve.csv','futures_contract_panel.csv']:
  assert (CLEAN/required).is_file()
 log('Reusing complete verified frozen data; no API call required. Use --refresh for deliberate source refresh.')
 raise SystemExit(0)
audit=Path(os.environ.get('FIN7053_RAW_INPUTS',str(RAW)))
s=session()
# Reuse verified SIP snapshots, which end at the locked November 24 cutoff.
for n in ['SPY_sip_raw.csv','SPY_split.csv','SPY_all.csv','SVXY_sip_raw.csv','SVXY_split.csv','SVXY_all.csv','corporate_actions.json']:
 if not (RAW/n).exists():
  if not (audit/n).exists():raise RuntimeError('Missing authorized raw input '+n+'; see data/README.md')
  shutil.copy2(audit/n,RAW/n)
calpath=RAW/'calendar.json'
if not calpath.exists():writejson(calpath,alpaca_get(s,'/v2/calendar',{'start':'2015-01-01','end':'2027-03-01'},'https://paper-api.alpaca.markets'))
sessions=pd.DatetimeIndex(pd.to_datetime([x['date'] for x in readjson(calpath)]))
sessions.to_series(index=range(len(sessions))).to_csv(CLEAN/'exchange_calendar.csv',index=False,header=['date'])
cutoff=pd.Timestamp(CONFIG['cutoff']);idx=sessions[(sessions>='2016-01-01')&(sessions<=cutoff)]
prices={}
for symbol in ['SPY','SVXY']:
 f=pd.read_csv(RAW/(symbol+'_sip_raw.csv'));f['date']=pd.to_datetime(f.t,utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize();f=f.set_index('date').sort_index()
 assert f.index.is_unique and len(idx.difference(f.index))==0 and (f.c>0).all()
 prices[symbol]=f.loc[idx]
# Reconcile all quarterly SPY distributions; issuer's Australian CDI page quotes USD distributions rounded to five decimals.
html=(RAW/'ssga_spy.html').read_text()
tables=pd.read_html(io.StringIO(html));issuer=next(t for t in tables if any('Gross Distribution (USD)' in str(c) for c in t.columns))
issuer.to_csv(RAW/'ssga_distribution_table.csv',index=False)
acts=readjson(RAW/'corporate_actions.json')['corporate_actions']
div=pd.Series(0.,index=idx)
for row in acts['cash_dividends']:
 if row['symbol']=='SPY' and pd.Timestamp(row['ex_date']) in div.index:div.loc[row['ex_date']]+=row['rate']
repairs=[]
for date,amount in [('2016-03-18',1.04960),('2018-06-15',1.24557)]:
 # Confirm actual issuer USD amounts appear in the saved primary source.
 assert any(np.isclose(pd.to_numeric(issuer.iloc[:,3],errors='coerce'),amount,atol=0.000001))
 assert div.loc[date]==0;div.loc[date]=amount
 repairs.append({'ex_date_us':date,'USD':amount,'source':'https://www.ssga.com/au/en_gb/individual/etfs/state-street-spdr-sp-500-etf-spy','precision':'Issuer rounds USD to five decimals; at most a few millionths of one dollar per share.'})
nonzero=div[div>0]
assert len(nonzero)==43 and (nonzero.groupby(nonzero.index.to_period('Q')).size()==1).all()
nonzero.rename('dividend').to_csv(CLEAN/'spy_dividends_reconciled.csv')
writejson(ROOT/'results/dividend_reconciliation.json',{'repairs':repairs,'quarterly_count':43,'rule':'Close-to-close total return=(close+ex-date dividend)/previous close; dividend receivable recognized on ex-date for total-return benchmark, reinvested at close. Not actual cash paid on ex-date. Forecast uses log of the same return to remove mechanical dividend gaps.','audited':'One distribution per quarter 2016Q1–2026Q3; issuer table and Alpaca records reconciled; not independently certified accounting.'})
spy=prices['SPY'];svxy=prices['SVXY']
spy_tr=(spy.c+div)/spy.c.shift(1)-1
split=pd.Series(1.,index=idx)
for key in ['forward_splits','reverse_splits']:
 for row in acts[key]:
  if row['symbol']=='SVXY' and pd.Timestamp(row['ex_date']) in idx:split.loc[row['ex_date']]*=row['new_rate']/row['old_rate']
market=pd.DataFrame({'spy_close':spy.c,'spy_open':spy.o,'spy_dividend':div,'spy_return':spy_tr,'spy_logreturn':np.log1p(spy_tr),'svxy_open':svxy.o,'svxy_close':svxy.c,'svxy_volume':svxy.v,'split_ratio':split,'svxy_return':svxy.c*split/svxy.c.shift(1)-1})
for name in ['VIX','VVIX']:
 path=RAW/(name+'.csv')
 if not path.exists():
  r=requests.get(f'https://cdn.cboe.com/api/global/us_indices/daily_prices/{name}_History.csv',timeout=30);r.raise_for_status();path.write_bytes(r.content)
 f=pd.read_csv(path);f.columns=f.columns.str.strip().str.upper();datecol='DATE' if 'DATE' in f else f.columns[0];valcol='CLOSE' if 'CLOSE' in f else f.columns[-1]
 f['date']=pd.to_datetime(f[datecol]);f=f.set_index('date');market[name.lower()]=pd.to_numeric(f[valcol],errors='coerce').reindex(idx)
assert market.vix.notna().all()
rfpath=RAW/'DGS3MO.csv'
if not rfpath.exists():
 r=requests.get('https://fred.stlouisfed.org/graph/fredgraph.csv',params={'id':'DGS3MO','cosd':'2015-12-01','coed':str(cutoff.date())},timeout=30);r.raise_for_status();rfpath.write_bytes(r.content)
rf=pd.read_csv(rfpath,index_col=0,parse_dates=True).iloc[:,0];rf=pd.to_numeric(rf,errors='coerce')/100
market['yield']=rf.reindex(idx).ffill();market['cash_rate']=market['yield'].shift(1).ffill()
assert market.cash_rate.iloc[1:].notna().all()
market.to_csv(CLEAN/'market.csv',index_label='date')
log('Market and distribution reconciliation saved; daily SIP observations='+str(len(market)))
# Monthly expiry rules use the next month's actual options trading Friday; holidays shift to prior session.
def monthly_expiry(year,month):
 nextmonth=pd.Timestamp(year,month,1)+pd.offsets.MonthBegin(1)
 friday=pd.Timestamp(nextmonth.year,nextmonth.month,1)+pd.offsets.Week(weekday=4)+pd.offsets.Week(2)
 # If the month starts on Friday the offset would skip it; compute exactly from weekday instead.
 first=pd.Timestamp(nextmonth.year,nextmonth.month,1);friday=first+pd.Timedelta(days=(4-first.weekday())%7+14)
 if friday not in sessions:friday=sessions[sessions<friday][-1]
 expiry=friday-pd.Timedelta(days=30)
 if expiry not in sessions:expiry=sessions[sessions<expiry][-1]
 return expiry
future_dir=RAW/'VX';future_dir.mkdir(exist_ok=True)
def fetch_contract(month):
 expiry=monthly_expiry(month.year,month.month);path=future_dir/(str(expiry.date())+'.csv')
 status='cached'
 if not path.exists():
  url='https://cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX/VX_'+str(expiry.date())+'.csv'
  r=requests.get(url,timeout=35)
  if r.status_code!=200:return {'month':str(month.date()),'expiry':str(expiry.date()),'http_status':r.status_code},None
  path.write_bytes(r.content);status='downloaded'
 f=pd.read_csv(path);f['date']=pd.to_datetime(f['Trade Date']);f['expiry']=expiry;f['contract']='VX_'+str(expiry.date());f['settle']=pd.to_numeric(f.Settle,errors='coerce')
 assert f.date.is_unique and (f.settle>0).all() and not f.Futures.str.contains(r'\d{1,2} \(').any()
 expected_mon=calendar.month_abbr[month.month]
 assert expected_mon in str(f.Futures.iloc[0]),'Unexpected weekly/monthly label'
 # Completed contract's last observation must be its expiry, not an inferred back-adjusted maturity.
 if expiry<=cutoff:assert f.date.max()==expiry
 return {'month':str(month.date()),'expiry':str(expiry.date()),'rows':len(f),'start':str(f.date.min().date()),'last':str(f.date.max().date()),'status':status},f[['date','expiry','contract','settle']]
months=pd.date_range('2016-01-01','2027-01-01',freq='MS');inventory=[];parts=[]
with ThreadPoolExecutor(max_workers=6) as ex:
 for fut in as_completed([ex.submit(fetch_contract,m) for m in months]):
  record,part=fut.result();inventory.append(record)
  if part is not None:parts.append(part)
  if len(inventory)%20==0:log('VX contracts checked '+str(len(inventory))+'/'+str(len(months)))
writejson(ROOT/'results/futures_contract_inventory.json',inventory)
bad=[r for r in inventory if 'http_status' in r]
if bad:raise RuntimeError('Missing monthly contracts; inspect inventory '+str(bad))
panel=pd.concat(parts).sort_values(['date','expiry']);panel=panel[panel.date<=cutoff];panel.to_csv(CLEAN/'futures_contract_panel.csv',index=False)
# Morning-expiring contract is no longer the front at signal-time close on expiry date.
eligible=panel[panel.expiry>panel.date];fronts=[]
for date,g in eligible.groupby('date'):
 g=g.sort_values('expiry')
 if len(g)<2:continue
 a,b=g.iloc[0],g.iloc[1]
 fronts.append({'date':date,'F1':a.settle,'F2':b.settle,'expiry1':a.expiry,'expiry2':b.expiry,'contract1':a.contract,'contract2':b.contract,'slope':b.settle/a.settle-1})
curve=pd.DataFrame(fronts).set_index('date');curve=curve.reindex(idx)
required=curve.loc['2018-03-01':]
assert required.F1.notna().all() and required.F2.notna().all()
assert (pd.to_datetime(required.expiry1)>required.index).all() and (pd.to_datetime(required.expiry2)>pd.to_datetime(required.expiry1)).all()
transitions=required[required.contract1!=required.contract1.shift()]
transitions.to_csv(ROOT/'results/futures_transitions.csv',index_label='date')
curve.to_csv(CLEAN/'curve.csv',index_label='date')
writejson(ROOT/'results/data_quality.json',{'market_rows':len(market),'primary_sessions':len(required),'missing_primary_curve':int(required.F1.isna().sum()),'monthly_contract_files':len(parts),'weekly_excluded':True,'contract_expiry_verified_by_last_trade_date':True,'close_signal_excludes_expiring_morning_contract':True,'curve_transitions':len(transitions),'market_duplicate_dates':int(market.index.duplicated().sum()),'missing_vix':int(market.vix.isna().sum()),'cash_note':'Lagged yield proxy, not total-return Treasury ETF or broker interest.','calendar_source':'Alpaca official trading calendar; monthly maturity based on next-month third options Friday minus 30 days, holiday-adjusted, checked against actual completed-contract file ending dates.'})
checkpoint('01_data_verified',{'market_rows':len(market),'curve_rows':len(required),'contracts':len(parts)})
log('Data audit PASS; complete primary monthly term structure and contract transitions')
