#!/usr/bin/env python3
"""Confluencia TradingView en vivo (solo lectura) para el panel Pro.

Usa /usr/bin/python3 (tiene tradingview_ta v3.3.0 + yfinance).
NO reemplaza velas: Yahoo/Binance siguen siendo la fuente de backtest.
Es una confirmacion mas, nunca una orden (PAPER_ONLY).
"""
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'datos' / 'confluencia_tv.json'
PY = '/usr/bin/python3'

SCRIPT = r'''
import json, sys
from tradingview_ta import TA_Handler, Interval
par = sys.argv[1]
tf = sys.argv[2] if len(sys.argv) > 2 else '1h'
iv = {'1h': Interval.INTERVAL_1_HOUR,
      '4h': Interval.INTERVAL_4_HOURS,
      '1d': Interval.INTERVAL_1_DAY}.get(tf, Interval.INTERVAL_1_HOUR)
sym = par.replace('USDT', '')
h = TA_Handler(symbol=sym, screener='crypto', exchange='BINANCE', interval=iv)
a = h.get_analysis()
i = a.indicators
out = {'par': par, 'tf': tf, 'fuente': 'tradingview_ta',
       'recomendacion': a.summary['RECOMMENDATION'],
       'buy': a.summary['BUY'], 'neutral': a.summary['NEUTRAL'], 'sell': a.summary['SELL'],
       'RSI': round(i.get('RSI'), 2) if i.get('RSI') is not None else None,
       'EMA10': round(i.get('EMA10'), 4) if i.get('EMA10') is not None else None,
       'EMA200': round(i.get('EMA200'), 4) if i.get('EMA200') is not None else None,
       'close': i.get('close')}
print(json.dumps(out))
'''

PARES = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT', 'ADAUSDT',
         'THETAUSDT', 'HBARUSDT', 'ETCUSDT', 'ARBUSDT']


def _env_limpio():
    """Quitar PYTHONPATH heredado (venv 3.14 contamina el 3.9 de /usr/bin)."""
    import os
    env = dict(os.environ)
    env.pop('PYTHONPATH', None)
    env.pop('VIRTUAL_ENV', None)
    return env


def consultar(par: str) -> dict:
    """1 sola consulta (1h) + pausa para no agotar el rate limit de TradingView."""
    import time
    for intento in range(2):
        try:
            r = subprocess.run([PY, '-c', SCRIPT, par, '1h'],
                               capture_output=True, text=True, timeout=45,
                               env=_env_limpio())
            if r.returncode == 0 and r.stdout.strip():
                return json.loads(r.stdout.strip())
            if '429' in r.stderr:
                time.sleep(12)
        except Exception:
            time.sleep(3)
    return {'par': par, 'error': 'rate limit', 'fuente': 'tradingview_ta'}


def main():
    import time
    datos = []
    for p in PARES:
        datos.append(consultar(p))
        time.sleep(15)  # espaciar consultas: TradingView limita a ~1 req / 15s
    j = {'actualizado': subprocess.run(['date', '-u', '+%Y-%m-%dT%H:%M:%SZ'],
                                       capture_output=True, text=True).stdout.strip(),
         'fuente': 'tradingview_ta (confluencia, NO backtest)', 'datos': datos}
    OUT.write_text(json.dumps(j, indent=2, ensure_ascii=False) + '\n')
    ok = sum(1 for d in datos if d.get('recomendacion'))
    print(f'confluencia: {ok}/{len(datos)} pares -> {OUT}')


if __name__ == '__main__':
    main()
