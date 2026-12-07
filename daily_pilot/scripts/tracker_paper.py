#!/usr/bin/env python3
"""TRACKER PAPER — cartera mixta de 6 pares (PAPER_ONLY).

Registra en daily_pilot/datos/tracker_paper.json las señales de las DOS
estrategias validadas:

  · PULLBACK (BTC, THETA, HBAR, ETC): ema13/200, swing5, ret_pos,
    target Fib 1.5, 50% en 1R -> Break-Even.
  · REVERSION (ARB, XRP): caida 12% en 8 velas 4h, stop en el minimo,
    target 30% del retroceso.

Origenes marcados: replay (ventana inicial) / forward (nuevas despues del alta).
Idempotente: merge por (par, timestamp). Lee velas DIRECTO del historico,
nunca via velas() (bug de cache ya corregido).

Uso:
    python3 daily_pilot/scripts/tracker_paper.py
    python3 daily_pilot/scripts/tracker_paper.py --resumen
"""
from __future__ import annotations

import argparse
import datetime
import json
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
PILOT = BASE / 'daily_pilot'
sys.path.insert(0, str(PILOT / 'scripts'))

import estrategias_validadas as EV  # noqa: E402
sys.path.insert(0, str(PILOT / 'core'))
from tramos import regimen_de  # noqa: E402
from jerarquia import determinar  # noqa: E402

JOURNAL = PILOT / 'datos' / 'tracker_paper.json'
CARTERA = PILOT / 'datos' / 'cartera_mixta.json'
TF = '4h'
LIMITE = 1000
CAPITAL = EV.CAPITAL
RIESGO_USD = round(CAPITAL * EV.RIESGO_PCT, 2)   # 1,05 USD


def _ms_ahora() -> int:
    return int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000)


def _ahora_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _fecha(ts) -> str:
    if not ts:
        return ''
    return datetime.datetime.fromtimestamp(int(ts) / 1000,
                                           datetime.timezone.utc).strftime('%Y-%m-%d %H:%M')


def _leer_json(p: Path):
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        return None


def _escribir_json(p: Path, d: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    _tmp = p.with_suffix('.json.tmp')
    _tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    _tmp.replace(p)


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


def _velas_cerradas(par: str):
    """Ultimas LIMITE velas 4h cerradas, leidas del historico directo."""
    v = EV.cargar(par)
    if not v:
        return [], f'sin velas para {par}'
    if v[-1]['ts'] + 4 * 3600 * 1000 > _ms_ahora():
        v = v[:-1]              # ultima vela abierta: fuera
    v = v[-LIMITE:]
    if len(v) < 230:
        return [], f'velas insuficientes ({len(v)} < 230)'
    return v, None


def _replay(v: list, s: dict, salida: str = 'half') -> dict:
    """Replica de EV.simular. salida='full' para SHY ( igual que el backtest )."""
    i, e, st0, tg = s['i'], s['entry'], s['stop'], s['target']
    risk = e - st0
    if risk <= 0:
        return {'estado': 'INVALIDA', 'resultado_R': 0.0, 'R_actual': 0.0,
                'parcial': False, 'be': False, 'stop_actual': st0, 'barras': 0,
                'cierre_ts': None, 'cierre_fecha': None}
    R = (tg - e) / risk
    be_at = s.get('be_at')
    be_trigger = e + be_at * risk if be_at else None
    max_bars = s.get('max_bars', 120)
    st = st0
    be = parcial = False
    realized = 0.0
    estado = 'ABIERTA'
    cierre_ts = None
    barras = 0
    fin = min(i + max_bars, len(v))
    for j in range(i + 1, fin):
        barras = j - i
        hi, lo = v[j]['high'], v[j]['low']
        if be_trigger and not be and hi >= be_trigger:
            be = True
            st = e
        if salida == 'half' and not parcial and hi >= e + risk:
            parcial = True
            realized += 0.5
        if lo <= st:
            realized += (0.5 * (0.0 if st == e else -1.0) if parcial
                         else (0.0 if st == e else -1.0))
            # parcial 1R + stop en la misma/barra posterior con riesgo 0 neto
            # -> PARCIAL_BE (no CERRADA_STOP con 0R). El ledger normalizaba
            # esto en lectura; ahora la fuente lo emite con el estado correcto.
            if parcial and abs(realized) < 1e-12 and st != e:
                estado = 'PARCIAL_BE'
            else:
                estado = 'CERRADA_BE' if st == e else 'CERRADA_STOP'
            cierre_ts = v[j]['ts']
            break
        if hi >= tg:
            realized += 0.5 * R if parcial else R
            estado = 'CERRADA_TARGET'
            cierre_ts = v[j]['ts']
            break

    if estado == 'ABIERTA':
        if i + max_bars <= len(v):
            estado = 'CERRADA_TIEMPO'
            cierre_ts = v[fin - 1]['ts']
            R_actual = realized
        else:
            estado = 'EN_BE' if parcial else 'ABIERTA'
            ultimo = v[-1]['close'] if len(v) > i + 1 else e
            resto = 0.5 if parcial else 1.0
            R_actual = realized + resto * (ultimo - e) / risk
    else:
        R_actual = realized

    return {'estado': estado, 'resultado_R': round(realized, 4),
            'R_actual': round(R_actual, 4), 'parcial': parcial, 'be': be,
            'stop_actual': round(st, 8), 'barras': barras,
            'cierre_ts': cierre_ts,
            'cierre_fecha': _fecha(cierre_ts) if cierre_ts else None}


def _cerrado_paper(o: dict) -> bool:
    """Cerrado en el paper: CERRADA_* o PARCIAL_BE/BE (parcial + R0)."""
    est = str(o.get('estado') or '')
    return est.startswith('CERRADA') or est in ('PARCIAL_BE', 'BE')


def metricas_ops(ops: list) -> dict:
    cerradas = sorted([o for o in ops if _cerrado_paper(o)],
                      key=lambda o: o.get('cierre_ts') or 0)
    abiertas = [o for o in ops if not _cerrado_paper(o)]
    out = [float(o.get('resultado_R') or 0.0) for o in cerradas]
    if out:
        eq = peak = dd = 0.0
        for o in out:
            eq += o
            peak = max(peak, eq)
            dd = min(dd, eq - peak)
        wins = [o for o in out if o > 0]
        losses = [o for o in out if o <= 0]
        sw, sl = sum(wins), abs(sum(losses))
        m = {'E': round(sum(out) / len(out), 3),
             'acierto': round(100.0 * len(wins) / len(out), 1),
             'total': round(eq, 1), 'dd': round(dd, 1),
             'pf': round(sw / sl, 2) if sl else None}
    else:
        m = {'E': None, 'acierto': None, 'total': 0.0, 'dd': 0.0, 'pf': None}

    fwd = [o for o in ops if o.get('origen') == 'forward']
    fwd_out = [float(o.get('resultado_R') or 0.0) for o in fwd
               if _cerrado_paper(o)]
    return {'n': len(ops), 'cerradas': len(cerradas), 'abiertas': len(abiertas),
            'E': m['E'], 'acierto': m['acierto'], 'total': m['total'],
            'dd': m['dd'], 'pf': m['pf'],
            'usd': round(m['total'] * RIESGO_USD, 2),
            'forward_n': len(fwd), 'forward_cerradas': len(fwd_out),
            'forward_E': round(sum(fwd_out) / len(fwd_out), 3) if fwd_out else None}


def _replay_short(v: list, s: dict) -> dict:
    """Espejo de _replay para short: stop sobre la entrada, target debajo."""
    i, e, st0, tg = s['i'], s['entry'], s['stop'], s['target']
    risk = st0 - e
    if risk <= 0:
        return {'estado': 'INVALIDA', 'resultado_R': 0.0, 'R_actual': 0.0,
                'parcial': False, 'be': False, 'stop_actual': st0, 'barras': 0,
                'cierre_ts': None, 'cierre_fecha': None}
    R = (e - tg) / risk
    be_at = s.get('be_at')
    be_trigger = e - be_at * risk if be_at else None
    max_bars = s.get('max_bars', 120)
    st = st0; be = parcial = False; realized = 0.0; estado = 'ABIERTA'
    cierre_ts = None; barras = 0; R_actual = 0.0
    fin = min(i + max_bars, len(v))
    for j in range(i + 1, fin):
        barras = j - i
        hi, lo = v[j]['high'], v[j]['low']
        if be_trigger and not be and lo <= be_trigger:
            be = True; st = e
        if not parcial and lo <= e - risk:
            parcial = True; realized += 0.5
        if hi >= st:
            realized += (0.5 * (0.0 if st == e else -1.0) if parcial
                         else (0.0 if st == e else -1.0))
            if parcial and abs(realized) < 1e-12 and st != e:
                estado = 'PARCIAL_BE'
            else:
                estado = 'CERRADA_BE' if st == e else 'CERRADA_STOP'
            cierre_ts = v[j]['ts']; break
        if lo <= tg:
            realized += 0.5 * R if parcial else R
            estado = 'CERRADA_TARGET'; cierre_ts = v[j]['ts']; break
    if estado == 'ABIERTA':
        if i + max_bars <= len(v):
            estado = 'CERRADA_TIEMPO'; cierre_ts = v[fin - 1]['ts']; R_actual = realized
        else:
            estado = 'EN_BE' if parcial else 'ABIERTA'
            ultimo = v[-1]['close'] if len(v) > i + 1 else e
            resto = 0.5 if parcial else 1.0
            R_actual = realized + resto * (e - ultimo) / risk
    else:
        R_actual = realized
    return {'estado': estado, 'resultado_R': round(realized, 4),
            'R_actual': round(R_actual, 4), 'parcial': parcial, 'be': be,
            'stop_actual': round(st, 8), 'barras': barras,
            'cierre_ts': cierre_ts,
            'cierre_fecha': _fecha(cierre_ts) if cierre_ts else None}


def actualizar(verbose: bool = False) -> dict:
    """Escanea los 6 pares, registra/actualiza señales y guarda el journal."""
    cartera = _leer_json(CARTERA) or {}
    pares = {p['par']: p for p in cartera.get('pares') or [] if p.get('par')}
    ahora = _ahora_iso()

    j = _leer_json(JOURNAL)
    if not isinstance(j, dict) or not isinstance(j.get('operaciones'), list):
        j = {'version': 2, 'paper_only': True, 'creado': ahora, 'operaciones': []}

    datos, errores = {}, []
    ultima_ts = 0
    for par in pares:
        v, err = _velas_cerradas(par)
        if err:
            errores.append({'par': par, 'error': err})
            continue
        if par in EV.PULLBACK:
            sen = EV.senales_pullback(v, EV.PULLBACK[par])
        elif par == 'SHY':
            sen = EV.senales_rango(v, EV.RANGO_SHY)
        elif par in EV.REVERSION:
            sen = EV.senales_reversion(v, EV.REVERSION[par])
        else:
            continue
        datos[par] = (v, sen)
        ultima_ts = max(ultima_ts, v[-1]['ts'])

    if not j.get('desde_ts'):
        j['desde_ts'] = ultima_ts or _ms_ahora()
        j['desde'] = _fecha(j['desde_ts'])
    desde_ts = int(j['desde_ts'])

    ops = j['operaciones']
    idx = {(o.get('par'), int(o.get('senal_ts') or 0)): o for o in ops}
    nuevas = actualizadas = 0
    cambio = False

    def _abierta(par: str) -> bool:
        """Una posición por par: no abrir otra si ya hay una ABIERTA."""
        return any(o.get('par') == par and str(o.get('estado') or '') == 'ABIERTA'
                   for o in ops)
    # C01 — jerarquia W>D>4H (core/jerarquia.py): gate de las señales FORWARD NUEVAS.
    # Solo se emiten forward signals alineadas con la direccion de la jerarquia
    # (long/short). 'correccion' -> la SEMANAL manda (long si W alcista, short si W bajista).
    # Solo se alinea la DIRECCION. 'no_operar' tiene DOS causas: (a) W=rango/sin det ->
    # 'any' (sin direccion macro -> la estrategia 4H procede, no congelamos forward); o
    # (b) W direccional pero 4H/D en contra -> 'none' (bloquear ambas: C01 prohíbe operar).
    # El replay (historico) NO se toca (es el registro). Si faltan velas 1w/1d o hay error
    # -> 'any' (sin gate). 'none' lo descartan ambos bucles.
    allowed_dir = {}
    correccion = set()  # pars en modo correccion (opcion D): emite long y short con riesgo 1-2%
    for _par in datos:
        try:
            _wv = EV.cargar(_par, '1w'); _dv = EV.cargar(_par, '1d')
            if not _wv or not _dv:
                allowed_dir[_par] = 'any'
                if verbose: print(f"  [C01] {_par}: sin velas 1w/1d -> sin gate (fallback)")
                continue
            _w = regimen_de(_wv)['regimen']; _d = regimen_de(_dv)['regimen']; _h = regimen_de(datos[_par][0])['regimen']
            _dj = determinar(_w, _d, _h)['direccion']
            _wn = str(_w or '').lower().replace('tendencia_', '')
            _w_dir = ('alcista' in _wn) or ('bajista' in _wn)
            if _dj == 'long': _a = 'long'
            elif _dj == 'short': _a = 'short'
            elif _dj == 'correccion': _a = 'any'; correccion.add(_par)  # opcion D: correccion = tipo de op propio (1-2%), emite long y short; marcado tipo_operacion='correccion'
            elif _dj == 'no_operar': _a = 'any' if not _w_dir else 'none'  # W=rango->any; W dir+4H/D en contra->none (bloquear)
            else: _a = None  # salida nueva de determinar(): fail-closed (bloquear) + log
            if _a is None: print(f"  [C01] WARN {_par}: direccion jerarquia desconocida ({_dj}) -> bloqueado")
            allowed_dir[_par] = _a
            if verbose: print(f"  [C01] {_par}: W={_wn} D={_d} 4H={_h} -> {_dj} allow={_a}")
        except Exception as _e:
            allowed_dir[_par] = 'any'
            if verbose: print(f"  [C01] {_par}: ERROR jerarquia ({_e}) -> sin gate (fallback)")
    for par, (v, sen) in datos.items():
        for s in sen:
            ts = v[s['i']]['ts']
            o = idx.get((par, ts))
            if ts > desde_ts and allowed_dir.get(par) in (None, 'short', 'none') and o is None:
                continue  # C01: no emitir forward LONG que contradiga (incl. no_operar con W dir)
            if o is None:
                _is_corr = par in correccion
                if ts > desde_ts and not _is_corr and _abierta(par):
                    # una posicion por par para señales forward normales
                    # (una correccion emite LONG+SHORT a proposito: test_c01 M).
                    continue
                _pct = (0.015 if _is_corr else (EV.RIESGO_SHY if par == 'SHY' else EV.RIESGO_PCT))
                o = {'id': f'{par}-{ts}', 'par': par, 'senal_ts': ts,
                     'senal_fecha': _fecha(ts),
                     'tipo_operacion': 'correccion' if _is_corr else 'long',
                     'origen': 'forward' if ts > desde_ts else 'replay',
                     'capital_referencia': CAPITAL,
                     'riesgo_pct': round(_pct * 100, 2),
                     'riesgo_usd': round(CAPITAL * _pct, 2)}
                ops.append(o)
                idx[(par, ts)] = o
                nuevas += 1
                cambio = True

            if par == 'SHY':
                tipo = 'rango_shy'
            else:
                tipo = 'reversion' if par in EV.REVERSION else 'pullback'
            risk = s['entry'] - s['stop']
            # PLAN CONGELADO: entrada/stop/target/sizing se escriben UNA SOLA VEZ.
            # Solo el resultado (_replay) se actualiza con velas nuevas.
            if not o.get('congelado'):
                sz = EV.size_position(s['entry'], s['stop'],
                                      pct=_pct) or {}
                o.update({
                    'estrategia': tipo,
                    'entrada': round(s['entry'], 8),
                    'stop_inicial': round(s['stop'], 8),
                    'target': round(s['target'], 8),
                    'riesgo_unidad': round(risk, 8),
                    'R_objetivo': round((s['target'] - s['entry']) / risk, 3)
                    if risk > 0 else None,
                    'be_trigger': round(s['entry'] + s['be_at'] * risk, 8)
                    if s.get('be_at') and risk > 0 else None,
                    'unidades': sz.get('unidades'),
                    'notional_usd': sz.get('notional'),
                    'margen_20x_usd': sz.get('margen_20x'),
                    'congelado': True,
                })
            res = _replay(v, s, salida='full' if par == 'SHY' else 'half')
            campos = ('estado', 'resultado_R', 'R_actual', 'parcial', 'be',
                      'stop_actual', 'barras', 'cierre_ts', 'cierre_fecha')
            old = {k: o.get(k) for k in campos}
            o.update(res)
            if old != {k: o.get(k) for k in campos}:
                o['actualizado'] = ahora
                actualizadas += 1
                cambio = True

    # SHORTs validados (solo combinaciones con ventaja estadística).
    # Si el modulo no define SHORT_VALIDADAS (aun no hay shorts validados), se omite
    # la seccion en lugar de revientar el updater con AttributeError.
    idx_short = {(o.get('par'), int(o.get('senal_ts') or 0), 'short'): o
                 for o in ops if str(o.get('dir') or '').upper() == 'SHORT'}
    # No hay shorts validados: SHORT_VALIDADAS queda indefinido a propósito y
    # esta sección es no-op (getattr devuelve {}).
    for par, (tipo_short, cfg_short) in getattr(EV, 'SHORT_VALIDADAS', {}).items():
        if par not in datos:
            continue
        v = datos[par][0]
        if tipo_short == 'reversion_short':
            sen_short = EV.senales_reversion_short(v, cfg_short)
        elif tipo_short == 'pullback_short':
            sen_short = EV.senales_pullback_short(v, cfg_short)
        else:
            continue
        for s in sen_short:
            ts = v[s['i']]['ts']
            o = idx_short.get((par, ts, 'short'))
            if ts > desde_ts and allowed_dir.get(par) in (None, 'long', 'none') and o is None:
                continue  # C01: no emitir forward SHORT que contradiga (incl. no_operar con W dir)
            if o is None:
                _is_corr = par in correccion
                if ts > desde_ts and not _is_corr and _abierta(par):
                    # una posicion por par para señales forward normales
                    # (una correccion emite LONG+SHORT a proposito: test_c01 M).
                    continue
                _pct = 0.015 if _is_corr else EV.RIESGO_PCT
                o = {'id': f'{par}-S-{ts}', 'par': par, 'senal_ts': ts,
                     'senal_fecha': _fecha(ts), 'dir': 'SHORT',
                     'tipo_operacion': 'correccion' if _is_corr else 'short',
                     'origen': 'forward' if ts > desde_ts else 'replay',
                     'capital_referencia': CAPITAL,
                     'riesgo_pct': round(_pct * 100, 2),
                     'riesgo_usd': round(CAPITAL * _pct, 2)}
                ops.append(o)
                idx_short[(par, ts, 'short')] = o
                nuevas += 1
                cambio = True
            risk = s['stop'] - s['entry']
            if not o.get('congelado'):
                sz = EV.size_position_short(s['entry'], s['stop'], pct=_pct) or {}
                o.update({
                    'estrategia': tipo_short,
                    'entrada': round(s['entry'], 8),
                    'stop_inicial': round(s['stop'], 8),
                    'target': round(s['target'], 8),
                    'riesgo_unidad': round(risk, 8),
                    'R_objetivo': round((s['entry'] - s['target']) / risk, 3)
                    if risk > 0 else None,
                    'be_trigger': round(s['entry'] - s['be_at'] * risk, 8)
                    if s.get('be_at') and risk > 0 else None,
                    'unidades': sz.get('unidades'),
                    'notional_usd': sz.get('notional'),
                    'margen_20x_usd': sz.get('margen_20x'),
                    'congelado': True,
                })
            res = _replay_short(v, s)
            campos = ('estado', 'resultado_R', 'R_actual', 'parcial', 'be',
                      'stop_actual', 'barras', 'cierre_ts', 'cierre_fecha')
            old = {k: o.get(k) for k in campos}
            o.update(res)
            if old != {k: o.get(k) for k in campos}:
                o['actualizado'] = ahora
                actualizadas += 1
                cambio = True

    ventanas = {par: v[0]['ts'] for par, (v, _sen) in datos.items()}
    antes = len(ops)
    ops[:] = [o for o in ops
              if not (o.get('origen') == 'replay'
                      and o.get('par') in ventanas
                      and int(o.get('senal_ts') or 0) < ventanas[o['par']])]
    podadas = antes - len(ops)
    if podadas:
        cambio = True
    ops.sort(key=lambda o: (o.get('senal_ts') or 0, o.get('par') or ''))

    j['version'] = 2
    j['generado'] = ahora
    j['estrategia'] = {
        'nombre': (cartera.get('cartera') or {}).get('nombre') or 'cartera mixta',
        'timeframe': TF, 'pares': list(pares),
        'estrategias': cartera.get('estrategias'),
        'capital_referencia': CAPITAL,
        'riesgo_pct': round(EV.RIESGO_PCT * 100, 2), 'riesgo_usd': RIESGO_USD,
    }
    j['fuente_velas'] = list(pares)
    j['errores'] = errores
    resumen_old = j.get('resumen')
    j['resumen'] = metricas_ops(ops)
    if j['resumen'] != resumen_old:
        cambio = True

    nuevo = not JOURNAL.exists()
    if cambio or nuevo:
        _respaldar()
        _escribir_json(JOURNAL, j)

    if verbose:
        if cambio or nuevo:
            _imprimir_resumen(j, nuevas, actualizadas, podadas)
        else:
            print(f"TRACKER PAPER · sin cambios ({len(ops)} operaciones, "
                  f"+{nuevas} nuevas / {actualizadas} actualizadas / -{podadas} podadas)")
    return j


def _imprimir_resumen(j: dict, nuevas: int = 0, actualizadas: int = 0,
                      podadas: int = 0) -> None:
    r = metricas_ops(j.get('operaciones') or [])
    print(f"TRACKER PAPER · 6 PARES · {r['n']} operaciones "
          f"({r['cerradas']} cerradas, {r['abiertas']} abiertas) · "
          f"+{nuevas} nuevas / {actualizadas} actualizadas / -{podadas} podadas")
    print(f"  E {r['E']}R · acierto {r['acierto']}% · PF {r['pf']} · "
          f"DD {r['dd']}R · total {r['total']}R (${r['usd']:+.2f} a 0,35%)")
    print(f"  forward: {r['forward_n']} ops · "
          f"E {r['forward_E'] if r['forward_E'] is not None else '—'} · "
          f"desde {j.get('desde') or '—'}")
    for par in (j.get('estrategia') or {}).get('pares') or []:
        m = metricas_ops([o for o in j.get('operaciones') or []
                          if o.get('par') == par])
        print(f"  {par:10s} n={m['n']:3d} cerradas={m['cerradas']:3d} "
              f"E={m['E']} win={m['acierto']} PF={m['pf']} DD={m['dd']}")
    for e in j.get('errores') or []:
        print(f"  ERROR {e.get('par')}: {e.get('error')}")
    abiertas = [o for o in j.get('operaciones') or []
                if not _cerrado_paper(o)]
    for o in abiertas:
        print(f"  ABIERTA {o['par']} @ {o['entrada']} stop {o['stop_actual']} "
              f"target {o['target']} R_actual {o['R_actual']} ({o['estado']})")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--resumen', action='store_true', help='solo muestra el journal')
    a = ap.parse_args()
    if a.resumen:
        j = _leer_json(JOURNAL)
        if not j:
            print('sin journal: corré primero sin --resumen')
            return 1
        _imprimir_resumen(j)
        return 0
    actualizar(verbose=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
