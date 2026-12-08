#!/usr/bin/env python3
"""motor_velas.py — setups por par/estrategia sobre velas CERRADAS. Read-only.

Única lógica de lectura de velas para la read model. No genera órdenes, no
escribe journals, no abre posiciones. No usa semaforo.py (ni abs() para decidir).
"""
from __future__ import annotations
import json, hashlib, math, datetime
from pathlib import Path

B = Path(__file__).resolve().parents[2]              # ~/YouTubeTradingAgent
PILOT = B / 'daily_pilot'
VELAS = PILOT / 'datos' / 'velas'
CARTERA_MIXTA = PILOT / 'datos' / 'cartera_mixta.json'
FUTUROS = PILOT / 'datos' / 'cartera_futuros_final.json'
ACCIONES = PILOT / 'datos' / 'acciones_cartera.json'

TF_MS = {'1h': 3_600_000, '4h': 4 * 3_600_000, '1d': 24 * 3_600_000}
SNAPSHOT_TS = 1796565900000                          # 2026-12-06T14:05:00Z

CARTERA_CRIPTO = {'ARBUSDT','AVAXUSDT','BTCUSDT','DOGEUSDT','DOTUSDT','ETCUSDT',
                  'FILUSDT','HBARUSDT','INJUSDT','LINKUSDT','NEARUSDT','THETAUSDT','XRPUSDT'}


def tf_ms(tf: str) -> int:
    return TF_MS[tf]


def _is_cripto(par: str) -> bool:
    return par in {p.replace('USDT', '') for p in CARTERA_CRIPTO}


def load_raw(par: str, tf: str):
    base = par + 'USDT' if _is_cripto(par) else par
    p = VELAS / f'{base}_{tf}.json'
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text()).get('velas', [])
    except Exception:
        return None


def cerradas(raw, tf: str, snapshot_ts: int = SNAPSHOT_TS):
    """Solo velas con ts + tf_ms <= snapshot_ts; ordenadas y dedup por ts."""
    if not raw:
        return []
    m = tf_ms(tf)
    seen = {}
    for x in sorted(raw, key=lambda z: z['ts']):
        if x['ts'] + m <= snapshot_ts:
            seen[x['ts']] = {'ts': x['ts'], 'open': x['open'], 'high': x['high'],
                             'low': x['low'], 'close': x['close']}
    return [seen[t] for t in sorted(seen)]


def data_hash(v) -> str:
    canon = [{'ts': x['ts'], 'open': x['open'], 'high': x['high'], 'low': x['low'], 'close': x['close']}
             for x in v]
    s = json.dumps(canon, separators=(',', ':'), sort_keys=True)
    return 'sha256:' + hashlib.sha256(s.encode()).hexdigest()


def freshness(closed, tf: str, snapshot_ts: int = SNAPSHOT_TS, is_crypto: bool = True) -> str:
    if not closed:
        return 'missing'
    last_end = closed[-1]['ts'] + tf_ms(tf)
    gap = snapshot_ts - last_end
    if gap <= tf_ms(tf):
        return 'ok'
    if is_crypto:
        return 'stale'
    # mercado cerrado (fin de semana): última sesión del viernes y ahora es lunes/marte
    try:
        d = datetime.datetime.utcfromtimestamp(closed[-1]['ts'] / 1000)
    except Exception:
        return 'stale'
    if d.weekday() == 4 and gap <= 3 * 86_400_000:
        return 'closed'
    return 'stale'


# ------------------------------------------------------------------ utilidades
def _ema(c, n):
    out = [None] * len(c)
    if len(c) < n:
        return out
    k = 2 / (n + 1)
    a = sum(c[:n]) / n
    out[n - 1] = a
    for i in range(n, len(c)):
        a = k * c[i] + (1 - k) * a
        out[i] = a
    return out


def _swings(v, n=5):
    hi, lo = [], []
    for i in range(n, len(v) - n):
        if all(v[i]['high'] > v[j]['high'] for j in range(i - n, i)) and \
           all(v[i]['high'] >= v[j]['high'] for j in range(i + 1, i + n + 1)):
            hi.append((i, v[i]['high']))
        if all(v[i]['low'] < v[j]['low'] for j in range(i - n, i)) and \
           all(v[i]['low'] <= v[j]['low'] for j in range(i + 1, i + n + 1)):
            lo.append((i, v[i]['low']))
    return hi, lo


def _dist(precio, nivel):
    if not nivel or nivel <= 0:
        return None, None
    firm = (precio - nivel) / nivel * 100
    return firm, abs(firm)


def _setup_id(par, estrategia, tf, ts):
    return f'{par}:{estrategia}:{tf}:{ts}'


def _base_setup(par, display, estrategia, label, modo, direccion, tf, tf_conf, tf_stop,
                nivel, nivel_ts, precio, precio_ts, confirmado, estado, vela_conf_ts,
                cierre_conf, regla, regla_version, motivo, freshness, dhash,
                ref=None, ref_ts=None, nivel_regla=None, hora_1h=None):
    firm, absw = _dist(precio, nivel) if nivel else (None, None)
    ov = []
    if ref is not None:
        ov.append({'tipo': 'ref', 'precio': ref, 'label': 'ref', 'ts': ref_ts or nivel_ts})
    if nivel is not None:
        ov.append({'tipo': 'nivel', 'precio': nivel, 'label': 'nivel', 'ts': nivel_ts})
    if cierre_conf is not None:
        ov.append({'tipo': 'entrada', 'precio': cierre_conf, 'label': 'entrada', 'ts': vela_conf_ts or nivel_ts})
    return {
        'id': _setup_id(par, estrategia, tf, nivel_ts),
        'par': par, 'display': display, 'estrategia': estrategia, 'estrategia_label': label,
        'modo': modo, 'direccion': direccion, 'tf': tf, 'tf_confirmacion': tf_conf, 'tf_stop': tf_stop,
        'nivel': nivel, 'nivel_ts': nivel_ts, 'nivel_regla': nivel_regla,
        'ref': ref, 'ref_ts': ref_ts,
        'precio': precio, 'precio_ts': precio_ts,
        'distancia_firmada_pct': round(firm, 4) if firm is not None else None,
        'distancia_abs_pct': round(absw, 4) if absw is not None else None,
        'estado': estado, 'confirmado': bool(confirmado),
        'vela_confirmacion_ts': vela_conf_ts, 'cierre_confirmacion': cierre_conf,
        'hora_confirmacion_1h_ts': hora_1h,
        'regla': regla, 'regla_version': regla_version, 'motivo': motivo,
        'freshness': freshness, 'data_hash': dhash,
        'plan_reproducible': None, 'plan_nota': None, 'overlays': ov,
    }


# ------------------------------------------------------------------ reversion 12%
def evaluar_reversion(v4, cfg, snapshot_ts=SNAPSHOT_TS, at_ts=None):
    """Última vela cerrada (o la de at_ts) con la regla de caída 12% (ref=max(close[i-8:i]))."""
    if not v4 or len(v4) < 9:
        return None
    caida = cfg.get('caida', 0.12); rebote = cfg.get('rebote', 0.45)
    end = len(v4) - 1
    if at_ts is not None:
        cand = [x for x in v4 if x['ts'] <= at_ts]
        if not cand:
            return None
        # recortar hasta la vela más cercana <= at_ts (incluida si cierra antes)
        end = max(i for i, x in enumerate(v4) if x['ts'] <= at_ts)
    c = [x['close'] for x in v4[:end + 1]]
    l = [x['low'] for x in v4[:end + 1]]
    if end < 8:
        return None
    i = end
    ref = max(c[i - 8:i])
    trigger = ref * (1 - caida)
    precio = c[i]
    low = l[i]
    firm, absw = _dist(precio, trigger)
    # confirmación: cierra <= trigger y por encima del mínimo*1.002
    if c[i] <= trigger and c[i] > low * 1.002:
        entry = c[i]; stop = low; target = entry + (ref - entry) * rebote
        return _base_setup(
            None, None, 'reversion', 'Reversión 12% · 4h', 'forward', 'LONG', '4h', '4h', '4h',
            trigger, v4[i]['ts'], precio, v4[i]['ts'] + 4 * 3600_000, True, 'CONFIRMADO',
            v4[i]['ts'], entry, 'caida>=12pct_8x4h + close>low*1.002', 'reversion_v1',
            'Vela 4h confirmó caída >=12% con rechazo sobre el mínimo.', 'ok', _dh(v4[:end + 1]),
            ref=ref, ref_ts=v4[i - 8]['ts'], nivel_regla='max(close[i-8:i]) * 0.88',
        ), {'entry': entry, 'stop': stop, 'target': target, 'ref': ref, 'trigger': trigger}
    # no confirmó
    if c[i] <= low * 1.002:
        estado = 'RECHAZADO'
        motivo = 'Cerró en el mínimo sin rechazo.'
    elif absw is not None and absw <= 0.5:
        estado = 'CERCA · FALTA CONFIRMACIÓN'
        motivo = f'Cerca del gatillo ({absw:.2f}%); falta el cierre 4h.'
    elif absw is not None and absw <= 3.0:
        estado = 'ESPERANDO CAÍDA 12%'
        motivo = f'Esperando caída 12% desde ref {ref:.4f} (faltan {absw:.2f}%).'
    elif absw is not None:
        estado = 'LEJOS'
        motivo = f'Lejos del gatillo ({absw:.2f}%).'
    else:
        estado = 'SIN FORMACIÓN'; motivo = 'Sin ventana suficiente.'
    return _base_setup(
        None, None, 'reversion', 'Reversión 12% · 4h', 'forward', 'LONG', '4h', '4h', '4h',
        trigger, v4[i]['ts'], precio, v4[i]['ts'] + 4 * 3600_000, False, estado,
        None, None, 'caida>=12pct_8x4h + close>low*1.002', 'reversion_v1', motivo, 'ok',
        _dh(v4[:end + 1]), ref=ref, ref_ts=v4[i - 8]['ts'], nivel_regla='max(close[i-8:i]) * 0.88',
    ), {'entry': None, 'stop': None, 'target': None, 'ref': ref, 'trigger': trigger}


def _dh(v):
    return data_hash(v) if v else None


# ------------------------------------------------------------------ BOS 4h+1h
def _import_test_bos():
    import test_bos as TB
    return TB


def bos_rupturas(v4, v1, side='long'):
    """Todas las rupturas BOS (detecta) con ts; usa test_bos.detectar (misma regla)."""
    if not v4 or len(v4) < 30:
        return []
    if not v1 or len(v1) < 300:
        return []
    try:
        TB = _import_test_bos()
        ops = TB.detectar(v4, v1, side)
    except Exception:
        return []
    out = []
    for o in ops:
        i4 = o.get('i4')
        if i4 is None or i4 >= len(v4):
            continue
        out.append({'ts': v4[i4]['ts'], 'entry': o['entry'], 'stop': o['stop'],
                   'target': o['target'], 'ref': o.get('ref'), 'i4': i4})
    return out


def evaluar_bos(v4, v1, snapshot_ts=SNAPSHOT_TS, at_ts=None, side='long'):
    """BOS actual (o en at_ts). Reutiliza test_bos.detectar (1h) o cae a 4h-only."""
    if not v4:
        return None, None
    if at_ts is not None:
        v4c = [x for x in v4 if x['ts'] <= at_ts]
        v1c = [x for x in (v1 or []) if x['ts'] <= at_ts]
    else:
        v4c = v4; v1c = v1 or []
    if len(v4c) < 30:
        return None, None
    rupt = bos_rupturas(v4c, v1c, side) if v1c and len(v1c) >= 300 else []
    if rupt:
        r = rupt[-1]  # la más reciente
        # ref = pivote: inferimos del stop/entry (risk) -> usamos stop como ancla; ref=entry+(entry-stop)/1.5? mejor guardar stop
        risk = abs(r['entry'] - r['stop'])
        ref = r['entry'] + (r['entry'] - r['stop']) / 1.5 if side == 'long' else r['entry'] - (r['stop'] - r['entry']) / 1.5
        return _base_setup(
            None, None, 'bos_long' if side == 'long' else 'bos_short',
            'BOS 4h+1h', 'forward', 'LONG' if side == 'long' else 'SHORT', '4h', '1h', '4h',
            r.get('ref') or r['stop'], r['ts'], r['entry'], r['ts'] + 4 * 3600_000, True, 'CONFIRMADO',
            r['ts'], r['entry'],
            'pivote_4h_no_roto + cierre_4h>piv*1.001 + cierre_1h>piv*1.001', 'bos_v1',
            f'Ruptura 4h confirmada por cierre 1h el {dt(r["ts"])}.', 'ok',
            _dh(v4c), ref=r.get('ref') or r['stop'], nivel_regla='test_bos.detectar (5L/5R, 1.001/0.999, 1.5R)',
        ), {'entry': r['entry'], 'stop': r['stop'], 'target': r['target'], 'ref': r.get('ref')}
    # sin ruptura (o sin 1h): cercanía al último pivote 4h
    _, lo = _swings(v4c, 5)
    hi, _ = _swings(v4c, 5)
    cand = hi if side == 'long' else lo
    if not cand:
        return None, None
    j, piv = cand[-1]
    precio = v4c[-1]['close']
    firm, absw = _dist(precio, piv)
    if v1c and len(v1c) >= 300:
        if absw is not None and absw <= 0.5:
            estado = 'CERCA · FALTA CONFIRMACIÓN'
        elif absw is not None and absw <= 3.0:
            estado = 'ESPERANDO RUPTURA'
        elif absw is not None:
            estado = 'LEJOS'
        else:
            estado = 'SIN FORMACIÓN'
        motivo = f'Esperando ruptura 4h sobre pivote {piv:.4f} ({absw:.2f}% away).'
    else:
        # sin 1h: solo 4h
        if absw is not None and absw <= 0.5:
            estado = 'CERCA · FALTA CONFIRMACIÓN'
        elif absw is not None and absw <= 3.0:
            estado = 'ESPERANDO RUPTURA'
        elif absw is not None:
            estado = 'LEJOS'
        else:
            estado = 'SIN FORMACIÓN'
        motivo = f'Sin 1h; 4h pivote {piv:.4f} ({absw:.2f}%).'
    return _base_setup(
        None, None, 'bos_long' if side == 'long' else 'bos_short',
        'BOS 4h+1h', 'forward', 'LONG' if side == 'long' else 'SHORT', '4h', '4h', '4h',
        piv, v4c[j]['ts'], precio, v4c[-1]['ts'] + 4 * 3600_000, False, estado,
        None, None, 'pivote_4h_no_roto + cierre_4h>piv*1.001', 'bos_v1', motivo, 'ok',
        _dh(v4c), ref=piv, ref_ts=v4c[j]['ts'], nivel_regla='ultimo pivote 4h no roto (5L/5R)',
    ), {'entry': None, 'stop': None, 'target': None, 'ref': piv}


def dt(ms):
    return datetime.datetime.utcfromtimestamp(ms / 1000).strftime('%Y-%m-%d %H:%M')


# ------------------------------------------------------------------ pullback
def evaluar_pullback(v4, cfg, snapshot_ts=SNAPSHOT_TS):
    if not v4 or len(v4) < 210:
        return None, None
    ef_n = cfg.get('ema_fast', 13); et_n = cfg.get('ema_trend', 200); sw = cfg.get('swing_n', 5)
    fibo = cfg.get('fibo_ext', 1.618); be = cfg.get('be_at', 1.0)
    c = [x['close'] for x in v4]; h = [x['high'] for x in v4]; l = [x['low'] for x in v4]
    ef = _ema(c, ef_n); et = _ema(c, et_n)
    if et[-1] is None or ef[-1] is None:
        return None, None
    i = len(v4) - 1
    precio = c[i]
    nivel = ef[i]
    firm, absw = _dist(precio, nivel)
    # tendencia
    if c[i] <= et[i] or ef[i] <= et[i]:
        estado = 'SIN FORMACIÓN · tendencia rota'
        motivo = 'close <= EMA200 o EMA13 <= EMA200 (tendencia rota).'
    elif l[i] > ef[i] * 1.003 or c[i] <= ef[i]:
        # tocó el nivel y rechazó / sin rechazo
        estado = 'PULLBACK SIN RECHAZO'
        motivo = 'Low > EMA13*1.003 o close <= EMA13 (sin retroceso/rechazo).'
    else:
        # confirmó pullback con rechazo
        _, bajos = _swings(v4, sw)
        _, altos = _swings(v4, sw)
        cand = [p for (j, p) in bajos if j < i]
        ch = [p for (j, p) in altos if j < i]
        if not cand:
            estado = 'ESPERANDO PULLBACK'; motivo = 'Sin swing low previo.'
        else:
            stop = cand[-1]; entry = c[i]
            rng = (ch[-1] - stop) if ch else (entry - stop)
            if rng <= 0:
                estado = 'PULLBACK SIN RECHAZO'; motivo = 'Rango inválido.'
            else:
                target = stop + rng * fibo
                return _base_setup(
                    None, None, 'pullback', 'Pullback 4h', 'forward', 'LONG', '4h', '4h', '4h',
                    nivel, v4[i]['ts'], entry, v4[i]['ts'] + 4 * 3600_000, True, 'CONFIRMADO',
                    v4[i]['ts'], entry, 'close>EMA200 + EMA13>EMA200 + low<=EMA13*1.003 + close>EMA13',
                    'pullback_v1', 'Pullback con rechazo sobre EMA13 confirmado.', 'ok',
                    _dh(v4), ref=nivel, ref_ts=v4[i]['ts'],
                    nivel_regla='EMA13 sobre EMA200 + low<=EMA13*1.003 + close>EMA13',
                ), {'entry': entry, 'stop': stop, 'target': target, 'ref': nivel}
    return _base_setup(
        None, None, 'pullback', 'Pullback 4h', 'forward', 'LONG', '4h', '4h', '4h',
        nivel, v4[i]['ts'], precio, v4[i]['ts'] + 4 * 3600_000, False, estado,
        None, None, 'EMA13/EMA200 + low/close', 'pullback_v1', motivo, 'ok',
        _dh(v4), ref=nivel, ref_ts=v4[i]['ts'], nivel_regla='EMA13/EMA200',
    ), {'entry': None, 'stop': None, 'target': None, 'ref': nivel}


# ------------------------------------------------------------------ scale-in (replay)
def evaluar_scalein(v1, v4, snapshot_ts=SNAPSHOT_TS):
    if not v1 or not v4:
        return None, None
    try:
        import scalein_fibo as SF
        ops = SF.detectar_validados(v1, v4)
    except Exception:
        return None, None
    if not ops:
        return None, None
    o = ops[-1]  # el más reciente
    # nivel: el mínimo/fibos de las últimas 24 velas 1h
    lows = [x['low'] for x in v1[-24:]]
    nivel = min(lows) if lows else None
    precio = v1[-1]['close']
    firm, absw = _dist(precio, nivel) if nivel else (None, None)
    return _base_setup(
        None, None, 'scalein', 'Scale-in Fibonacci 1h+4h', 'replay', 'LONG', '1h+4h', '1h', '4h',
        nivel, v1[-1]['ts'], precio, v1[-1]['ts'] + 3600_000, False, 'REPLAY',
        None, None, 'scalein_fibo.detectar_validados', 'scalein_v1',
        'Scale-in es replay; no entra al forward ni a las métricas.', 'ok',
        _dh(v4),
    ), {'entry': None, 'stop': None, 'target': None, 'ref': nivel}


# ------------------------------------------------------------------ orquestador
def _estrategias_par(par):
    """{par: [estrategias,...]} desde cartera_mixta + futuros + acciones."""
    out = {}
    def add(par, est):
        out.setdefault(par, [])
        if est not in out[par]:
            out[par].append(est)
    if CARTERA_MIXTA.exists():
        d = json.loads(CARTERA_MIXTA.read_text())
        for e in d.get('estrategias', []):
            clave = e.get('clave')
            for p in e.get('pares', []):
                base = p[:-4] if p.endswith('USDT') and p not in ('USDBRL',) else p
                add(base, clave)
    for f in (_load_json(FUTUROS) or []):
        add(f.get('par'), f.get('est'))
    for f in (_load_json(ACCIONES) or []):
        add(f.get('par'), f.get('est'))
    return out


def _load_json(p):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return None


def evaluar_par(par, estrategias, snapshot_ts=SNAPSHOT_TS):
    """Devuelve (setups_actuales, precio, precio_ts, freshness, is_crypto)."""
    v4 = cerradas(load_raw(par, '4h'), '4h', snapshot_ts)
    v1 = cerradas(load_raw(par, '1h'), '1h', snapshot_ts)
    raw4 = load_raw(par, '4h')
    is_crypto = _is_cripto(par)
    if not v4:
        return [], None, None, 'missing', is_crypto
    precio = v4[-1]['close']
    precio_ts = v4[-1]['ts'] + 4 * 3600_000
    fres = freshness(v4, '4h', snapshot_ts, is_crypto)
    dhash4 = data_hash(v4)
    setups = []
    for est in estrategias:
        if est == 'reversion':
            cfg = {'caida': 0.12, 'rebote': 0.45}
            s, _ = evaluar_reversion(v4, cfg, snapshot_ts)
        elif est == 'pullback':
            cfg = {'ema_fast': 13, 'ema_trend': 200, 'swing_n': 5, 'fibo_ext': 1.618, 'be_at': 1.0}
            s, _ = evaluar_pullback(v4, cfg, snapshot_ts)
        elif est == 'bos':
            s, _ = evaluar_bos(v4, v1, snapshot_ts, side='long')
        elif est == 'scalein':
            s, _ = evaluar_scalein(v1, v4, snapshot_ts)
        else:
            s = None
        if s is not None:
            s['par'] = par; s['display'] = par
            s['data_hash'] = dhash4 if est != 'scalein' else (data_hash(v4) if v4 else None)
            setups.append(s)
    return setups, precio, precio_ts, fres, is_crypto


def build_setups(snapshot_ts=SNAPSHOT_TS):
    """{par: {'setups':[...], 'precio':..., 'precio_ts':..., 'freshness':..., 'is_crypto':...}}"""
    m = {}
    def add(par, e):
        m.setdefault(par, [])
        if e not in m[par]:
            m[par].append(e)
    if CARTERA_MIXTA.exists():
        d = json.loads(CARTERA_MIXTA.read_text())
        for e in d.get('estrategias', []):
            for p in e.get('pares', []):
                base = p[:-4] if p.endswith('USDT') and p not in ('USDBRL',) else p
                add(base, e.get('clave'))
    for f in (_load_json(FUTUROS) or []):
        add(f.get('par'), f.get('est'))
    for f in (_load_json(ACCIONES) or []):
        add(f.get('par'), f.get('est'))
    out = {}
    for par, ests in m.items():
        setups, precio, precio_ts, fres, is_c = evaluar_par(par, ests, snapshot_ts)
        out[par] = {'setups': setups, 'precio': precio, 'precio_ts': precio_ts,
                   'freshness': fres, 'is_crypto': is_c, 'estrategias': ests}
    return out


if __name__ == '__main__':
    import sys
    snap = int(sys.argv[1]) if len(sys.argv) > 1 else SNAPSHOT_TS
    r = build_setups(snap)
    print(f"par con setups: {len(r)}")
    for par, v in list(r.items())[:6]:
        print(par, [(s['estrategia'], s['estado'], s['nivel'], s['confirmado']) for s in v['setups']])
