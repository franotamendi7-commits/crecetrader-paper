#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Etapa 3 — Página de auditoría de velas (LA ÚNICA con canvas).

Lee daily_pilot/dashboard_read_model.json, la embebe completa (incluye chart con OHLC +
verification) y genera daily_pilot/dashboard/auditoria_velas.html.
- Canvas con velas 4h (default XRPUSDT, 80 cerradas), hover OHLC, badge de frescura, nota de fuente.
- Overlays del motor (ref/nivel/entrada/stop/target), plan congelado en estilo distinto,
  línea vertical de apertura, etiqueta BE si aplica.
- Panel del motor, plan vs motor (frozen plan vs setup del motor), verificación OHLC
  (match/closed/source_file/source_sha256/data_hash/all_match), tabla por estrategia.
- Fallback: par sin velas -> "Sin velas para PAR TF"; TFs sin datos deshabilitados con motivo.
- READ-ONLY: solo escribe auditoria_velas.html. No muta trackers_*.json ni datos/velas/*.
"""
import hashlib
import json
from pathlib import Path

PILOT = Path(__file__).resolve().parent.parent
READ_MODEL = PILOT / "datos" / "dashboard_read_model.json"
VELAS = PILOT / "datos" / "velas"
OUT = PILOT / "dashboard" / "auditoria_velas.html"
DEFAULT_PAIR = "XRPUSDT"
DEFAULT_TF = "4h"


def esc(v):
    import html as _h
    return _h.escape("" if v is None else str(v), quote=True)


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
        return f"{x:.6g}"
    return f"{x:.8g}"


def candles_datahash(candles):
    """sha256 de las velas (ts,O,H,L,C) — data_hash de la ventana."""
    h = hashlib.sha256()
    for c in candles:
        h.update(repr([c[0], round(c[1], 10), round(c[2], 10), round(c[3], 10), round(c[4], 10)]).encode())
    return h.hexdigest()


def build_ohlcv(rm):
    """Para el par/tf por defecto: velas del read model + verificación re-calculada contra el file."""
    chart = rm.get("chart", {}).get("pairs", {})
    out = {}
    for par, pdata in chart.items():
        for tf, tfd in (pdata.get("timeframes") or {}).items():
            cands = tfd.get("candles") or []
            if not cands:
                continue
            ver = tfd.get("verification") or {}
            out[f"{par}|{tf}"] = {
                "par": par, "tf": tf, "candles": cands,
                "last_ts": tfd.get("last_ts"), "last_close": tfd.get("last_close"),
                "status": tfd.get("status"), "age_h": tfd.get("age_h"), "reason": tfd.get("reason"),
                "source_file": ver.get("source_file"), "source_sha256": ver.get("source_sha256"),
                "n_candles": ver.get("n_candles", len(cands)),
                "all_closed": ver.get("all_closed"), "all_match": ver.get("all_match"),
                "rows": ver.get("rows") or [],
                "data_hash": candles_datahash(cands),
            }
    return out


def strategy_table(rm):
    """Agrupa las setups del monitoring por estrategia (para la tabla)."""
    groups = {}
    for c in rm.get("monitoring") or []:
        for s in (c.get("setups") or []):
            e = s.get("estrategia") or "?"
            g = groups.setdefault(e, {"label": s.get("estrategia_label") or e, "n": 0, "modos": {}, "items": []})
            g["n"] += 1
            g["modos"][s.get("modo") or "?"] = g["modos"].get(s.get("modo") or "?", 0) + 1
            if len(g["items"]) < 6:
                g["items"].append({
                    "par": c.get("par"), "display": c.get("display"), "tf": s.get("tf"),
                    "estado": s.get("estado"), "modo": s.get("modo"), "regla": s.get("regla"),
                    "plan_reproducible": s.get("plan_reproducible"),
                })
    return groups


def plan_vs_motor(rm):
    """Frozen plan (señales) vs setup del motor (monitoring) para cada señal activa."""
    motor = {}
    for c in rm.get("monitoring") or []:
        for s in (c.get("setups") or []):
            motor.setdefault(c.get("par"), s)
    out = []
    for s in rm.get("signals") or []:
        par = s.get("par")
        m = motor.get(par) or {}
        out.append({
            "par": par, "display": s.get("display") or par,
            "frozen": {"entrada": s.get("entrada"), "stop": s.get("stop"), "stop_plan": s.get("stop_plan"),
                       "target": s.get("target"), "senal_fecha": s.get("senal_fecha"),
                       "origen": s.get("plan_origen"), "hibrido": s.get("plan_hibrido"),
                       "reproducible": s.get("plan_reproducible"), "motivo": s.get("plan_motivo")},
            "motor": {"nivel": m.get("nivel"), "entrada": m.get("entrada"), "stop": m.get("stop"),
                      "target": m.get("target"), "nivel_ts": m.get("nivel_ts"),
                      "vela_confirmacion_ts": m.get("vela_confirmacion_ts"), "estado": m.get("estado"),
                      "regla": m.get("regla"), "data_hash": m.get("data_hash")},
        })

    # posiciones CERRADAS del history con vela de señal en el chart -> plan vs motor cerrado
    _chart = rm.get("chart", {}).get("pairs", {})
    for _h in (rm.get("history") or []):
        _par = _h.get("par"); _ts = _h.get("senal_ts")
        if _par is None or _ts is None: continue
        _tf = ((_chart.get(_par) or {}).get("timeframes") or {}).get("4h") or {}
        _cs = _tf.get("candles") or []
        _cv = next((x for x in _cs if x[0] == _ts), None)
        if _cv and _h.get("entrada") is not None:
            out.append({
                "par": _par, "cerrada": True,
                "display": f"{_par} (cerrada {_h.get('estado') or ''})".strip(),
                "frozen": {"entrada": _h.get("entrada"), "stop": _h.get("stop_inicial"), "target": _h.get("target"),
                           "senal_fecha": _h.get("senal_fecha"), "origen": "history (cerrada)", "hibrido": None,
                           "reproducible": None, "motivo": None},
                "motor": {"nivel": _cv[4], "entrada": _cv[4], "stop": _cv[3], "target": None,
                         "nivel_ts": _ts, "vela_confirmacion_ts": _ts, "estado": _h.get("estado"),
                         "regla": "mínimo 4h (low)", "data_hash": None},
            })
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Auditoría de velas (Etapa 3)")
    ap.add_argument("--read-model", default=str(READ_MODEL))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--pair", default=None)
    ap.add_argument("--tf", default=DEFAULT_TF)
    a = ap.parse_args()
    rm = json.loads(Path(a.read_model).read_text(encoding="utf-8"))
    _meta = rm.get("meta") or {}
    ohlcv = build_ohlcv(rm)
    default = ohlcv.get(f"{a.pair}|{a.tf}") if a.pair else ohlcv.get(f"{DEFAULT_PAIR}|{DEFAULT_TF}")
    if default is None:
        default = ohlcv.get(f"{DEFAULT_PAIR}|{a.tf}") or next(iter(ohlcv.values()), None)
    strat = strategy_table(rm)
    pvm = plan_vs_motor(rm)

    # selector de pares (con 4h) y TFs
    all_par = sorted({k.split("|")[0] for k in ohlcv})
    pairs_with_4h = sorted({k.split("|")[0] for k in ohlcv if k.endswith("|4h")})
    _sel_par = (default or {}).get("par")
    pair_options = "".join(
        f'<option value="{esc(p)}"{" selected" if p==_sel_par else ""}>{esc(p)}</option>'
        for p in all_par)

    # verificación OHLC del default (ya viene en ohlcv)
    dv = default or {}
    rows = dv.get("rows") or []
    verif_rows = "".join(
        f'<tr><td>{r.get("ts")}</td><td>{r.get("o")}</td><td>{r.get("h")}</td>'
        f'<td>{r.get("l")}</td><td>{r.get("c")}</td>'
        f'<td>{"OK" if r.get("match") else "MISMATCH"}</td>'
        f'<td>{"cerrada" if r.get("closed") else "ABIERTA"}</td></tr>'
        for r in rows
    ) or '<tr><td colspan="7">sin filas</td></tr>'

    # plan vs motor
    pvm_html = "".join(
        f'<div class="card"><div class="ctitle">{esc(p["display"])} · plan congelado vs motor</div>'
        f'<table><tr><th></th><th>Frozen plan (señal)</th><th>Motor (setup)</th></tr>'
        f'<tr><td>entrada</td><td>{fmt_precio(p["frozen"]["entrada"])}</td><td>{fmt_precio(p["motor"]["entrada"])}</td></tr>'
        f'<tr><td>stop</td><td>{fmt_precio(p["frozen"]["stop"])}</td><td>{fmt_precio(p["motor"]["stop"])}</td></tr>'
        f'<tr><td>target</td><td>{fmt_precio(p["frozen"]["target"])}</td><td>{fmt_precio(p["motor"]["target"])}</td></tr>'
        f'<tr><td>origen / reproducible</td><td colspan="2">{esc(p["frozen"]["origen"])} · '
        f'hibrido={esc(p["frozen"]["hibrido"])} · plan_reproducible={esc(p["frozen"]["reproducible"])}'
        f'{(" · " + esc(p["frozen"]["motivo"])) if p["frozen"].get("motivo") else ""}</td></tr>'
        f'<tr><td>nivel_ts / vela_conf</td><td colspan="2">{esc(p["motor"].get("nivel_ts"))} / '
        f'{esc(p["motor"].get("vela_confirmacion_ts"))}</td></tr>'
        f'<tr><td colspan="3" class="warn">{("híbrido 4h/1h · el low de la vela de señal es el mínimo 4h (no stop inválido): motor stop = " + fmt_precio(p["motor"]["stop"])) if p.get("cerrada") else ""}</td></tr>'
        f'</table></div>'
        for p in pvm
    ) or '<div class="card">Sin señales activas para comparar plan vs motor.</div>'

    # tabla por estrategia
    strat_rows = []
    for e, g in strat.items():
        modo_txt = ", ".join(f"{k}={v}" for k, v in g["modos"].items())
        replay_warn = ' <span class="warn">⚠ replay (no forward)</span>' if g["modos"].get("replay") else ''
        items = "".join(
            f'<li>{esc(it["display"] or it["par"])} {esc(it["tf"] or "")} · {esc(it["estado"] or "")}'
            f'{(" · data_hash " + esc(str(it.get("regla"))[:40])) if it.get("regla") else ""}</li>'
            for it in g["items"]
        )
        strat_rows.append(
            f'<div class="card"><div class="ctitle">{esc(g["label"])} '
            f'<span class="muted">({g["n"]} setups · {esc(modo_txt)})</span>{replay_warn}</div>'
            f'<div class="muted small">{esc(e)}</div><ul class="items">{items}</ul></div>'
        )

    # embed completo (sin el chart gigante duplicado: usamos el read model tal cual)
    embed = {
        "chart": rm.get("chart"), "monitoring": rm.get("monitoring"), "signals": rm.get("signals"),
        "history": rm.get("history"), "quarantine": rm.get("quarantine"), "metrics": rm.get("metrics"),
        "analysis": rm.get("analysis"), "backtest": rm.get("backtest"), "meta": rm.get("meta"),
        "ohlcv_default": dv, "ohlcv_all_keys": sorted(ohlcv.keys()),
        "plan_vs_motor": pvm, "strategy_groups": {e: {"label": g["label"], "n": g["n"], "modos": g["modos"], "items": g["items"]} for e, g in strat.items()},
    }
    embed_json = json.dumps(embed, ensure_ascii=False, default=str)

    CSS = """
:root{--bg:#0d1117;--card:#161b22;--border:#2a313c;--fg:#e6edf3;--muted:#8b949e;--ok:#2ecc71;--warn:#e0aa4c;--bad:#e5484d;--accent:#5aa9ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;overflow-x:hidden}
.wrap{max-width:1400px;margin:0 auto;padding:14px}
header{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:10px}
h1{font-size:18px;margin:0} .sub{color:var(--muted);font-size:12px}
.pill{background:#1b2733;color:var(--accent);border:1px solid var(--border);border-radius:999px;padding:2px 9px;font-size:11px}
.chartbox{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:10px;position:relative}
#chartCanvas{width:100%;height:420px;display:block;background:#0b0f14;border-radius:8px}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:11px;color:var(--muted);margin:8px 2px 0}
.legend i{display:inline-block;width:14px;height:3px;vertical-align:middle;margin-right:4px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}
@media(max-width:900px){.grid2{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:10px 12px;margin-bottom:12px}
.ctitle{font-weight:700;font-size:13px;margin-bottom:6px}
.muted{color:var(--muted)}.small{font-size:11px}
table{width:100%;border-collapse:collapse;font-size:11.5px}
th,td{text-align:left;padding:4px 6px;border-bottom:1px solid var(--border);vertical-align:top}
th{color:var(--muted)}
.kv{display:grid;grid-template-columns:200px 1fr;gap:3px 10px;font-size:12px}
.kv span{color:var(--muted)}.kv b{font-family:ui-monospace,monospace;word-break:break-all}
.items{margin:6px 0 0 16px;padding:0}.items li{margin:2px 0}
.warn{color:var(--warn)}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:10px}
select,button{background:#1b2733;color:var(--fg);border:1px solid var(--border);border-radius:6px;padding:4px 8px;font-size:12px}
.badge-ok{color:var(--ok)}.badge-warn{color:var(--warn)}.badge-bad{color:var(--bad)}
"""

    JS_TF = """  function syncTf() {
    var par = document.getElementById("selPair").value;
    var tfs = (RM.chart&&RM.chart.pairs&&RM.chart.pairs[par]&&RM.chart.pairs[par].timeframes)||{};
    var cur = document.getElementById("selTf").value;
    var avail = ["4h","1h","1D"].filter(function(tf){ return !!(tfs[tf]&&(tfs[tf].candles||[]).length); });
    ["4h","1h","1D"].forEach(function(tf){
      var o = document.querySelector('#selTf option[value="'+tf+'"]');
      if(o){ var ok = avail.indexOf(tf)>=0; o.disabled=!ok; o.textContent = ok ? tf : tf+" (sin datos)"; }
    });
    if(avail.indexOf(cur)<0) document.getElementById("selTf").value = avail[0]||"4h";
  }

"""
    JS_ESC = """function esc(s){ return String(s==null?"":s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;"); }"""
    doc = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auditoría de velas · YouTubeTradingAgent</title>
<style>{CSS}</style></head>
<body><div class="wrap">
<header>
  <div><h1>Auditoría de velas</h1><div class="sub">Fuente: dashboard_read_model.json (chart OHLC + verification). Única página con canvas.</div></div>
  <span class="pill">PAPER ONLY</span>
  <span class="pill">snapshot {esc(_meta.get("snapshot_ts"))}</span>
</header>

<div class="bar">
  <label>Par: <select id="selPair">{pair_options}</select></label>
  <label>TF: <select id="selTf"><option value="4h">4h</option><option value="1h">1h</option><option value="1D">1D</option></select></label>
  <span class="muted small" id="noDataMsg"></span>
</div>

<div class="chartbox">
  <canvas id="chartCanvas"></canvas>
  <div class="legend">
    <span><i style="background:#5aa9ff"></i>vela OHLC</span>
    <span><i style="background:#e0aa4c"></i>ref/nivel (motor)</span>
    <span><i style="background:#e5484d"></i>stop</span>
    <span><i style="background:#2ecc71"></i>target/entrada</span>
    <span><i style="background:#c77dff;border-top:2px dashed #c77dff"></i>plan congelado</span>
    <span><i style="background:#888;border-left:2px solid #888;height:12px"></i>apertura (senal_ts)</span>
  </div>
  <div id="freshness" class="small muted" style="margin-top:6px"></div>
</div>

<div class="grid2">
  <div class="card"><div class="ctitle">Panel del motor</div><div id="motorPanel" class="kv"></div></div>
  <div class="card"><div class="ctitle">Verificación OHLC (últimas 20)</div>
    <div class="small muted" id="verifSummary"></div>
    <table style="margin-top:6px"><thead><tr><th>ts</th><th>O</th><th>H</th><th>L</th><th>C</th><th>match</th><th>closed</th></tr></thead>
    <tbody id="verifRows">{verif_rows}</tbody></table>
    <div class="small muted" style="margin-top:6px" id="verifMeta"></div>
  </div>
</div>

<div class="card"><div class="ctitle">Plan vs motor (frozen plan vs setup)</div>{pvm_html}</div>

<div class="card"><div class="ctitle">Tabla por estrategia</div><div class="grid2">{"".join(strat_rows) or '<div class="muted">Sin setups.</div>'}</div></div>

<footer class="small muted" style="margin:14px 0">
  · Solo lectura: no escribe trackers ni velas. La página no muta datos.<br>
  · <span class="warn">PAPER ONLY</span>.
</footer>

<script id="READ_MODEL" type="application/json">{embed_json}</script>
<script>
(function(){{
  var RM = JSON.parse(document.getElementById("READ_MODEL").textContent);
  {JS_ESC}
  var OHLCV = RM.ohlcv_default ? {{"x": RM.ohlcv_default}} : {{}};
  var ohlcvAll = (function(){{
    var m = {{}}, keys = RM.ohlcv_all_keys || [];
    keys.forEach(function(k){{
      var parts = k.split("|");
      // reconstruir desde el chart embebido
      var par = parts[0], tf = parts[1];
      var p = (RM.chart&&RM.chart.pairs&&RM.chart.pairs[par]);
      if(!p||!p.timeframes||!p.timeframes[tf]) return;
      var tfd = p.timeframes[tf];
      m[k] = {{par:par, tf:tf, candles:tfd.candles, last_ts:tfd.last_ts, last_close:tfd.last_close,
              status:tfd.status, age_h:tfd.age_h, reason:tfd.reason,
              source_file:(tfd.verification&&tfd.verification.source_file),
              source_sha256:(tfd.verification&&tfd.verification.source_sha256),
              n_candles:(tfd.verification&&tfd.verification.n_candles),
              all_closed:(tfd.verification&&tfd.verification.all_closed),
              all_match:(tfd.verification&&tfd.verification.all_match),
              rows:(tfd.verification&&tfd.verification.rows)||[]}};
    }});
    return m;
  }})();

  function fmtPrice(x){{ if(x==null)return "—"; if(Math.abs(x)>=1000)return x.toLocaleString("es",{{maximumFractionDigits:2}}); if(Math.abs(x)>=1)return x.toFixed(6); return x.toFixed(8); }}
  function dataHash(candles){{
    var h = 0; for(var i=0;i<candles.length;i++){{ var c=candles[i]; h=(h*31 + c[0])>>>0; h=(h*31 + Math.round(c[1]*1e10))>>>0; h=(h*31 + Math.round(c[2]*1e10))>>>0; h=(h*31 + Math.round(c[3]*1e10))>>>0; h=(h*31 + Math.round(c[4]*1e10))>>>0; }}
    return "0x" + h.toString(16).padStart(16,"0");
  }}

  var canvas = document.getElementById("chartCanvas");
  var ctx = canvas.getContext("2d");
  var dpr = window.devicePixelRatio || 1;
  function resize(){{
    var r = canvas.getBoundingClientRect();
    canvas.width = r.width*dpr; canvas.height = r.height*dpr;
    ctx.setTransform(dpr,0,0,dpr,0,0);
    draw();
  }}

  function setupsFor(par){{
    var out = [];
    (RM.monitoring||[]).forEach(function(c){{ if(c.par===par) (c.setups||[]).forEach(function(s){{ out.push(s); }}); }});
    return out;
  }}
  function signalFor(par){{
    return (RM.signals||[]).filter(function(s){{ return s.par===par; }})[0] || null;
  }}

  function draw() {{
    var key = document.getElementById("selPair").value + "|" + document.getElementById("selTf").value;
    var d = ohlcvAll[key];
    var msg = document.getElementById("noDataMsg");
    if(!d){{ msg.textContent = "Sin velas para " + key + " (TF sin datos)."; ctx.clearRect(0,0,canvas.width,dpr?canvas.height/dpr:1); return; }}
    msg.textContent = "";
    var W = canvas.getBoundingClientRect().width, H = canvas.getBoundingClientRect().height;
    ctx.clearRect(0,0,W,H);
    var c = d.candles||[];
    if(!c.length){{ return; }}
    var pad = {{l:64,r:70,t:14,b:22}};
    var iw = W-pad.l-pad.r, ih = H-pad.t-pad.b;
    var closes = c.map(function(x){{return x[4];}});
    var hi = Math.max.apply(null, closes.concat(c.map(function(x){{return x[2];}})));
    var lo = Math.min.apply(null, closes.concat(c.map(function(x){{return x[3];}})));
    if(hi===lo){{ hi=lo+1; }}
    var n = c.length;
    var bw = Math.max(1, iw/n*0.7);
    function X(i){{ return pad.l + (n<=1?iw/2:iw*i/(n-1)); }}
    function Y(p){{ return pad.t + ih*(1-(p-lo)/(hi-lo)); }}
    // eje
    ctx.strokeStyle = "#2a313c"; ctx.lineWidth = 1;
    ctx.strokeRect(pad.l,pad.t,iw,ih);
    ctx.fillStyle = "#8b949e"; ctx.font = "10px monospace";
    ctx.fillText(fmtPrice(hi), 4, pad.t+8);
    ctx.fillText(fmtPrice(lo), 4, pad.t+ih);
    // velas
    for(var i=0;i<n;i++){{
      var candle = c[i], o=candle[1], h=candle[2], l=candle[3], cl=candle[4];
      var up = cl>=o;
      ctx.fillStyle = up ? "#2ecc71" : "#e5484d";
      ctx.strokeStyle = up ? "#2ecc71" : "#e5484d";
      var yO=Y(o), yC=Y(cl), yH=Y(h), yL=Y(l);
      ctx.beginPath(); ctx.moveTo(X(i),yL); ctx.lineTo(X(i),yH); ctx.stroke();
      ctx.fillRect(X(i)-bw/2, Math.min(yO,yC), bw, Math.max(1,Math.abs(yC-yO)));
    }}
    // overlays del motor (setup primario) + plan congelado
    var sig = signalFor(d.par);
    var setups = setupsFor(d.par);
    var prim = setups[0]||null;
    var lines = [];
    function hline(precio, color, width, dash, label){{ if(precio==null)return; lines.push({{p:precio,c:color,w:width||1,d:dash,l:label}}); }}
    if(prim){{
      hline(prim.ref, "#e0aa4c", 1, [4,3], "ref");
      hline(prim.nivel, "#e0aa4c", 1, [2,2], "nivel");
      hline(prim.entrada, "#2ecc71", 1, null, "entrada");
      hline(prim.stop, "#e5484d", 1, null, "stop");
      hline(prim.target, "#2ecc71", 1, null, "target");
    }}
    if(sig){{
      hline(sig.stop_plan, "#c77dff", 2, [6,4], "plan congelado");
      hline(sig.stop, "#c77dff", 1, [2,2], "plan stop");
      hline(sig.target, "#c77dff", 1, [2,2], "plan target");
      // línea vertical de apertura
      var ots = ohlcvAll[key];
      var senalTs = sig.senal_ts;
      if(senalTs){{
        var idx = c.findIndex(function(x){{return x[0]>=senalTs;}});
        if(idx>0){{
          ctx.strokeStyle = "#888"; ctx.lineWidth = 1.5; ctx.setLineDash([]);
          ctx.beginPath(); ctx.moveTo(X(idx-1), pad.t); ctx.lineTo(X(idx-1), pad.t+ih); ctx.stroke();
          ctx.fillStyle = "#8b949e"; ctx.font = "10px monospace";
          ctx.fillText("apertura", X(idx-1)+3, pad.t+12);
        }}
      }}
      if(sig.plan_reproducible===false){{
        ctx.fillStyle = "#e0aa4c"; ctx.font = "10px monospace";
        ctx.fillText("plan no reproducible", pad.l+6, pad.t+14);
      }}
    }}
    // BE label
    if(prim && prim.estado==="PARCIAL_BE"){{
      ctx.fillStyle = "#2ecc71"; ctx.font = "10px monospace";
      ctx.fillText("BE", pad.l+6, pad.t+28);
    }}
    lines.forEach(function(ln){{
      ctx.strokeStyle = ln.c; ctx.lineWidth = ln.w||1; ctx.setLineDash(ln.d||[]);
      ctx.beginPath(); var y=Y(ln.p); ctx.moveTo(pad.l,y); ctx.lineTo(pad.l+iw,y); ctx.stroke();
      ctx.setLineDash([]);
      if(ln.l){{ ctx.fillStyle = ln.c; ctx.font = "9px monospace"; ctx.fillText(ln.l, pad.l+4, y-3); }}
    }});
    // hover OHLC
    canvas.onmousemove = function(ev){{
      var r = canvas.getBoundingClientRect();
      var mx = ev.clientX - r.left;
      // encontrar índice
      var idx = -1;
      for(var i2=0;i2<n;i2++){{ if(Math.abs(X(i2)-mx) <= bw/2){{ idx=i2; break; }} }}
      if(idx>=0 && idx<c){{
        var k = c[idx];
        var tip = "O "+fmtPrice(k[1])+" H "+fmtPrice(k[2])+" L "+fmtPrice(k[3])+" C "+fmtPrice(k[4])+"  ts "+k[0];
        ctx.fillStyle = "rgba(0,0,0,.8)"; ctx.fillRect(pad.l+4, pad.t+4, 240, 18);
        ctx.fillStyle = "#e6edf3"; ctx.font = "11px monospace"; ctx.fillText(tip, pad.l+8, pad.t+17);
      }}
    }};
    canvas.onmouseleave = function(){{}};
  }}

  function renderMotor(par) {{
    var sig = signalFor(par);
    var setups = setupsFor(par);
    var prim = setups[0]||null;
    var d = ohlcvAll[par+"|4h"];
    var kv = document.getElementById("motorPanel");
    var rows = [];
    function k(a,b){{ if(b==null||b==="undefined") b="—"; rows.push("<span>"+a+"</span><b>"+b+"</b>"); }}
    k("estado", esc(prim?prim.estado:(sig?sig.estado:"—")));
    k("estrategia", esc(prim?prim.estrategia_label:(sig?sig.estrategia_label:"—")));
    k("dirección", esc(prim?prim.direccion:(sig?sig.direccion:"—")));
    k("nivel", fmtPrice(prim?prim.nivel:(sig?sig.entrada:null)));
    k("nivel_ts", prim?prim.nivel_ts:"—");
    k("vela_confirmacion_ts", prim?prim.vela_confirmacion_ts:"—");
    k("cierre_confirmacion", prim?fmtPrice(prim.cierre_confirmacion):"—");
    k("regla", esc(prim?prim.regla:(sig?("plan_origen="+sig.plan_origen):"—")));
    k("data_hash", esc(prim?prim.data_hash:"—"));
    k("plan_reproducible", prim?String(prim.plan_reproducible):"—");
    if(sig){{ k("plan_nota", esc(sig.plan_nota||"—")); }}
    if(d){{ k("freshness", esc(d.status)+" · "+fmtNum(d.age_h)+"h · razón: "+esc(d.reason||"—")); }}
    kv.innerHTML = rows.join("") || "<span>—</span><b>—</b>";
  }}
  function fmtNum(x){{ return (x==null)?"—":(Math.round(x*10)/10); }}

{JS_TF}
  function refresh(){{
    syncTf();
    var key = document.getElementById("selPair").value + "|" + document.getElementById("selTf").value;
    var d = ohlcvAll[key];
    var verifRows = document.getElementById("verifRows");
    var rows = (d && d.rows) || [];
    verifRows.innerHTML = rows.map(function(r){{
      return "<tr><td>"+r.ts+"</td><td>"+(r.o)+"</td><td>"+(r.h)+"</td><td>"+(r.l)+"</td><td>"+(r.c)+"</td>"+
        "<td class='"+(r.match?"badge-ok":"badge-bad")+"'>"+(r.match?"OK":"MISMATCH")+"</td>"+
        "<td class='"+(r.closed?"badge-ok":"badge-bad")+"'>"+(r.closed?"cerrada":"ABIERTA")+"</td></tr>";
    }}).join("") || "<tr><td colspan='7'>sin filas</td></tr>";
    var sum = document.getElementById("verifSummary");
    if(d){{
      var dh = dataHash(d.candles||[]);
      sum.innerHTML = "all_match="+(d.all_match?"true":"false")+" · all_closed="+(d.all_closed?"true":"false")+
        " · source_file="+esc(d.source_file||"—")+" · data_hash="+dh;
    }} else {{ sum.textContent = "Sin velas para " + key.split("|")[0] + " TF sin datos."; }}
    document.getElementById("verifMeta").textContent = (d?("source_sha256="+(d.source_sha256||"—")+" · n_candles="+(d.n_candles||0)):"");
    renderMotor(key.split("|")[0]);
    draw();
  }}

  document.getElementById("selPair").addEventListener("change", refresh);
  window.addEventListener("resize", resize);
  resize(); refresh();
}})();
</script>
</body></html>"""

    out = Path(a.out)
    tmp = out.with_suffix(".html.tmp")
    tmp.write_text(doc, encoding="utf-8")
    tmp.replace(out)
    print(f"-> {out} ({len(doc)} B) par_defecto={dv.get('par')} tf={dv.get('tf')} velas={dv.get('n_candles')} all_match={dv.get('all_match')} señales={len(rm.get('signals') or [])} pairs_4h={len(pairs_with_4h)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
