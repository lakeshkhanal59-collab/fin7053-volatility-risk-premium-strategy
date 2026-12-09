"""Locked historical VRP signal for December 7, 2026. GET requests only.

Run with Python 3; no third-party packages required. Credentials come from
environment variables. Set APCA_API_KEY_ID and APCA_API_SECRET_KEY privately.
No credentials, account information, or orders are printed or saved.
"""
import csv
import io
import json
import math
import os
import statistics
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

DAY = '2026-12-07'
START = '2026-10-20'
END = '2026-12-08T00:00:00Z'
HORIZON_END = '2027-01-06'
ET = ZoneInfo('America/New_York')


def main():
    key = os.environ.get('APCA_API_KEY_ID')
    secret = os.environ.get('APCA_API_SECRET_KEY')
    if not (key and secret):
        raise ValueError('Set APCA_API_KEY_ID and APCA_API_SECRET_KEY privately before running.')
    headers = {'APCA-API-KEY-ID': key, 'APCA-API-SECRET-KEY': secret}

    def get(base, path, params=None):
        url = base + path + ('?' + urlencode(params) if params else '')
        req = urllib.request.Request(url, method='GET', headers=headers if base.endswith('alpaca.markets') else {'User-Agent': 'FIN7053-readonly-signal/1.0'})
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.read().decode()

    def alpaca(base, path, params):
        result = json.loads(get(base, path, params))
        if isinstance(result, dict) and result.get('next_page_token'):
            raise ValueError('Unexpected pagination; no signal calculated.')
        return result

    data_base = 'https://data.alpaca.markets'
    params = {'timeframe': '1Day', 'start': START, 'end': END, 'feed': 'sip', 'adjustment': 'raw', 'limit': 1000}
    print('Retrieving completed Alpaca SIP SPY data...', flush=True)
    raw = alpaca(data_base, '/v2/stocks/SPY/bars', params)
    bars = raw.get('bars') or []
    adjusted = alpaca(data_base, '/v2/stocks/SPY/bars', {**params, 'adjustment': 'all'})
    actions = alpaca(data_base, '/v1/corporate-actions', {'symbols': 'SPY', 'types': 'cash_dividend,forward_split,reverse_split', 'start': START, 'end': DAY, 'limit': 1000})
    calendar = alpaca('https://paper-api.alpaca.markets', '/v2/calendar', {'start': START, 'end': HORIZON_END})
    dates = [datetime.fromisoformat(b['t'].replace('Z', '+00:00')).astimezone(ET).date().isoformat() for b in bars]
    expected = [c['date'] for c in calendar if START <= c['date'] <= DAY]
    if dates != expected or not dates or dates[-1] != DAY:
        raise ValueError('SPY data missing a required session or completed December 7 bar.')
    if any(not math.isfinite(float(b['c'])) or float(b['c']) <= 0 for b in bars):
        raise ValueError('Invalid raw closing price.')
    dividends, splits = {}, {}
    acts = actions.get('corporate_actions', {})
    for action in acts.get('cash_dividends', []):
        if action['symbol'] == 'SPY':
            d = action['ex_date']
            dividends[d] = dividends.get(d, 0.0) + float(action['rate'])
    for kind in ['forward_splits', 'reverse_splits']:
        for action in acts.get(kind, []):
            if action['symbol'] == 'SPY':
                d = action['ex_date']
                splits[d] = splits.get(d, 1.0) * float(action['new_rate']) / float(action['old_rate'])
    total_returns = [(float(bars[i]['c']) * splits.get(dates[i], 1.0) + dividends.get(dates[i], 0.0)) / float(bars[i-1]['c']) - 1 for i in range(1, len(bars))]
    adjusted_bars = adjusted.get('bars') or []
    if [b['t'] for b in adjusted_bars] != [b['t'] for b in bars]:
        raise ValueError('Raw and adjusted session dates disagree.')
    discrepancy = max(abs(total_returns[i-1] - (float(adjusted_bars[i]['c']) / float(adjusted_bars[i-1]['c']) - 1)) for i in range(1, len(bars)))
    if not math.isfinite(discrepancy) or discrepancy > 0.0002:
        raise ValueError('Original 2-basis-point corporate-action cross-check failed.')
    print('Retrieving official dated Cboe VIX history...', flush=True)
    rows = list(csv.DictReader(io.StringIO(get('https://cdn.cboe.com', '/api/global/us_indices/daily_prices/VIX_History.csv'))))
    match = [row for row in rows if datetime.strptime(row['DATE'].strip(), '%m/%d/%Y').date().isoformat() == DAY]
    if len(match) != 1:
        raise ValueError('Official December 7 VIX row missing or duplicated; no stale-date substitution.')
    vix = float(match[0]['CLOSE'])
    if not math.isfinite(vix) or vix <= 0:
        raise ValueError('Invalid VIX close.')
    log_returns = [math.log1p(r) for r in total_returns][-21:]
    if len(log_returns) != 21 or not all(math.isfinite(r) for r in log_returns):
        raise ValueError('21 valid log total returns required.')
    horizon_dates = [c['date'] for c in calendar if DAY < c['date'] <= HORIZON_END]
    n = len(horizon_dates)
    if not 15 <= n <= 25:
        raise ValueError('Invalid 30-calendar-day session count.')
    variance = statistics.variance(log_returns)
    forecast = variance * n * 365 / 30
    implied = (vix / 100) ** 2
    vrp = implied - forecast
    future = [c['date'] for c in calendar if c['date'] > DAY]
    result = {
        'signal_date': DAY,
        'target_session': future[0],
        'model': 'original locked hist_vrp; no curve or stress filter',
        'total_return_formula': '(close * split_ratio + ex_date_cash_dividend) / previous_close - 1',
        'return_count': 21,
        'return_window_start': dates[-21],
        'return_window_end': dates[-1],
        'mean_daily_log_return': statistics.mean(log_returns),
        'sum_squared_deviations': sum((r - statistics.mean(log_returns)) ** 2 for r in log_returns),
        'sample_variance_denominator': 20,
        'daily_log_return_sample_variance': variance,
        'horizon_end': HORIZON_END,
        'horizon_sessions': n,
        'annualization_multiplier': n * 365 / 30,
        'annualized_forecast_variance': forecast,
        'annualized_forecast_volatility_decimal': math.sqrt(forecast),
        'annualized_forecast_volatility_percent': math.sqrt(forecast) * 100,
        'official_cboe_vix_close': vix,
        'implied_variance': implied,
        'expected_vrp': vrp,
        'entry_signal': 'ON' if vrp > 0 else 'OFF',
        'target_svxy_allocation_percent': 20 if vrp > 0 else 0,
        'max_total_return_crosscheck_discrepancy': discrepancy,
        'horizon_session_dates': horizon_dates,
        'orders_submitted': 0,
    }
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    try:
        main()
    except urllib.error.HTTPError as error:
        print(f'BLOCKED: HTTP {error.code}. No signal inferred; no order submitted.', file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as error:
        print(f'BLOCKED: Network connection failed: {error.reason}. No order submitted.', file=sys.stderr)
        sys.exit(1)
    except Exception as error:
        print(f'BLOCKED: {type(error).__name__}: {error}. No order submitted.', file=sys.stderr)
        sys.exit(1)
