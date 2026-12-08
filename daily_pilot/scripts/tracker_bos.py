#!/usr/bin/env python3
"""TRACKER BOS — break of structure 4h + confirmación 1h (PAPER_ONLY).

Pares validados con 20 seeds (doble verificación, semillas distintas):
  INJ, DOGE, DOT

Contrato de ciclo (Etapa 4):
  · Al detectar un BOS se crea una fila ABIERTA con el plan congelado
    (entrada, stop_inicial, target) y abierta_en = senal_ts + tf_ms (4h).
    NO se marca CERRADA_BOS: eso era el bug de "cerrada al detectar" con el
    PnL del backtest.
  · En cada corrida se evalúan SOLO velas 4h cerradas con ts >= abierta_en:
      - toca stop_inicial  -> CERRADA_STOP (R -1)
      - toca target        -> CERRADA_TARGET (R +1.5)
      - toca ambos         -> CERRADA_STOP (el stop gana)
      - a 1R               -> stop trailed a la entrada (BE)
    Si no toca ninguno, queda ABIERTA con R_actual no realizado.
  · Idempotente por (par, senal_ts): una fila por par/señal. Las filas
    CERRADAS nunca se reescriben; solo se actualizan las ABIERTAS.
  · Una posición por par: no se abre otra mientras haya una ABIERTA.

Escritura atómica (.tmp + replace) y respaldo previo en
datos/_backup_etapa4_<timestamp>/ antes de cada escritura.
"""
from __future__ import annotations
import argparse, datetime, json, shutil, sys
from pathlib import Path
B = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(B / 'daily_pilot' / 'scripts'))
import test_bos as T  # noqa: E402

D = B / 'daily_pilot' / 'datos'
J = D / 'tracker_bos.json'
PARES = ['USDBRL']  # re-baseline 2026-12-07: INJ/DOGE/DOT + 8 ETF BOS = RUIDO (null circular); queda USDBRL
TF_MS = 4 * 3600 * 1000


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


def _respaldar() -> Path | None:
    """Copia el journal antes de escribir (Etapa 4)."""
    if not J.exists():
        return None
    ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    d = D / f'_backup_etapa4_{ts}'
    d.mkdir(parents=True, exist_ok=True)
    dest = d / J.name
    if dest.exists():
        # mismo segundo: nombre unico sin perder el respaldo
        dest = d / f'{J.stem}_{datetime.datetime.now(datetime.timezone.utc).strftime("%H%M%S%f")}{J.suffix}'
    shutil.copy2(J, dest)
    return dest


def _escribir(j: dict) -> None:
    """Escritura atomica: .tmp + replace."""
    _tmp = J.with_suffix('.json.tmp')
    _tmp.write_text(json.dumps(j, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    _tmp.replace(J)


def _evaluar_abierta(v4: list, entrada: float, stop_inicial: float, target: float,
                     desde_ms: int) -> dict:
    """Evalúa una ABIERTA con velas 4h cerradas >= desde_ms.

    Orden de decisión (el stop gana contra target; el target gana antes que el BE):
      1) low <= stop_inicial        -> CERRADA_STOP (R -1)
      2) high >= target             -> CERRADA_TARGET (R +1.5)
      3) high >= entrada+risk       -> stop trailed a la entrada (BE)
      4) low <= stop_actual         -> CERRADA_BE (R 0) o CERRADA_STOP
    Si ninguna, queda ABIERTA con R_actual no realizado.
    """
    risk = entrada - stop_inicial
    if risk <= 0:
        return {'estado': 'INVALIDA', 'resultado_R': 0.0, 'R_actual': 0.0,
                'stop_actual': stop_inicial, 'barras': 0, 'cierre_ts': None}
    be = entrada + risk
    st = stop_inicial
    be_hit = False
    cierre_ts = None
    barras = 0
    for v in v4:
        if v['ts'] < desde_ms:
            continue
        if v['ts'] + TF_MS > _ms_ahora():
            break  # solo velas cerradas
        barras += 1
        hi, lo = v['high'], v['low']
        # 1) stop original: gana aunque la misma vela toque target
        if lo <= stop_inicial:
            return {'estado': 'CERRADA_STOP', 'resultado_R': -1.0, 'R_actual': -1.0,
                    'stop_actual': stop_inicial, 'barras': barras, 'cierre_ts': v['ts']}
        # 2) target (antes que el BE: la vela toca objetivo; el stop original ya descartado)
        if hi >= target:
            return {'estado': 'CERRADA_TARGET', 'resultado_R': 1.5, 'R_actual': 1.5,
                    'stop_actual': st, 'barras': barras, 'cierre_ts': v['ts']}
        # 3) BE a 1R
        if hi >= be and not be_hit:
            be_hit = True
            st = entrada
        # 4) stop actual (BE)
        if lo <= st:
            if st == entrada:
                return {'estado': 'CERRADA_BE', 'resultado_R': 0.0, 'R_actual': 0.0,
                        'stop_actual': st, 'barras': barras, 'cierre_ts': v['ts']}
            return {'estado': 'CERRADA_STOP', 'resultado_R': -1.0, 'R_actual': -1.0,
                    'stop_actual': st, 'barras': barras, 'cierre_ts': v['ts']}

    # Abierta: R_actual no realizado con la última vela cerrada >= desde_ms.
    ultimo = None
    for v in reversed(v4):
        if v['ts'] >= desde_ms and v['ts'] + TF_MS <= _ms_ahora():
            ultimo = v['close']
            break
    if ultimo is None:
        ultimo = entrada
    r_actual = (ultimo - entrada) / risk
    return {'estado': 'ABIERTA', 'resultado_R': round(r_actual, 4),
            'R_actual': round(r_actual, 4), 'stop_actual': round(st, 8),
            'barras': barras, 'cierre_ts': None}


def _actualizar_abierta(o, v4, ahora):
    """Migra y evalúa una fila ABIERTA con su plan almacenado.

    Devuelve (cambio, ev). No toca filas cerradas; el llamador ya las filtró.
    """
    cambio = False
    if not o.get('stop_inicial'):
        o['stop_inicial'] = round(float(o.get('stop', o['entrada'])), 8)
        o['actualizado'] = ahora; cambio = True
    if not o.get('abierta_en'):
        o['abierta_en'] = int(o['senal_ts']) + TF_MS
        o['actualizado'] = ahora; cambio = True
    if not o.get('stop_actual'):
        o['stop_actual'] = o.get('stop_inicial')
        o['actualizado'] = ahora; cambio = True

    ev = _evaluar_abierta(
        v4, float(o['entrada']), float(o['stop_inicial']),
        float(o['target']), int(o['abierta_en']))
    old = {k: o.get(k) for k in
           ('estado', 'resultado_R', 'R_actual', 'stop_actual', 'barras', 'cierre_ts')}
    o.update(ev)
    if ev.get('cierre_ts') is not None:
        o['cierre_fecha'] = fecha(ev['cierre_ts'])
    elif o.get('cierre_fecha') is not None:
        # una ABIERTA no debe arrastrar un cierre anterior
        o['cierre_fecha'] = None
    if old != {k: o.get(k) for k in
               ('estado', 'resultado_R', 'R_actual', 'stop_actual', 'barras', 'cierre_ts')}:
        o['actualizado'] = ahora; cambio = True
    return cambio, ev


def actualizar(verbose=False):
    j = json.loads(J.read_text()) if J.exists() else {
        'version': 1, 'paper_only': True, 'creado': iso(), 'operaciones': []}
    ops = j['operaciones']
    idx = {(o['par'], o['senal_ts']): o for o in ops}
    abiertas = {o['par'] for o in ops if o.get('estado') == 'ABIERTA'}
    ahora = iso()
    nuevas = actualizadas = 0
    cambio = False
    procesados = set()

    # Velas por par, una sola carga (4h para el ciclo, 1h para la confirmación).
    velas = {}
    for par in PARES:
        v4, v1 = T.cargar(par, '4h'), T.cargar(par, '1h')
        if not v4 or not v1:
            continue
        v4 = _v_sin_abierta(v4, TF_MS)
        v1 = _v_sin_abierta(v1, 3600 * 1000)
        velas[par] = (v4, v1)

    # 1) Evaluar TODAS las ABIERTAS existentes con su plan almacenado,
    #    incluso si el detector no las reproduce hoy (fila legacy / señal
    #    ya no detectable). Así ninguna ABIERTA se queda sin revisar.
    for o in list(ops):
        if o.get('estado') != 'ABIERTA' or o['par'] not in velas:
            continue
        c, ev = _actualizar_abierta(o, velas[o['par']][0], ahora)
        if c:
            cambio = True
            actualizadas += 1
        if ev['estado'] != 'ABIERTA':
            abiertas.discard(o['par'])
        procesados.add(o['id'])

    # 2) Detecciones: crear solo si no hay fila y no hay posición ABIERTA.
    for par, (v4, v1) in velas.items():
        for s in T.detectar(v4, v1, 'long'):
            ts = int(v4[s['i4']]['ts'])
            key = (par, ts)
            o = idx.get(key)
            if o is not None:
                if o.get('estado') != 'ABIERTA':
                    continue  # cerrada: nunca reescribir
                if o['id'] in procesados:
                    continue  # ya evaluada en el paso 1
                c, ev = _actualizar_abierta(o, v4, ahora)
                if c:
                    cambio = True
                    actualizadas += 1
                if ev['estado'] != 'ABIERTA':
                    abiertas.discard(par)
                procesados.add(o['id'])
                continue
            if par in abiertas:
                # una posicion por par
                continue
            rec = {
                'id': f'{par}-{ts}', 'par': par, 'senal_ts': ts,
                'senal_fecha': fecha(ts),
                'origen': 'replay' if not j.get('desde_ts') or ts <= j['desde_ts'] else 'forward',
                'estrategia': 'bos_long',
                'entrada': round(float(s['entry']), 8),
                'stop_inicial': round(float(s['stop']), 8),
                'target': round(float(s['target']), 8),
                'abierta_en': ts + TF_MS,
                'stop_actual': round(float(s['stop']), 8),
                'estado': 'ABIERTA',
                'resultado_R': 0.0, 'R_actual': 0.0,
                'emitida': ahora, 'actualizado': ahora,
                'congelada': True,
            }
            ops.append(rec)
            idx[key] = rec
            nuevas += 1
            cambio = True
            # Evaluar de inmediato: si la vela siguiente ya toca stop/target,
            # la fila no debe quedar ABIERTA un ciclo de más.
            ev = _evaluar_abierta(
                v4, rec['entrada'], rec['stop_inicial'], rec['target'], rec['abierta_en'])
            old = {k: rec.get(k) for k in
                   ('estado', 'resultado_R', 'R_actual', 'stop_actual', 'barras', 'cierre_ts')}
            rec.update(ev)
            if ev.get('cierre_ts') is not None:
                rec['cierre_fecha'] = fecha(ev['cierre_ts'])
            if old != {k: rec.get(k) for k in
                       ('estado', 'resultado_R', 'R_actual', 'stop_actual', 'barras', 'cierre_ts')}:
                rec['actualizado'] = ahora
                cambio = True
            if ev['estado'] != 'ABIERTA':
                abiertas.discard(par)
            else:
                abiertas.add(par)
            procesados.add(rec['id'])
            actualizadas += 1

    if not j.get('desde_ts'):
        j['desde_ts'] = max([o['senal_ts'] for o in ops], default=0)
        j['desde'] = fecha(j['desde_ts']) if j['desde_ts'] else ''
        cambio = True

    ops.sort(key=lambda o: (o['senal_ts'], o['par']))

    if cambio:
        _respaldar()
        j['generado'] = ahora
        r = [float(o.get('resultado_R') or 0) for o in ops]
        eq = peak = dd = 0.0
        for x in r:
            eq += x; peak = max(peak, eq); dd = min(dd, eq - peak)
        j['resumen'] = {'n': len(r), 'win': round(100*sum(1 for x in r if x>0)/len(r),1) if r else 0,
                        'total_R': round(eq,2), 'dd_R': round(dd,2),
                        'forward_n': sum(1 for o in ops if o.get('origen')=='forward')}
        j['config'] = {'estrategia':'BOS 4h+1h long','pares':PARES,'seeds':20}
        _escribir(j)
    else:
        j['generado'] = ahora  # solo en memoria; no se reescribe

    if verbose:
        if cambio:
            s = j['resumen']
            print(f"BOS · {s['n']} ops · {s['win']}% · {s['total_R']:+.2f}R · "
                  f"DD {s['dd_R']:.2f}R · +{nuevas} nuevas / {actualizadas} actualizadas · "
                  f"forward {s['forward_n']}")
        else:
            print(f"BOS · sin cambios ({len(ops)} ops, 0 nuevas / 0 actualizadas)")
    return j


if __name__ == '__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--resumen',action='store_true')
    a=ap.parse_args()
    if a.resumen:
        print(json.dumps((json.loads(J.read_text()) if J.exists() else {}).get('resumen',{}),indent=2))
    else:
        actualizar(verbose=True)