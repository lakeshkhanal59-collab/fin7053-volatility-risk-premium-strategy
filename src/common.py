from pathlib import Path
import os,sys,json,hashlib,datetime,time
ROOT=Path(__file__).resolve().parents[1]
WORKSPACE=Path(os.environ.get('FIN7053_WORKSPACE',str(ROOT)))
os.environ['MPLCONFIGDIR']=str(ROOT/'checkpoints/mpl')
os.environ['IPYTHONDIR']=str(ROOT/'checkpoints/ipython')
os.environ['JUPYTER_RUNTIME_DIR']=str(ROOT/'checkpoints/jupyter_runtime')
def readjson(p):return json.loads(Path(p).read_text())
CONFIG=readjson(ROOT/'research_lock.json')
def writejson(p,obj):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_suffix(p.suffix+'.tmp')
 with tmp.open('w') as f:json.dump(obj,f,indent=2,default=str);f.flush();os.fsync(f.fileno())
 os.replace(tmp,p)
def checkpoint(stage,details):
 writejson(ROOT/'checkpoints'/f'{stage}.json',{'stage':stage,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'details':details})
def log(message):
 with (ROOT/'checkpoints/audit_log.txt').open('a') as f:f.write(datetime.datetime.now(datetime.timezone.utc).isoformat()+' '+message+'\n')
 print(message,flush=True)
def session():
 import requests
 if not os.environ.get('APCA_API_KEY_ID') or not os.environ.get('APCA_API_SECRET_KEY'):
  raise RuntimeError('Set APCA_API_KEY_ID and APCA_API_SECRET_KEY in the private environment')
 c={'api_key':os.environ['APCA_API_KEY_ID'],'secret_key':os.environ['APCA_API_SECRET_KEY'],'endpoint':os.environ.get('APCA_API_BASE_URL','https://paper-api.alpaca.markets')}
 assert c['endpoint']=='https://paper-api.alpaca.markets'
 s=requests.Session();s.headers.update({'APCA-API-KEY-ID':c['api_key'],'APCA-API-SECRET-KEY':c['secret_key']})
 return s
def alpaca_get(s,path,params=None,host='https://data.alpaca.markets'):
 assert host in ['https://data.alpaca.markets','https://paper-api.alpaca.markets'] and '/orders' not in path
 for k in range(3):
  r=s.get(host+path,params=params,timeout=40,allow_redirects=False)
  if r.status_code==429:time.sleep(15);continue
  if r.status_code==200:return r.json()
  raise RuntimeError(f'Alpaca GET {path}: HTTP {r.status_code}')
 raise RuntimeError('Rate limit persisted')
