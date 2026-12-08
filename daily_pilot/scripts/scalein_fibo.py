#!/usr/bin/env python3
"""SCALE-IN FIBONACCI — la idea de Francisco, medida.

Concepto (de sus capturas 25/11):
  · Cambio de ESTRUCTURA confirmado en 1h + validación en 4h.
  · Entrada inicial en la zona del mínimo de rango / Fibo 0.382-0.5.
  · Si el precio retrocede a 0.5 y 0.61, AGREGAR capital (promediar).
  · Stop fijo estructural (bajo el mínimo del tramo).
  · Riesgo TOTAL máximo 5% del capital (no 5% por tramo).
  · Target extensión Fibo 1.25 / 1.5.

Corrección 2026-12-05: la detección ahora devuelve el ESTADO real de cada
operación (CERRADA_TARGET / CERRADA_STOP / CERRADA_TIEMPO / ABIERTA) con el
precio de salida, las piernas exactas y el R de entrada, para que el tracker
pueda evaluar las forward EN VIVO (antes: se marcaban CERRADAS al detectar
con el PnL del backtest y nunca se reevaluaban).

Se mide con velas 1h reales. PAPER_ONLY.
"""
import sys, json, math, statistics, datetime
from pathlib import Path
sys.path.insert(0, '/Users/franciscootamendi/YouTubeTradingAgent/daily_pilot/scripts')

V = Path('/Users/franciscootamendi/YouTubeTradingAgent/daily_pilot/datos/velas')
CAPITAL = 5680.38          # capital real de la captura de Quantfury
RIESGO_TOTAL = 0.02        # 2% del capital por operación
MIN_R = 0.04               # filtro: target al menos 4% sobre el stop


def ema(vals, n):
    k=2/(n+1); e=None; out=[None]*len(vals)
    for i,x in enumerate(vals):
        e=x if e is None else x*k+e*(1-k); out[i]=e
    return out


def swing_highs(v, n=5):
    out=[]
    for i in range(n,len(v)-n):
        if all(v[i]['high']>=x['high'] for x in v[i-n:i]+v[i+1:i+1+n]):
            out.append((i,v[i]['high']))
    return out


def _cfg(look=24, max_rango=0.12, stop_pct=0.03, target=1.25, swing_n=5, max_bars=72):
    return dict(look=look, max_rango=max_rango, stop_pct=stop_pct,
                target=target, swing_n=swing_n, max_bars=max_bars)


def detectar(v1, v4, cfg):
    """Genera operaciones con scale-in. Devuelve además el estado real de cada
    una evaluado con las velas ACTUALES (para forward en vivo)."""
    c=[x['close'] for x in v1]; l=[x['low'] for x in v1]; h=[x['high'] for x in v1]
    e20=ema(c,20); e50=ema(c,50)
    sh=swing_highs(v1, cfg['swing_n'])
    c4=[x['close'] for x in v4]; e4=ema(c4,50)
    t4={x['ts']: (c4[i] > e4[i] if e4[i] else False) for i,x in enumerate(v4)}
    ops=[]
    i=cfg['look']+200
    while i < len(v1)-1:
        lo=min(l[i-cfg['look']:i]); hi=max(h[i-cfg['look']:i]); rng=hi-lo
        if rng<=0 or rng/lo > cfg['max_rango']:
            i+=1; continue
        fib382=lo+rng*0.382; fib5=lo+rng*0.5; fib61=lo+rng*0.618
        if not (fib382*0.995 <= c[i] <= fib5*1.005):
            i+=1; continue
        prev=[p for (j,p) in sh if j<i]
        if not prev:
            i+=1; continue
        if c[i] <= prev[-1]:
            i+=1; continue
        ts4 = v1[i]['ts'] - (v1[i]['ts'] % (4*3600*1000))
        if not t4.get(ts4, False):
            i+=1; continue
        if e20[i] and e50[i] and e20[i] < e50[i]:
            i+=1; continue

        stop = lo * (1 - cfg['stop_pct'])
        t125 = lo + rng*1.25; t15 = lo + rng*1.5
        tgt = t125 if cfg['target']==1.25 else t15
        legs=[(i, c[i], 0.4)]
        j=i+1; added5=added61=False
        hit_target=False; hit_stop=False
        maxb=i+cfg['max_bars']
        while j < len(v1) and j <= maxb:
            if not added5 and l[j] <= fib5*1.002 and c[j] >= fib5*0.995:
                legs.append((j, c[j], 0.3)); added5=True
            if not added61 and l[j] <= fib61*1.002 and c[j] >= fib61*0.995:
                legs.append((j, c[j], 0.3)); added61=True
            if l[j] <= stop:
                hit_stop=True; break
            if h[j] >= tgt:
                hit_target=True; break
            j+=1
        if hit_target:
            exit_i=j; exit_price=tgt; estado='CERRADA_TARGET'
        elif hit_stop:
            exit_i=j; exit_price=stop; estado='CERRADA_STOP'
        elif j > maxb:
            exit_i=maxb; exit_price=v1[maxb]['close']; estado='CERRADA_TIEMPO'
        else:
            exit_i=min(j, len(v1)-1); exit_price=v1[exit_i]['close']; estado='ABIERTA'
        # PnL con las piernas y el precio de salida (mismo esquema que antes)
        pnl=0.0
        for (ei,entry,peso) in legs:
            riesgo_usd=CAPITAL*RIESGO_TOTAL*peso
            dist=entry-stop
            if dist<=0: continue
            und=riesgo_usd/dist
            pnl += und*(exit_price-entry)
        ops.append({'i':i,'entry':c[i],'ts':v1[i]['ts'],'legs':len(legs),
                    'stop':stop,'target':tgt,'exit_price':exit_price,'exit_i':exit_i,
                    'pnl':pnl,'ret_pct':100*pnl/CAPITAL,
                    'R': (pnl / (CAPITAL*RIESGO_TOTAL*sum(p for _,_,p in legs))) if (legs and CAPITAL and RIESGO_TOTAL) else 0.0,
                    'R_entrada':(tgt-stop)/stop if stop>0 else 0.0,  # filtro MIN_R
                    'estado':estado,'legs_detail':legs,
                    'hit_target':hit_target,'hit_stop':hit_stop})
        # salto para no solapar: desde la salida
        i = (exit_i+1) if exit_i+1 > i else i+1
    return ops


PARES_VALIDADOS = []  # re-baseline 2026-12-07: scale-in INVALIDADO por look-ahead (filtro por R realizado)


def detectar_validados(v1, v4):
    """Scale-in con el filtro R>=4% aplicado (filtro de ENTRADA, no de salida)."""
    ops = detectar(v1, v4, _cfg())
    return [o for o in ops if o.get('R_entrada', 0) >= MIN_R]


def metricas(ops):
    if not ops: return None
    p=[o['pnl'] for o in ops]
    eq=peak=dd=0.0
    for x in p:
        eq+=x; peak=max(peak,eq); dd=min(dd,eq-peak)
    w=[x for x in p if x>0]; l=[x for x in p if x<=0]
    return {'n':len(ops),'retorno':round(eq,2),'pct':round(100*eq/CAPITAL,1),
            'win':round(100*len(w)/len(p),1),'dd':round(dd,2),
            'E':round(statistics.mean(p),2),
            'legs':round(statistics.mean(o['legs'] for o in ops),2)}


if __name__=='__main__':
    v1=json.loads((V/'BTCUSDT_1h.json').read_text())['velas']
    v4=json.loads((V/'BTCUSDT_4h.json').read_text())['velas']
    print(f"velas 1h: {len(v1)} | 4h: {len(v4)}")
    print(f"{'look':>5} {'maxr':>6} {'stop%':>6} {'tgt':>5} | {'n':>4} {'ret$':>8} {'%':>7} {'win':>6} {'dd$':>8} {'legs':>5}")
    res=[]
    for look,rango,stop,tgt in [(24,0.12,0.03,1.25),(24,0.12,0.03,1.5),
                                (48,0.15,0.03,1.25),(48,0.15,0.04,1.25),
                                (12,0.08,0.02,1.25),(48,0.15,0.03,1.5)]:
        cfg=_cfg(look=look,max_rango=rango,stop_pct=stop,target=tgt)
        ops=detectar(v1,v4,cfg); m=metricas(ops)
        if not m: continue
        print(f"{look:>5} {rango:>6.2f} {stop:>6.2f} {tgt:>5.2f} | {m['n']:>4} {m['retorno']:>8.2f} {m['pct']:>6.1f}% "
              f"{m['win']:>5.1f}% {m['dd']:>8.2f} {m['legs']:>5.2f}")
        res.append((m['pct'],look,rango,stop,tgt,m))
    res.sort(reverse=True)
    print("\nmejor:",res[0][1:5] if res else None)