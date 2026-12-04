"""Public saved-evidence verification, no vendor data or credentials required."""
from pathlib import Path
import json,hashlib
import pandas as pd,numpy as np
from common import ROOT

def run():
    lock=json.loads((ROOT/'research/COURSE_AUDIT_LOCK.json').read_text())
    for name,expected in {**lock['original_preserved_sha256'],**lock['locked_file_sha256']}.items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,'Locked file changed: '+name
    out=ROOT/'results/course_mastery';old=pd.read_csv(ROOT/'results/confirmatory_tests.csv');summary=pd.read_csv(out/'multiple_testing_summary.csv')
    for gname,g in old.groupby('family'):
        s=summary.query('family==@gname').iloc[0];assert s.n_hypotheses==13 and s.raw_p_lt_05==int((g.p<.05).sum())
        for c in ['BH','BY','Bonferroni']:assert s[c]==int((g[c+'_p']<=.05).sum())
    w=pd.read_csv(out/'walk_forward_windows.csv');assert pd.to_datetime(w.test_end).max()<pd.Timestamp('2025-01-01');assert not w.parameters_reselected.any()
    for _,g in w.groupby(['method','model']):
        assert all(pd.to_datetime(g.train_end)<pd.to_datetime(g.test_start))
    f=json.loads((out/'forecast_reconstruction.json').read_text());assert all(x['passed'] and x['max_abs_difference']==0 for x in f['checks']) and f['truncated_market_history_prefix_check']
    n=json.loads((out/'notebook_reexecution.json').read_text());assert len(n)==8 and all(x['errors']==0 for x in n)
    p=json.loads((out/'paper_adapter_validation.json').read_text());assert p['orders_submitted']==0 and not p['POST_called']
    print('PASS: locked original/new files,39original hypotheses, pre2025fixed windows, exact forecast reconstruction,8notebooks,zero orders. Saved-evidence verification, not source-data reconstruction.')
if __name__=='__main__':run()
