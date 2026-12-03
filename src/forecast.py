from common import *
import pandas as pd,numpy as np,warnings
from arch import arch_model

def ewma(r,lam=.94):
 out=np.full(len(r),np.nan);h=None
 for i,x in enumerate(r):
  if np.isfinite(x):h=x*x if h is None else lam*h+(1-lam)*x*x
  if h is not None:out[i]=h
 return out

def run():
 path=ROOT/'data/clean/features.csv'
 if path.exists() and (ROOT/'checkpoints/02_forecasts_verified.json').exists():log('Reusing verified sequential forecasts');return
 market=pd.read_csv(ROOT/'data/clean/market.csv',index_col=0,parse_dates=True)
 curve=pd.read_csv(ROOT/'data/clean/curve.csv',index_col=0,parse_dates=True)
 f=market.join(curve);r=f.spy_logreturn.to_numpy()
 dates=pd.DatetimeIndex(pd.to_datetime(readjson(ROOT/'data/raw/calendar.json')[i]['date']) for i in range(len(readjson(ROOT/'data/raw/calendar.json'))))
 n=np.searchsorted(dates.values,(f.index+pd.Timedelta(days=30)).values,side='right')-np.searchsorted(dates.values,f.index.values,side='right')
 f['horizon_sessions']=n
 f['hist_var']=f.spy_logreturn.rolling(21).var()*n*365/30
 f['ewma_var']=ewma(r)*n*365/30
 garch=np.full(len(f),np.nan);fitlog=[];params=None;lastmonth=None;hnext=None
 for i,date in enumerate(f.index):
  if i<252:continue
  month=(date.year,date.month)
  if month!=lastmonth:
   sample=r[max(1,i-755):i+1]*100
   try:
    with warnings.catch_warnings():
     warnings.simplefilter('ignore');result=arch_model(sample,mean='Zero',vol='GARCH',p=1,q=1,rescale=False).fit(disp='off',show_warning=False)
    p=result.params;a=float(p['alpha[1]']);b=float(p['beta[1]']);om=float(p.omega)/10000
    if result.convergence_flag!=0 or a+b>=.9995 or om<=0:raise ValueError('Nonstationary/failed GARCH fit')
    hnext=float(result.forecast(horizon=1).variance.iloc[-1,0])/10000;params=(om,a,b)
    fitlog.append({'date':str(date.date()),'omega':om,'alpha':a,'beta':b,'persistence':a+b,'n':len(sample),'fallback':False})
   except Exception as exc:
    params=None;hnext=None;fitlog.append({'date':str(date.date()),'n':len(sample),'fallback':True,'reason':type(exc).__name__})
   lastmonth=month
  elif params is not None:
   om,a,b=params;hnext=om+a*r[i]**2+b*hnext
  if params is None:garch[i]=f.ewma_var.iloc[i]
  else:
   om,a,b=params;rho=a+b;vbar=om/(1-rho)
   total=n[i]*vbar+(hnext-vbar)*(1-rho**n[i])/(1-rho)
   garch[i]=max(total,1e-12)*365/30
 f['garch_var']=garch
 for model in ['hist','ewma','garch']:f[model+'_vrp']=(f.vix/100)**2-f[model+'_var']
 f['rv5']=f.spy_logreturn.rolling(5).std()*np.sqrt(252)
 f['rv63']=f.spy_logreturn.rolling(63).std()*np.sqrt(252)
 f['svxy_vol63']=f.svxy_return.rolling(63).std()*np.sqrt(252)
 f['adv63']=(f.svxy_close*f.svxy_volume).rolling(63).mean()
 f['stress_ok']=(f.vix<=30)&(f.vix/f.vix.shift(5)-1<=.25)&(f.rv5<=1.5*f.rv63)
 f['label_end']=f.index+pd.Timedelta(days=30)
 labels=np.full(len(f),np.nan)
 for i in range(len(f)):
  if f.label_end.iloc[i]<=f.index[-1]:labels[i]=np.sum(r[i+1:i+1+n[i]]**2)*365/30
 f['realized_forward_var']=labels
 primary=f.loc['2018-03-01':]
 assert primary[['hist_var','ewma_var','garch_var','svxy_vol63','adv63','F1','F2']].notna().all().all()
 assert ((primary[['hist_var','ewma_var','garch_var']]>0).all()).all()
 f.to_csv(path,index_label='date');pd.DataFrame(fitlog).to_csv(ROOT/'results/garch_fit_log.csv',index=False)
 checkpoint('02_forecasts_verified',{'rows':len(f),'monthly_fits':len(fitlog),'fallbacks':sum(x['fallback'] for x in fitlog),'primary_forecast_missing':0,'horizon_sessions_min':int(primary.horizon_sessions.min()),'horizon_sessions_max':int(primary.horizon_sessions.max())})
 log('Sequential forecast audit PASS; monthly GARCH fits='+str(len(fitlog))+'; fallbacks='+str(sum(x['fallback'] for x in fitlog)))

if __name__=='__main__':run()
