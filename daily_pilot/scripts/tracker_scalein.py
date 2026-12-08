#!/usr/bin/env python3
"""TRACKER SCALE-IN — cartera de 5 pares validados (PAPER_ONLY).

Registra en daily_pilot/datos/tracker_scalein.json las operaciones del
scale-in Fibonacci con filtro R>=4%, riesgo 2% del capital.

MODO: REPLAY SIEMPRE. Scale-in es una estrategia histórica (backtest): no se
evalúa en vivo, no se generan filas forward y no entra al forward del ledger.
Las filas se conservan congeladas con su resultado de backtest (CERRADA_SCALEIN)
y no se reescriben. El ledger las clasifica como otra liga (replay/backtest),
nunca como forward.

Idempotente: merge por (par, timestamp). Lee velas directo del historico.
Escritura atómica (.tmp + replace) y respaldo previo en
datos/_backup_etapa4_<timestamp>/ antes de cada escritura.
"""
from __future__ import annotations
import argparse, datetime, json, shutil, sys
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


def _respaldar() -> Path | None:
    """Copia el journal antes de escribir (Etapa 4)."""
    if not JOURNAL.exists():
        return None
    ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    d = PILOT / 'datos' / f'_backup_etapa4_{ts}'
    d.mkdir(parents=True, exist_ok=True)
    dest = d / JOURNAL.name
    if dest.exists():
        dest = d / f'{JOURNAL.stem}_{datetime.datetime.now(datetime.timezone.utc).strftime("%H%M%S%f")}{JOURNAL.suffix}'
    shutil.copy2(JOURNAL, dest)
    return dest


def _escribir(j: dict) -> None:
    """Escritura atomica: .tmp + replace."""
    _tmp = JOURNAL.with_suffix('.json.tmp')
    _tmp.write_text(json.dumps(j, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    _tmp.replace(JOURNAL)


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
        if v1[-1]['ts'] + 3600 * 1000 > ahora_ms:
            v1 = v1[:-1]
        for o in S.detectar_validados(v1, v4):
            ts = o['ts']
            key = (par, ts)
            if key not in idx:
                rec = {'id': f'{par}-{ts}', 'par': par, 'senal_ts': ts,
                       'senal_fecha': fecha(ts),
                       # scale-in es replay/backtest siempre: nunca forward
                       'origen': 'replay'}
                rec.update({'estrategia': 'scalein_fibo', 'legs': o['legs'],
                            'entrada': round(o.get('entry') or o['legs_detail'][0][1], 8),
                            'stop': round(o['stop'], 8), 'target': round(o['target'], 8),
                            'R': round(o.get('R', 0), 4),
                            'estado': 'CERRADA_SCALEIN',
                            'cierre_fecha': fecha(ts), 'emitida': ahora,
                            'congelada': True,
                            'resultado_usd': round(o['pnl'], 2),
                            'capital': S.CAPITAL, 'riesgo_pct': 2.0,
                            'riesgo_usd': round(S.CAPITAL * 0.02, 2),
                            'actualizado': ahora})
                ops.append(rec)
                idx[key] = rec
                nuevas += 1
            # señal congelada: NO reescribir (evita falsear entrada con velas ya cambiadas)

    ops.sort(key=lambda o: (o['senal_ts'], o['par']))

    # Resumen: replay (backtest congelado) vs forward (siempre 0: replay-only).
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
    nuevo = not JOURNAL.exists()
    if nuevas or nuevo:
        _respaldar()
        _escribir(j)

    if verbose:
        if nuevas or nuevo:
            f = rs.get('forward') or {}
            rp = rs.get('replay') or {}
            print(f"TRACKER SCALE-IN · {rs['n']} ops · replay {rp.get('n',0)} "
                  f"(${rp.get('total_usd',0):+.2f}) · forward 0 (replay-only) "
                  f"· +{nuevas} nuevas / {actualizadas} actualizadas")
            for o in fwd:
                if not _cerrado(o):
                    print(f"  ABIERTA {o['par']} @ {o.get('entrada')} stop {o.get('stop')} "
                          f"tp {o.get('target')} R_actual {o.get('R')} ({o.get('estado')})")
        else:
            print(f"TRACKER SCALE-IN · sin cambios ({len(ops)} ops, +{nuevas} nuevas)")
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