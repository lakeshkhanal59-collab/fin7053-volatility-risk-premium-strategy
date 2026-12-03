"""Execute the existing eight notebooks without regenerating or changing their code."""
from pathlib import Path
import sys,os,json,tempfile
import nbformat
from nbclient import NotebookClient
ROOT=Path(__file__).resolve().parents[1]
def run():
    kd=ROOT/'checkpoints/jupyter_data/kernels/fin7053-portable';kd.mkdir(parents=True,exist_ok=True)
    (kd/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],'display_name':'FIN7053 portable','language':'python','env':{'PYTHONPATH':os.environ.get('PYTHONPATH',''),'IPYTHONDIR':str(ROOT/'checkpoints/ipython'),'MPLCONFIGDIR':str(ROOT/'checkpoints/mpl')}}))
    os.environ['JUPYTER_PATH']=str(ROOT/'checkpoints/jupyter_data')
    rows=[]
    for p in sorted((ROOT/'notebooks').glob('*.ipynb')):
        nb=nbformat.read(p,as_version=4)
        NotebookClient(nb,timeout=600,kernel_name='fin7053-portable',resources={'metadata':{'path':str(ROOT)}}).execute()
        nbformat.write(nb,p);rows.append({'notebook':p.name,'executed':True,'errors':0});print('PASS '+p.name,flush=True)
    (ROOT/'results/notebook_execution_audit.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':run()
