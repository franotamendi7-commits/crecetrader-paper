#!/usr/bin/env python3
"""ACTUALIZAR VELAS — incremental, 13 pares operativos, 1h y 4h.

Solo baja desde la ultima vela guardada. Corre cada 15 min.
Los trackers leen estos archivos: sin esto el forward esta congelado.
"""
from __future__ import annotations
import argparse, datetime, json, sys, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE / 'daily_pilot' / 'scripts'))
from descargar_velas import BINANCE, BINANCE_FALLBACK, BINANCE_TF, DIR, klines_page  # noqa: E402

PARESES = [
    'BTCUSDT','XRPUSDT','HBARUSDT','LINKUSDT','AVAXUSDT','FILUSDT','NEARUSDT',
    'THETAUSDT','ETCUSDT','ARBUSDT','INJUSDT','DOGEUSDT','DOTUSDT',
]
LIM = 1000

# Techo global del paso (seg). Si Binance no responde se corta y se siguen con las
# velas existentes (vienen del repo de datos, 0/5). Evita que el job se cancele a los 10 min.
DEADLINE_SEC = 120


def fetch(par: str, tf: str, desde: int | None, timeout: int = 10):
    return klines_page(par, tf, desde or 1483228800000, LIM, timeout=timeout)


def actualizar(par: str, tf: str, verbose=False, deadline: float | None = None) -> dict:
    path = DIR / f'{par}_{tf}.json'
    velas = json.loads(path.read_text()).get('velas', []) if path.exists() else []
    if not velas:
        # Sin cache: backfill COMPLETO desde 2017 hasta 'ahora' (descargar pagina).
        # Evita el bug anterior (5 lotes desde 2017 => cargaba las velas mas VIEJAS, no las actuales).
        from descargar_velas import descargar
        vs = descargar(par, tf)
        path.write_text(json.dumps({'par':par,'tf':tf,'fuente':'binance','velas':vs}, indent=1, ensure_ascii=False))
        return {'par':par,'tf':tf,'nuevas':len(vs),'total':len(vs),
                'ultima':datetime.datetime.utcfromtimestamp(vs[-1]['ts']/1000).strftime('%Y-%m-%d %H:%M') if vs else ''}
    if deadline and time.monotonic() > deadline:
        return {'par':par,'tf':tf,'nuevas':0,'total':len(velas),'techo':'techo global alcanzado'}
    desde = velas[-1]['ts'] + 1
    nuevas = []
    for _ in range(5):
        if deadline and time.monotonic() > deadline:
            break
        lote = fetch(par, tf, desde)
        if not lote:
            break
        nuevas += [{'ts': int(k[0]), 'open': float(k[1]), 'high': float(k[2]),
                    'low': float(k[3]), 'close': float(k[4]), 'volumen': float(k[5])}
                   for k in lote]
        if len(lote) < LIM:
            break
        desde = int(lote[-1][0]) + 1
        time.sleep(0.12)
    if nuevas:
        velas += [v for v in nuevas if not velas or v['ts'] > velas[-1]['ts']]
        path.write_text(json.dumps({'par':par,'tf':tf,'fuente':'binance',
                                    'velas':velas}, indent=1, ensure_ascii=False))
    return {'par':par,'tf':tf,'nuevas':len(nuevas),'total':len(velas),
            'ultima':datetime.datetime.utcfromtimestamp(velas[-1]['ts']/1000).strftime('%Y-%m-%d %H:%M') if velas else ''}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--pares',nargs='*',default=PARESES)
    ap.add_argument('--tf',nargs='+',default=['1h','4h'])
    a=ap.parse_args()
    deadline = time.monotonic() + DEADLINE_SEC
    res=[]
    for par in a.pares:
        if time.monotonic() > deadline:
            print(f'[techo {DEADLINE_SEC}s] se corta el incremental; se quedan con las velas existentes', flush=True)
            break
        for tf in a.tf:
            try:
                r=actualizar(par,tf,deadline=deadline)
            except Exception as e:
                r={'par':par,'tf':tf,'nuevas':-1,'error':f'{type(e).__name__}: {e}'}
            res.append(r)
            print(f"{r['par']:>10} {r['tf']:>3} +{r['nuevas']:>4} · {r.get('ultima','')} "
                  f"{r.get('error','')}", flush=True)
    ok=sum(1 for r in res if r['nuevas']>=0)
    tot=sum(max(0,r['nuevas']) for r in res)
    print(f"OK {ok}/{len(res)} · {tot} velas nuevas", flush=True)


if __name__=='__main__': main()
