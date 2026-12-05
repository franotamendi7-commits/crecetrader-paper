#!/usr/bin/env python3
"""PROCESADOR BATCH — 100 capturas de acciones en una sola corrida.

Uso (mañana, cuando Francisco pase las capturas):
  1. Pegar los tickers extraídos en `datos/capturas_100_tickers.txt`
     (uno por línea, formato: TICKER o TICKER=SIMBOLO_YAHOO).
  2. Correr: /usr/bin/python3 scripts/procesar_capturas_batch.py
  3. Entrega: resultados_batch.jsonl + batch_resumen.md + asignacion final.

No descarga nada masivamente sin verificar antes. PAPER_ONLY.
"""
from __future__ import annotations
import json, sys, time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import yfinance as yf
import numpy as np

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B / 'scripts'))
import backtest_etfs3 as T

TICKERS = B / 'datos' / 'capturas_100_tickers.txt'
OUT = B / 'datos' / 'resultados_batch.jsonl'
RES = B / 'datos' / 'batch_resumen.md'
RIESGO = 0.0017
ANIOS = 2.39


def leer_tickers() -> dict[str, str]:
    if not TICKERS.exists():
        print(f'FALTA {TICKERS}'); return {}
    out = {}
    for line in TICKERS.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if '=' in line:
            q, s = line.split('=', 1); out[q.strip()] = s.strip()
        else:
            out[line] = line
    return out


def verificar(par: str, sym: str) -> tuple[bool, int, str]:
    """1 sola consulta Yahoo; sufijo ya resuelto en el archivo de entrada."""
    try:
        h = yf.Ticker(sym).history(period='730d', interval='4h',
                                   auto_adjust=False).dropna(subset=['Close'])
        if h is None or len(h) < 200:
            return False, 0, 'SIN_VELAS'
        cl = h['Close'].astype(float).values
        if not (np.isfinite(cl).all() and cl.min() > 0):
            return False, len(h), 'DATO_INVALIDO'
        velas = [{'ts': int(ts.timestamp()*1000), 'open': float(r['Open']),
                  'high': float(r['High']), 'low': float(r['Low']),
                  'close': float(r['Close']), 'volumen': float(r.get('Volume', 0) or 0)}
                 for ts, r in h.iterrows()]
        (B/'datos'/'velas'/f'{par}_4h.json').write_text(
            json.dumps({'par': par, 'symbol_yahoo': sym, 'velas': velas}, ensure_ascii=False))
        return True, len(velas), 'OK'
    except Exception as e:
        return False, 0, f'ERROR:{str(e)[:50]}'


def main():
    mp = leer_tickers()
    if not mp:
        return 2
    print(f'tickers: {len(mp)}', flush=True)
    integ, rows = [], []
    for i, (par, sym) in enumerate(mp.items(), 1):
        ok, n, estado = verificar(par, sym)
        integ.append({'par': par, 'symbol': sym, 'n': n, 'estado': estado})
        print(f'[{i}/{len(mp)}] {par:8} {sym:10} n={n:5} {estado}', flush=True)
        if not ok:
            continue
        v = T.cargar_velas(par, '4h')
        for est in ('bos', 'pullback', 'reversion', 'scalein'):
            try:
                r = T.correr_par(par, est, v)
                if not r:
                    continue
                r['tf'] = '4h'
                r['profit_anual_pct'] = round(r['real'] * (r['n']/ANIOS) * RIESGO * 100, 2)
                r['dd_pct'] = round(abs(r['dd']) * RIESGO * 100, 2)
                rows.append(r)
            except Exception as e:
                rows.append({'par': par, 'estrategia': est, 'n': 0,
                             'veredicto': 'ERROR', 'motivo': str(e)[:80]})
        time.sleep(0.5)

    OUT.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n')

    positivos = [r for r in rows if r.get('profit_anual_pct', 0) > 0 and r['n'] >= 20]
    positivos.sort(key=lambda r: -(r['profit_anual_pct'] / max(r['dd_pct'], 0.01)))
    # un par = una estrategia (la de mayor score)
    mejor = {}
    for r in positivos:
        sc = r['profit_anual_pct'] / max(r['dd_pct'], 0.01)
        if r['par'] not in mejor or sc > mejor[r['par']][0]:
            mejor[r['par']] = (sc, r)
    final = sorted(mejor.values(), key=lambda x: -x[0])

    L = ['# BATCH DE CAPTURAS — resumen', '',
         f'Generado: {datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}', '',
         f'- Tickers recibidos: {len(mp)}',
         f'- Con velas reales: {sum(1 for x in integ if x["estado"]=="OK")}',
         f'- Sin velas: {sum(1 for x in integ if x["estado"]!="OK")}',
         f'- Pruebas: {len(rows)} · veredictos: {dict(Counter(r["veredicto"] for r in rows))}',
         f'- Profit positivo: {len(positivos)} · pares finales: {len(final)}', '',
         '| Par | Estrategia | Profit/año | DD | Score |',
         '|---|---|---:|---:|---:|']
    for sc, r in final[:60]:
        L.append(f'| {r["par"]} | {r["estrategia"]} | +{r["profit_anual_pct"]:.2f}% | '
                 f'{r["dd_pct"]:.2f}% | {sc:.2f} |')
    L += ['', '**Pendiente**: doble verificación (splits + 20 seeds) sobre los pares finales.',
          '**PAPER_ONLY** — ninguna orden real.']
    RES.write_text('\n'.join(L) + '\n')
    (B/'datos'/'batch_integridad.json').write_text(json.dumps(integ, indent=2)+'\n')

    print(f'\nOK={sum(1 for x in integ if x["estado"]=="OK")}/{len(mp)} '
          f'positivos={len(positivos)} finales={len(final)}', flush=True)
    print(f'-> {OUT}\n-> {RES}', flush=True)


if __name__ == '__main__':
    main()
