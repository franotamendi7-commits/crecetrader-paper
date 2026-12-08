#!/usr/bin/env python3
"""Test C01 punto D: correccion -> LONG+SHORT marcados, riesgo 1.5%, stop propio.

Verifica que cuando jerarquia.determinar devuelve CORRECCION, tracker_paper
emite una LONG y una SHORT, cada una con tipo_operacion='correccion' y
riesgo 1.5% (los dos), con su propio stop. Y que las operaciones normales
(encadena) NO cambian (siguen long/short a 5%).

Sin red, PAPER_ONLY. Usa copia en /tmp (nunca el repo vivo).
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE / 'daily_pilot' / 'core'))
sys.path.insert(0, str(BASE / 'daily_pilot' / 'scripts'))

import estrategias_validadas as EV  # noqa: E402
import tracker_paper as TP  # noqa: E402
from tramos import regimen_de  # noqa: E402
from jerarquia import determinar  # noqa: E402

OK = FALLO = 0


def caso(nombre, cond, detalle=''):
    global OK, FALLO
    if cond:
        OK += 1
        print(f'OK    | {nombre} | {detalle}')
    else:
        FALLO += 1
        print(f'FALLO | {nombre} | {detalle}')


def series(kind, n=400, step_ms=4 * 3600 * 1000):
    """Zigzag (swing structure) para que tramos.regimen_de haya pivotes.

    kinds: alcista / bajista / rango (default) / CORRECCION.
    CORRECCION = zigzag alcista con pisos y techos crecientes salvo el ULTIMO
    techo que cae (maximos[-1] < maximos[-2]) -> regimen CORRECCION.
    """
    if str(kind).upper() == 'CORRECCION':
        return _series_correccion(n, step_ms)
    out, t = [], 1767225600000
    base = 100.0
    for i in range(n):
        phase = i % 10
        if kind == 'alcista':
            base += 2 if phase < 5 else -1
        elif kind == 'bajista':
            base -= 2 if phase < 5 else -1
        else:
            base = 100 + (2 if phase < 5 else -2)
        c = base
        out.append({'ts': t + i * step_ms, 'open': c, 'high': c + 1,
                    'low': c - 1, 'close': c, 'volume': 1})
    return out


def _series_correccion(n=400, step_ms=4 * 3600 * 1000):
    """Zigzag alcista con el ULTIMO maximo fallando (regimen CORRECCION). Escala a n."""
    tail = 70
    i0 = max(0, n - tail)
    pts = [(i0 + 10, 5.0), (i0 + 20, 10.0), (i0 + 30, 8.0),
           (i0 + 40, 15.0), (i0 + 50, 13.0), (i0 + 60, 14.0)]
    closes = [0.0] * n

    def fill(a, va, b, vb):
        for i in range(a, b + 1):
            f = (i - a) / (b - a)
            closes[i] = va + f * (vb - va)

    fill(0, 7.0, i0 + 10, 5.0)
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        fill(a, va, b, vb)
    fill(pts[-1][0], pts[-1][1], n - 1, pts[-1][1] - 1.0)

    out, t = [], 1767225600000
    for i in range(n):
        c = round(closes[i], 2)
        out.append({'ts': t + i * step_ms, 'open': c, 'high': c + 0.3,
                    'low': c - 0.3, 'close': c, 'volume': 1})
    return out


REAL_1W = EV.cargar('THETAUSDT', '1w')
REAL_4H = EV.cargar('THETAUSDT', '4h')


def setup(journal_path, cartera_path, w, d, h, short=False):
    """Copia /tmp + EV.cargar mockeado (1w=alcista/bajista/rango, 4h=REAL o rango)."""
    for p in (journal_path, cartera_path):
        if os.path.exists(p):
            os.remove(p)
    Path(cartera_path).write_text(json.dumps({'pares': [{'par': 'THETAUSDT'}]}))
    Path(journal_path).write_text(json.dumps({
        'version': 2, 'paper_only': True, 'operaciones': [], 'desde_ts': 1500000000000,
    }))

    real_cargar = EV.cargar
    fourh = REAL_4H if h == 'REAL' else series(h, 400)

    def cargar(par, tf='4h'):
        if tf == '4h':
            return fourh
        if tf == '1w':
            return series(w, 400)
        if tf == '1d':
            return series(d, 400)
        return real_cargar(par, tf)

    def sp(v, cfg):
        c = v[350]['close']
        stop = min(min(x['low'] for x in v[330:350]), c * 0.95)
        return [{'i': 350, 'entry': c, 'stop': stop, 'target': c * 1.06,
                 'be_at': 1.0, 'max_bars': 120}]

    def sps(v, cfg):
        c = v[350]['close']
        stop = max(max(x['high'] for x in v[330:350]), c * 1.05)
        return [{'i': 350, 'entry': c, 'stop': stop, 'target': c * 0.90,
                 'be_at': 1.0, 'max_bars': 120}]

    EV.cargar = cargar
    EV.senales_pullback = sp
    EV.senales_pullback_short = sps
    # fixture autocontenido: THETA es el par pullback del caso (independiente de
    # qué pares estén validados en producción).
    EV.PULLBACK = {'THETAUSDT': {}}
    if short:
        EV.SHORT_VALIDADAS = {'THETAUSDT': ('pullback_short', {})}
    else:
        EV.SHORT_VALIDADAS = {}

    TP.JOURNAL = Path(journal_path)
    TP.CARTERA = Path(cartera_path)
    return real_cargar


def run_case(w, d, h, short=False):
    """Ejecuta actualizar sobre copia /tmp y devuelve (ops, w_reg, d_reg, h_reg)."""
    td = tempfile.mkdtemp(prefix='c01test_')
    j, c = Path(td) / 'j.json', Path(td) / 'c.json'
    try:
        setup(j, c, w, d, h, short=short)
        TP.actualizar(verbose=False)
        ops = json.loads(j.read_text())['operaciones']
        return ops
    finally:
        EV.cargar = None  # no importa: el setup re-mockea en cada caso
        shutil.rmtree(td, ignore_errors=True)


def wr(kind):
    return regimen_de(series(kind, 400))['regimen']
def dr(kind):
    return regimen_de(series(kind, 400))['regimen']
def hr(kind):
    return regimen_de(REAL_4H if kind == 'REAL' else series(kind, 400))['regimen']


def correcciones(ops):
    return [o for o in ops if o.get('tipo_operacion') == 'correccion']


def detalle(ops):
    partes = []
    for o in ops:
        partes.append(f"{o.get('dir') or 'LONG'}@r{o.get('riesgo_pct')}%/{o.get('tipo_operacion')}")
    return ' | '.join(partes) if partes else '—'


# ---------- Caso K: W alcista + D bajista -> correccion fuerte ----------
# Sin SHORT_VALIDADAS el SHORT (pullback_short) no es valido -> solo LONG.
# La correccion NO se colapsa a una direccion: se marca tipo_operacion=correccion.
ops = run_case('alcista', 'bajista', 'RANGO')
corr = correcciones(ops)
l = [o for o in corr if str(o.get('dir') or 'LONG').upper() != 'SHORT']
s = [o for o in corr if str(o.get('dir') or 'LONG').upper() == 'SHORT']
caso('K: correccion -> LONG (1, sin SHORT_VALIDADAS)', len(l) == 1 and len(s) == 0,
     f'{len(corr)} corr ({detalle(corr)})')
caso('K: tipo_operacion=correccion (no colapsado a long/short)',
     len(corr) == 1 and l[0].get('tipo_operacion') == 'correccion',
     detalle(corr))
caso('K: riesgo 1.5% (correccion, no base 0.35%)',
     len(corr) == 1 and corr[0].get('riesgo_pct') == 1.5,
     detalle(corr))
caso('K: stop propio (stop_inicial < entrada, long)',
     len(corr) == 1 and corr[0].get('stop_inicial') < corr[0].get('entrada'),
     detalle(corr))

# ---------- Caso M: correccion + SHORT_VALIDADAS -> LONG y SHORT ----------
# Con SHORT_VALIDADAS el SHORT (pullback_short) tambien es valido. La correccion
# emite AMBOS: LONG y SHORT marcados tipo_operacion='correccion', 1.5% cada uno,
# cada uno con su propio stop (LONG stop < entrada, SHORT stop > entrada).
ops = run_case('alcista', 'bajista', 'RANGO', short=True)
corr = correcciones(ops)
l = [o for o in corr if str(o.get('dir') or 'LONG').upper() != 'SHORT']
s = [o for o in corr if str(o.get('dir') or 'LONG').upper() == 'SHORT']
caso('M: correccion con SHORT_VALIDADAS -> LONG + SHORT', len(l) == 1 and len(s) == 1,
     f'{len(corr)} corr ({detalle(corr)})')
caso('M: ambos tipo_operacion=correccion (no colapsados)',
     len(corr) == 2 and all(o.get('tipo_operacion') == 'correccion' for o in corr),
     detalle(corr))
caso('M: ambos riesgo 1.5%', len(corr) == 2 and all(o.get('riesgo_pct') == 1.5 for o in corr),
     detalle(corr))
caso('M: stops propios (LONG stop < entrada, SHORT stop > entrada)',
     len(l) == 1 and len(s) == 1
     and l[0].get('stop_inicial') < l[0].get('entrada')
     and s[0].get('stop_inicial') > s[0].get('entrada'),
     detalle(corr))

# ---------- serie CORRECCION: regimen directo (no determinable por alcista/bajista/rango) ----------
caso('serie CORRECCION -> regimen CORRECCION',
     regimen_de(series('CORRECCION', 400))['regimen'] == 'CORRECCION',
     regimen_de(series('CORRECCION', 400))['motivo'])

# ---------- Contraste: NO correccion intactos (B y G) ----------
# B: W/D alcista, 4H rango -> long puro, 5%, tipo_operacion='long'
ops = run_case('alcista', 'alcista', 'RANGO')
longs = [o for o in ops if str(o.get('dir') or 'LONG').upper() != 'SHORT']
shorts = [o for o in ops if str(o.get('dir') or 'LONG').upper() == 'SHORT']
caso('B: 1 long, 0 correcciones', len(longs) == 1 and len(shorts) == 0 and not correcciones(ops),
     detalle(ops))
caso('B: long puro tipo_operacion=long (no correccion)',
     any(o.get('tipo_operacion') == 'long' for o in longs),
     detalle(ops))
caso('B: riesgo base 0.35% (sin sobreprecio)',
     any(o.get('riesgo_pct') == 0.35 for o in longs),
     detalle(ops))

# G: W/D bajista, 4H rango, SHORT_VALIDADAS -> short puro, 5%
ops = run_case('bajista', 'bajista', 'RANGO', short=True)
longs = [o for o in ops if str(o.get('dir') or 'LONG').upper() != 'SHORT']
shorts = [o for o in ops if str(o.get('dir') or 'LONG').upper() == 'SHORT']
caso('G: 1 short, 0 correcciones', len(longs) == 0 and len(shorts) == 1 and not correcciones(ops),
     detalle(ops))
caso('G: short puro tipo_operacion=short (no correccion)',
     any(o.get('tipo_operacion') == 'short' for o in shorts),
     detalle(ops))
caso('G: riesgo base 0.35% (sin sobreprecio)',
     any(o.get('riesgo_pct') == 0.35 for o in shorts),
     detalle(ops))

# Fix 1: las correcciones deben estar dimensionadas a 1.5% (no 0.35%):
# unidades == round(300 * 0.015 / |entrada - stop_inicial|), LONG y SHORT.
def _corr_units_ok(ops_):
    for o in ops_:
        if o.get('tipo_operacion') != 'correccion':
            continue
        dist = abs(o['entrada'] - o['stop_inicial'])
        if dist <= 0 or abs(o['unidades'] * dist - 300.0 * 0.015) > 0.01:
            return False
    return True
caso('Fix1: unidades de correcciones (LONG+SHORT) == 1.5%',
     len(corr) == 2 and _corr_units_ok(corr),
     f"u={[o.get('unidades') for o in corr]}")
print(f'\n{OK}/{OK + FALLO} pruebas OK')
sys.exit(1 if FALLO else 0)
