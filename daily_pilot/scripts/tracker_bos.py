#!/usr/bin/env python3
"""TRACKER BOS — break of structure 4h + confirmación 1h (PAPER_ONLY).

Pares validados con 20 seeds (doble verificación, semillas distintas):
  INJ, DOGE, DOT
"""
from __future__ import annotations
import argparse, datetime, json, sys
from pathlib import Path
B = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(B / 'daily_pilot' / 'scripts'))
import test_bos as T  # noqa: E402

D = B / 'daily_pilot' / 'datos'
J = D / 'tracker_bos.json'
PARES = ['INJUSDT','DOGEUSDT','DOTUSDT','USDBRL','BOVA11','COPX','DIA','ECH','EWY','GDX','GLD','SLV']


def iso():
    return datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')


def fecha(ts):
    return datetime.datetime.utcfromtimestamp(ts / 1000).strftime('%Y-%m-%d %H:%M')


def _ms_ahora() -> int:
    return int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000)


def _v_sin_abierta(v: list, tf_ms: int) -> list:
    """Descarta la ultima vela si todavia esta abierta (cierre no alcanzado)."""
    if v and v[-1]['ts'] + tf_ms > _ms_ahora():
        v = v[:-1]
    return v


def _simular_estado(v, s):
    """Simula una operación y devuelve el estado (reemplaza a T.simular_estado,
    que no existe en test_bos). Long y short, con BE y salida parcial."""
    i = s['i4']; e = float(s['entry']); st0 = float(s['stop']); tg = float(s['target'])
    maxb = int(s.get('max_bars', 96))
    if s.get('dir') == 'short':
        risk = st0 - e
        if risk <= 0:
            return {'estado': 'INVALIDA', 'resultado_R': 0.0, 'R_actual': 0.0,
                    'stop_actual': st0, 'barras': 0, 'cierre_ts': None}
        R = (e - tg) / risk
        be = e - s['be_at'] * risk if s.get('be_at') else None
        st = st0; be_hit = False; partial = False; realized = 0.0
        estado = 'ABIERTA'; cierre_ts = None; barras = 0
        fin = min(i + maxb, len(v))
        for j in range(i + 1, fin):
            barras = j - i
            hi, lo = v[j]['high'], v[j]['low']
            if be and not be_hit and lo <= be:
                be_hit = True; st = e
            if not partial and lo <= e - risk:
                partial = True; realized += 0.5
            if hi >= st:
                realized += -0.5 if partial else -1.0
                estado = 'CERRADA_STOP'; cierre_ts = v[j]['ts']; break
            if lo <= tg:
                realized += 0.5 * R if partial else R
                estado = 'CERRADA_TARGET'; cierre_ts = v[j]['ts']; break
        if estado == 'ABIERTA':
            if i + maxb <= len(v):
                estado = 'CERRADA_TIEMPO'; cierre_ts = v[fin - 1]['ts']
            else:
                ultimo = v[-1]['close']
                realized += (0.5 if partial else 1.0) * (e - ultimo) / risk
        return {'estado': estado, 'resultado_R': round(realized, 4),
                'R_actual': round(realized, 4), 'stop_actual': round(st, 8),
                'barras': barras, 'cierre_ts': cierre_ts}
    # long
    risk = e - st0
    if risk <= 0:
        return {'estado': 'INVALIDA', 'resultado_R': 0.0, 'R_actual': 0.0,
                'stop_actual': st0, 'barras': 0, 'cierre_ts': None}
    R = (tg - e) / risk
    be = e + s['be_at'] * risk if s.get('be_at') else None
    st = st0; be_hit = False; partial = False; realized = 0.0
    estado = 'ABIERTA'; cierre_ts = None; barras = 0
    fin = min(i + maxb, len(v))
    for j in range(i + 1, fin):
        barras = j - i
        hi, lo = v[j]['high'], v[j]['low']
        if be and not be_hit and hi >= be:
            be_hit = True; st = e
        if not partial and hi >= e + risk:
            partial = True; realized += 0.5
        if lo <= st:
            realized += (0.5 * (0.0 if st == e else -1.0) if partial
                         else (0.0 if st == e else -1.0))
            estado = 'CERRADA_BE' if st == e else 'CERRADA_STOP'
            cierre_ts = v[j]['ts']; break
        if hi >= tg:
            realized += 0.5 * R if partial else R
            estado = 'CERRADA_TARGET'; cierre_ts = v[j]['ts']; break
    if estado == 'ABIERTA':
        if i + maxb <= len(v):
            estado = 'CERRADA_TIEMPO'; cierre_ts = v[fin - 1]['ts']
        else:
            ultimo = v[-1]['close']
            realized += (0.5 if partial else 1.0) * (ultimo - e) / risk
    return {'estado': estado, 'resultado_R': round(realized, 4),
            'R_actual': round(realized, 4), 'stop_actual': round(st, 8),
            'barras': barras, 'cierre_ts': cierre_ts}


def actualizar(verbose=False):
    j = json.loads(J.read_text()) if J.exists() else {
        'version': 1, 'paper_only': True, 'creado': iso(), 'operaciones': []}
    ops = j['operaciones']
    idx = {(o['par'], o['senal_ts']): o for o in ops}
    nuevas = 0
    ahora_ms = _ms_ahora()
    for par in PARES:
        v4, v1 = T.cargar(par, '4h'), T.cargar(par, '1h')
        if not v4 or not v1:
            continue
        v4 = _v_sin_abierta(v4, 4 * 3600 * 1000)
        v1 = _v_sin_abierta(v1, 3600 * 1000)
        for s in T.detectar(v4, v1, 'long'):
            ts = int(v4[s['i4']]['ts'])
            key = (par, ts)
            o = idx.get(key)
            if o is None:
                o = {'id': f'{par}-{ts}', 'par': par, 'senal_ts': ts,
                     'senal_fecha': fecha(ts),
                     'origen': 'replay' if not j.get('desde_ts') or ts <= j['desde_ts'] else 'forward'}
                ops.append(o); idx[key] = o; nuevas += 1
            # Plan congelado (entrada/stop/target) se escribe UNA sola vez.
            # El campo real es 'congelada' (no 'congelado'): leer el otro
            # reescribía el plan y re-sellaba 'emitida' en cada corrida.
            if not (o.get('congelada') or o.get('congelado')):
                o.update({'estrategia': 'bos_long',
                          'entrada': round(s['entry'], 4),
                          'stop': round(s['stop'], 4),
                          'target': round(s['target'], 4),
                          'congelada': True, 'emitida': iso()})
            if o.get('origen') != 'forward':
                # replay histórico: NO se recalcula (backtest ya validado, números intactos)
                continue
            # forward: el resultado se recalcula con las velas actuales en cada ejecución.
            # Plan congelado respetado: si la op ya tiene entrada/stop/target guardados,
            # se usan esos (no se re-deriva el snapshot de velas).
            s_eff = dict(s)
            if o.get('entrada') is not None:
                s_eff['entry'] = o['entrada']
            if o.get('stop') is not None:
                s_eff['stop'] = o['stop']
            if o.get('target') is not None:
                s_eff['target'] = o['target']
            # Una operación ABIERTA no se marca cerrada hasta que stop/target/time
            # realmente se cumplen (bug corregido: antes quedaba CERRADA_BOS R=0).
            st = _simular_estado(v4, s_eff)
            o.update({'estado': st['estado'],
                      'resultado_R': st['resultado_R'],
                      'R_actual': st.get('R_actual'),
                      'stop_actual': st.get('stop_actual'),
                      'barras': st.get('barras', 0),
                      'cierre_fecha': fecha(st['cierre_ts']) if st.get('cierre_ts') else None,
                      'actualizado': iso()})
    if not j.get('desde_ts'):
        j['desde_ts'] = max([o['senal_ts'] for o in ops], default=0)
    ops.sort(key=lambda o: (o['senal_ts'], o['par']))
    r = [float(o.get('resultado_R') or 0) for o in ops]
    eq = peak = dd = 0.0
    for x in r:
        eq += x; peak = max(peak, eq); dd = min(dd, eq - peak)
    j['generado'] = iso()
    j['resumen'] = {'n': len(r), 'win': round(100*sum(1 for x in r if x>0)/len(r),1) if r else 0,
                    'total_R': round(eq,2), 'dd_R': round(dd,2),
                    'forward_n': sum(1 for o in ops if o.get('origen')=='forward')}
    j['config'] = {'estrategia':'BOS 4h+1h long','pares':PARES,'seeds':20}
    J.write_text(json.dumps(j, indent=2, ensure_ascii=False)+'\n')
    if verbose:
        s=j['resumen']
        print(f"BOS · {s['n']} ops · {s['win']}% · {s['total_R']:+.2f}R · "
              f"DD {s['dd_R']:.2f}R · +{nuevas} nuevas · forward {s['forward_n']}")
    return j


if __name__ == '__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--resumen',action='store_true')
    a=ap.parse_args()
    if a.resumen:
        print(json.dumps((json.loads(J.read_text()) if J.exists() else {}).get('resumen',{}),indent=2))
    else:
        actualizar(verbose=True)
