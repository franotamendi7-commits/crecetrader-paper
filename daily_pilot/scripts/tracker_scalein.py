#!/usr/bin/env python3
"""TRACKER SCALE-IN — cartera de 5 pares validados (PAPER_ONLY).

Registra en daily_pilot/datos/tracker_scalein.json las operaciones del
scale-in Fibonacci con filtro R>=4%, riesgo 2% del capital.

CORRECCIÓN 2026-12-05: las operaciones FORWARD ahora se evalúan EN VIVO con
las velas actualizadas en cada ejecución. Antes se marcaban CERRADAS al
detectarlas con el PnL del backtest y nunca se reevaluaban (el forward se
congelaba con un resultado falso). Ahora:
  · replay (histórico): queda congelado con su PnL de backtest.
  · forward: se re-evalúa en cada corrida; cierra en target/stop/time con el
    resultado REAL y, si no, queda ABIERTA con R no realizado.

Idempotente: merge por (par, timestamp). Lee velas directo del historico.
"""
from __future__ import annotations
import argparse, datetime, json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
PILOT = BASE / 'daily_pilot'
sys.path.insert(0, str(PILOT / 'scripts'))
import scalein_fibo as S  # noqa: E402

JOURNAL = PILOT / 'datos' / 'tracker_scalein.json'
S.RIESGO_TOTAL = 0.02
CFG = dict(look=24, max_rango=0.12, stop_pct=0.03, target=1.25,
           swing_n=5, max_bars=72)


def ahora_iso():
    return datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')


def fecha(ts):
    return datetime.datetime.utcfromtimestamp(ts / 1000).strftime('%Y-%m-%d %H:%M')


def leer(p):
    try:
        return json.loads(p.read_text()) if p.exists() else None
    except Exception:
        return None


def _cerrado(o):
    return str(o.get('estado') or '').startswith('CERRADA')


def _nueva_o_update(par, c, v1, ahora, origen):
    """Construye/actualiza un registro desde una detección (c, velas v1)."""
    entry = float(c.get('entry') or c['legs_detail'][0][1])
    stop = float(c['stop']); tgt = float(c['target'])
    exit_price = float(c['exit_price'])
    estado = c.get('estado') or 'ABIERTA'
    exit_i = int(c.get('exit_i') or 0)
    cierre = fecha(v1[exit_i]['ts']) if (0 <= exit_i < len(v1)) else ''
    if estado == 'ABIERTA':
        cierre = ''
    legs = c.get('legs_detail') or []
    rec = {
        'id': f'{par}-{int(c["ts"])}', 'par': par, 'senal_ts': int(c['ts']),
        'senal_fecha': fecha(int(c['ts'])), 'origen': origen,
        'estrategia': 'scalein_fibo',
        'legs': len(legs), 'legs_detail': [[int(b), float(p), float(w)] for (b, p, w) in legs],
        'entrada': round(entry, 8), 'stop': round(stop, 8), 'target': round(tgt, 8),
        'exit_price': round(exit_price, 8), 'exit_i': exit_i,
        'R': round(float(c.get('R') or 0), 4),
        'R_entrada': round(float(c.get('R_entrada') or 0), 4),
        'estado': estado,
        'cierre_fecha': cierre,
        'emitida': ahora, 'actualizado': ahora,
        'resultado_usd': round(float(c.get('pnl') or 0.0), 2),
        'capital': S.CAPITAL, 'riesgo_pct': 2.0,
        'riesgo_usd': round(S.CAPITAL * 0.02, 2),
        'congelada': True,
    }
    if estado == 'ABIERTA':
        rec['abierta'] = True
    return rec


def actualizar(verbose=False):
    j = leer(JOURNAL)
    if not isinstance(j, dict) or not isinstance(j.get('operaciones'), list):
        j = {'version': 1, 'paper_only': True, 'creado': ahora_iso(), 'operaciones': []}

    ahora = ahora_iso()
    ops = j['operaciones']
    idx = {(o.get('par'), int(o.get('senal_ts') or 0)): o for o in ops}
    nuevas = actualizadas = 0

    for par in S.PARES_VALIDADOS:
        a = S.V / f'{par}_1h.json'
        b = S.V / f'{par}_4h.json'
        if not a.exists() or not b.exists():
            continue
        v1 = json.loads(a.read_text())['velas']
        v4 = json.loads(b.read_text())['velas']
        ahora_ms = int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000)
        if v4 and v4[-1]['ts'] + 4 * 3600 * 1000 > ahora_ms:
            v4 = v4[:-1]
        if v1 and v1[-1]['ts'] + 3600 * 1000 > ahora_ms:
            v1 = v1[:-1]
        if len(v1) < 300:
            continue

        cands = S.detectar(v1, v4, CFG)
        by_ts = {int(c['ts']): c for c in cands}

        # 1) Actualizar en vivo las FORWARD existentes (replay queda congelado).
        for o in ops:
            if o.get('par') != par or o.get('origen') != 'forward':
                continue
            c = by_ts.get(int(o.get('senal_ts') or 0))
            if not c:
                # Forward que ya no se reproduce en las velas actuales
                # (datos re-descargados / señal obsoleta): se marca y se
                # excluye de los resultados, nunca se inventa un PnL.
                if str(o.get('estado')) != 'SIN_RE_DETECTAR':
                    o['estado'] = 'SIN_RE_DETECTAR'
                    o['nota'] = 'no re-detectada en velas actuales'
                    o['resultado_usd'] = 0.0
                    o['cierre_fecha'] = ''
                    o['actualizado'] = ahora
                continue
            nuevo = _nueva_o_update(par, c, v1, ahora, 'forward')
            o.update(nuevo)
            actualizadas += 1

        # 2) Agregar señales forward nuevas (después del alta), con filtro de entrada.
        desde = int(j.get('desde_ts') or 0)
        for c in cands:
            ts = int(c['ts'])
            if (par, ts) in idx:
                continue
            if desde and ts <= desde:
                continue
            if float(c.get('R_entrada') or 0) < S.MIN_R:
                continue
            rec = _nueva_o_update(par, c, v1, ahora, 'forward')
            ops.append(rec); idx[(par, ts)] = rec; nuevas += 1

    if not j.get('desde_ts'):
        j['desde_ts'] = max([o['senal_ts'] for o in ops], default=0)
        j['desde'] = fecha(j['desde_ts']) if j['desde_ts'] else ''
    ops.sort(key=lambda o: (o['senal_ts'], o['par']))

    # Resumen: replay (backtest congelado) vs forward (vivo), y cerradas vs abiertas.
    def _agg(sub):
        sub = [o for o in sub if o.get('estado') != 'SIN_RE_DETECTAR']
        cer = [o for o in sub if _cerrado(o)]
        abi = [o for o in sub if not _cerrado(o)]
        p = [float(o.get('resultado_usd') or 0) for o in cer]
        eq = peak = dd = 0.0
        for x in p:
            eq += x; peak = max(peak, eq); dd = min(dd, eq - peak)
        w = [x for x in p if x > 0]
        return {'n': len(sub), 'cerradas': len(cer), 'abiertas': len(abi),
                'win': round(100 * len(w) / len(p), 1) if p else 0,
                'total_usd': round(eq, 2), 'dd_usd': round(dd, 2),
                'open_usd': round(sum(float(o.get('resultado_usd') or 0) for o in abi), 2)}
    replay = [o for o in ops if o.get('origen') != 'forward']
    fwd = [o for o in ops if o.get('origen') == 'forward']
    fwd_v = [o for o in fwd if o.get('estado') != 'SIN_RE_DETECTAR']
    rs = _agg(ops)
    rs['replay'] = _agg(replay)
    rs['forward'] = _agg(fwd_v)
    rs['forward_n'] = len(fwd_v)
    rs['forward_cerradas'] = sum(1 for o in fwd_v if _cerrado(o))
    rs['forward_abiertas'] = sum(1 for o in fwd_v if not _cerrado(o))
    rs['forward_total_usd'] = round(sum(float(o.get('resultado_usd') or 0)
                                       for o in fwd_v if _cerrado(o)), 2)
    rs['forward_sin_detectar'] = sum(1 for o in fwd if o.get('estado') == 'SIN_RE_DETECTAR')
    rs['config'] = {'filtro': 'R>=4%', 'riesgo_pct': 2.0, 'pares': S.PARES_VALIDADOS}
    j['generado'] = ahora
    j['resumen'] = rs
    JOURNAL.write_text(json.dumps(j, indent=2, ensure_ascii=False) + '\n')

    if verbose:
        f = rs.get('forward') or {}
        rp = rs.get('replay') or {}
        print(f"TRACKER SCALE-IN · {rs['n']} ops · replay {rp.get('n',0)} "
              f"(${rp.get('total_usd',0):+.2f}) · forward {rs['forward_n']} "
              f"({f.get('cerradas',0)} cerradas / {f.get('abiertas',0)} abiertas) "
              f"· forward cerradas ${rs['forward_total_usd']:+.2f} "
              f"· +{nuevas} nuevas / {actualizadas} actualizadas")
        for o in fwd:
            if not _cerrado(o):
                print(f"  ABIERTA {o['par']} @ {o.get('entrada')} stop {o.get('stop')} "
                      f"tp {o.get('target')} R_actual {o.get('R')} ({o.get('estado')})")
    return j


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--resumen', action='store_true')
    a = ap.parse_args()
    if a.resumen:
        j = leer(JOURNAL)
        print(json.dumps(j.get('resumen') if j else {}, indent=2, ensure_ascii=False))
    else:
        actualizar(verbose=True)