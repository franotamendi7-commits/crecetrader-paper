#!/usr/bin/env python3
"""ACTUALIZAR VELAS DE ETFs (Yahoo) de forma incremental. 1h + 4h.

Cubre los 9 pares congelados del universo (BOS + SHY). Los 8 primeros van con su
símbolo directo en Yahoo; BOVA11 se toma de BOVA11.SA (B3) — verificado idéntico
al BOVA11 actual en el solape de fechas (mismos precios).

Aprende desde la última vela guardada y resamplea 4h. Requiere solo stdlib (urllib).
"""
from __future__ import annotations
import argparse, datetime, json, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / 'daily_pilot' / 'datos' / 'velas'
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh)'}

# par -> ticker Yahoo (BOVA11 solo existe como BOVA11.SA en Yahoo/B3)
PARES = {
    'COPX': 'COPX', 'DIA': 'DIA', 'ECH': 'ECH', 'EWY': 'EWY',
    'GDX': 'GDX', 'GLD': 'GLD', 'SLV': 'SLV', 'SHY': 'SHY',
    'BOVA11': 'BOVA11.SA',
}
DEADLINE_SEC = 120


def _chart(ticker: str, desde_ms: int, hasta_ms: int | None = None, interval: str = '1h') -> list[dict]:
    hasta = hasta_ms or int(time.time() * 1000)
    p1, p2 = desde_ms // 1000, hasta // 1000
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?period1={p1}&period2={p2}&interval={interval}")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        d = json.load(r)
    res = d['chart']['result'][0]
    ts = res.get('timestamp') or []
    q = res['indicators']['quote'][0]
    out = []
    for i, t in enumerate(ts):
        c = q['close'][i]
        if c is None:
            continue
        o = q['open'][i]; h = q['high'][i]; lo = q['low'][i]
        o = o if o is not None else c; h = h if h is not None else c; lo = lo if lo is not None else c
        if not (o > 0 and h > 0 and lo > 0 and c > 0):
            continue
        out.append({'ts': int(t * 1000), 'open': float(o), 'high': float(h),
                   'low': float(lo), 'close': float(c), 'volumen': 0})
    return out


def _resample(v: list[dict], horas: int = 4) -> list[dict]:
    step = horas * 3600 * 1000
    out, cur = [], None
    for x in v:
        b = (x['ts'] // step) * step
        if cur is None or cur['ts'] != b:
            if cur:
                out.append(cur)
            cur = {'ts': b, 'open': x['open'], 'high': x['high'],
                   'low': x['low'], 'close': x['close'], 'volumen': 0}
        else:
            cur['high'] = max(cur['high'], x['high'])
            cur['low'] = min(cur['low'], x['low'])
            cur['close'] = x['close']
    if cur:
        out.append(cur)
    return out


def _merge(existing: list[dict], nuevas: list[dict]) -> list[dict]:
    by = {x['ts']: x for x in existing}
    for n in nuevas:
        if n['ts'] > (existing[-1]['ts'] if existing else 0):
            by[n['ts']] = n
    return [by[k] for k in sorted(by)]


def actualizar(par: str, ticker: str, deadline: float | None = None) -> dict:
    p1 = OUT / f'{par}_1h.json'
    prev = json.loads(p1.read_text()).get('velas', []) if p1.exists() else []
    if prev and deadline and time.monotonic() > deadline:
        return {'par': par, 'nuevas': 0, 'total': len(prev), 'techo': 'deadline'}
    if prev:
        desde = prev[-1]['ts'] + 1
        nuevas = _chart(ticker, desde)
        nuevas = [n for n in nuevas if n['ts'] > prev[-1]['ts']]
        velas = _merge(prev, nuevas)
    else:
        # sin cache: backfill amplio
        desde = int((time.time() - 400 * 86400) * 1000)
        velas = _chart(ticker, desde)
        nuevas = list(velas)
        if len(velas) < 100:
            return {'par': par, 'nuevas': -1, 'total': 0, 'error': 'pocas velas (backfill)'}
    p1.write_text(json.dumps({'par': par, 'tf': '1h', 'fuente': 'yahoo',
                              'velas': velas}, indent=1, ensure_ascii=False))
    v4 = _resample(velas)
    (OUT / f'{par}_4h.json').write_text(json.dumps({'par': par, 'tf': '4h', 'fuente': 'yahoo',
                                                    'velas': v4}, indent=1, ensure_ascii=False))
    return {'par': par, 'nuevas': len(nuevas),
            'total': len(velas),
            'ultima': datetime.datetime.fromtimestamp(velas[-1]['ts'] / 1000, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pares', nargs='*', default=list(PARES))
    a = ap.parse_args()
    deadline = time.monotonic() + DEADLINE_SEC
    for par in a.pares:
        if time.monotonic() > deadline:
            print(f'[techo {DEADLINE_SEC}s] corte incremental', flush=True)
            break
        tk = PARES.get(par, par)
        try:
            r = actualizar(par, tk, deadline=deadline)
        except Exception as e:
            r = {'par': par, 'nuevas': -1, 'error': f'{type(e).__name__}: {e}'}
        print(f"{r['par']:>8} +{r.get('nuevas', -1):>4} · total={r.get('total', 0):>5} · {r.get('ultima', r.get('error', ''))}", flush=True)


if __name__ == '__main__':
    main()