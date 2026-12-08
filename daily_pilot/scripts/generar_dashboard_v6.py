#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Etapa 2 — Dashboard 0 canvas, alimentado SOLO por el read model.

Lee daily_pilot/datos/dashboard_read_model.json y genera daily_pilot/dashboard/index.html.
NO lee trackers crudos, NO ejecuta _refresh_trackers, NO lee velas crudas, NO dibuja velas.
No contiene <canvas>/chartCanvas/CHART_DATA/chart.pairs (la auditoría de velas, Etapa 3, es la
única página con canvas). El render es read-only: solo escribe index.html (tmp+replace);
no muta trackers_*.json ni datos/velas/*.
"""
import json
import html
from pathlib import Path

PILOT = Path(__file__).resolve().parent.parent
READ_MODEL = PILOT / "datos" / "dashboard_read_model.json"
OUT = PILOT / "dashboard" / "index.html"


def esc(v):
    return html.escape("" if v is None else str(v), quote=True)


def fmt_precio(x):
    if x is None:
        return "—"
    try:
        x = float(x)
    except Exception:
        return esc(x)
    if abs(x) >= 1000:
        return f"{x:,.2f}"
    if abs(x) >= 1:
        return f"{x:.4f}"
    return f"{x:.6f}"


def primary_setup(card):
    """La setup primaria de la tarjeta (la que se muestra y la que abre el modal)."""
    setups = card.get("setups") or []
    if not setups:
        return None
    target = card.get("setup_mostrado_id")
    for s in setups:
        if s.get("id") == target:
            return s
    return setups[0]


def build_setups_map(monitoring):
    """par|setup_id -> campos del motor que muestra el modal (sin probabilidad)."""
    out = {}
    for c in monitoring:
        for s in (c.get("setups") or []):
            out[f"{c.get('par')}|{s.get('id')}"] = {
                "par": c.get("par"),
                "display": c.get("display"),
                "estrategia": s.get("estrategia"),
                "estrategia_label": s.get("estrategia_label"),
                "modo": s.get("modo"),
                "direccion": s.get("direccion"),
                "tf": s.get("tf"),
                "tf_confirmacion": s.get("tf_confirmacion"),
                "tf_stop": s.get("tf_stop"),
                "estado": s.get("estado"),
                "confirmado": s.get("confirmado"),
                "nivel": s.get("nivel"),
                "nivel_ts": s.get("nivel_ts"),
                "vela_confirmacion_ts": s.get("vela_confirmacion_ts"),
                "cierre_confirmacion": s.get("cierre_confirmacion"),
                "regla": s.get("regla"),
                "regla_version": s.get("regla_version"),
                "data_hash": s.get("data_hash"),
                "plan_reproducible": s.get("plan_reproducible"),
                "plan_nota": s.get("plan_nota"),
                "plan_motivo": s.get("plan_motivo"),
                "precio": s.get("precio"),
                "distancia_abs_pct": s.get("distancia_abs_pct"),
                "overlays": s.get("overlays"),
            }
    return out


CSS = """
:root{--bg:#0d1117;--card:#161b22;--border:#2a313c;--fg:#e6edf3;--muted:#8b949e;
--ok:#2ecc71;--warn:#e0aa4c;--bad:#e5484d;--accent:#5aa9ff;--radius:10px}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{background:var(--bg);color:var(--fg);font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
overflow-x:hidden;-webkit-text-size-adjust:100%}
.wrap{max-width:1280px;margin:0 auto;padding:16px}
header{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:12px}
header h1{font-size:20px;margin:0}
header .sub{color:var(--muted);font-size:12px}
.pill{background:#1b2733;color:var(--accent);border:1px solid var(--border);border-radius:999px;
padding:3px 10px;font-size:11px;font-weight:600;white-space:nowrap}
.dot{font-size:22px}
.hoy{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:10px 12px;margin-bottom:14px;display:flex;gap:16px;flex-wrap:wrap;align-items:center;font-size:12px}
.hoy .lbl{color:var(--muted);text-transform:uppercase;letter-spacing:.6px}
.hoy .pill{background:transparent;border:0;padding:0;color:var(--fg)}
.filters{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 12px}
.filtro{background:var(--card);border:1px solid var(--border);color:var(--muted);border-radius:999px;
padding:5px 12px;font-size:12px;cursor:pointer}
.filtro.active{background:#1d2b3a;color:var(--accent);border-color:var(--accent);font-weight:600}
.grupo{margin:18px 0 6px}
.gtit{font-size:13px;text-transform:uppercase;letter-spacing:.8px;color:var(--muted);margin:0 0 8px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}
.mcard{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:10px 12px;
cursor:pointer;text-align:left;color:var(--fg);width:100%;font:inherit;transition:border-color .12s}
.mcard:hover{border-color:var(--accent)}
.mcard .top{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.mcard .par{font-weight:700;font-size:14px}
.mcard .px{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px;color:var(--muted)}
.mcard .meta{display:flex;justify-content:space-between;gap:8px;font-size:11px;color:var(--muted);margin-top:6px}
.mcard .strat{color:var(--fg);font-size:12px;margin-top:4px}
.badge{font-size:10px;padding:2px 7px;border-radius:999px;border:1px solid var(--border);white-space:nowrap}
.badge.ok{color:var(--ok);border-color:rgba(46,204,113,.4)}
.badge.warn{color:var(--warn);border-color:rgba(224,170,76,.4)}
.badge.bad{color:var(--bad);border-color:rgba(229,72,77,.4)}
.badge.no-repro{color:var(--warn);border-color:rgba(224,170,76,.55)}
.nota{color:var(--muted);font-size:11px;margin-top:6px}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--border);vertical-align:top}
th{color:var(--muted);font-weight:600;position:sticky;top:0;background:var(--bg)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin:10px 0}
.kpi{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:8px 10px}
.kpi span{display:block;color:var(--muted);font-size:11px}
.kpi b{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:15px}
section{margin:22px 0 8px}
.shead{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin-bottom:8px}
.shead h2{font-size:16px;margin:0}
.shead .n,.shead .hint{color:var(--muted);font-size:11px}
.chips{display:flex;flex-direction:column;gap:6px}
.chip{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:7px 10px;font-size:12px}
.sigtab{font-variant-numeric:tabular-nums;margin-top:4px}
.sigtab th{font-size:10px;text-transform:uppercase;letter-spacing:.5px;padding:5px 8px}
.sigtab th.num,.sigtab td.num{text-align:right;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.sigtab td{padding:8px}
.sigtab .spar{font-weight:700;font-size:13px}
.sigtab td.ok{color:var(--ok)}.sigtab td.bad{color:var(--bad)}.sigtab td.neu{color:var(--muted)}
#modal-overlay{position:fixed;inset:0;background:rgba(0,0,0,.66);display:none;align-items:flex-start;justify-content:center;padding:24px;z-index:50;overflow:auto}
#modal-overlay.open{display:flex}
.modal{background:var(--card);border:1px solid var(--border);border-radius:12px;max-width:640px;width:100%;padding:16px;position:relative;max-height:90vh;overflow:auto}
.modal-x{position:absolute;top:8px;right:10px;background:none;border:0;color:var(--muted);font-size:22px;cursor:pointer}
.modal h3{margin:0 0 8px;font-size:16px}
.modal .kv{display:grid;grid-template-columns:180px 1fr;gap:4px 12px;font-size:12px}
.modal .kv span{color:var(--muted)}
.modal .kv b{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;word-break:break-all}
footer{color:var(--muted);font-size:11px;margin:24px 0 12px;border-top:1px solid var(--border);padding-top:10px}
@media (max-width:520px){.modal .kv{grid-template-columns:1fr}.wrap{padding:10px}header h1{font-size:17px}}
@media print{.filters,#modal-overlay{display:none}}
"""


def render():
    rm = json.loads(READ_MODEL.read_text(encoding="utf-8"))
    monitoring = rm.get("monitoring") or []
    signals = rm.get("signals") or []
    history = rm.get("history") or []
    quarantine = rm.get("quarantine") or []
    metrics = rm.get("metrics") or {}
    analysis = rm.get("analysis") or {}
    backtest = rm.get("backtest") or {}
    _meta = rm.get("meta") or {}

    # --- filtros por categoría (38 / 13 / 1 / 8 / 8 / 8) ---
    cats = ["Cripto", "Divisa", "ETF", "Futuros", "Acciones"]
    counts = {c: sum(1 for x in monitoring if x.get("categoria") == c) for c in cats}
    filters = ['<button class="filtro active" data-cat="ALL">Todo · %d</button>' % len(monitoring)]
    for c in cats:
        filters.append('<button class="filtro" data-cat="%s">%s · %d</button>' % (esc(c), esc(c), counts.get(c, 0)))
    filters_html = '<div class="filters" id="filtros">%s</div>' % "".join(filters)

    # --- tarjetas monitoreo ---
    grupos = []
    for c in cats:
        items = [x for x in monitoring if x.get("categoria") == c]
        if not items:
            continue
        cards = []
        for x in items:
            ps = primary_setup(x)
            st = ps.get("estado") if ps else x.get("estado")
            strat = ps.get("estrategia_label") if ps else "—"
            tf = ps.get("tf") if ps else ""
            direc = ps.get("direccion") if ps else ""
            badge = ""
            if x.get("estado") == "EN SEÑALES":
                badge = ' <span class="badge no-repro" title="plan no reproducible">plan no reproducible</span>'
            sem = x.get("semaforo") or "gray"
            sem_cls = {"ok": "ok", "warn": "warn", "bad": "bad"}.get(sem, "warn")
            precio = fmt_precio(x.get("precio"))
            cards.append(
                f'<button class="mcard" data-key="{esc(x.get("par"))}|{esc(ps.get("id") if ps else "")}">'
                f'<div class="top"><span class="par">{esc(x.get("display") or x.get("par"))}</span>'
                f'<span class="px">{precio}</span></div>'
                f'<div class="strat">{esc(strat)}{(" · " + esc(tf)) if tf else ""}'
                f'{(" " + esc(direc)) if direc else ""}</div>'
                f'<div class="meta"><span class="badge {sem_cls}">{esc(x.get("estado") or "—")}</span>'
                f'<span>{esc("CONFIRMADO" if (ps and ps.get("confirmado") and ps.get("modo")=="forward") else (ps.get("modo") or "—"))}</span></div>'
                f'<div class="nota">{esc(x.get("motivo") or "")[:120]}</div>'
                f'{badge}</button>'
            )
        grupos.append(f'<div class="grupo" data-grupo="{esc(c)}"><div class="gtit">{esc(c)} · {len(items)}</div>'
                     f'<div class="grid">{"".join(cards)}</div></div>')
    monitoreo_html = "".join(grupos)

    # --- señales (tabla institucional) ---
    def _pnl_cls(x):
        try:
            v = float(x)
        except Exception:
            return 'neu'
        return 'ok' if v > 0 else ('bad' if v < 0 else 'neu')

    def _fmt_r(x):
        if x is None:
            return '—'
        try:
            v = float(x)
        except Exception:
            return esc(x)
        return ('+' if v > 0 else '') + f'{v:.2f}R'

    def _fmt_usd(x):
        if x is None:
            return '—'
        try:
            v = float(x)
        except Exception:
            return esc(x)
        return ('+' if v > 0 else '') + f'{v:,.2f}'

    def _dir_badge(d):
        d = str(d or '').upper()
        if 'SHORT' in d:
            return '<span class="badge bad">SHORT</span>'
        if 'LONG' in d:
            return '<span class="badge ok">LONG</span>'
        return f'<span class="badge warn">{esc(d or "—")}</span>'

    sig_rows = []
    for s in signals:
        pr = s.get("plan_reproducible")
        plan = (f'<span class="badge no-repro" title="{esc(s.get("plan_nota") or "plan no reproducible")}">'
                'plan no reproducible</span>') if pr is False else ''
        r_no = s.get("r_no_realizado")
        usd_no = s.get("usd_no_realizado")
        sig_rows.append(
            '<tr>'
            f'<td class="spar">{esc(s.get("display") or s.get("par"))}</td>'
            f'<td>{esc(s.get("estrategia_label") or s.get("estrategia") or "—")}</td>'
            f'<td>{_dir_badge(s.get("direccion"))}</td>'
            f'<td class="num">{fmt_precio(s.get("entrada"))}</td>'
            f'<td class="num">{fmt_precio(s.get("stop"))}</td>'
            f'<td class="num">{fmt_precio(s.get("target"))}</td>'
            f'<td class="num {_pnl_cls(r_no)}">{_fmt_r(r_no)}</td>'
            f'<td class="num {_pnl_cls(usd_no)}">{_fmt_usd(usd_no)}</td>'
            f'<td>{plan}</td>'
            '</tr>'
        )
    if signals:
        senales_html = (
            '<table class="sigtab"><thead><tr>'
            '<th>Par</th><th>Estrategia</th><th>Dir</th>'
            '<th class="num">Entrada</th><th class="num">Stop</th><th class="num">Target</th>'
            '<th class="num">R</th><th class="num">USD</th><th>Plan</th>'
            '</tr></thead><tbody>' + "".join(sig_rows) + '</tbody></table>'
        )
    else:
        senales_html = '<div class="nota">Sin señales forward activas.</div>'

    # --- historial + métricas (UNA sección) ---
    hist_rows = []
    for h in history:
        hist_rows.append(
            f'<tr><td>{esc(h.get("senal_fecha"))}</td><td>{esc(h.get("display") or h.get("par"))}</td>'
            f'<td>{esc(h.get("estrategia_label") or h.get("estrategia"))}</td><td>{esc(h.get("direccion"))}</td>'
            f'<td>{esc(h.get("estado"))}</td><td>{fmt_precio(h.get("entrada"))}</td>'
            f'<td>{fmt_precio(h.get("salida") if h.get("salida") is not None else h.get("cierre"))}</td>'
            f'<td>{h.get("r") if h.get("r") is not None else "—"}</td>'
            f'<td>{h.get("usd") if h.get("usd") is not None else "—"}</td></tr>'
        )
    hist_table = ("<table><thead><tr><th>Fecha</th><th>Par</th><th>Estrategia</th><th>Dir</th>"
                 "<th>Estado</th><th>Entrada</th><th>Salida</th><th>R</th><th>USD</th></tr></thead>"
                 "<tbody>" + "".join(hist_rows) + "</tbody></table>") if hist_rows else '<div class="nota">Sin cerradas.</div>'

    # cuarentena (11) con botón "Ver 11"
    quar_rows = "".join(
        f'<tr><td>{esc(q.get("senal_fecha"))}</td><td>{esc(q.get("par"))}</td>'
        f'<td>{esc(q.get("motivo"))}</td><td>{esc(q.get("detalle"))[:120]}</td></tr>'
        for q in quarantine
    )
    quar_block = ('<details><summary class="filtro">Ver %d</summary>'
                 '<table style="margin-top:8px"><thead><tr><th>Fecha</th><th>Par</th><th>Motivo</th><th>Detalle</th></tr></thead>'
                 '<tbody>%s</tbody></table></details>' % (len(quarantine), quar_rows)) if quarantine else '<div class="nota">Sin cuarentena.</div>'

    bt = backtest or {}
    backtest_html = '<div class="chip"><b>Backtest</b> — %s</div>' % esc(bt.get("nota") or "No disponible")

    # --- análisis ---
    niveles = analysis.get("niveles") or []
    niv_html = "".join(
        f'<div class="chip"><b>{fmt_precio(n.get("precio"))}</b> · {esc(n.get("tipo"))}'
        f'{" · " + str(n.get("menciones")) + " menc." if n.get("menciones") else ""}</div>'
        for n in niveles[:12]
    ) or '<div class="nota">Sin niveles.</div>'
    esc_html = "".join(
        f'<div class="chip"><b>{esc(e.get("nombre"))}</b> — {esc(e.get("detalle"))[:200]}</div>'
        for e in (analysis.get("escenarios") or [])[:3]
    ) or '<div class="nota">Sin escenarios.</div>'

    # --- datos embebidos (sin chart) para el modal ---
    rm_embed = {k: rm.get(k) for k in ("monitoring", "signals", "history", "quarantine", "metrics", "analysis", "backtest")}
    embed_json = json.dumps(rm_embed, ensure_ascii=False, default=str)

    doc = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>YouTubeTradingAgent · tablero</title>
<style>{CSS}</style></head>
<body><div class="wrap">

<header>
  <div class="dot">₿</div>
  <div><h1>YouTubeTradingAgent · tablero</h1>
  <div class="sub">Leído del read model (datos reales · PAPER ONLY)</div></div>
  <span class="pill">● PAPER ONLY</span>
  <span class="pill" id="snap">snapshot {esc(_meta.get("snapshot_ts"))}</span>
</header>

<div class="hoy">
  <span class="lbl">Hoy</span>
  <span class="pill">● generado {esc(str(_meta.get("generado_en","—"))[:16].replace("T"," "))} UTC</span>
  <span style="color:var(--muted)">monitoring {len(monitoring)} · señales {len(signals)} · historial {len(history)} · cuarentena {len(quarantine)}</span>
</div>

{filters_html}

<section>
  <div class="shead"><h2>Monitoreo</h2><span class="n">{len(monitoring)} tarjetas</span>
  <span class="hint">clic en una tarjeta → estado del motor (sin probabilidad)</span></div>
  {monitoreo_html}
</section>

<section>
  <div class="shead"><h2>Señales</h2><span class="n">{len(signals)} forward activas</span></div>
  <div class="chips">{senales_html}</div>
</section>

<section>
  <div class="shead"><h2>Historial y métricas</h2><span class="n">{len(history)} cerradas · n={metrics.get("n")} · {metrics.get("total_r")}R</span></div>
  <div class="kpis">
    <div class="kpi"><span>n</span><b>{metrics.get("n")}</b></div>
    <div class="kpi"><span>W/L/BE</span><b>{metrics.get("wins")}/{metrics.get("losses")}/{metrics.get("be")}</b></div>
    <div class="kpi"><span>total R</span><b>{metrics.get("total_r")}</b></div>
    <div class="kpi"><span>PF</span><b>{metrics.get("profit_factor")}</b></div>
    <div class="kpi"><span>DD</span><b>{metrics.get("max_drawdown_r")}</b></div>
    <div class="kpi"><span>cuarentena</span><b>{len(quarantine)}</b></div>
  </div>
  {hist_table}
  <div style="margin:12px 0 6px">{quar_block}</div>
  <div style="margin-top:14px">{backtest_html}</div>
</section>

<section>
  <div class="shead"><h2>Análisis</h2><span class="n">{esc(analysis.get("video_id","—"))}</span>
  <span class="hint">lectura del video · no es predicción</span></div>
  <div class="chip" style="margin-bottom:8px"><b>{esc(analysis.get("titulo",""))}</b><br>
  <span style="color:var(--muted)">publicado {esc(str(analysis.get("publicado",""))[:16].replace("T"," "))} · {analysis.get("n_niveles")} niveles · {analysis.get("arriba")} arriba / {analysis.get("abajo")} abajo</span></div>
  <div class="chips">{niv_html}{esc_html}</div>
</section>

<footer>
  · El dashboard lee <code>daily_pilot/datos/dashboard_read_model.json</code> y no escribe trackers ni velas.<br>
  · Sin gráfico en esta página (la auditoría de velas, Etapa 3, es la única con canvas).<br>
  · <span style="color:var(--warn)">PAPER ONLY</span> — no ejecuta órdenes.
</footer>

<div id="modal-overlay" onclick="if(event.target.id==='modal-overlay')cerrarModal()">
  <div class="modal" onclick="event.stopPropagation()">
    <button class="modal-x" onclick="cerrarModal()" aria-label="Cerrar">×</button>
    <div id="modal-body"></div>
  </div>
</div>

<script id="RM" type="application/json">{embed_json}</script>
<script>
(function(){{
  var RM = JSON.parse(document.getElementById("RM").textContent);
  var SETUPS = (function(){{
    var m = {{}}, mon = RM.monitoring || [];
    mon.forEach(function(c){{(c.setups||[]).forEach(function(s){{
      m[c.par + "|" + s.id] = s;
    }});}});
    return m;
  }})();
  function cerrarModal(){{
    var o = document.getElementById("modal-overlay");
    if(o){{o.classList.remove("open");document.body.style.overflow="";}}
  }}
  window.cerrarModal = cerrarModal;
  document.getElementById("filtros").addEventListener("click", function(e){{
    var b = e.target.closest(".filtro"); if(!b) return;
    var cat = b.getAttribute("data-cat");
    document.querySelectorAll(".filtro").forEach(function(x){{x.classList.remove("active");}});
    b.classList.add("active");
    document.querySelectorAll(".grupo").forEach(function(g){{
      var gc = g.getAttribute("data-grupo");
      g.style.display = (cat==="ALL" || gc===cat) ? "" : "none";
    }});
  }});
  document.addEventListener("click", function(ev){{
    var card = ev.target.closest(".mcard"); if(!card) return;
    ev.preventDefault();
    var key = card.getAttribute("data-key");
    var s = SETUPS[key];
    var body = document.getElementById("modal-body");
    if(!s){{
      body.innerHTML = "<p>Sin setup para esta tarjeta.</p>";
    }} else {{
      var pr = s.plan_reproducible;
      body.innerHTML = "<h3>" + (s.display||s.par) + " · " + (s.estrategia_label||s.estrategia||"") + "</h3>" +
        "<div class=\\"kv\\">" +
        "<span>estado motor</span><b>" + (s.estado||"—") + "</b>" +
        "<span>dirección</span><b>" + (s.direccion||"—") + "</b>" +
        "<span>TF</span><b>" + (s.tf||"—") + " / conf " + (s.tf_confirmacion||"—") + " / stop " + (s.tf_stop||"—") + "</b>" +
        "<span>nivel</span><b>" + (s.nivel==null?"—":Number(s.nivel).toFixed(6)) + "</b>" +
        "<span>nivel_ts</span><b>" + (s.nivel_ts?s.nivel_ts:"—") + "</b>" +
        "<span>vela_confirmacion_ts</span><b>" + (s.vela_confirmacion_ts?s.vela_confirmacion_ts:"—") + "</b>" +
        "<span>cierre_confirmacion</span><b>" + (s.cierre_confirmacion==null?"—":Number(s.cierre_confirmacion).toFixed(6)) + "</b>" +
        "<span>regla</span><b>" + (s.regla||"—") + "</b>" +
        "<span>regla_version</span><b>" + (s.regla_version||"—") + "</b>" +
        "<span>data_hash</span><b>" + (s.data_hash||"—") + "</b>" +
        "<span>plan_reproducible</span><b>" + (pr===null?"—":(pr?"true":"false")) + "</b>" +
        (s.plan_nota ? "<span>plan_nota</span><b>" + s.plan_nota + "</b>" : "") +
        "<span>modo</span><b>" + (s.modo||"—") + "</b>" +
        "</div>";
    }}
    var o = document.getElementById("modal-overlay");
    if(o){{o.classList.add("open");document.body.style.overflow="hidden";}}
  }});
  document.addEventListener("keydown", function(e){{ if(e.key==="Escape") cerrarModal(); }});
}})();
</script>
</body></html>"""

    tmp = OUT.with_suffix(".html.tmp")
    tmp.write_text(doc, encoding="utf-8")
    tmp.replace(OUT)
    print(f"-> {OUT} ({len(doc)} B) monitoring={len(monitoring)} señales={len(signals)} historial={len(history)} cuarentena={len(quarantine)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(render())
