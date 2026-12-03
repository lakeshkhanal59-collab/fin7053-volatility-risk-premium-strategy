"""STR035 diagnostics for the FIN 7053 presentation (see ANALYSIS_PLAN.md).

Descriptive / post-hoc analyses on top of the locked v0 research. No new trading rule is
introduced and nothing here changes selection. Run from the project root:
    python src/str035_analysis.py
Outputs: results/str035/*.csv|json
"""
from common import *
from engine import backtest, signals
from analyze import PERIODS, rf_returns, hac_mean
import pandas as pd, numpy as np, statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

OUT = ROOT / 'results/str035'
OUT.mkdir(parents=True, exist_ok=True)
ALL = {**PERIODS, 'full': ('2018-03-01', CONFIG['cutoff'])}
RULES = CONFIG['active_models']
COST = readjson(ROOT / 'results/selection_lock.json')['cost_bps']
SELECTED = readjson(ROOT / 'results/selection_lock.json')['model']


def ols_hac(y, X, lags=22):
    X = sm.add_constant(X)
    d = pd.concat([y.rename('y'), X], axis=1).dropna()
    return sm.OLS(d.y, d.drop(columns='y')).fit(cov_type='HAC', cov_kwds={'maxlags': lags}), len(d)


def load():
    f = pd.read_csv(ROOT / 'data/clean/features.csv', index_col=0, parse_dates=True)
    return f


def french():
    def read(path, cols):
        rows = []
        for line in Path(path).read_text().splitlines():
            parts = [p.strip() for p in line.split(',')]
            if len(parts) == len(cols) + 1 and parts[0].isdigit() and len(parts[0]) == 8:
                rows.append([pd.Timestamp(parts[0])] + [float(x) / 100 for x in parts[1:]])
        return pd.DataFrame(rows, columns=['date'] + cols).set_index('date')
    ff = read(ROOT / 'data/external/F-F_Research_Data_5_Factors_2x3_daily.csv', ['MKT', 'SMB', 'HML', 'RMW', 'CMA', 'RF'])
    mom = read(ROOT / 'data/external/F-F_Momentum_Factor_daily.csv', ['UMD'])
    return ff.join(mom, how='inner')


# 1. Theoretical VRP: VIX^2 versus subsequently realized variance (no trading)
def theoretical_vrp(f):
    rows = []
    x = f.dropna(subset=['realized_forward_var']).copy()
    x['vrp_var'] = (x.vix / 100) ** 2 - x.realized_forward_var
    x['vrp_vol'] = x.vix - np.sqrt(x.realized_forward_var) * 100
    for name, (a, b) in {'all_2016_2026': ('2016-01-01', CONFIG['cutoff']), **ALL}.items():
        y = x.loc[a:b]
        t = hac_mean(y.vrp_var)
        rows.append({'period': name, 'n_days': len(y), 'mean_VIX': y.vix.mean(),
                     'mean_realized_vol_next30d': (np.sqrt(y.realized_forward_var) * 100).mean(),
                     'mean_VRP_vol_points': y.vrp_vol.mean(), 'median_VRP_vol_points': y.vrp_vol.median(),
                     'mean_VRP_variance': y.vrp_var.mean(), 'HAC_t_variance': t['t'],
                     'share_days_VIX_above_realized': (y.vrp_var > 0).mean(),
                     'worst_VRP_vol_points': y.vrp_vol.min(), 'worst_date': str(y.vrp_vol.idxmin().date()),
                     'note': 'Overlapping 30-day labels; HAC(22). Risk-neutral vs realized; not a tradable return.'})
    pd.DataFrame(rows).to_csv(OUT / 'theoretical_vrp.csv', index=False)
    x[['vix', 'realized_forward_var', 'vrp_vol']].to_csv(OUT / 'theoretical_vrp_series.csv')
    return pd.DataFrame(rows)


# 2. From VRP to SVXY: term structure and carry
def vrp_to_svxy(f):
    x = f.loc['2018-03-01':CONFIG['cutoff']].copy()
    out = {'sample': '2018-03-01..cutoff (current -0.5x objective)',
           'share_days_contango_F2_gt_F1': float((x.slope > 0).mean()),
           'mean_slope_F2_over_F1_minus_1': float(x.slope.mean()),
           'median_slope': float(x.slope.median())}
    dlv = np.log(x.vix).diff()
    fit, n = ols_hac(x.svxy_return, dlv.rename('dlogVIX'))
    out.update({'regression': 'SVXY daily return = a + b * dlog(spot VIX)', 'n': n,
                'intercept_daily': float(fit.params['const']), 'intercept_annualized_x252': float(fit.params['const'] * 252),
                'intercept_HAC_t': float(fit.tvalues['const']), 'beta_dlogVIX': float(fit.params['dlogVIX']),
                'beta_HAC_t': float(fit.tvalues['dlogVIX']), 'R2': float(fit.rsquared),
                'mean_SVXY_daily_return_annualized_x252': float(x.svxy_return.mean() * 252),
                'SVXY_CAGR': float((1 + x.svxy_return).prod() ** (252 / len(x)) - 1),
                'interpretation': 'Intercept = average SVXY return on a day spot VIX is unchanged (roll-down/carry proxy). '
                                  'Slope = sensitivity to spot VIX moves. Approximate decomposition, not an index replication.'})
    # contango vs backwardation days: mean next-day SVXY (descriptive)
    nxt = x.svxy_return.shift(-1)
    out['mean_next_day_SVXY_when_contango_annualized'] = float(nxt[x.slope > 0].mean() * 252)
    out['mean_next_day_SVXY_when_backwardation_annualized'] = float(nxt[x.slope <= 0].mean() * 252)
    writejson(OUT / 'vrp_to_svxy.json', out)
    return out


# 3. Static vs timing with identical inputs
def static_vs_timing(f, rf):
    x = f.loc['2018-03-01':]
    w = signals(x)
    led = {n: backtest(x, w[n], COST) for n in RULES + ['SVXY_20', 'cash']}
    perf, diffs = [], []
    for period, (a, b) in ALL.items():
        static = led['SVXY_20']['return'].loc[a:b]
        for n in RULES:
            r = led[n]['return'].loc[a:b]
            avgw = float(led[n]['target_weight'].loc[a:b].mean())
            matched = backtest(x, pd.Series(avgw, index=x.index), COST)['return'].loc[a:b]
            d1 = hac_mean(r - static); d2 = hac_mean(r - matched)
            diffs.append({'period': period, 'model': n, 'avg_target_weight': avgw,
                          'rule_ann_excess': float((r - rf.reindex(r.index)).mean() * 252),
                          'static20_ann_excess': float((static - rf.reindex(r.index)).mean() * 252),
                          'matched_static_ann_excess': float((matched - rf.reindex(r.index)).mean() * 252),
                          'diff_vs_static20_ann': d1['mean'] * 252, 'diff_vs_static20_t': d1['t'], 'diff_vs_static20_p': d1['p'],
                          'timing_contribution_ann': d2['mean'] * 252, 'timing_t': d2['t'], 'timing_p': d2['p']})
    d = pd.DataFrame(diffs)
    parts = []
    for period, g in d.groupby('period', sort=False):
        g = g.copy()
        for col, lab in [('diff_vs_static20_p', 'vs20'), ('timing_p', 'timing')]:
            for m, short in [('fdr_bh', 'BH'), ('fdr_by', 'BY'), ('bonferroni', 'Bonf')]:
                g[f'{lab}_{short}_p'] = multipletests(g[col], method=m)[1]
        parts.append(g)
    d = pd.concat(parts)
    d.to_csv(OUT / 'static_vs_timing.csv', index=False)
    # Same-input performance table for static vs selected vs cash
    for n in ['SVXY_20', SELECTED, 'cash']:
        for period, (a, b) in ALL.items():
            l = led[n].loc[a:b]
            from engine import metrics
            m = metrics(l['return'], rf, l.ending_weight)
            perf.append({'model': n, 'period': period, **{k: m[k] for k in ['CAGR', 'ann_vol', 'ann_excess_mean', 'Sharpe', 'max_drawdown', 'worst_day']},
                         'avg_exposure': m.get('avg_exposure'), 'total_cost': float(l.cost.sum())})
    pd.DataFrame(perf).to_csv(OUT / 'static_selected_cash_same_inputs.csv', index=False)
    # check against v0 saved ledgers (identical engine and inputs)
    chk = {n: float(np.max(np.abs(led[n].wealth - pd.read_csv(ROOT / f'results/ledger_{n}.csv', index_col=0, parse_dates=True).wealth)))
           for n in RULES + ['SVXY_20', 'cash']}
    writejson(OUT / 'same_input_check.json', {'max_wealth_diff_vs_v0_ledgers': chk, 'cost_bps': COST, 'lag': 1, 'cash': 'lagged DGS3MO proxy'})
    return d, led


# 4. Factor attribution on actual portfolios
def factor_attribution(f, rf, led):
    ff = french()
    x = f.loc['2018-03-01':]
    series = {'SVXY_100pct': pd.read_csv(ROOT / 'results/ledger_SVXY_100.csv', index_col=0, parse_dates=True)['return'],
              'static_20pct_SVXY': led['SVXY_20']['return'], 'selected_' + SELECTED: led[SELECTED]['return']}
    mkt_spy = (x.spy_return - rf.reindex(x.index)).rename('SPY_excess')
    dvix = (x.vix.diff() / 100).rename('dVIX')
    rows = []
    for name, r in series.items():
        for period, (a, b) in ALL.items():
            ex_pkg = (r - rf.reindex(r.index)).loc[a:b]
            models = {
                'CAPM_SPY': pd.concat([mkt_spy], axis=1),
                'CAPM_SPY_plus_downside': pd.concat([mkt_spy, np.minimum(mkt_spy, 0).rename('downside')], axis=1),
            }
            for label, X in models.items():
                fit, n = ols_hac(ex_pkg, X.loc[a:b])
                rows.append({'portfolio': name, 'period': period, 'model': label, 'n': n, 'alpha_ann': fit.params['const'] * 252,
                             'alpha_t': fit.tvalues['const'], 'R2': fit.rsquared,
                             **{f'b_{k}': fit.params[k] for k in X.columns}, **{f't_{k}': fit.tvalues[k] for k in X.columns},
                             'sample_end': str(ex_pkg.index.max().date())})
            ex_ff = (r - ff.RF.reindex(r.index)).loc[a:b].dropna()
            ex_ff = ex_ff.loc[ex_ff.index.isin(ff.index)]
            for label, cols in {'FF5_UMD': ['MKT', 'SMB', 'HML', 'RMW', 'CMA', 'UMD'],
                                'FF5_UMD_dVIX': ['MKT', 'SMB', 'HML', 'RMW', 'CMA', 'UMD', 'dVIX']}.items():
                X = ff.join(dvix, how='left')[cols].reindex(ex_ff.index)
                fit, n = ols_hac(ex_ff, X)
                rows.append({'portfolio': name, 'period': period, 'model': label, 'n': n, 'alpha_ann': fit.params['const'] * 252,
                             'alpha_t': fit.tvalues['const'], 'R2': fit.rsquared,
                             **{f'b_{k}': fit.params[k] for k in cols}, **{f't_{k}': fit.tvalues[k] for k in cols},
                             'sample_end': str(ex_ff.index.max().date())})
    d = pd.DataFrame(rows)
    p = []
    for (period, model), g in d.groupby(['period', 'model'], sort=False):
        g = g.copy(); g['alpha_p'] = 2 * (1 - __import__('scipy').stats.norm.cdf(np.abs(g.alpha_t))); p.append(g)
    d = pd.concat(p)
    d.to_csv(OUT / 'factor_attribution.csv', index=False)
    return d


# 5. February 2018 and tail risk
def february_2018(f):
    x = f.loc['2018-01-02':'2018-02-27']
    w = signals(x)
    rows = []
    for n in ['SVXY_20'] + RULES:
        l = backtest(x, w[n], COST)
        feb = l.loc['2018-02-01':'2018-02-27']
        rows.append({'model': n, 'return_Feb1_to_Feb27': float((1 + feb['return']).prod() - 1),
                     'worst_day_return': float(feb['return'].min()), 'worst_day': str(feb['return'].idxmin().date()),
                     'weight_held_into_Feb6_open': float(l.ending_weight.loc['2018-02-05']),
                     'weight_held_into_Feb5_open': float(l.ending_weight.loc['2018-02-02'])})
    gates = f.loc['2018-02-01':'2018-02-06', ['vix', 'F1', 'F2', 'slope', 'hist_vrp', 'ewma_vrp', 'garch_vrp', 'stress_ok', 'svxy_close', 'svxy_return']]
    shock = {'F1_change_Feb2_to_Feb5': float(f.F1.loc['2018-02-05'] / f.F1.loc['2018-02-02'] - 1),
             'F2_change_Feb2_to_Feb5': float(f.F2.loc['2018-02-05'] / f.F2.loc['2018-02-02'] - 1),
             'SVXY_old_minus1x_Feb2close_to_Feb6close': float(f.svxy_close.loc['2018-02-06'] / f.svxy_close.loc['2018-02-02'] - 1),
             'SVXY_old_Feb_month_return': float(f.svxy_close.loc['2018-02-27'] / f.svxy_close.loc['2018-01-31'] - 1),
             'scaled_current_minus0p5x_one_day_loss_range': [-0.5 * float(f.F2.loc['2018-02-05'] / f.F2.loc['2018-02-02'] - 1),
                                                             -0.5 * float(f.F1.loc['2018-02-05'] / f.F1.loc['2018-02-02'] - 1)],
             'note': 'Old objective was -1x the daily short-term VIX futures index; ProShares cut it to -0.5x effective 2018-02-28 '
                     '(references.csv R1). Scaled loss uses -0.5 x the front-two VX settlement change (constant-maturity index lies between). '
                     'Sample excluded from v0 primary backtest. Descriptive only.'}
    shock['portfolio_loss_at_20pct_range'] = [0.2 * v for v in shock['scaled_current_minus0p5x_one_day_loss_range']]
    pd.DataFrame(rows).to_csv(OUT / 'feb2018_rules.csv', index=False)
    gates.to_csv(OUT / 'feb2018_gate_states.csv')
    writejson(OUT / 'feb2018_shock.json', shock)


def crash_exposure(led):
    windows = {'COVID_2020': ('2020-02-19', '2020-04-30'), 'Aug_2024': ('2024-08-01', '2024-08-15'), 'Apr_2025': ('2025-04-01', '2025-04-30')}
    svxy = pd.read_csv(ROOT / 'results/ledger_SVXY_100.csv', index_col=0, parse_dates=True)['return']
    rows = []
    for ev, (a, b) in windows.items():
        worst = svxy.loc[a:b].idxmin()
        for n in ['SVXY_20'] + RULES:
            l = led[n]
            held = float(l.ending_weight.shift(1).loc[worst])
            rows.append({'event': ev, 'worst_SVXY_day': str(worst.date()), 'SVXY_return_that_day': float(svxy.loc[worst]),
                         'model': n, 'weight_held_into_worst_day': held,
                         'window_return': float((1 + l['return'].loc[a:b]).prod() - 1)})
    pd.DataFrame(rows).to_csv(OUT / 'crash_exposure.csv', index=False)


# 6. Course application: mean-variance and estimation uncertainty (development only)
def mean_variance_dev(f, rf):
    x = f.loc['2018-03-01':'2022-12-31']
    R = pd.DataFrame({'SPY': x.spy_return, 'SVXY': x.svxy_return}).sub(rf.reindex(x.index), axis=0).dropna()

    def solve(R):
        mu = R.mean().to_numpy() * 252; S = R.cov().to_numpy() * 252
        best = (-np.inf, None)
        grid = np.linspace(0, 1, 201)
        for a in grid:  # long-only, fully invested risky mix; Sharpe is scale-free so cash split is irrelevant
            wv = np.array([1 - a, a]); sr = wv @ mu / np.sqrt(wv @ S @ wv)
            if sr > best[0]: best = (sr, a)
        inv = np.linalg.inv(S); mv = inv @ np.ones(2) / (np.ones(2) @ inv @ np.ones(2))
        return best[1], best[0], mv, mu, S
    a, sr, mv, mu, S = solve(R)
    rng = np.random.default_rng(7053); n = len(R); draws = []
    arr = R.to_numpy()
    for _ in range(1000):
        starts = rng.integers(0, n, int(np.ceil(n / 22)))
        idx = np.concatenate([(np.arange(22) + s) % n for s in starts])[:n]
        draws.append(solve(pd.DataFrame(arr[idx], columns=R.columns))[0])
    draws = np.array(draws)
    out = {'sample': 'development 2018-03-01..2022-12-31 only', 'ann_excess_mean': dict(zip(R.columns, mu.tolist())),
           'ann_vol': dict(zip(R.columns, np.sqrt(np.diag(S)).tolist())), 'correlation_SPY_SVXY': float(R.corr().iloc[0, 1]),
           'tangency_long_only_SVXY_share_of_risky': float(a), 'tangency_Sharpe': float(sr),
           'min_variance_unconstrained_risky_weights_SPY_SVXY': mv.tolist(),
           'min_variance_long_only_risky_weights_SPY_SVXY': [float(1-np.clip(mv[1],0,1)),float(np.clip(mv[1],0,1))],
           'bootstrap_SVXY_share_p5_p50_p95': np.quantile(draws, [.05, .5, .95]).tolist(),
           'bootstrap_share_of_draws_at_0': float((draws == 0).mean()), 'bootstrap_share_of_draws_at_100pct': float((draws == 1).mean()),
           'note': 'Week 2/3 illustration of mean-variance and estimation error. Not used to set the 20% cap or select any rule.'}
    np.savetxt(OUT / 'mv_bootstrap_draws.csv', draws, delimiter=',')
    writejson(OUT / 'mean_variance_dev.json', out)


def run():
    f = load(); rf = rf_returns(f)
    theoretical_vrp(f)
    vrp_to_svxy(f)
    d, led = static_vs_timing(f, rf)
    factor_attribution(f, rf, led)
    february_2018(f)
    crash_exposure(led)
    mean_variance_dev(f, rf)
    log('STR035 diagnostics written to results/str035')


if __name__ == '__main__':
    run()
