#!/usr/bin/env python3
"""Dashboard v6 — tablero limpio.

Dos bloques separados:
    1 · MERCADO QUANTFURY  : precios reales de las 33 criptos operables.
    2 · ANÁLISIS CRECETRADER: lo que dijo el canal hoy (simple).

Sin paneles de estrategia: no hay backtest, ni ticket, ni paper, ni alertas.

Uso:
    python3 daily_pilot/scripts/generar_dashboard_v6.py
    open daily_pilot/dashboard/index.html
    # o via servidor local:
    python3 -m http.server 8765 --directory daily_pilot/dashboard

PAPER_ONLY: muestra, no ejecuta.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
PILOT = BASE / 'daily_pilot'
sys.path.insert(0, str(PILOT / 'core'))
sys.path.insert(0, str(PILOT / 'scripts'))

PARES_QUANTFURY = [
    'ARBUSDT', 'AVAXUSDT', 'BTCUSDT', 'DOGEUSDT', 'DOTUSDT', 'ETCUSDT', 'FILUSDT', 'HBARUSDT', 'INJUSDT', 'LINKUSDT', 'NEARUSDT', 'THETAUSDT', 'XRPUSDT', 'USDBRL', 'BOVA11', 'COPX', 'DIA', 'ECH', 'EWY', 'GDX', 'GLD', 'SLV',
]
STATUS_ESPERADO = {'SUSDT': 'TRADING', 'TONUSDT': 'BREAK'}


def esc(s):
    import html
    return html.escape(str(s or ''))


def cargar(p, default=None):
    q = Path(p)
    if not q.exists():
        return default
    try:
        return json.loads(q.read_text())
    except Exception:
        return default


def fmt_precio(x) -> str:
    if x is None:
        return '—'
    if x >= 1000:
        return f'{x:,.0f}'
    if x >= 100:
        return f'{x:,.2f}'
    if x >= 1:
        return f'{x:.3f}'
    return f'{x:.5f}'


# ------------------------------------------------------------------ datos
def mercado() -> list:
    """Precio real + cambio 24h de cada par de Quantfury.

    Cripto: Binance via velas(). Divisas/ETF: ultimo close de las velas
    Yahoo ya descargadas ( paso 1h )
    """
    from velas import velas
    OUT = PILOT / 'datos' / 'velas'
    DIV = {'USDBRL','EURUSD','GBPUSD','AUDUSD','NZDUSD','USDCAD','USDCHF',
           'USDCNY','USDHKD','USDJPY','USDMXN','USDNOK'}
    ETF = {'BOVA11','COPX','DIA','ECH','EWY','GDX','GLD','SLV'}
    out = []
    for par in PARES_QUANTFURY:
        disp = par.replace('USDT', '')
        if disp in DIV | ETF:
            p = OUT / f'{disp}_1h.json'
            if p.exists():
                v = json.loads(p.read_text())['velas']
                if len(v) >= 25:
                    ult, ant = v[-1], v[-25]
                    out.append({'par': disp, 'precio': float(ult['close']),
                                'cambio': round((ult['close']-ant['close'])/ant['close']*100,2)
                                if ant['close'] else 0.0,
                                'fuente': 'yahoo', 'status': ''})
                    continue
            out.append({'par':disp,'precio':None,'cambio':None,
                        'fuente':'sin velas locales','status':''})
            continue
        r = velas(par, '1d', limite=3)
        if 'error' in r or len(r['velas']) < 2:
            out.append({'par': disp, 'precio': None,
                        'cambio': None, 'fuente': r.get('error', 'sin datos'),
                        'status': STATUS_ESPERADO.get(par, '')})
            continue
        v, prev = r['velas'][-1], r['velas'][-2]
        out.append({
            'par': disp,
            'precio': float(v['close']),
            'cambio': round((v['close'] - prev['close']) / prev['close'] * 100, 2)
            if prev['close'] else 0.0,
            'fuente': r['fuente'],
            'status': STATUS_ESPERADO.get(par, ''),
        })
    return out


def lectura_agente(info: dict, niveles: list) -> dict:
    """Reparto alcista/bajista a partir de lo dicho por el canal.

    Es una lectura del texto, NO una prediccion. La suma es 100.
    """
    if not info or not niveles:
        return {'alcista': None, 'bajista': None, 'lateral': None, 'evidencia': []}
    ref = float(niveles[0].get('precio') or 0)
    arriba = sum(1 for n in niveles if ref and float(n.get('precio') or 0) > ref)
    abajo = sum(1 for n in niveles if ref and float(n.get('precio') or 0) < ref)
    tot = max(1, arriba + abajo)
    # si hay muchos niveles arriba, sesgo alcista; muchos abajo, bajista
    pct_ar = round(arriba / tot * 100)
    pct_ab = round(abajo / tot * 100)
    lateral = max(0, 100 - abs(pct_ar - pct_ab))
    alcista = pct_ar
    bajista = pct_ab
    return {'alcista': pct_ar, 'bajista': round(100 - pct_ar, 2), 'lateral': None,
            'evidencia': ['Basado en los niveles dichos en el video']}


# ------------------------------------------------------------------ HTML
def _e(x) -> str:
    """Alias de esc usado por el panel de señales unificado."""
    return esc(x)


from panel_operativo import CSS as CSS_OPERATIVO, html as html_operativo
from panel_pro import CSS as CSS_PRO, html as html_pro
from tracker_paper import actualizar as actualizar_tracker
from tracker_bos import actualizar as actualizar_bos
from tracker_scalein import actualizar as actualizar_scalein

CSS = CSS_OPERATIVO + CSS_PRO + '''
:root{--bg:#080c12;--bg2:#0d1420;--card:#131b28;--card2:#182233;--bd:#232f42;--fg:#eaf1f9;
--muted:#7f8ea3;--acc:#5aa2ff;--ok:#3ecf7a;--bad:#ff6b63;--warn:#e0aa4c}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);
font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,"Inter",sans-serif;font-size:14px;
 font-variant-numeric:tabular-nums;
-webkit-font-smoothing:antialiased}
.wrap{max-width:1240px;margin:0 auto;padding:26px 22px 48px}

header{display:flex;align-items:center;gap:14px;margin-bottom:6px}
.dot{width:42px;height:42px;border-radius:12px;
background:#f7931a;
box-shadow:0 6px 20px rgba(247,147,26,.35);
display:flex;align-items:center;justify-content:center;font-weight:800;color:#fff;font-size:20px}
h1{font-size:23px;margin:0;font-weight:700;letter-spacing:-.3px}
.sub{color:var(--muted);font-size:13px;margin-top:4px}
.pill{margin-left:auto;display:flex;align-items:center;gap:7px;color:var(--ok);
border:1px solid rgba(62,207,122,.45);background:rgba(62,207,122,.10);
border-radius:20px;padding:7px 15px;font-size:12px;font-weight:700;letter-spacing:.5px}
.pill .p{width:7px;height:7px;border-radius:50%;background:var(--ok);
box-shadow:0 0 0 3px rgba(62,207,122,.22)}

.hoy{display:flex;gap:14px;align-items:center;background:var(--card);
border:1px solid var(--bd);border-radius:14px;padding:13px 18px;margin:18px 0 24px;
font-size:13px;flex-wrap:wrap}
.lbl{color:var(--muted);font-weight:600;text-transform:uppercase;font-size:11px;letter-spacing:.8px}
.badge{background:rgba(62,207,122,.14);border:1px solid rgba(62,207,122,.45);color:var(--ok);
border-radius:9px;padding:6px 12px;font-weight:700;font-size:12px}
.badge.no{background:rgba(255,107,99,.12);border-color:rgba(255,107,99,.45);color:var(--bad)}
.sep{color:var(--bd)}

section{margin-bottom:30px}
.shead{display:flex;align-items:baseline;gap:12px;margin-bottom:14px;padding-bottom:10px;
border-bottom:1px solid var(--bd)}
h2{font-size:12px;text-transform:uppercase;letter-spacing:1.2px;color:var(--acc);
margin:0;font-weight:700;white-space:nowrap}
.shead .n{color:var(--muted);font-size:12px;font-variant-numeric:tabular-nums}
.shead .hint{margin-left:auto;color:var(--muted);font-size:11px}

.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(152px,1fr));gap:10px}
.mcard{background:var(--card);
border:1px solid var(--bd);border-radius:11px;padding:13px 14px;
transition:border-color .15s,transform .15s}
.mcard:hover{border-color:var(--acc);transform:translateY(-1px)}
.mcard-link{display:block;text-decoration:none;color:inherit}
.mcard .par{font-weight:700;font-size:14px;letter-spacing:.2px}
.mcard .precio{font-size:19px;font-weight:700;margin:6px 0 3px;
font-variant-numeric:tabular-nums;letter-spacing:-.2px}
.mcard .chg{font-size:13px;font-weight:600;font-variant-numeric:tabular-nums}
.up{color:var(--ok)} .down{color:var(--bad)} .flat{color:var(--muted)}
.brk{color:var(--bad);font-size:10px;font-weight:700;letter-spacing:.4px}

.leer{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
.lcard{border-radius:13px;padding:17px 18px;border:1px solid;position:relative;overflow:hidden}
.lcard::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px}
.lcard.a{background:rgba(62,207,122,.08);border-color:rgba(62,207,122,.35)} .lcard.a::before{background:var(--ok)}
.lcard.b{background:rgba(255,107,99,.08);border-color:rgba(255,107,99,.35)} .lcard.b::before{background:var(--bad)}
.lcard.c{background:rgba(224,170,76,.08);border-color:rgba(224,170,76,.35)} .lcard.c::before{background:var(--warn)}
.lcard .t{font-size:14px;font-weight:700;display:flex;justify-content:space-between;
align-items:center}
.lcard .p{font-size:31px;font-weight:800;font-variant-numeric:tabular-nums;letter-spacing:-.5px}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:13px}
.chip{background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.07);
border-radius:20px;padding:5px 12px;font-size:12px;color:var(--muted)}
.nivel{background:var(--card);border:1px solid var(--bd);
border-radius:11px;padding:13px 15px;display:flex;justify-content:space-between;
align-items:center;gap:14px}
.nivel b{font-variant-numeric:tabular-nums;font-size:15px;font-weight:700}
.nivel .men{color:var(--muted);font-size:12px}
.nivel .cita{color:var(--muted);font-size:11px;max-width:380px;
overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
footer{color:var(--muted);font-size:12px;margin-top:30px;line-height:1.7;
border-top:1px solid var(--bd);padding-top:16px}
.warn{color:var(--warn);font-weight:600}
.kpi{display:flex;gap:26px;margin-top:10px;flex-wrap:wrap}
.kpi div{font-size:12px;color:var(--muted)}
.kpi b{display:block;font-size:17px;color:var(--fg);font-variant-numeric:tabular-nums;
margin-top:3px}
.graf{width:100%;height:150px;background:rgba(255,255,255,.02);border:1px solid var(--bd);border-radius:10px}
.sin-datos{color:var(--muted);font-size:12px;padding:14px}
.pdetail{display:none}
.dom-a{border-left:3px solid rgba(62,207,122,.55)}
.grupo{margin-bottom:18px}
.grupo .gtit{font-size:10px;text-transform:uppercase;letter-spacing:1.2px;color:var(--ok);
  margin-bottom:9px;padding-bottom:6px;border-bottom:1px solid var(--bd)}
.grupo:last-child .gtit{color:var(--warn)}
.sem{display:flex;align-items:center;gap:5px;font-size:9px;margin-top:6px;letter-spacing:.2px}
.sem i{width:7px;height:7px;border-radius:50%;display:inline-block;flex:none}
.sem.verde{color:var(--ok)} .sem.verde i{background:var(--ok);box-shadow:0 0 7px var(--ok)}
.sem.amarillo{color:var(--warn)} .sem.amarillo i{background:var(--warn)}
.sem.rojo{color:var(--muted)} .sem.rojo i{background:var(--bad)}
.mcard.link{text-decoration:none}
.dom-b{border-left:3px solid rgba(224,170,74,.55)}
.dom-c{border-left:3px solid rgba(224,170,74,.55)}
@media (max-width:1024px){
 body{padding:18px 16px 40px}
 .grid{grid-template-columns:repeat(auto-fill,minmax(140px,1fr))}
 .leer{grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
}
@media (max-width:640px){
 body{padding:14px 12px 32px}
 .grid{grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}
 h1{font-size:19px}
 .kpi{gap:14px}
}
#modal-overlay{display:none;position:fixed;inset:0;z-index:60;background:rgba(3,6,10,.72);align-items:center;justify-content:center;padding:18px}
#modal-overlay.open{display:flex}
#modal-overlay .modal{background:var(--bg2);border:1px solid var(--bd);border-radius:16px;max-width:780px;width:100%;max-height:84vh;overflow-y:auto;padding:24px;position:relative;box-shadow:0 24px 70px rgba(0,0,0,.55)}
#modal-overlay .modal h2{font-size:15px;text-transform:uppercase;letter-spacing:1.2px;color:var(--acc);margin:0 0 4px}
#modal-overlay .modal h3{font-size:11px;text-transform:uppercase;letter-spacing:1px;color:var(--acc);margin:18px 0 8px}
#modal-overlay .modal .meta{color:var(--muted);font-size:12px;line-height:1.7}
#modal-overlay .modal .kpi{display:flex;gap:26px;margin-top:10px;flex-wrap:wrap}
#modal-overlay .modal .kpi div{font-size:12px;color:var(--muted)}
#modal-overlay .modal .kpi b{display:block;font-size:17px;color:var(--fg);font-variant-numeric:tabular-nums;margin-top:3px}
#modal-overlay .modal .nivel{background:var(--card);border:1px solid var(--bd);border-radius:11px;padding:13px 15px;display:flex;justify-content:space-between;align-items:center;gap:14px;margin-bottom:8px}
#modal-overlay .modal .graf{width:100%;height:150px;background:rgba(255,255,255,.02);border:1px solid var(--bd);border-radius:10px}
#modal-overlay .modal .sin-datos{color:var(--muted);font-size:12px;padding:14px}
#modal-overlay .modal .res{border-radius:14px;padding:18px 20px;border:1px solid var(--bd);background:var(--card);margin-bottom:0}
#modal-x{position:absolute;top:12px;right:14px;background:none;border:1px solid var(--bd);color:var(--muted);width:30px;height:30px;border-radius:8px;cursor:pointer;font-size:16px;line-height:1}
#modal-x:hover{color:var(--fg);border-color:var(--acc)}
.sg-c{border-radius:14px;padding:18px 20px;border:1px solid var(--bd);
 background:var(--card);margin-bottom:26px}
.sg-c .mt{font-size:11px;text-transform:uppercase;letter-spacing:1px;color:var(--acc);margin-bottom:12px}
.sg-c .op{border:1px solid var(--bd);border-radius:9px;padding:10px 12px;margin-bottom:7px;
 background:rgba(255,255,255,.02);font-size:12px}
.sg-c .op .h{display:flex;justify-content:space-between;gap:8px;font-weight:700;margin-bottom:5px}
.sg-c .op .d{color:var(--muted);font-variant-numeric:tabular-nums;line-height:1.55}
.sg-c .vacio{color:var(--muted);font-size:12px;padding:10px 0}
.sg-c .kpi{display:flex;gap:18px;flex-wrap:wrap;margin-top:10px}
.sg-c .kpi div{font-size:12px;color:var(--muted)}
.sg-c .kpi b{display:block;font-size:16px;color:var(--fg);font-variant-numeric:tabular-nums;margin-top:2px}

/* señales forward clicables -> modal */
.op-link{display:block;text-decoration:none;color:inherit;border-radius:9px}
.op-link .op{transition:border-color .15s,background .15s}
.op-link:hover .op{border-color:var(--acc);background:rgba(90,162,255,.06)}
.op-link:hover .sig-hint{color:var(--acc)}
.sig-hint{display:block;margin-top:6px;font-size:11px;color:var(--acc);font-weight:700;letter-spacing:.3px}
.opdet table{width:100%;border-collapse:collapse;margin-top:8px;font-size:13px}
.opdet th{text-align:left;color:var(--muted);font-weight:600;padding:5px 10px 5px 0;vertical-align:top;width:38%}
.opdet td{font-variant-numeric:tabular-nums;padding:5px 0}
.opdet .mt{color:var(--acc);font-size:12px;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px}
'''


def mcard(x, sem=None) -> str:
    par = esc(x['par'])
    st = ' <span class="brk">BREAK</span>' if x.get('status') == 'BREAK' else ''
    sem_html = ''
    if sem:
        color = sem.get('color', 'rojo')
        txt = sem.get('estado', '')
        dist = sem.get('dist')
        dTxt = f'{dist:.2f}%' if dist is not None else '—'
        sem_html = (f'<div class="sem {color}"><i></i>{esc(txt)} · {dTxt}</div>')
    if x['precio'] is None:
        return (f'<a class="mcard-link" href="#par-{par}" onclick="abrirModal(this)"><div class="mcard"><div class="par">{par}{st}</div>'
                f'<div class="precio flat">—</div><div class="chg flat">sin datos</div>{sem_html}</div></a>')
    cls = 'up' if x['cambio'] >= 0 else 'down'
    flecha = '▲' if x['cambio'] > 0.05 else ('▼' if x['cambio'] < -0.05 else '·')
    return (f'<a class="mcard-link" href="#par-{par}" onclick="abrirModal(this)"><div class="mcard"><div class="par">{par}{st}</div>'
            f'<div class="precio">{fmt_precio(x["precio"])}</div>'
            f'<div class="chg {cls}">{flecha} {x["cambio"]:+.2f}%</div>{sem_html}</div></a>')


def lcard(clase, titulo, pct, color_var) -> str:
    if pct is None:
        return f'<div class="lcard {clase}"><div class="t"><span>{titulo}</span></div><div class="p" style="color:var(--muted)">—</div></div>'
    return (f'<div class="lcard {clase}"><div class="t"><span>{titulo}</span>'
            f'<span class="p" style="color:{color_var}">{pct}%</span></div></div>')


def _es_num(x, dec=2, signo=False) -> str:
    """Numero con coma decimal; negativo con signo menos tipografico."""
    try:
        v = float(x)
    except Exception:
        return '—'
    s = f'{v:.{dec}f}'.replace('.', ',')
    if v < 0:
        return '−' + s.lstrip('-')
    if signo and v > 0:
        return '+' + s
    return s


def _pdetalles(mer: list, niveles: list, est: dict) -> str:
    """Vista por par: datos reales del mercado + estrategia validada cuando existe."""
    m = {x['par']: x for x in mer}
    pares_est = {p.get('par'): p for p in (est or {}).get('pares') or []}
    estrategias = {e.get('clave'): e for e in (est or {}).get('estrategias') or []}
    cartera = (est or {}).get('cartera') or {}
    capital = _es_num(cartera.get('capital'), 0)
    riesgo_pct = _es_num(cartera.get('riesgo_por_operacion_pct'), 2)
    riesgo_usd = _es_num(cartera.get('riesgo_usd'), 2)
    pie = (f'capital ${capital} · riesgo {riesgo_pct}% = ${riesgo_usd} · '
           '20x · PAPER ONLY')
    bloques = []
    for par in PARES_QUANTFURY:
        disp = par.replace('USDT', '')
        x = m.get(disp) or {}
        precio_s = fmt_precio(x.get('precio')) if x.get('precio') is not None else '—'
        chg_s = f'{x["cambio"]:+.2f}%' if x.get('cambio') is not None else '—'
        niv = '<div class="meta">sin niveles configurados</div>'
        if par == 'BTCUSDT' and niveles:
            top = sorted(niveles, key=lambda z: -(z.get('menciones') or 0))[:8]
            niv = ''.join(
                f'<div class="niv"><b>{fmt_precio(float(n.get("precio")))}</b>'
                f'<span class="men">x{n.get("menciones")} menciones</span></div>' for n in top)
        e = pares_est.get(par)
        if e:
            label = {'VALIDADA': 'VALIDADA', 'CON RESERVA': 'CON RESERVA',
                     'VALIDADA CON RESERVA': 'CON RESERVA', 'DÉBIL': 'DÉBIL',
                     'DEBIL': 'DÉBIL'}.get(e.get('estado'), e.get('estado') or '—')
            ed = estrategias.get(e.get('estrategia')) or {}
            nombre_est = ed.get('nombre') or e.get('estrategia') or '—'
            regla = ed.get('regla') or '—'
            if e.get('null_p') is not None:
                null_txt = (f'Null p {_es_num(e.get("null_p"), 3)} · '
                            f'seeds {e.get("seeds") or "—"}')
            else:
                null_txt = f'Null seeds {e.get("null_seeds") or "—"}'
            if e.get('wf_train') is not None:
                wf_txt = (f'WF train → test {_es_num(e.get("wf_train"), 3, True)} → '
                          f'{_es_num(e.get("wf_test"), 3, True)}')
            else:
                wf_txt = f'WF test {_es_num(e.get("wf_test"), 3, True)}'
            nota = (f'<div class="meta">{esc(e.get("nota"))}</div>'
                    if e.get('nota') else '')
            ar = (f'<div class="kpi">'
                  f'<div><span>Estado</span><b>{esc(label)}</b></div>'
                  f'<div><span>Señales/mes</span><b>{_es_num(e.get("por_mes"), 1)}</b></div>'
                  f'<div><span>E(R)</span><b>{_es_num(e.get("E_R"), 3, True)}R</b></div>'
                  f'<div><span>Acierto</span><b>{_es_num(e.get("acierto_pct"), 1)}%</b></div>'
                  f'<div><span>DD</span><b>{_es_num(e.get("dd_R"), 1)}R</b></div>'
                  f'<div><span>PF</span><b>{_es_num(e.get("pf"), 2)}</b></div>'
                  f'</div>'
                  f'<div class="meta">estrategia: {esc(nombre_est)}</div>'
                  f'<div class="meta">regla: {esc(regla)}</div>'
                  f'<div class="meta">{esc(null_txt)}</div>'
                  f'<div class="meta">{esc(wf_txt)}</div>'
                  f'{nota}')
        else:
            ar = '<div class="meta">sin estrategia validada</div>'
        bloques.append(
            f'<section class="pdetail" id="par-{esc(disp)}">'
            f'<div class="res">'
            f'<div class="shead"><h2>{esc(par)}</h2><span class="n">{esc(disp)}</span>'
            f'<span class="hint">detalle operativo</span></div>'
            f'<div class="kpi">'
            f'<div><span>Activo</span><b>{esc(disp)}</b></div>'
            f'<div><span>Precio</span><b>{esc(precio_s)}</b></div>'
            f'<div><span>Cambio 24h</span><b>{esc(chg_s)}</b></div>'
            f'<div><span>Estado</span><b>{esc(x.get("status") or "—")}</b></div>'
            f'</div>'
            f'<h3>Niveles</h3>{niv}'
            f'<h3>Estrategia validada</h3>{ar}'
            f'<div class="meta">{esc(pie)}</div>'
            f'</div></section>')
    return ''.join(bloques)


def _distancia_futuro(par: str, est: str):
    """Distancia del precio al nivel de activacion, sobre velas 4h del futuro."""
    import estrategias_validadas as EV
    raw = cargar(PILOT / 'datos' / 'velas' / f'{par}_4h.json') or {}
    v = raw.get('velas', []) if isinstance(raw, dict) else raw
    if not v:
        return None
    c = [x['close'] for x in v]
    precio = c[-1]
    if est == 'bos':
        piv = [v4['high'] for i, v4 in enumerate(v[5:-5], 5)
               if all(v[i]['high'] > v[j]['high'] for j in range(i-5, i))
               and all(v[i]['high'] >= v[j]['high'] for j in range(i+1, i+6))]
        nivel = max(piv[-3:]) if piv else None
    elif est == 'pullback':
        ef = EV.ema(c, 13); et = EV.ema(c, 200)
        nivel = ef[-1] if et[-1] and c[-1] > et[-1] else None
    elif est == 'reversion':
        ref = max(c[-30:]); nivel = ref * (1 - 0.12)
    else:
        return None
    if not nivel or nivel <= 0:
        return None
    return abs(precio - nivel) / precio * 100, precio, nivel


def _plan_futuro(par: str, est: str):
    """Plan REAL del backtest: ultima señal del detector con entry/stop/target."""
    import backtest_etfs3 as T
    v = T.cargar_velas(par, '4h')
    if not v:
        return None
    sig = T.get_signals(est, v)
    if not sig:
        return None
    s = sig[-1]
    entry, stop, target = s['entry'], s['stop'], s['target']
    if not (entry > stop > 0):
        return None
    dist = abs(v[-1]['close'] - entry) / v[-1]['close'] * 100
    return {'entry': entry, 'stop': stop, 'target': target,
            'dist': dist, 'R': (target - entry) / (entry - stop),
            'precio': v[-1]['close']}


def _color_futuro(pct):
    if pct is None:
        return 'rojo', 'sin formación'
    if pct <= 0.5:
        return 'verde', 'falta confirmación 4h'
    if pct <= 3.0:
        return 'amarillo', 'esperando ruptura'
    return 'rojo', 'lejos del nivel'


def _cartera_cards(titulo: str, archivo: str) -> str:
    """Grupo generico de cartera: cards + semaforo + modal con plan real.
    Orden: primeras las señales cercanas a operar (verde/amarillo),
    al final las más lejanas o sin formación (rojo)."""
    cartera = cargar(PILOT / 'datos' / archivo) or []
    if not cartera:
        return (f'<div class="grupo"><div class="gtit">{titulo} · 0</div>'
                '<div class="grid"><div class=nota>sin pares en cartera</div></div></div>')
    items = []
    for f in cartera:
        par = f.get('par', '')
        est = f.get('est', '')
        plan = _plan_futuro(par, est)
        pct = plan['dist'] if plan else None
        seeds = f.get('seeds', 0)
        # Semáforo: verde = cerca y robusto, amarillo = cerca pero débil o esperando,
        # rojo = lejos del nivel (sin formación).
        if pct is None:
            color, txt = 'rojo', 'sin formación'
        elif pct <= 0.5:
            color, txt = 'verde', 'cerca' if seeds >= 15 else 'cerca PERO débil'
        elif pct <= 3.0:
            color, txt = 'amarillo', 'esperando rupture'
        else:
            color, txt = 'rojo', 'lejos del nivel'
        p = PILOT / 'datos' / 'velas' / f'{par}_4h.json'
        precio = cambio = None
        if p.exists():
            v = cargar(p).get('velas') or []
            if len(v) >= 2:
                precio = float(v[-1]['close'])
                if len(v) >= 26 and v[-26]['close']:
                    cambio = round((precio - float(v[-26]['close'])) / float(v[-26]['close']) * 100, 2)
        pr = fmt_precio(precio) if precio else '—'
        ch = f'{cambio:+.2f}%' if cambio is not None else '—'
        cls = 'up' if (cambio or 0) > 0 else ('down' if (cambio or 0) < 0 else '')
        dTxt = f'{pct:.2f}%' if pct is not None else '—'
        nivel = fmt_precio(plan['entry']) if plan else '—'
        riesgo = 0.17
        stop_s = target_s = und_s = margen_s = R_s = '—'
        if plan:
            entrada, stop, target = plan['entry'], plan['stop'], plan['target']
            stop_s, target_s = fmt_precio(stop), fmt_precio(target)
            R_s = f'{plan["R"]:.2f}R'
            und = riesgo / (entrada - stop)
            und_s = f'{und:.4f}'
            margen_s = f'${und * entrada / 20:.2f}'
        card = (f'<a class="mcard-link" href="#par-{esc(par)}" onclick="abrirModal(this)">'
                f'<div class="mcard"><div class="par">{esc(par)}</div>'
                f'<div class="precio">{pr}</div><div class="chg {cls}">{ch}</div>'
                f'<div class="sem {color}"><i></i>{esc(txt)} · {dTxt}</div></div></a>')
        det = (f'<section class="pdetail" id="par-{esc(par)}"><div class="res">'
               f'<div class="shead"><h2>{esc(par)}</h2><span class="n">FUTURO · {esc(est)}</span>'
               f'<span class="hint">detalle operativo</span></div>'
               f'<div class="kpi">'
               f'<div><span>Precio</span><b>{pr}</b></div>'
               f'<div><span>Entrada (nivel)</span><b>{nivel}</b></div>'
               f'<div><span>Stop</span><b>{stop_s}</b></div>'
               f'<div><span>Target</span><b>{target_s}</b></div>'
               f'<div><span>Distancia</span><b>{dTxt}</b></div>'
               f'<div><span>R objetivo</span><b>{R_s}</b></div>'
               f'<div><span>Unidades</span><b>{und_s}</b></div>'
               f'<div><span>Margen 20x</span><b>{margen_s}</b></div>'
               f'<div><span>Capital</span><b>${f.get("capital", 0):.1f}</b></div>'
               f'</div>'
               f'<div class="meta">profit +{f.get("profit", 0):.2f}% · DD {f.get("dd", 0):.2f}% · '
               f'seeds {f.get("seeds", "—")}/20 · riesgo $0.17 · PAPER ONLY</div>'
               f'</div></section>')
        items.append((color, pct, card, det))
    # Orden: verde (cerca) primero, luego amarillo, luego rojo.
    # Dentro de cada grupo, por distancia ascendente (cerca primero).
    items.sort(key=lambda x: (x[0], x[1] if x[1] is not None else 999))
    cards_html = ''.join(x[2] for x in items)
    detalles_html = ''.join(x[3] for x in items)
    return (f'<div class="grupo"><div class="gtit">{titulo} · {len(cartera)} pares</div>'
            f'<div class="grid">{cards_html}</div></div>' + detalles_html)


def _op_detalle(o: dict) -> str:
    """Detalle completo de una operación forward para el modal."""
    def g(k):
        v = o.get(k)
        return v if v not in (None, '', 0, 0.0) else '—'
    ok_vela, motivo = _entrada_en_vela(o)
    val = 'NO VÁLIDA' if (o.get('valida') is False or ok_vela is False) else (f'ok · {motivo}' if ok_vela else motivo)
    filas = [
        ('Par', o.get('par')), ('Estrategia', o.get('estrategia')),
        ('Tipo', o.get('tipo_operacion') or 'long'), ('Origen', o.get('origen')),
        ('Estado', o.get('estado')), ('Validación', val), ('Entrada', o.get('entrada')),
        ('Stop', o.get('stop') or o.get('stop_inicial')), ('Target', o.get('target')),
        ('R objetivo', o.get('R_objetivo')), ('Resultado R', o.get('resultado_R')),
        ('R actual', o.get('R_actual')), ('Stop actual', o.get('stop_actual')),
        ('Señal (fecha)', o.get('senal_fecha')), ('Cierre', o.get('cierre_fecha')),
        ('Unidades', o.get('unidades')), ('Capital ref', o.get('capital_referencia') or o.get('capital')),
        ('Riesgo USD', o.get('riesgo_usd')), ('Riesgo %', o.get('riesgo_pct')),
        ('Congelado', o.get('congelada')),
    ]
    rows = ''.join(f'<tr><th>{_e(str(l))}</th><td>{_e(str(v))}</td></tr>' for l, v in filas if v not in (None, '', '—'))
    return (f'<div class="opdet"><div class="mt">{_e(str((o.get("par") or "").replace("USDT", "")))} · '
            f'{_e(o.get("estrategia") or "")} · {_e(o.get("estado") or "")}</div>'
            f'<table>{rows}</table></div>')


def html_senales_unificado() -> str:
    """Panel de señales unificado — SOLO operaciones con origen == 'forward'.

    Las ACTIVAS van primero; cada tarjeta es clicabla y abre un modal con el
    detalle completo (reutiliza el modal #modal-overlay del cartera).
    """
    ops_fwd = []
    for nombre in ('tracker_scalein.json', 'tracker_bos.json', 'tracker_paper.json'):
        j = cargar(PILOT / 'datos' / nombre) or {}
        for o in (j.get('operaciones') or []):
            if o.get('origen') == 'forward':
                o = dict(o)
                o['_tracker'] = nombre
                ops_fwd.append(o)
    ops_fwd.sort(key=lambda o: int(o.get('senal_ts') or 0))
    # invalidas (no válidas / entrada fuera de vela) NO pueden caerse
    invalidas = [o for o in ops_fwd if o.get('valida') is False or _entrada_en_vela(o)[0] is False]
    resto = [o for o in ops_fwd if o not in invalidas]
    act = [o for o in ops_fwd if not str(o.get('estado') or '').startswith('CERRADA')]
    inv_cerradas = [o for o in invalidas if o not in act]
    cerradas_rec = [o for o in reversed(resto) if str(o.get('estado') or '').startswith('CERRADA')][:10]
    # ORDEN: activas primero, luego cerradas inválidas, luego las recientes cerradas
    _seen, hist = set(), []
    for o in act + inv_cerradas + cerradas_rec:
        if id(o) not in _seen:
            _seen.add(id(o)); hist.append(o)
    n_fwd = len(ops_fwd)
    n_act = len(act)
    if not hist:
        items = ('<div class="vacio">Sin señales forward nuevas hoy. '
                 'El panel se carga con cada nueva señal emitida por los trackers.</div>')
        modals = ''
    else:
        items, modals = '', ''
        for i, o in enumerate(hist):
            par = _e((o.get('par') or '').replace('USDT', ''))
            d = _e(o.get('senal_fecha') or '')
            ent = _e(o.get('entrada') or o.get('stop_inicial') or '—')
            sto = _e(o.get('stop') or o.get('stop_inicial') or '—')
            tgt = _e(o.get('target') or '—')
            ec = _e(o.get('estado') or 'ABIERTA')
            tag = 'ok' if not str(o.get('estado') or '').startswith('CERRADA') else 'muted'
            tipo = o.get('tipo_operacion') or 'long'
            tipo_tag = 'warn' if tipo == 'correccion' else tag
            tipo_lbl = 'CORRECCIÓN 1.5%' if tipo == 'correccion' else ('LONG' if tipo == 'long' else ('SHORT' if tipo == 'short' else tipo))
            ok_vela, motivo = _entrada_en_vela(o)
            if o.get('valida') is False or ok_vela is False:
                vela_tag, vela_txt = 'bad', 'NO VÁLIDA'
            elif ok_vela is True:
                vela_tag, vela_txt = 'ok', f'en vela {motivo}'
            else:
                vela_tag, vela_txt = 'warn', motivo
            items += (
                f'<a class="mcard-link op-link" href="#op-{i}">'
                f'<div class="op"><div class="h"><span>{par} · {_e(o.get("estrategia") or "")}</span>'
                f'<span class="{tipo_tag}">{tipo_lbl}</span>'
                f'<span class="{tag}">{ec}</span>'
                f'<span class="{vela_tag}">{vela_txt}</span></div>'
                f'<div class="d">{d} · entrada {ent} · stop {sto} · tp {tgt}</div>'
                f'<span class="sig-hint">ver detalle →</span></div></a>'
            )
            modals += f'<div id="op-{i}" style="display:none">{_op_detalle(o)}</div>'
    return (f'<div class="sg-c"><div class="mt">Señales · paper trading · FORWARD</div>'
            f'<div class="kpi"><div><span>Señales forward</span><b>{n_fwd}</b></div>'
            f'<div><span>Activas</span><b>{n_act}</b></div>'
            f'<div><span>Historial (activas + recientes)</span><b>{len(hist)}</b></div></div>'
            f'{items}{modals}</div>')



def _entrada_en_vela(o: dict):
    """True si la entrada cae en el rango de la vela del senal_ts.

    Paper y scale-in se miden contra 4h. BOS toma la entrada del cierre 1h
    (test_bos.py), así que se mide contra 1h y, si no hay, contra 4h.
    Tolerancia de 1e-4 relativa: Yahoo imprime el high con más decimales
    que el journal (USDBRL 5.5947 vs 5.59469986).
    """
    par, ts, ent = o.get('par') or '', o.get('senal_ts'), o.get('entrada')
    if ent is None or ts is None:
        return None, 'sin entrada'
    tfs = ('1h', '4h') if o.get('_tracker') == 'tracker_bos.json' else ('4h',)
    for tf in tfs:
        b = _vela_de(par, tf, ts)
        if not b:
            continue
        tol = abs(ent) * 1e-4
        if b['low'] - tol <= ent <= b['high'] + tol:
            return True, tf
    return False, 'fuera de la vela cerrada'


def _vela_de(par: str, tf: str, ts):
    """Vela cerrada con ese timestamp, o None. Solo lectura."""
    raw = cargar(PILOT / 'datos' / 'velas' / f'{par}_{tf}.json') or {}
    velas = raw.get('velas') if isinstance(raw, dict) else raw
    if not isinstance(velas, list):
        return None
    for x in velas:
        if x.get('ts') == ts:
            return x
    return None


def _refresh_trackers():
    """Actualiza los 3 trackers (paper/bos/scalein) antes de dibujar (forward en vivo).
    Verificado: actualizar() CONSERVA las forward activas (paper: congeladas -> plan intacto;
    bos/scalein: solo append) y es idempotente (2 ejecuciones sin pérdidas de activas/planes).
    El clobber previo fue el merge 8fd91735 (--theirs), NO el actualizar. Un fallo no rompe el dash."""
    for nombre, fn in (('paper', actualizar_tracker),
                      ('bos', actualizar_bos),
                      ('scalein', actualizar_scalein)):
        try:
            fn()
        except Exception as e:
            print(f'[tracker {nombre}] error: {e}', file=sys.stderr)


def _parse_ts(v):
    """Parsea los formatos mezclados del proyecto (ISO Z/+00:00 o 'YYYY-MM-DD HH:MM UTC')."""
    if not v:
        return None
    t = str(v).strip()
    if t.endswith(' UTC'):
        try:
            return datetime.strptime(t[:-4], '%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    try:
        return datetime.fromisoformat(t.replace('Z', '+00:00'))
    except ValueError:
        return None


def _hace(dt, now):
    """(texto relativo, color). verde <2h, ámbar <24h, rojo >=24h, gris sin fecha."""
    if dt is None:
        return ('sin fecha', '#888888')
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    mins = (now - dt).total_seconds() / 60.0
    if mins < 0:
        mins = 0.0
    if mins < 120:
        return (f'hace {int(mins)} min', '#2ecc71')
    if mins < 1440:
        return (f'hace {int(mins // 60)} h', '#e0aa4c')
    return (f'hace {int(mins // 1440)} d', '#e5484d')


def _fmt(dt):
    return dt.strftime('%Y-%m-%d %H:%M') if dt else '—'


def _chip(label, value, dt, now, extra=''):
    txt, col = _hace(dt, now)
    v = esc(value) if value else '—'
    ex = f' <span style="color:#888888">{esc(extra)}</span>' if extra else ''
    return (f'<span><span class="lbl">{esc(label)}</span> <b>{v}</b>{ex} '
            f'<span style="color:{col}">{esc(txt)}</span></span>')


def main() -> int:
    info = cargar(PILOT / 'datos' / 'informe_hoy.json') or {}
    # El resumen simple del video debe venir SIEMPRE de resumen_video.json
    # (analisis vigente), no del AGENTE_<video viejo>.json.
    rv = cargar(PILOT / 'analisis' / 'resumen_video.json') or {}
    vid = rv.get('video_id') or info.get('video_id') or ''
    niveles = rv.get('niveles') or []
    mer = mercado()
    _refresh_trackers()          # paper + bos + scalein (forward en vivo)
    lec = lectura_agente(info, niveles)
    video_ok = bool(rv and niveles)
    if not video_ok:
        # Sin video vigente NO se inventa un reparto Alcista/Bajista: se dice claro.
        lec = {'alcista': None, 'bajista': None, 'lateral': None,
               'evidencia': ['SIN VIDEO VIGENTE — sin análisis de canal hoy']}
    fuen = sorted({x.get('fuente', '') for x in mer if x.get('fuente')})
    # Los nombres en mercado() vienen sin sufijo (BTC, USDBRL, ...).
    DIVISAS_NOMBRES = {'USDBRL', 'EURUSD', 'GBPUSD', 'AUDUSD', 'NZDUSD',
                       'USDCAD', 'USDCHF', 'USDCNY', 'USDHKD', 'USDJPY',
                       'USDMXN', 'USDNOK'}
    ETFS_NOMBRES = {'BOVA11', 'COPX', 'DIA', 'ECH', 'EWY', 'GDX', 'GLD', 'SLV'}
    crip = [x for x in mer if x['par'] not in DIVISAS_NOMBRES | ETFS_NOMBRES]
    div = [x for x in mer if x['par'] in DIVISAS_NOMBRES]
    etf = [x for x in mer if x['par'] in ETFS_NOMBRES]
    from semaforo import calcular as semaforo_calcular
    _carga = cargar(PILOT / 'datos' / 'cartera_mixta.json') or {}
    _sp = [(p if p in DIVISAS_NOMBRES | ETFS_NOMBRES else p.replace('USDT',''), e['clave'])
           for e in _carga.get('estrategias',[]) for p in e.get('pares',[])]
    sem = {s['par']: s for s in semaforo_calcular(_sp)}
    # Un verde por cercania no implica señal fiable: cross-check con semillas
    # del par en cartera_mixta (seeds como '18/20' o número).
    for pares in _carga.get('pares', []) or []:
        raw_par = pares.get('par', '')
        clave_par = raw_par.replace('USDT', '')   # cartera usa LINKUSDT, semáforo LINK
        s = sem.get(clave_par)
        if not s or s.get('color') != 'verde':
            continue
        raw = str(pares.get('seeds') or '')
        try:
            ok = int(raw.split('/')[0]) if '/' in raw else int(raw)
        except Exception:
            ok = None
        nota = str(pares.get('nota') or '')
        import re as _re
        mp = _re.search(r'p\s*=\s*([0-9.]+)', nota)
        pv = float(mp.group(1)) if mp else None
        # Si no se puede leer p de la nota, NO otorgar verde (fail-safe).
        if pv is None:
            s['color'] = 'amarillo'
            s['estado'] = 'cerca · fiabilidad no verificada'
            continue
        fragile = pv >= 0.04 or (pares.get('acierto_pct') == 100.0)
        if ok is not None and ok < 15 or fragile:
            motivo = f'p={pv:.3f}' if pv is not None else f'{ok}/20'
            s['color'] = 'amarillo'
            s['estado'] = f'cerca PERO frágil ({motivo})'
        elif ok is not None:
            s['estado'] = f'cerca · robusto {ok}/20'
    orden = {'verde':0,'amarillo':1,'rojo':2}
    def key(x):
        s = sem.get(x['par'], {})
        return (orden.get(s.get('color','rojo'),2), s.get('dist') if s.get('dist') is not None else 999)
    cards_fut = _cartera_cards('FUTUROS', 'cartera_futuros_final.json')
    cards_acc = _cartera_cards('ACCIONES', 'acciones_cartera.json')
    cards = (f'<div class="grupo"><div class="gtit">CRIPTOS · {len(crip)} pares</div>'
             f'<div class="grid">{"".join(mcard(x, sem.get(x["par"])) for x in sorted(crip,key=key))}</div></div>'
             f'<div class="grupo"><div class="gtit">DIVISAS · {len(div)} {"par" if len(div)==1 else "pares"}</div>'
             f'<div class="grid">{"".join(mcard(x, sem.get(x["par"])) for x in sorted(div,key=key)) or "<div class=nota>sin divisas activas</div>"}</div></div>'
             f'<div class="grupo"><div class="gtit">ETFS · {len(etf)}</div>'
             f'<div class="grid">{"".join(mcard(x, sem.get(x["par"])) for x in sorted(etf,key=key)) or "<div class=nota>sin etfs activos</div>"}</div></div>'
             + cards_fut + cards_acc)
    secciones_pdetalles = _pdetalles(mer, niveles, cargar(PILOT / 'datos' / 'cartera_mixta.json'))

    ev = ''.join(f'<span class="chip">{esc(e)}</span>' for e in lec['evidencia'])
    top = [n for n in niveles[:6]]
    niv_html = ''.join(
        f'<div class="nivel"><b>{fmt_precio(float(n["precio"]))}</b>'
        f'<span>{esc(str(n.get("tipo") or ""))}</span></div>'
        for n in top) or '<div class="nota">sin niveles hoy</div>'
    ent_html = ''.join(
        f'<div class="chip">{esc(str(e.get("nombre") or ""))}: '
        f'{esc(str(e.get("detalle") or "")[:110])}</div>'
        for e in (rv.get('escenarios') or [])[:3]) or '<div class="nota">sin entradas definidas</div>'
    sesgo = esc(str(rv.get('sesgo') or '—'))

    hay_video = 'SÍ' if vid else 'NO'
    badge_cls = 'badge no' if not vid else 'badge'
    revisado = info.get('publicado', '')[:16].replace('T', ' ') or '—'
    gen = cargar(PILOT / 'datos' / 'monitor_senales.json') or {}
    estado = cargar(PILOT / 'estado' / 'estado_hoy.json') or {}
    tablero = (gen.get('generado') or '')[:16].replace('T', ' ').replace('Z', '') or '—'
    titulo = f'Análisis de {info.get("par") or "Mercado"}'

    modal_html = '''
<div id="modal-overlay" onclick="cerrarModal()">
  <div class="modal" onclick="event.stopPropagation()">
    <button class="modal-x" onclick="cerrarModal()" aria-label="Cerrar">×</button>
    <div id="modal-body"></div>
  </div>
</div>
<script>
document.addEventListener('click', function(ev) {
  var a = ev.target && ev.target.closest ? ev.target.closest('a.mcard-link') : null;
  if (a) { ev.preventDefault(); abrirModal(a.getAttribute('href').slice(1)); }
});
function cerrarModal() {
  var m = document.getElementById('modal-overlay');
  if (m) { m.classList.remove('open'); document.body.style.overflow = ''; }
}
function abrirModal(id) {
  var el = document.getElementById(id);
  var b = document.getElementById('modal-body');
  if (!el || !b) { return; }
  b.innerHTML = el.innerHTML;
  var m = document.getElementById('modal-overlay');
  if (m) { m.classList.add('open'); document.body.style.overflow = 'hidden'; }
}
document.addEventListener('keydown', function(ev) { if (ev.key === 'Escape') { cerrarModal(); } });
</script>
'''

    CSS_FUTURO = '''
/* --- tema futuristico / neon (referencia visual; el motor no cambia) --- */
body{background:radial-gradient(1200px 600px at 15% -10%, rgba(62,207,122,.10), transparent 60%),radial-gradient(900px 500px at 110% 10%, rgba(90,162,255,.10), transparent 55%),var(--bg)}
h1,.gtit,.shead h2{text-shadow:0 0 18px rgba(62,207,122,.35)}
header h1,.grupo .gtit{letter-spacing:1.4px}
.mcard,.cd,.op,.kpi > div,.nivel{border-color:rgba(62,207,122,.22)}
.mcard:hover,.cd:hover{border-color:rgba(62,207,122,.55);box-shadow:0 0 22px rgba(62,207,122,.12)}
.kpi b,.precio,.nivel b{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.3px}
.sem i{box-shadow:0 0 8px currentColor}
.pill{color:var(--ok);text-shadow:0 0 12px rgba(62,207,122,.6)}
.badge.no{color:var(--warn);text-shadow:0 0 12px rgba(224,170,76,.5)}
'''

    # --- P1#6: 'Hoy' unificado en una sola fuente de calendario + frescura por dato ---
    _ahora = datetime.now(timezone.utc)
    _vid = rv.get('video_id') or info.get('video_id') or '—'
    _vid_an = _parse_ts(rv.get('analizado_at') or info.get('analizado_at') or rv.get('publicado'))
    _vid_pub = (rv.get('publicado') or info.get('publicado') or '')[:10]
    _sig = _parse_ts(gen.get('generado'))
    _est = estado or {}
    _est_estado = _est.get('estado') or '—'
    _est_dt = _parse_ts(_est.get('ultima_revision'))
    _extra_vid = 'pub ' + _vid_pub
    _hoy_html = (
        '<div class="hoy"><span class="lbl">Hoy</span> '
        + '<span class="pill">● generado ' + _ahora.strftime('%Y-%m-%d %H:%M') + ' UTC</span>'
        + '<div style="margin-top:6px;display:flex;flex-wrap:wrap;gap:16px;align-items:center">'
        + _chip('Video', _vid, _vid_an, _ahora, extra=_extra_vid)
        + _chip('Señales', _fmt(_sig), _sig, _ahora)
        + _chip('Estado', _est_estado, _est_dt, _ahora)
        + '</div></div>'
    )
    doc = f'''<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>YouTubeTradingAgent · tablero</title><style>{CSS}</style><style>{CSS_FUTURO}</style></head>
<body><div class="wrap">

<header>
  <div class="dot">₿</div>
  <div><h1>{esc(titulo)}</h1><div class="sub">Tablero de decisión · datos reales de Binance</div></div>
  <div class="pill">● PAPER ONLY</div>
</header>

{_hoy_html}

<section class="dom-a">
  <div class="shead"><h2>Mercado Quantfury</h2><span class="n">{len(mer)} pares operables</span><span class="hint">precio y cambio 24h</span></div>
  <div class="grid">{cards}</div>
</section>

{secciones_pdetalles}

{html_operativo()}

{html_pro()}
{html_senales_unificado()}

<section class="dom-c">
  <div class="shead"><h2>Resumen CreceTrader</h2><span class="n">REFERENCIA · video (no en vivo)</span><span class="hint">{'sin video vigente' if not video_ok else 'resumen del canal'}</span></div>
  {('<div class="nota" style="color:var(--warn);margin:6px 0">Sin video vigente: este bloque no aporta señal live. La operación se toma de los trackers FORWARD, no de aquí.</div>' if not video_ok else '')}
  <div class="leer">
    {lcard('a', 'Alcista', lec['alcista'], 'var(--ok)')}
    {lcard('b', 'Bajista', lec['bajista'], 'var(--bad)')}
  </div>
  <div class="chips" style="margin-top:12px">{ev}</div>
  <div class="chips" style="margin-top:16px;flex-direction:column;align-items:stretch;gap:8px">
    <div style="font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.6px;margin-bottom:2px">Niveles clave</div>
    {niv_html}
  </div>
  <div class="kpi" style="margin-top:14px">
    <div><span>Sesgo</span><b>{sesgo}</b></div>
  </div>
  <div class="chips" style="margin-top:12px;flex-direction:column;align-items:stretch;gap:8px">
    <div style="font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.6px;margin-bottom:2px">Posibles entradas según CreceTrader</div>
    {ent_html}
  </div>
</section>

<footer>
  · Los precios son <b>reales</b> (Binance, solo lectura), caché de 5 minutos — no es un feed en vivo.<br>
  · {'Sin video vigente: no se calcula reparto Alcista/Bajista (no hay análisis de canal).<br>' if not video_ok else '· El reparto Alcista/Bajista se calcula de los <b>niveles dichos en el video</b>: es una lectura del texto, no una predicción.<br>'}
  · Fuente: {esc(", ".join(f for f in fuen if f))} · video {esc(vid)}<br>
  · <span class="warn">PAPER ONLY</span> — no ejecuta órdenes. La decisión la toma el trader.
</footer>

{modal_html}

</div></body></html>'''

    out = PILOT / 'dashboard' / 'index.html'
    _tmp = out.with_suffix('.html.tmp')
    _tmp.write_text(doc, encoding='utf-8')
    _tmp.replace(out)
    print(f'-> {out} ({len(doc)} B)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
