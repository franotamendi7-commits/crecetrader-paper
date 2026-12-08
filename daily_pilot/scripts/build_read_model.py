#!/usr/bin/env python3
"""build_read_model.py — lee motor + ledger + velas y escribe dashboard_read_model.json.

Fuente única de verdad para el dash (proyección sin chart/verification) y la
página de auditoría (completa). Read-only: no escribe trackers ni velas.
Uso:  python3 build_read_model.py [--verify] [--velas DIR] [--out JSON]
"""
from __future__ import annotations
import json, sys, hashlib, argparse, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_velas as M
import ledger as L

B = Path(__file__).resolve().parents[2]
PILOT = B / 'daily_pilot'
VELAS = PILOT / 'datos' / 'velas'
SNAPSHOT_TS = M.SNAPSHOT_TS
OUT = PILOT / 'datos' / 'dashboard_read_model.json'

ETF_SET = {'BOVA11', 'COPX', 'DIA', 'ECH', 'EWY', 'GDX', 'GLD', 'SLV'}
CRIPTO_BASES = {'ARB', 'AVAX', 'BTC', 'DOGE', 'DOT', 'ETC', 'FIL', 'HBAR',
               'INJ', 'LINK', 'NEAR', 'THETA', 'XRP'}
DIV_SET = {'USDBRL', 'EURUSD', 'GBPUSD', 'AUDUSD', 'NZDUSD', 'USDCAD', 'USDCHF',
           'USDCNY', 'USDHKD', 'USDJPY', 'USDMXN', 'USDNOK'}


def _load(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def categoria(par):
    if par in CRIPTO_BASES:
        return 'Cripto'
    if par in DIV_SET:
        return 'Divisa'
    if par in ETF_SET:
        return 'ETF'
    return None


def is_cripto(par):
    return par in CRIPTO_BASES


def _cambio_24h(v4, precio, precio_ts, tf='4h'):
    """Vela cerrada más cercana a (precio_ts - 24h) en la misma TF; sin futuro."""
    if not v4 or not precio or not precio_ts:
        return None, None, None
    m = M.tf_ms(tf)
    target = precio_ts - 24 * 3600_000
    best = min(v4, key=lambda x: abs(x['ts'] + m - target))
    ref_close = best['close']
    if not ref_close:
        return None, None, None
    if abs((best['ts'] + m) - target) > 2 * m:
        return None, None, None
    chg = round((precio - ref_close) / ref_close * 100, 2)
    return chg, best['ts'] + m, tf


# ------------------------------------------------------------------ universe
def universe():
    U = {}

    def add(par, cat, ests, seeds=0, crypto=False):
        u = U.setdefault(par, {'par': par, 'display': par, 'categoria': cat,
                              'estrategias': [], 'seeds': seeds, 'es_cripto': crypto})
        for e in ests:
            if e not in u['estrategias']:
                u['estrategias'].append(e)

    d = _load(PILOT / 'datos' / 'cartera_mixta.json', {}) or {}
    for e in d.get('estrategias', []):
        clave = e.get('clave')
        for p in e.get('pares', []):
            base = p[:-4] if p.endswith('USDT') and p not in ('USDBRL',) else p
            add(base, categoria(base), [clave], 0, is_cripto(base))
    for f in (_load(PILOT / 'datos' / 'cartera_futuros_final.json', []) or []):
        add(f.get('par'), 'Futuros', [f.get('est')], f.get('seeds', 0), False)
    for f in (_load(PILOT / 'datos' / 'acciones_cartera.json', []) or []):
        add(f.get('par'), 'Acciones', [f.get('est')], f.get('seeds', 0), False)
    # orden: Cripto, Divisa, ETF, Futuros, Acciones
    order = {'Cripto': 0, 'Divisa': 1, 'ETF': 2, 'Futuros': 3, 'Acciones': 4}
    return sorted(U.values(), key=lambda u: (order.get(u['categoria'], 9), u['par']))


# ------------------------------------------------------------------ plan reproducible
def _close(a, b):
    if a is None or b is None:
        return False
    return abs(a - b) <= max(1e-4 * abs(b), 1e-8)


def _reference_setup(par, estrategia, senal_ts, v4, v1):
    """Setup del motor en senal_ts (para plan_reproducible). (setup, motivo)."""
    if estrategia in ('reversion', 'pullback'):
        cfg = {'caida': 0.12, 'rebote': 0.45} if estrategia == 'reversion' else \
              {'ema_fast': 13, 'ema_trend': 200, 'swing_n': 5, 'fibo_ext': 1.618, 'be_at': 1.0}
        fn = M.evaluar_reversion if estrategia == 'reversion' else M.evaluar_pullback
        s, _ = fn(v4, cfg, snapshot_ts=SNAPSHOT_TS, at_ts=senal_ts)
        if s and s.get('vela_confirmacion_ts') == senal_ts:
            return s, None
        return None, 'sin_setup_en_senal_ts'
    if estrategia in ('bos_long', 'bos_short'):
        side = 'long' if 'long' in estrategia else 'short'
        for r in M.bos_rupturas(v4, v1, side):
            if r['ts'] == senal_ts:
                return _setup_from_ruptura(par, r, side), None
        return None, 'sin_setup_en_senal_ts'
    return None, 'sin_setup_en_senal_ts'


def plan_reproducible(par, estrategia, senal_ts, plan_hibrido, plan_entrada, plan_stop, plan_target, v4, v1):
    ref, motivo = _reference_setup(par, estrategia, senal_ts, v4, v1)
    if ref is None:
        return False, motivo or 'sin_setup_en_senal_ts'
    # vela_confirmacion debe == senal_ts (reversion/pullback) — ya verificado en _reference
    # para BOS la ruptura exacta en senal_ts (no encontrada -> sin_setup)
    if plan_hibrido:
        return False, 'plan_hibrido_sin_regla'
    if not (_close(ref.get('cierre_confirmacion'), plan_entrada) and
            _close(ref.get('stop'), plan_stop) and _close(ref.get('target'), plan_target)):
        return False, 'valores_no_coinciden'
    return True, 'coincide_con_motor'


# ------------------------------------------------------------------ tarjeta
_SEM = {
    'EN SEÑALES': 'ok', 'CONFIRMADO 4H · SIN SEÑAL': 'ok',
    'CERCA · FALTA CONFIRMACIÓN 4H': 'near',
    'ESPERANDO RUPTURA 4H': 'warn', 'ESPERANDO CAÍDA 12%': 'warn', 'ESPERANDO PULLBACK': 'warn',
    'RECHAZADO': 'bad', 'LEJOS DEL NIVEL': 'bad', 'SIN FORMACIÓN': 'dim',
    'REPLAY · NO FORWARD': 'info', 'DATOS VIEJOS': 'dim', 'SIN DATOS': 'dim',
}
_CARD_MAP = {
    'CONFIRMADO': 'CONFIRMADO 4H · SIN SEÑAL',
    'ESPERANDO CAÍDA 12%': 'ESPERANDO CAÍDA 12%',
    'ESPERANDO PULLBACK': 'ESPERANDO PULLBACK',
    'ESPERANDO RUPTURA': 'ESPERANDO RUPTURA 4H',
    'CERCA · FALTA CONFIRMACIÓN': 'CERCA · FALTA CONFIRMACIÓN 4H',
    'RECHAZADO': 'RECHAZADO',
    'PULLBACK SIN RECHAZO': 'RECHAZADO',
    'LEJOS': 'LEJOS DEL NIVEL',
    'SIN FORMACIÓN': 'SIN FORMACIÓN',
    'SIN FORMACIÓN · tendencia rota': 'SIN FORMACIÓN',
    'RUPTURA 4H SIN 1H': 'ESPERANDO RUPTURA 4H',
    'REPLAY': 'REPLAY · NO FORWARD',
}


def _pick_mostrado(setups, position_estrategia):
    """(1) estrategia de posición; (2) forward de menor distancia; (3) scalein nunca gana."""
    if not setups:
        return None
    if position_estrategia:
        for s in setups:
            if s['estrategia'] == position_estrategia:
                return s
    fwd = [s for s in setups if s['modo'] == 'forward']
    if fwd:
        return min(fwd, key=lambda s: (s['distancia_abs_pct'] if s['distancia_abs_pct'] is not None else 9e9))
    return min(setups, key=lambda s: s['estrategia'])


def build_card(u, setups_info, position, v4, v1):
    par = u['par']
    setups = setups_info.get('setups', [])
    precio = setups_info.get('precio')
    precio_ts = setups_info.get('precio_ts')
    fres = setups_info.get('freshness')
    pos_estr = position['estrategia'] if position else None

    # setup de referencia (posición: trigger/closest; si no, el elegido)
    ref = None
    if position:
        # para el mostrado: evaluar la estrategia de la posición en senal_ts, o la más cercana
        if position['estrategia'] in ('reversion', 'pullback'):
            cfg = {'caida': 0.12, 'rebote': 0.45} if position['estrategia'] == 'reversion' else \
                  {'ema_fast': 13, 'ema_trend': 200, 'swing_n': 5, 'fibo_ext': 1.618, 'be_at': 1.0}
            fn = M.evaluar_reversion if position['estrategia'] == 'reversion' else M.evaluar_pullback
            r, _ = fn(v4, cfg, snapshot_ts=SNAPSHOT_TS, at_ts=position['senal_ts'])
            if r:
                ref = r
        elif position['estrategia'] in ('bos_long', 'bos_short'):
            side = 'long' if 'long' in position['estrategia'] else 'short'
            rup = M.bos_rupturas(v4, v1, side)
            antes = [r for r in rup if r['ts'] <= position['senal_ts']]
            ref_ts = antes[-1]['ts'] if antes else (rup[-1]['ts'] if rup else None)
            # el setup mostrado: la ruptura más cercana a senal_ts (o la actual)
            if rup:
                r = min(rup, key=lambda x: abs(x['ts'] - position['senal_ts']))
                ref = _setup_from_ruptura(par, r, side)
        if ref is None and setups:
            ref = _pick_mostrado(setups, pos_estr)
    mostrado = ref if ref else _pick_mostrado(setups, pos_estr)

    # setups del array: para posición, la estrategia de la posición usa el ref; el resto, actuales
    arr = []
    if position and ref:
        ref = {**ref, 'plan_reproducible': position.get('plan_reproducible'),
               'plan_nota': motor_o_nota(par, position, position.get('plan_reproducible'),
                                         position.get('motivo_pr') or 'sin_setup_en_senal_ts'),
               'par': par, 'display': par}
        arr = [ref]
        for s in setups:
            if s['estrategia'] != position['estrategia']:
                arr.append({**s, 'par': par, 'display': par})
    else:
        arr = [{**s, 'par': par, 'display': par} for s in setups]

    # estado de la tarjeta
    if position:
        card_estado = 'EN SEÑALES'
    elif not v4:
        card_estado = 'SIN DATOS'
    elif fres == 'stale':
        card_estado = 'DATOS VIEJOS'
    elif fres == 'missing':
        card_estado = 'SIN DATOS'
    elif mostrado is None:
        card_estado = 'SIN FORMACIÓN'
    elif mostrado.get('confirmado') and mostrado['modo'] == 'forward':
        card_estado = 'CONFIRMADO 4H · SIN SEÑAL'
    elif mostrado['modo'] == 'replay' and not any(s['modo'] == 'forward' for s in setups):
        card_estado = 'REPLAY · NO FORWARD'
    else:
        card_estado = _CARD_MAP.get(mostrado.get('estado'), mostrado.get('estado', 'SIN FORMACIÓN'))

    sema = _SEM.get(card_estado, 'dim')
    # motivo
    if position:
        motivo = f"posición forward abierta ({position['estrategia']}); plan congelado no reproducible" \
                 if not position.get('plan_reproducible') else \
                 f"posición forward abierta ({position['estrategia']})"
    elif mostrado is None:
        motivo = 'Sin setup evaluable.'
    else:
        motivo = mostrado.get('motivo') or card_estado

    # cambio 24h
    chg, chg_ts, chg_tf = _cambio_24h(v4, precio, precio_ts) if v4 else (None, None, None)
    return {
        'par': par, 'display': u['display'], 'categoria': u['categoria'],
        'precio': precio, 'precio_ts': precio_ts,
        'precio_fuente': 'Binance' if u['es_cripto'] else 'Yahoo',
        'cambio_24h': chg, 'cambio_24h_ts': chg_ts, 'cambio_24h_tf': chg_tf,
        'estado': card_estado, 'semaforo': sema,
        'setup_mostrado_id': mostrado['id'] if mostrado else None,
        'motivo': motivo,
        'setups': arr,
    }


def _setup_from_ruptura(par, r, side):
    """Construye un setup CONFIRMADO desde una ruptura (ts, entry, stop, target)."""
    # reutilizamos la estructura; nivel aproximado por ref=stop
    entry, stop, target = r['entry'], r['stop'], r['target']
    nivel = r.get('ref') or stop
    firm, absw = M._dist(entry, nivel) if nivel else (None, None)
    return {
        'id': f'{par}:bos_long:4h:{r["ts"]}',
        'par': par, 'display': par, 'estrategia': 'bos_long', 'estrategia_label': 'BOS 4h+1h',
        'modo': 'forward', 'direccion': 'LONG' if side == 'long' else 'SHORT', 'tf': '4h',
        'tf_confirmacion': '1h', 'tf_stop': '4h',
        'nivel': entry, 'ref': entry, 'ref_ts': r['ts'],
        'entrada': entry, 'stop': stop, 'target': target,
        'precio': entry, 'precio_ts': r['ts'] + 4 * 3600_000,
        'distancia_firmada_pct': round(firm, 4) if firm is not None else None,
        'distancia_abs_pct': round(absw, 4) if absw is not None else None,
        'estado': 'CONFIRMADO', 'confirmado': True,
        'vela_confirmacion_ts': r['ts'], 'cierre_confirmacion': entry,
        'hora_confirmacion_1h_ts': None,
        'regla': 'pivote_4h_no_roto + cierre_4h>piv*1.001 + cierre_1h>piv*1.001',
        'regla_version': 'bos_v1',
        'motivo': f'Ruptura 4h confirmada por cierre 1h el {M.dt(r["ts"])}.',
        'freshness': 'ok', 'data_hash': None,
        'plan_reproducible': None, 'plan_nota': None, 'overlays': [],
    }


# ------------------------------------------------------------------ signals
def build_signals(activas, setups_map):
    out = []
    for a in sorted(activas, key=lambda x: x['par']):
        par = a['par']
        info = setups_map.get(par, {})
        v4 = M.cerradas(M.load_raw(par, '4h'), '4h', SNAPSHOT_TS)
        v1 = M.cerradas(M.load_raw(par, '1h'), '1h', SNAPSHOT_TS)
        precio = info.get('precio') or (v4[-1]['close'] if v4 else None)
        # plan_reproducible contra el motor en senal_ts
        pr, motivo = plan_reproducible(
            par, a['estrategia'], a['senal_ts'], a.get('plan_hibrido'),
            a.get('entrada'), a.get('stop_para_riesgo') or a.get('stop_inicial'), a.get('target'),
            v4, v1)
        stop_plan = a.get('stop_para_riesgo') or a.get('stop_inicial')
        # R/USD no realizado desde el precio actual
        entry = a.get('entrada'); stop = stop_plan
        r_no = usd_no = None
        if precio and entry and stop:
            risk = entry - stop
            if risk:
                r_no = round((precio - entry) / risk, 4)
                qty = a.get('cantidad')
                if qty:
                    usd_no = round(r_no * a.get('riesgo_usd') or r_no * (risk * qty), 4)
                else:
                    # sizing calc (USDBRL): riesgo por trade documentado
                    risk_usd = a.get('riesgo_usd') or 3.00
                    qty_calc = round(risk_usd / risk, 2)
                    usd_no = round(r_no * risk_usd, 2)
                    a = {**a, '_qty_calc': qty_calc, '_risk_calc': risk_usd}
                a = {**a, 'r_no_realizado': r_no, 'usd_no_realizado': usd_no}
        # sizing calc si no hay cantidad (USDBRL)
        qty = a.get('cantidad'); risk_usd = a.get('riesgo_usd')
        if not qty and precio and entry and stop:
            risk = abs(entry - stop)
            if risk:
                risk_usd = a.get('riesgo_usd') or 3.00
                qty = round(risk_usd / risk, 2)
                risk_usd = a.get('riesgo_usd') or 3.00
        row = {
            'id': a['id'], 'par': par, 'display': a['display'],
            'direccion': a['direccion'], 'estado': a['estado'],
            'estrategia': a['estrategia'],
            'estrategia_label': a.get('estrategia_label') or a['estrategia'],
            'tf_senal': a.get('tf_senal', '4h'), 'tf_confirmacion': a.get('tf_confirmacion'),
            'tf_stop': a.get('tf_stop'),
            'entrada': entry, 'stop': stop_plan, 'stop_plan': stop_plan,
            'stop_actual': a.get('stop_actual'), 'stop_actual_invalido': a.get('stop_actual_invalido'),
            'target': a.get('target'),
            'cantidad': qty, 'riesgo_usd': risk_usd,
            'riesgo_fuente': a.get('riesgo_fuente') or ('calc' if not a.get('cantidad') else a.get('riesgo_fuente')),
            'senal_ts': a['senal_ts'], 'senal_fecha': M.dt(a['senal_ts']),
            'precio': precio, 'precio_ts': info.get('precio_ts'),
            'r_no_realizado': a.get('r_no_realizado'),
            'usd_no_realizado': a.get('usd_no_realizado'),
            'usd_fuente': 'calc' if not a.get('cantidad') else a.get('usd_fuente'),
            'abierta_en': a.get('abierta_en'),
            'plan_origen': a.get('plan_origen'), 'plan_hibrido': a.get('plan_hibrido'),
            'plan_reproducible': pr, 'plan_nota': motor_o_nota(par, a, pr, motivo),
            'plan_motivo': motivo,
            'nota': a.get('stop_actual_nota'),
        }
        out.append(row)
    return out


def motor_o_nota(par, a, pr, motivo):
    if pr:
        return 'Plan coincide con el motor en senal_ts.'
    if motivo == 'plan_hibrido_sin_regla':
        return ('Plan congelado híbrido 4h/1h; el detector 4h actual produce otra entrada/stop; '
                'no reproducible por un detector de TF única. Se conserva para R/USD.')
    if motivo == 'sin_setup_en_senal_ts':
        return 'No hay setup del motor en el senal_ts de la posición; el más cercano difiere del plan congelado.'
    return 'Plan no reproducible.'


# ------------------------------------------------------------------ chart / verification
def _vela_file(par, tf='4h'):
    base = par + 'USDT' if M._is_cripto(par) else par
    return VELAS / f'{base}_{tf}.json'


def build_chart(universe_list, setups_map):
    pairs = {}
    for u in universe_list:
        par = u['par']
        full = par + 'USDT' if M._is_cripto(par) else par
        fp = _vela_file(full, '4h')
        if not fp.exists():
            continue
        raw = json.loads(fp.read_text()).get('velas', [])
        closed = M.cerradas(raw, '4h', SNAPSHOT_TS)
        if not closed:
            continue
        sha = hashlib.sha256(fp.read_bytes()).hexdigest()
        candles = [[x['ts'], x['open'], x['high'], x['low'], x['close']] for x in closed[-80:]]
        last = closed[-1]
        # verificación contra el archivo (re-leer y comparar)
        src = json.loads(fp.read_text()).get('velas', [])
        by_ts = {x['ts']: x for x in src}
        rows = []
        all_match = True
        for c in candles[-20:]:
            ts, o, h, l, cc = c
            s = by_ts.get(ts)
            ok = bool(s) and abs(s['open'] - o) < 1e-12 and abs(s['high'] - h) < 1e-12 and \
                 abs(s['low'] - l) < 1e-12 and abs(s['close'] - cc) < 1e-12
            all_match = all_match and ok
            rows.append({'ts': ts, 'o': o, 'h': h, 'l': l, 'c': cc, 'match': ok, 'closed': True})
        all_closed = all(x['ts'] + 4 * 3600_000 <= SNAPSHOT_TS for x in closed)
        pairs[full] = {
            'par': full, 'categoria': u['categoria'], 'source': 'Binance' if u['es_cripto'] else 'Yahoo',
            'timeframes': {'4h': {
                'candles': candles, 'last_ts': last['ts'], 'last_close': last['close'],
                'status': setups_map.get(par, {}).get('freshness', 'ok'),
                'age_h': round((SNAPSHOT_TS - (last['ts'] + 4 * 3600_000)) / 3600_000, 2),
                'reason': None,
                'verification': {'source_file': fp.name, 'source_sha256': sha,
                                 'n_candles': len(candles), 'all_closed': all_closed,
                                 'all_match': all_match, 'rows': rows},
            }},
        }
    return {'default_pair': 'XRPUSDT', 'pairs': pairs}


# ------------------------------------------------------------------ analysis / backtest
def build_analysis():
    """Etapa 5: análisis desde resumen_video.json + informe_hoy.json.

    Reutiliza scripts/analisis_dia.py (whitelist: sin probabilidades ni lateral).
    Si algo falla, emite un estado explícito sin datos inventados.
    """
    try:
        from analisis_dia import construir, leer_json
        rv, m_r = leer_json(PILOT / 'analisis' / 'resumen_video.json')
        inf, m_i = leer_json(PILOT / 'datos' / 'informe_hoy.json')
        return construir(rv, inf, m_r, m_i)
    except Exception:  # noqa: BLE001
        return {
            'estado': 'sin video vigente',
            'fuente': None,
            'video_id': None,
            'titulo': None,
            'publicado': None,
            'niveles': [],
            'n_niveles': 0,
            'referencia': None,
            'arriba': None,
            'abajo': None,
            'papel_only': True,
            'nota': 'No se pudo leer resumen_video.json/informe_hoy.json.',
            'fallback': {'resumen_video': 'error', 'informe_hoy': 'error', 'uso': 'ninguno'},
        }


def build_backtest():
    b = _load(PILOT / 'datos' / 'backtest_resumen.json', None)
    if b:
        return b
    return {'disponible': False, 'nota': 'Backtest histórico (no forward) se completa en Etapa 6.'}


# ------------------------------------------------------------------ main
def build(snapshot_ts=SNAPSHOT_TS, vela_dir=None):
    global VELAS
    if vela_dir:
        VELAS = Path(vela_dir)
    snap = L.build_ledger()
    setups_map = M.build_setups(snapshot_ts)
    # recargar v4/v1 por par para cards/signals
    cache = {}
    def v4of(par):
        if par not in cache:
            cache[par] = M.cerradas(M.load_raw(par, '4h'), '4h', snapshot_ts)
        return cache[par]
    def v1of(par):
        k = ('1h', par)
        if k not in cache:
            cache[k] = M.cerradas(M.load_raw(par, '1h'), '1h', snapshot_ts)
        return cache[k]
    # posiciones por par
    pos_by_par = {a['par']: a for a in snap['activas']}
    # monitoring
    monitoring = []
    for u in universe():
        par = u['par']
        info = setups_map.get(par, {'setups': [], 'precio': None, 'precio_ts': None, 'freshness': 'missing'})
        v4 = v4of(par); v1 = v1of(par)
        position = pos_by_par.get(par)
        # attach plan_reproducible al setup de referencia de la posición
        if position and info.get('setups'):
            pr, motivo = plan_reproducible(par, position['estrategia'], position['senal_ts'],
                                          position.get('plan_hibrido'),
                                          position.get('entrada'),
                                          position.get('stop_para_riesgo') or position.get('stop_inicial'),
                                          position.get('target'), v4, v1)
            position = {**position, 'plan_reproducible': pr, 'motivo_pr': motivo}
        monitoring.append(build_card(u, info, position, v4, v1))
    signals = build_signals(snap['activas'], setups_map)
    # history / quarantine / metrics desde el ledger
    history = []
    for v in snap['validas']:
        history.append({
            'id': v['id'], 'par': v['par'], 'display': v.get('display', v['par'].replace('USDT', '')),
            'estrategia': v['estrategia'], 'estrategia_label': v.get('estrategia_label'),
            'direccion': v['direccion'], 'tf_senal': v.get('tf_senal', '4h'),
            'senal_ts': v['senal_ts'], 'senal_fecha': M.dt(v['senal_ts']),
            'estado': v['estado'], 'entrada': v.get('entrada'), 'stop_inicial': v.get('stop_inicial'),
            'target': v.get('target'), 'salida': v.get('salida'),
            'cierre': v.get('cerrada_en'), 'cierre_ts': v.get('cerrada_en_ms'),
            'r': v.get('resultado_R'), 'usd': v.get('resultado_usd'),
            'usd_fuente': v.get('usd_fuente'), 'resultado': v.get('estado'),
        })
    quarantine = []
    for c in snap['cuarentena']:
        quarantine.append({'id': c['id'], 'par': c['par'], 'senal_ts': c['senal_ts'],
                           'senal_fecha': M.dt(c['senal_ts']), 'motivo': c.get('motivo'),
                           'detalle': c.get('detalle') or c.get('motivo_cuarentena')})
    metrics = dict(snap['metrics'])
    metrics['total_r'] = round(metrics.get('total_r', 0), 2)
    metrics['expectancy_r'] = round(metrics.get('expectancy_r', 0), 4)
    model = {
        'meta': {'generado_en': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                 'snapshot_ts': snapshot_ts, 'paper_only': True,
                 'fuentes': ['Binance', 'Yahoo'], 'video_id': 'Py5hHZVsvBY',
                 'motor_version': 'motor_velas_v1', 'read_model_version': '1.0'},
        'engine_meta': {'solo_velas_cerradas': True, 'snapshot_ts': snapshot_ts,
                        'reglas': {'bos': 'bos_v1', 'reversion': 'reversion_v1',
                                  'pullback': 'pullback_v1', 'scalein': 'scalein_v1'}},
        'monitoring': monitoring,
        'signals': signals,
        'history': history,
        'quarantine': quarantine,
        'metrics': metrics,
        'analysis': build_analysis(),
        'backtest': build_backtest(),
        'chart': build_chart(universe(), setups_map),
    }
    return model


def verify(model, vela_dir=None):
    """Re-lee las fuentes y confirma que el chart sigue cuadrando (anti-tamper).

    Gatea sobre el CONTENIDO DERIVADO (las velas cerradas del snapshot, recalculadas
    desde la fuente), NO sobre el sha de bytes: un tick del tracker que agrega o
    actualiza velas posteriores al snapshot no debe falsear la verificación.
    """
    global VELAS
    if vela_dir:
        VELAS = Path(vela_dir)
    ok = True
    H = 4 * 3600_000
    for par, pdata in model['chart']['pairs'].items():
        tf4 = pdata['timeframes']['4h']
        fp = _vela_file(par, '4h')
        if not fp.exists():
            ok = False; print(f'VERIFY FAIL {par}: falta {fp}'); continue
        try:
            raw = json.loads(fp.read_text()).get('velas', [])
            # ventana del snapshot = hasta la ultima vela cerrada del modelo (independiente del reloj actual)
            snap = tf4['last_ts'] + H
            curr = [[x['ts'], x['open'], x['high'], x['low'], x['close']] for x in M.cerradas(raw, '4h', snap)]
        except Exception as e:
            ok = False; print(f'VERIFY FAIL {par}: no se pudo re-derivar ({e})'); continue
        model_c = tf4['candles']
        if len(curr) < len(model_c):
            ok = False; print(f'VERIFY FAIL {par}: la fuente perdio velas (truncacion)'); continue
        tail = curr[-len(model_c):] if model_c else []
        mism = 0
        for i, (ts, o, h, l, c) in enumerate(model_c):
            cts, co, ch, cl, cc = tail[i]
            if ts != cts or abs(o - co) > 1e-9 or abs(h - ch) > 1e-9 or abs(l - cl) > 1e-9 or abs(c - cc) > 1e-9:
                mism += 1
        if mism:
            ok = False; print(f'VERIFY FAIL {par}: {mism} vela(s) del snapshot no coinciden con la fuente'); continue
        if tf4['verification'].get('n_candles') not in (None, len(model_c)):
            ok = False; print(f'VERIFY FAIL {par}: n_candles inconsistente'); continue
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--verify', action='store_true')
    ap.add_argument('--velas', default=None)
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--snapshot', type=int, default=SNAPSHOT_TS)
    args = ap.parse_args()
    if args.verify:
        model = json.loads(Path(args.out).read_text())
        ok = verify(model, args.velas)
        print('VERIFY OK' if ok else 'VERIFY FAIL')
        sys.exit(0 if ok else 1)
    model = build(args.snapshot, args.velas)
    Path(args.out).write_text(json.dumps(model, ensure_ascii=False, indent=1))
    print(f"monitoring={len(model['monitoring'])} signals={len(model['signals'])} "
          f"history={len(model['history'])} quarantine={len(model['quarantine'])} "
          f"metrics.n={model['metrics']['n']} total_r={model['metrics']['total_r']}")
    from collections import Counter
    fwd = Counter(s['estado'] for c in model['monitoring']
                  for s in c['setups'] if s.get('modo') == 'forward')
    print(f"setups: confirmados={fwd.get('CONFIRMADO',0)} "
          f"cerca={fwd.get('CERCA · FALTA CONFIRMACIÓN',0)} "
          f"rechazados={fwd.get('RECHAZADO',0)} "
          f"sin_formacion={fwd.get('SIN FORMACIÓN · tendencia rota',0)} "
          f"| lejos={fwd.get('LEJOS',0)} esperando_ruptura={fwd.get('ESPERANDO RUPTURA',0)} "
          f"pullback_sin_rechazo={fwd.get('PULLBACK SIN RECHAZO',0)} replay={fwd.get('REPLAY',0)}")
    for s in model['signals']:
        print(f"  {s['par']} plan_reproducible={s['plan_reproducible']} motivo={s.get('plan_motivo','')}")
    # XRP: posición cerrada (tracker avanzó); chequeo informativo del plan congelado 04Dic20
    try:
        v4 = M.cerradas(M.load_raw('XRP', '4h'), '4h', args.snapshot)
        v1 = M.cerradas(M.load_raw('XRP', '1h'), '1h', args.snapshot)
        pr, mot = plan_reproducible('XRPUSDT', 'reversion', 1796414400000, True,
                                   0.7214, 0.6979, 0.79871, v4, v1)
        print(f"  XRP plan_reproducible={pr} motivo={mot} (motor 04Dic20; posición cerrada)")
    except Exception as e:  # noqa: BLE001
        print(f"  XRP check omitido: {e}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
