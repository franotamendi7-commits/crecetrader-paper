#!/usr/bin/env python3
"""Renderiza daily_pilot/dashboard/tablero_carry.html desde datos/paper/monthly.csv.
Autocontenido (sin JS ni fetch): se abre con file:// y muestra todo.
Uso: python3 scripts/render_carry_tablero.py"""
import csv, os, html

BASE = os.path.expanduser("~/YouTubeTradingAgent/daily_pilot")
CSV = os.path.join(BASE, "datos/paper/monthly.csv")
OUT = os.path.join(BASE, "dashboard/tablero_carry.html")

rows = []
with open(CSV, newline="") as fh:
    for d in csv.DictReader(fh):
        rows.append({
            "month": d["month"],
            "nav": float(d["nav"]),
            "cost": float(d["cost"]),
            "fund": float(d["funding_pnl"]),
            "price": float(d["price_pnl"]),
            "total": float(d["total_pnl"]),
            "long": float(d["long_pnl"]),
            "short": float(d["short_pnl"]),
            "flong": float(d["funding_long"]),
            "fshort": float(d["funding_short"]),
        })

initial = rows[0]["nav"] - rows[0]["total"]
final = rows[-1]["nav"]
sum_fund = sum(r["fund"] for r in rows)
sum_price = sum(r["price"] for r in rows)
sum_cost = sum(r["cost"] for r in rows)
sum_total = sum(r["total"] for r in rows)
sum_long = sum(r["long"] for r in rows)
sum_short = sum(r["short"] for r in rows)
ret = (final / initial - 1) * 100

def fmt(x, sign=True):
    s = f"{x:+,.2f}" if sign else f"{x:,.2f}"
    return s

def cls(x):
    return "pos" if x > 0 else ("neg" if x < 0 else "")

# --- agregado anual ---
years = sorted({r["month"][:4] for r in rows})
annual = []
for y in years:
    rr = [r for r in rows if r["month"][:4] == y]
    annual.append({
        "year": y,
        "neto": sum(r["total"] for r in rr),
        "fund": sum(r["fund"] for r in rr),
        "price": sum(r["price"] for r in rr),
        "long": sum(r["long"] for r in rr),
        "short": sum(r["short"] for r in rr),
        "cost": sum(r["cost"] for r in rr),
    })

# --- gráfico de equity (SVG) ---
W, H = 960, 300
pad_l, pad_r, pad_t, pad_b = 56, 16, 16, 34
n = len(rows)
navs = [r["nav"] for r in rows]
lo = min(min(navs), initial)
hi = max(navs)
span = max(hi - lo, 1e-9)
def px(i):
    return pad_l + (W - pad_l - pad_r) * (i / max(n - 1, 1))
def py(v):
    return H - pad_b - (H - pad_t - pad_b) * ((v - lo) / span)
pts = " ".join(f"{px(i):.1f},{py(r['nav']):.1f}" for i, r in enumerate(rows))
area = f"{pad_l},{H - pad_b} " + pts + f" {W - pad_r},{H - pad_b}"
# grid lines
grid = ""
for k in range(5):
    v = lo + span * k / 4
    y = py(v)
    grid += f'<line x1="{pad_l}" y1="{y:.1f}" x2="{W-pad_r}" y2="{y:.1f}" class="grid"/>'
    grid += f'<text x="{pad_l-8}" y="{y+4:.1f}" class="axis" text-anchor="end">{v:,.0f}</text>'
# x labels: cada ~6 meses
xlab = ""
for i, r in enumerate(rows):
    if i % 6 == 0 or i == n - 1:
        xlab += f'<text x="{px(i):.1f}" y="{H-12}" class="axis" text-anchor="middle">{r["month"]}</text>'
# start marker
start_y = py(initial)
svg = f'''<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Equidad del paper">
  <style>
    .grid {{ stroke:#e3e6ea; stroke-width:1; }}
    .axis {{ font-size:11px; fill:#5b6470; }}
    .area {{ fill:rgba(26,127,55,.10); }}
    .line {{ fill:none; stroke:#1a7f37; stroke-width:2.2; stroke-linejoin:round; }}
    .end {{ fill:#1a7f37; }}
  </style>
  {grid}
  <polygon class="area" points="{area}"/>
  <polyline class="line" points="{pts}"/>
  <circle cx="{px(0):.1f}" cy="{start_y:.1f}" r="3.5" class="end"/>
  <text x="{px(0):.1f}" y="{start_y-8:.1f}" class="axis" text-anchor="middle">inicio {initial:,.0f}</text>
  <circle cx="{px(n-1):.1f}" cy="{py(final):.1f}" r="4" class="end"/>
  <text x="{px(n-1):.1f}" y="{py(final)-10:.1f}" class="axis" text-anchor="middle">final {final:,.2f}</text>
  {xlab}
</svg>'''

# --- tablero anual ---
def tr_year(a):
    return (f"<tr><td class='b'>{a['year']}</td>"
            f"<td class='{cls(a['neto'])}'>{fmt(a['neto'])}</td>"
            f"<td class='{cls(a['fund'])}'>{fmt(a['fund'])}</td>"
            f"<td class='{cls(a['price'])}'>{fmt(a['price'])}</td>"
            f"<td class='{cls(a['long'])}'>{fmt(a['long'])}</td>"
            f"<td class='{cls(a['short'])}'>{fmt(a['short'])}</td>"
            f"<td class='{cls(a['cost'])}'>{fmt(a['cost'], sign=False)}</td></tr>")
annual_rows = "".join(tr_year(a) for a in annual)
annual_rows += (f"<tr class='tot'><td class='b'>Total</td>"
    f"<td class='{cls(sum_total)}'>{fmt(sum_total)}</td>"
    f"<td class='{cls(sum_fund)}'>{fmt(sum_fund)}</td>"
    f"<td class='{cls(sum_price)}'>{fmt(sum_price)}</td>"
    f"<td class='{cls(sum_long)}'>{fmt(sum_long)}</td>"
    f"<td class='{cls(sum_short)}'>{fmt(sum_short)}</td>"
    f"<td class='{cls(sum_cost)}'>{fmt(sum_cost, sign=False)}</td></tr>")

# --- tablero mensual ---
def tr_month(r):
    return (f"<tr><td class='b'>{r['month']}</td>"
            f"<td>{r['nav']:,.2f}</td>"
            f"<td class='{cls(r['fund'])}'>{fmt(r['fund'])}</td>"
            f"<td class='{cls(r['price'])}'>{fmt(r['price'])}</td>"
            f"<td class='{cls(r['total'])}'>{fmt(r['total'])}</td>"
            f"<td class='{cls(r['long'])}'>{fmt(r['long'])}</td>"
            f"<td class='{cls(r['short'])}'>{fmt(r['short'])}</td>"
            f"<td class='{cls(r['cost'])}'>{fmt(r['cost'], sign=False)}</td></tr>")
month_rows = "".join(tr_month(r) for r in rows)

today = __import__("datetime").date.today().isoformat()

doc = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Carry de funding · paper</title>
<style>
  :root {{ --fg:#1a1d21; --muted:#5b6470; --line:#e3e6ea; --card:#fff; --pos:#1a7f37; --neg:#b42318; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:24px; font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; color:var(--fg); background:#f6f7f9; }}
  .wrap {{ max-width:1080px; margin:0 auto; }}
  h1 {{ font-size:22px; margin:0 0 4px; }}
  .sub {{ color:var(--muted); margin:0 0 16px; }}
  .badge {{ display:inline-block; background:#fff4e0; color:#8a5a00; border:1px solid #f0d9a8; border-radius:999px; padding:3px 10px; font-size:12px; font-weight:600; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin:16px 0; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px; }}
  .k .l {{ font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.03em; }}
  .k .v {{ font-size:22px; font-weight:700; margin-top:4px; }}
  .pos {{ color:var(--pos); }} .neg {{ color:var(--neg); }}
  h2 {{ font-size:17px; margin:28px 0 10px; }}
  .chart {{ width:100%; height:auto; display:block; background:var(--card); border:1px solid var(--line); border-radius:12px; }}
  table {{ width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--line); border-radius:12px; overflow:hidden; }}
  th, td {{ padding:8px 10px; text-align:right; border-bottom:1px solid var(--line); font-variant-numeric:tabular-nums; }}
  th:first-child, td:first-child {{ text-align:left; }}
  thead th {{ background:#f0f2f5; font-size:12px; text-transform:uppercase; letter-spacing:.03em; color:var(--muted); position:sticky; top:0; }}
  tbody tr:last-child td {{ border-bottom:0; }}
  tr.tot td {{ font-weight:700; background:#f0f2f5; }}
  td.b {{ font-weight:600; }}
  .note {{ color:var(--muted); font-size:13px; margin:8px 0 0; }}
  .plan {{ background:#eef4ff; border:1px solid #c9d8f5; border-radius:12px; padding:14px 16px; margin:16px 0; }}
  .plan ul {{ margin:8px 0 0 18px; padding:0; }}
  details {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 16px; margin-top:16px; }}
  summary {{ cursor:pointer; font-weight:600; }}
  .scroll {{ max-height:420px; overflow:auto; border:1px solid var(--line); border-radius:12px; }}
  footer {{ color:var(--muted); font-size:12px; margin:24px 0 8px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Carry de funding · paper (long/short k=5)</h1>
  <p class="sub">Generado {today} · señal = funding trailing 90d al cierre del mes previo · costo 5 bps por turnover · sin apalanc (gross 1x) <span class="badge">PAPER_ONLY</span></p>

  <div class="grid">
    <div class="card k"><div class="l">Capital inicial</div><div class="v">{initial:,.2f}</div></div>
    <div class="card k"><div class="l">Equity final</div><div class="v">{final:,.2f}</div></div>
    <div class="card k"><div class="l">Retorno total</div><div class="v {cls(ret)}">{ret:+.1f}%</div></div>
    <div class="card k"><div class="l">Funding acum.</div><div class="v {cls(sum_fund)}">{fmt(sum_fund)}</div></div>
    <div class="card k"><div class="l">Precio neto</div><div class="v {cls(sum_price)}">{fmt(sum_price)}</div></div>
    <div class="card k"><div class="l">Costos</div><div class="v">{fmt(sum_cost, sign=False)}</div></div>
    <div class="card k"><div class="l">Neto total</div><div class="v {cls(sum_total)}">{fmt(sum_total)}</div></div>
  </div>

  <h2>Equidad del paper</h2>
  {svg}
  <p class="note">Long precio {fmt(sum_long)} · Short precio {fmt(sum_short)} · Funding {fmt(sum_fund)} · Costos {fmt(sum_cost, sign=False)} → neto {fmt(sum_total)}.</p>

  <h2>Resumen anual</h2>
  <table>
    <thead><tr><th>Año</th><th>NETO</th><th>Funding</th><th>Precio</th><th>Long</th><th>Short</th><th>Costos</th></tr></thead>
    <tbody>{annual_rows}</tbody>
  </table>
  <p class="note">El <b>short</b> pesa: pierde en bull (−764/−229/−308 en 2021/2023/2024) y gana en bear (+182/+279 en 2022/2025). El neto de cada año = long + short + funding − costos.</p>

  <div class="plan">
    <b>Plan de asignación (acordado)</b>
    <ul>
      <li><b>~500 USDT en Earn</b> — pasivo, sin riesgo de precio si es stablecoin.</li>
      <li><b>~500 USDT para funding en futuros</b> — en <b>paper</b> hasta autorización real.</li>
    </ul>
    <p class="note" style="margin:8px 0 0">Ojo: Binance Earn ≠ funding de futuros. Earn paga su rendimiento pasivo; el funding de futuros requiere posiciones long/short y tiene riesgo de precio (no se puede aislar “solo funding” del perp). Live: requiere cuenta/API real, permiso de short y autorización explícita. Hoy PAPER_ONLY.</p>
  </div>

  <h2>Mensual <span class="note">({len(rows)} meses)</span></h2>
  <details open>
    <summary>Ver tabla mensual completa</summary>
    <div class="scroll" style="margin-top:10px">
      <table>
        <thead><tr><th>Mes</th><th>Equity</th><th>Funding</th><th>Precio</th><th>Total</th><th>Long</th><th>Short</th><th>Costos</th></tr></thead>
        <tbody>{month_rows}</tbody>
      </table>
    </div>
  </details>

  <footer>
    PAPER_ONLY — ejecución simulada, sin dinero real. Nada commiteado/pusheado sin autorización.<br>
    Regenerar: <code>python3 daily_pilot/scripts/carry_agent.py --start 2021-01 --end 2026-11 --capital 500 &amp;&amp; python3 daily_pilot/scripts/render_carry_tablero.py</code>
  </footer>
</div>
</body>
</html>
"""

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as fh:
    fh.write(doc)
print(f"tablero -> {OUT} ({len(rows)} meses, final {final:.2f})")