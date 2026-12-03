"""Verify public saved results. This does not reconstruct licensed market data."""
from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd
from statsmodels.stats.multitest import multipletests
ROOT=Path(__file__).resolve().parents[1]
def run():
    assert hashlib.sha256((ROOT/'research_lock.json').read_bytes()).hexdigest()=='31636094cf7b66035992f7e686edcd9fc6f78bddeb3fee478b357e533e188c38'
    p=pd.read_csv(ROOT/'results/performance.csv');c=json.loads((ROOT/'results/final_conclusion.json').read_text());x=p.query('model=="hist_vrp" and period=="test"').iloc[0]
    assert np.isclose(x.CAGR,c['test_metrics']['CAGR']) and abs(x.CAGR-.03584793693951216)<1e-12
    assert json.loads((ROOT/'results/selection_lock.json').read_text())['model']=='hist_vrp'
    t=pd.read_csv(ROOT/'results/confirmatory_tests.csv')
    for family,g in t.groupby('family'):
        assert len(g)==13 and np.allclose(multipletests(g.p,method='fdr_by')[1],g.BY_p)
    assert not c['capital_allocation_supported']
    if (ROOT/'presentation/slides.json').exists():
        s=json.loads((ROOT/'presentation/slides.json').read_text());assert len(s)==22
        assert all(a['source'] for a in s)
    print('PASS: unchanged research lock, saved headline results, three BY families and selected conclusion. Saved-result verification only.')
if __name__=='__main__':run()
