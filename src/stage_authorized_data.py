"""Restore ignored, licensed inputs from the user's unchanged private archive."""
from pathlib import Path
import os,zipfile,hashlib,shutil
ROOT=Path(__file__).resolve().parents[1]
EXPECTED='7b28380eb7cad51653dd1be306a7ead8b4b9a66f68d6d7deba43ba8f081b7d77'
def run():
    src=Path(os.environ['FIN7053_ORIGINAL_ARCHIVE']).expanduser()
    if hashlib.sha256(src.read_bytes()).hexdigest()!=EXPECTED:raise RuntimeError('Original archive hash mismatch')
    count=0
    with zipfile.ZipFile(src) as z:
        for i in z.infolist():
            p=Path(i.filename);parts=p.parts
            if not parts or i.is_dir():continue
            if parts[0]=='FIN7053_Volatility_Research':p=Path(*parts[1:])
            if p.is_absolute() or '..' in p.parts:raise RuntimeError('Unsafe archive path')
            keep=p.parts[0]=='data' or (p.parts[0]=='results' and 'ledger' in p.name and p.suffix=='.csv')
            if not keep:continue
            target=ROOT/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(i));count+=1
    print(f'Restored {count} private data/ledger files, excluded by .gitignore. Research lock unchanged.')
if __name__=='__main__':run()
