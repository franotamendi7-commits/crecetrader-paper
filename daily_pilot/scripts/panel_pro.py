#!/usr/bin/env python3
"""PANEL OPERATIVO PRO — estilo referencia, SIN gráfico, 100% datos reales.

Todo se alimenta de los tracker_*.json con origen == 'forward'. Si no hay
forward, muestra 0 y estados vacíos (nunca relleno ni backtest).

CORRECCIÓN 2026-12-05:
  · Cada activo es cliclico: al apretarlo se muestra su señal completa
    (antes solo se mostraba la primera).
  · Salud en vivo: R actual, si va a favor/en contra, distancia al stop/target.
  · Estadísticas separadas activas/cerradas y acierto/PF SOLO sobre cerradas
    (honesto; antes confundía señales abiertas con "no operé").
  · Historial con resultado de cada cerrada.
  · Excluye SIN_RE_DETECTAR (no inventa resultados).
"""
from __future__ import annotations
import html as _h
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
D = BASE / 'daily_pilot' / 'datos'
CSS = '''
.po{border-radius:14px;border:1px solid var(--bd);background:var(--card);margin-bottom:26px;overflow:hidden}
.po .top{padding:16px 20px;border-bottom:1px solid var(--bd);display:flex;
justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.po .top h2{margin:0;font-size:15px;letter-spacing:.3px}
.po .top .sub{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:1px}
.po .nav{display:flex;gap:6px;flex-wrap:wrap}
.po .nav span{cursor:pointer;font-size:11px;padding:5px 10px;border-radius:20px;border:1px solid var(--bd);color:var(--muted)}
.po .nav span:hover{border-color:var(--acc);color:var(--fg)}
.po .nav span.on{border-color:rgba(62,207,122,.5);color:var(--ok);background:rgba(62,207,122,.08)}
.po .po-panel{display:none}
.po .po-panel.on{display:block}
.po .grid{display:grid;grid-template-columns:230px 1fr;gap:0}
.po .side{border-right:1px solid var(--bd);padding:14px;max-height:520px;overflow:auto}
.po .side .h{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-bottom:10px}
.po .act{display:block;width:100%;text-align:left;background:rgba(255,255,255,.02);
border:1px solid var(--bd);border-radius:9px;padding:9px 10px;margin-bottom:7px;cursor:pointer;color:var(--fg);font:inherit}
.po .act:hover{border-color:var(--acc)}
.po .act.on{border-color:var(--ok);background:rgba(62,207,122,.08)}
.po .act .r{display:flex;justify-content:space-between;align-items:center;font-weight:700;font-size:12px}
.po .act .s{font-size:10px;color:var(--muted)}
.po .main{padding:16px;min-width:0}
.po .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
.po .cd{border:1px solid var(--bd);border-radius:10px;padding:12px;background:rgba(255,255,255,.02)}
.po .cd h4{margin:0 0 8px;font-size:10px;text-transform:uppercase;letter-spacing:.8px;color:var(--muted)}
.po .cd .kv{display:flex;justify-content:space-between;gap:8px;font-size:12px;padding:3px 0;
border-bottom:1px solid rgba(255,255,255,.04)}
.po .cd .kv:last-child{border:0}
.po .cd .kv b{font-variant-numeric:tabular-nums;text-align:right}
.po .ok{color:var(--ok)} .po .bad{color:var(--bad)} .po .neu{color:var(--muted)} .po .warn{color:var(--warn)}
.po .empty{padding:26px;text-align:center;color:var(--muted);font-size:12px}
.po table{width:100%;border-collapse:collapse;font-size:11px;font-variant-numeric:tabular-nums}
.po th{text-align:left;color:var(--muted);font-weight:500;text-transform:uppercase;
letter-spacing:.5px;padding:8px 6px;border-bottom:1px solid var(--bd)}
.po td{padding:8px 6px;border-bottom:1px solid rgba(255,255,255,.04)}
.po .foot{padding:10px 20px;border-top:1px solid var(--bd);font-size:10px;color:var(--muted)}
@media(max-width:900px){.po .grid{grid-template-columns:1fr}.po .side{border-right:0;border-bottom:1px solid var(--bd);max-height:none}}
'''


def _e(x):
    return _h.escape(str(x or ''))


def _n(x, d=2):
    try:
        return f'{float(x):,.{d}f}'
    except Exception:
        return '—'


def _j(name):
    try:
        return json.loads((D / name).read_text()) if (D / name).exists() else {}
    except Exception:
        return {}


TF = {'scalein': '1h+4h', 'bos': '4h+1h', 'pullback': '4h', 'reversion': '4h'}
NOMBRE = {'scalein': 'Scale-in Fibonacci', 'bos': 'BOS 4h+1h',
          'pullback': 'Pullback bull-run', 'reversion': 'Reversión 12%'}
REGLAS = {
    'scalein': 'Fase1 subida → Fase2 retroceso 38,2% → entradas en 61,8% y 100%',
    'bos': 'Ruptura de estructura en 4h confirmada por cierre en 1h',
    'pullback': 'Pullback sobre EMA en tendencia, target Fibo 1.5, salida half',
    'reversion': 'Caída 12% en 8 velas 4h, cierre sobre el mínimo',
}


def _cerrado(s):
    return str(s.get('estado') or '').startswith('CERRADA')


def _precio(par):
    for tf in ('4h', '1h'):
        p = D / 'velas' / f'{par}_{tf}.json'
        if p.exists():
            try:
                v = json.loads(p.read_text())['velas']
                if len(v) >= 2:
                    return float(v[-1]['close'])
            except Exception:
                pass
    return None


def _r_de(s):
    """Resultado en R (uniforma resultado_usd de scale-in con resultado_R)."""
    if s.get('resultado_R') is not None:
        return float(s['resultado_R'])
    usd = s.get('resultado_usd')
    if usd is not None and s.get('riesgo_usd'):
        try:
            return float(usd) / float(s['riesgo_usd'])
        except Exception:
            return float(usd)
    return None


def _salud(s):
    """(estado, color, texto) de la salud en vivo de una operación."""
    if str(s.get('estado') or '') == 'SIN_RE_DETECTAR':
        return ('SIN RE-DETECTAR', 'var(--warn)', 'no reproducible en velas actuales')
    if _cerrado(s):
        r = _r_de(s)
        col = 'var(--ok)' if (r is not None and r > 0) else 'var(--bad)'
        txt = f"{'+' if (r or 0) >= 0 else ''}{r:+.2f}R" if r is not None else '—'
        return ('CERRADA', col, txt)
    entrada = s.get('entrada') or s.get('stop_inicial')
    stop = s.get('stop') or s.get('stop_inicial')
    precio = _precio(s.get('par'))
    if precio is None or entrada in (None, ''):
        return ('ABIERTA', 'var(--muted)', 'sin precio')
    try:
        is_short = (str(s.get('dir') or '').upper() == 'SHORT'
                    or 'short' in str(s.get('estrategia') or '').lower())
        if is_short:
            risk = float(stop) - float(entrada)
            r = (float(entrada) - float(precio)) / risk if risk > 0 else 0.0
        else:
            risk = float(entrada) - float(stop)
            r = (float(precio) - float(entrada)) / risk if risk > 0 else 0.0
    except Exception:
        r = 0.0
    col = 'var(--ok)' if r > 0.1 else ('var(--bad)' if r < -0.1 else 'var(--warn)')
    tgt = s.get('target')
    extra = ''
    try:
        if tgt:
            extra = f" · tp {float(tgt):,.4f} ({(float(tgt)-float(precio))/float(precio)*100:+.2f}%)"
    except Exception:
        pass
    return ('ABIERTA', col, f"en {r:+.2f}R · {precio:,.4f}{extra}")


def forward():
    out = []
    for nombre in ('tracker_scalein.json', 'tracker_bos.json', 'tracker_paper.json'):
        for o in (_j(nombre).get('operaciones') or []):
            if o.get('origen') == 'forward':
                x = dict(o)
                clave = str(x.get('estrategia') or '')
                x['tf'] = TF.get(clave, '4h')
                x['nombre'] = NOMBRE.get(clave, clave or '—')
                x['dir'] = 'SHORT' if 'short' in str(x.get('estrategia', '')).lower() else 'LONG'
                out.append(x)
    out.sort(key=lambda o: int(o.get('senal_ts') or 0), reverse=True)
    return out


def detalle(s):
    if not s:
        return '''<div class="cards">
          <div class="cd"><h4>Detalle de la señal</h4>
            {kv('Par', '—')}{kv('Dirección', '—')}{kv('Temporalidad', '—')}
            {kv('Estrategia', '—')}{kv('Estado', 'sin señal activa', 'neu')}
          </div>
          <div class="cd"><h4>Plan de operación</h4>
            {kv('Entrada', '—')}{kv('Stop Loss', '—')}{kv('Target', '—')}
            {kv('R:R', '—')}{kv('Emitida', '—')}
          </div>
          <div class="cd"><h4>Salud en vivo</h4>
            {kv('Estado', 'sin señal', 'neu')}{kv('R actual', '—')}{kv('Precio', '—')}
          </div>
          <div class="cd"><h4>Justificación</h4>
            <div style="font-size:12px;color:var(--muted);line-height:1.6">
              Sin señal forward registrada todavía. Los trackers corren sobre velas
              cerradas; cuando aparezca una señal real se mostrará acá. PAPER_ONLY.</div>
          </div>
        </div>'''
    entrada = s.get('entrada') or s.get('stop_inicial')
    stop = s.get('stop') or s.get('stop_inicial')
    target = s.get('target')
    risk = None; rr = None
    try:
        risk = abs(float(entrada) - float(stop))
        rr = abs(float(target) - float(entrada)) / risk if risk else None
    except Exception:
        pass
    estado, col, txt = _salud(s)
    return f'''<div class="cards">
      <div class="cd"><h4>Detalle de la señal</h4>
        {kv('Par', str(s.get('par') or '').replace('USDT', ''))}
        {kv('Dirección', s.get('dir'), 'ok' if s.get('dir') == 'LONG' else 'bad')}
        {kv('Temporalidad', s.get('tf'))}
        {kv('Estrategia', s.get('nombre'))}
        {kv('Estado', s.get('estado') or 'ACTIVA', 'ok')}
      </div>
      <div class="cd"><h4>Plan de operación</h4>
        {kv('Entrada', _n(entrada, 4))}
        {kv('Stop Loss', _n(stop, 4), 'bad')}
        {kv('Target', _n(target, 4), 'ok')}
        {kv('R:R', f'1 : {_n(rr, 2)}' if rr else '—')}
        {kv('Emitida', s.get('senal_fecha'))}
      </div>
      <div class="cd"><h4>Salud en vivo</h4>
        {kv('Estado', estado, 'ok' if 'ABIERTA' in estado or 'CERRADA' in estado and 'BAD' not in col else 'neu')}
        {kv('Salud', txt, 'ok' if col == 'var(--ok)' else ('bad' if col == 'var(--bad)' else 'warn'))}
        {kv('Precio', _n(_precio(s.get('par')), 4) if _precio(s.get('par')) else '—')}
        {kv('R actual', _salud_R(s))}
      </div>
      <div class="cd"><h4>Justificación</h4>
        <div style="font-size:12px;color:var(--muted);line-height:1.6">
          Señal forward del tracker <b>{_e(s.get('estrategia'))}</b> sobre velas
          cerradas. PAPER_ONLY: no se ejecutaron órdenes.
        </div>
      </div>
    </div>'''


def _salud_R(s):
    r = _r_de(s)
    if s.get('estado') == 'SIN_RE_DETECTAR':
        return '—'
    if _cerrado(s):
        return f"{'+' if (r or 0) >= 0 else ''}{r:+.2f}R" if r is not None else '—'
    entrada = s.get('entrada') or s.get('stop_inicial')
    stop = s.get('stop') or s.get('stop_inicial')
    precio = _precio(s.get('par'))
    try:
        is_short = (str(s.get('dir') or '').upper() == 'SHORT'
                    or 'short' in str(s.get('estrategia') or '').lower())
        if is_short:
            risk = float(stop) - float(entrada)
            rr = (float(entrada) - float(precio)) / risk if risk and precio else 0
        else:
            risk = float(entrada) - float(stop)
            rr = (float(precio) - float(entrada)) / risk if risk and precio else 0
        return f"{rr:+.2f}R (en vivo)"
    except Exception:
        return '—'


def kv(k, v, cls=''):
    return f'<div class="kv"><span>{_e(k)}</span><b class="{cls}">{_e(v)}</b></div>'


def tabla(ops):
    if not ops:
        return '<div class="empty">sin señales forward registradas</div>'
    filas = []
    for s in ops[:20]:
        entry = s.get('entrada') or s.get('stop_inicial')
        stop = s.get('stop') or s.get('stop_inicial')
        tg = s.get('target')
        risk = None; rr = None
        try:
            risk = abs(float(entry) - float(stop))
            rr = abs(float(tg) - float(entry)) / risk if risk else None
        except Exception:
            pass
        estado, col, txt = _salud(s)
        if _cerrado(s):
            r = _r_de(s)
            res = f"{'+' if (r or 0) >= 0 else ''}{r:+.2f}R"
            rescls = 'ok' if (r or 0) > 0 else 'bad'
        elif s.get('estado') == 'SIN_RE_DETECTAR':
            res = '—'; rescls = 'neu'
        else:
            res = txt; rescls = 'ok' if col == 'var(--ok)' else ('bad' if col == 'var(--bad)' else 'neu')
        filas.append(
            f'<tr><td>{_e(s.get("senal_fecha"))}</td>'
            f'<td>{_e(str(s.get("par") or "").replace("USDT", ""))}</td>'
            f'<td class="{"ok" if s.get("dir")=="LONG" else "bad"}">{_e(s.get("dir"))}</td>'
            f'<td>{_e(s.get("tf"))}</td><td>{_n(entry,4)}</td><td>{_n(stop,4)}</td>'
            f'<td>{_n(tg,4)}</td><td>{_n(rr,2)}</td>'
            f'<td class="{rescls}">{_e(res)}</td>'
            f'<td>{_e(s.get("estado") or "ACTIVA")}</td></tr>')
    return ('<table><thead><tr><th>Fecha</th><th>Par</th><th>Dir</th><th>TF</th>'
            '<th>Entrada</th><th>SL</th><th>Target</th><th>R:R</th><th>Resultado</th><th>Estado</th>'
            '</tr></thead><tbody>' + ''.join(filas) + '</tbody></table>')


def html() -> str:
    ops = forward()
    validas = [s for s in ops if s.get('estado') != 'SIN_RE_DETECTAR']
    activas = [s for s in validas if not _cerrado(s)]
    cerradas = [s for s in validas if _cerrado(s)]
    sin_detectar = [s for s in ops if s.get('estado') == 'SIN_RE_DETECTAR']

    side = ''
    for k, s in enumerate(activas[:8]):
        estado, col, txt = _salud(s)
        side += (f'<button class="act" data-i="{k}" type="button">'
                 f'<span class="r"><span>{_e(str(s.get("par") or "").replace("USDT",""))}</span>'
                 f'<span style="color:{col}">{txt.split(" ·")[0]}</span></span>'
                 f'<span class="s">{_e(s.get("dir"))} · {_e(s.get("tf"))} · {_e(s.get("estado"))}</span>'
                 f'</button>') or ''
    if not side:
        side = '<div class="s neu">sin activos operativos</div>'

    # Estadísticas SOLO sobre forward cerradas (honesto), con activas aparte.
    rs = [_r_de(s) for s in cerradas]
    rs = [r for r in rs if r is not None]
    wins = sum(1 for r in rs if r > 0)
    pf = (sum(r for r in rs if r > 0) / abs(sum(r for r in rs if r < 0))
          if any(r < 0 for r in rs) else None)
    vals = rs
    def spark(vals):
        if not vals: return ''
        lo, hi = min(vals), max(vals); rng = hi - lo or 1
        pts = ' '.join(f'{i*100/max(1,len(vals)-1):.1f},{28-(v-lo)/rng*24:.1f}' for i, v in enumerate(vals))
        color = 'var(--ok)' if vals[-1] >= vals[0] else 'var(--bad)'
        return f'<svg viewBox="0 0 100 30" width="100%" height="24" preserveAspectRatio="none"><polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/></svg>'
    stats = (f'<div class="cards">'
             f'<div class="cd"><h4>Forward · volumen</h4>'
             f'{kv("Total forward", len(validas))}{kv("Activas", len(activas), "ok" if activas else "neu")}'
             f'{kv("Cerradas", len(cerradas))}{kv("Sin re-detectar", len(sin_detectar), "warn" if sin_detectar else "")}'
             f'<div class="s" style="margin-top:6px">Las activas se actualizan en vivo; las cerradas tienen resultado.</div></div>'
             f'<div class="cd"><h4>Estadísticas (cerradas)</h4>'
             f'{kv("Acierto", f"{100*wins/len(rs):.0f}%" if rs else "—")}'
             f'{kv("Profit factor", _n(pf, 2) if pf is not None else "—")}'
             f'{kv("Suma R", f"{sum(rs):+.2f}R" if rs else "—")}'
             f'{spark(vals)}</div>'
             f'<div class="cd"><h4>Salud en vivo</h4>'
             f'{kv("Activas", len(activas))}'
             f'{kv("Mejor R", f"{max(rs or [0]):+.2f}R" if rs else "—")}'
             f'{kv("Peor R", f"{min(rs or [0]):+.2f}R" if rs else "—")}'
             f'<div class="s" style="margin-top:6px;color:var(--muted)">El 0% no es un fallo del tracker: son las cerradas forward reales. '
             f'Las abiertas se ven con su salud y cierran en stop/target/time.</div></div>'
             f'</div>')

    # Detalles de cada activa (para el clic).
    det_cache = {str(k): detalle(s) for k, s in enumerate(activas)}
    det_json = json.dumps(det_cache, ensure_ascii=False).replace('</', '<\\/')
    default_det = det_cache.get('0') if activas else detalle(None)
    analisis_html = f'''<div class="cards">
      <div class="cd"><h4>Validación técnica</h4>
        {kv('Estructura', '—')}{kv('Zona', '—')}{kv('Volumen', '—')}
        {kv('Contexto', '—')}{kv('Estrategia', '—')}</div>
      <div class="cd"><h4>Multi-temporalidad</h4>
        {kv('Semanal', '—')}{kv('Diario', '—')}{kv('4H', '—')}{kv('1H', '—')}</div>
      <div class="cd"><h4>Justificación</h4>
        <div style="font-size:12px;color:var(--muted);line-height:1.6">
        Los trackers corren sobre velas cerradas. PAPER_ONLY.</div></div></div>'''

    return f'''<div class="po">
      <div class="top">
        <div><h2>Señales Crypto</h2><div class="sub">análisis técnico · price action · CreceTrader</div></div>
        <div class="nav"><span class="on" data-po="senales">Señales</span><span data-po="analisis">Análisis</span>
          <span data-po="historial">Historial</span><span data-po="estadisticas">Estadísticas</span></div>
      </div>
      <div class="grid">
        <div class="side"><div class="h">Activos ({len(activas)})</div>{side}</div>
        <div class="main">
          <div class="po-panel on" data-po="senales"><div id="det-active">{default_det}</div></div>
          <div class="po-panel" data-po="analisis">{analisis_html}</div>
          <div class="po-panel" data-po="historial">
            <div style="font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-bottom:8px">
              Historial de señales · forward real</div>
            {tabla(validas)}
          </div>
          <div class="po-panel" data-po="estadisticas">{stats}</div>
        </div>
      </div>
      <div class="foot">PAPER ONLY — ninguna orden real · datos solo de señales forward emitidas por los trackers · sin gráfico</div>
    </div>
    <script>
    var DET = {det_json};
    function poTab(name){{
      var root=document.querySelector('.po'); if(!root) return;
      root.querySelectorAll('.nav span').forEach(function(s){{
        s.classList.toggle('on', s.getAttribute('data-po')===name);
      }});
      root.querySelectorAll('.po-panel').forEach(function(p){{
        p.classList.toggle('on', p.getAttribute('data-po')===name);
      }});
    }}
    function selPro(i){{
      var el=document.getElementById('det-active');
      if(el && DET[i]!==undefined) el.innerHTML=DET[i];
      document.querySelectorAll('.side .act').forEach(function(b){{
        b.classList.toggle('on', String(b.getAttribute('data-i'))===String(i));
      }});
    }}
    document.querySelectorAll('.side .act').forEach(function(b){{
      b.addEventListener('click', function(){{ selPro(b.getAttribute('data-i')); }});
    }});
    document.querySelectorAll('.po .nav span[data-po]').forEach(function(s){{
      s.addEventListener('click', function(){{ poTab(s.getAttribute('data-po')); }});
    }});
    </script>'''