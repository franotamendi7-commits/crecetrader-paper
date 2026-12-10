#!/usr/bin/env python3
"""Descarga funding history (Binance USD-M, /fapi/v1/fundingRate, 8h) para el universo de pares.
Paginado con limit=1000, backoff en 429/418. Guarda datos/funding/{SYM}_funding.json
[{t_ms, rate, mark}] . rate es string en la API -> float. Re-ejecutable por simbolo."""
import json, os, glob, time, datetime, urllib.request, urllib.error

VELAS = os.path.expanduser("~/YouTubeTradingAgent/daily_pilot/datos/velas")
OUT   = os.path.expanduser("~/YouTubeTradingAgent/daily_pilot/datos/funding")
BASE  = "https://fapi.binance.com/fapi/v1/fundingRate"
START = int(datetime.datetime(2019,9,1,tzinfo=datetime.timezone.utc).timestamp()*1000)
os.makedirs(OUT, exist_ok=True)

def get(url, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
            return json.load(urllib.request.urlopen(req, timeout=25))
        except urllib.error.HTTPError as e:
            if e.code in (418,429) and i < tries-1:
                time.sleep(int(e.headers.get("Retry-After", 5))*(i+1)); continue
            if i == tries-1: raise
            time.sleep(2*(i+1))
        except Exception:
            if i == tries-1: raise
            time.sleep(2*(i+1))

def download(symbol):
    out=[]; cursor=START; now=int(datetime.datetime.now(datetime.timezone.utc).timestamp()*1000)
    while cursor < now:
        url = f"{BASE}?symbol={symbol}&startTime={cursor}&endTime={now}&limit=1000"
        d = get(url)
        if not d: break
        for x in d:
            out.append({"t": int(x["fundingTime"]), "rate": float(x["fundingRate"])})
        if len(d) < 1000: break
        cursor = int(d[-1]["fundingTime"]) + 1
    # dedupe + sort por t
    seen={}
    for x in out: seen[x["t"]]=x["rate"]
    rows=[{"t":t,"rate":r} for t,r in sorted(seen.items())]
    path=os.path.join(OUT, f"{symbol}_funding.json")
    json.dump({"symbol":symbol,"start":"2019-09-01","n":len(rows),
              "first":rows[0]["t"] if rows else None,"last":rows[-1]["t"] if rows else None,
              "funding":rows}, open(path,"w"))
    return rows

symbols=[os.path.basename(f).replace("_1d.json","") for f in glob.glob(VELAS+"/*_1d.json")]
symbols=[s for s in symbols if "SUSDT" not in s]
print(f"symbols={len(symbols)} start=2019-09-01")
allok=0
for i,s in enumerate(symbols,1):
    try:
        rows=download(s)
        if rows:
            import statistics
            mean=statistics.mean(r["rate"] for r in rows)
            ann=mean*3*365*100  # 3 funding/dia * 365 * 100 (porcentaje anual aproximado)
            print(f"[{i:2d}/{len(symbols)}] {s:12s} n={len(rows):5d} {datetime.datetime.fromtimestamp(rows[0]['t']/1000,datetime.timezone.utc).date()}..{datetime.datetime.fromtimestamp(rows[-1]['t']/1000,datetime.timezone.utc).date()} mean={mean*100:+.4f}%/8h ann~{ann:+.1f}%")
            allok+=1
        else:
            print(f"[{i:2d}/{len(symbols)}] {s:12s} EMPTY (sin historial futures?)")
    except Exception as e:
        print(f"[{i:2d}/{len(symbols)}] {s:12s} ERROR {e}")
print(f"DONE ok={allok}/{len(symbols)} -> {OUT}")
