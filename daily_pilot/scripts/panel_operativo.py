#!/usr/bin/env python3
"""Panel OPERATIVO: entradas activas y último estado de los trackers.

CORRECCIÓN 2026-12-05: separa BACKTEST (replay histórico, congelado) de
FORWARD (real, en vivo). Antes mostraba el PnL del backtest de scale-in
(292 señales / 97.6% / $11.128) como si fuera operativo. Ahora cada bloque
está etiquetado y el forward muestra solo lo real (cerradas + abiertas + sin
re-detectar).
"""
from __future__ import annotations
import html as _h
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
D = BASE / 'daily_pilot' / 'datos'
CSS = '''
.op{border-radius:14px;padding:18px 20px;border:1px solid var(--bd);
background:var(--card);margin-bottom:26px}
.op .mt{font-size:11px;text-transform:uppercase;letter-spacing:1px;color:var(--ok);margin-bottom:12px}
.op .row{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:9px}
.op .c{border:1px solid var(--bd);border-radius:9px;padding:10px 12px;background:rgba(255,255,255,.02)}
.op .c span{display:block;color:var(--muted);font-size:10px;text-transform:uppercase;letter-spacing:.5px}
.op .c b{font-size:15px;font-variant-numeric:tabular-nums}
.op .c small{display:block;color:var(--muted);font-size:10px;margin-top:2px}
.op .bt{border-left:3px solid var(--warn)}
.op .fv{border-left:3px solid var(--ok)}
.op .live{margin-top:12px;font-size:12px;color:var(--muted);line-height:1.6}
.op .live b{color:var(--ok)}
.op .live .warn{color:var(--warn)}
'''


def _e(x):
    return _h.escape(str(x or ''))


def _j(name):
    p = D / name
    try:
        return json.loads(p.read_text()) if p.exists() else {}
    except Exception:
        return {}


def _monto(x):
    try:
        return f"{float(x):+,.2f}"
    except Exception:
        return '—'


def html() -> str:
    si = _j('tracker_scalein.json')
    pp = _j('tracker_paper.json')
    rs = si.get('resumen') or {}
    rp = pp.get('resumen') or {}
    cs = si.get('config') or {}
    pares = cs.get('pares') or []
    rep = rs.get('replay') or {}
    fwd = rs.get('forward') or {}
    fwd_n = rs.get('forward_n', 0)
    fwd_c = rs.get('forward_cerradas', 0)
    fwd_a = rs.get('forward_abiertas', 0)
    sin_det = rs.get('forward_sin_detectar', 0)
    fwd_total = rs.get('forward_total_usd', 0.0)
    open_usd = fwd.get('open_usd', 0.0)

    return (
        f'<div class="op"><div class="mt">Panel operativo · PAPER TRADING</div>'
        f'<div class="row">'
        f'<div class="c"><span>Scale-in · pares</span><b>{len(pares)}</b>'
        f'<small>{", ".join(p.replace("USDT", "") for p in pares)}</small></div>'
        f'<div class="c bt"><span>Backtest scale-in (replay)</span><b>{rep.get("n", 0)} señales</b>'
        f'<small>acierto {rep.get("win", 0)}% · ${_monto(rep.get("total_usd", 0))} · DD ${_monto(rep.get("dd_usd", 0))}</small></div>'
        f'<div class="c fv"><span>FORWARD scale-in (real)</span><b>{fwd_n}</b>'
        f'<small>{fwd_c} cerradas / {fwd_a} abiertas · ${_monto(fwd_total)} cerradas'
        + (f' · en vivo ${_monto(open_usd)}' if open_usd else '')
        + f' · {sin_det} sin re-detectar</small></div>'
        f'<div class="c"><span>Forward pullback (paper)</span><b>{rp.get("forward_n", 0)}</b>'
        f'<small>señales forward del tracker paper (ARB/XRP)</small></div>'
        f'<div class="c"><span>Riesgo por operación</span><b>{cs.get("riesgo_pct", 2)}%</b>'
        f'<small>stop fijo + scale-in Fibo 0.5/0.618 · filtro R≥4%</small></div>'
        f'</div>'
        f'<div class="live">'
        f'<b>BACKTEST</b> = histórico congelado (no es capital real en vive). '
        f'<b>FORWARD</b> = señales reales en vivo: se evalúan en cada corrida y cierran en '
        f'stop/target/time con el resultado real. Las activas con salud en vivo están en '
        f'<b>Señales Crypto</b>; las cerradas van a historial y a Discord. '
        f'<br><span class="warn">Nota:</span> un forward "sin re-detectar" se marca y se excluye '
        f'de resultados (nunca se inventa un PnL). Si un forward sigue abierto y llega a '
        f'profit, se cierra al tocar el target — no se queda abierto.'
        f'</div></div>')