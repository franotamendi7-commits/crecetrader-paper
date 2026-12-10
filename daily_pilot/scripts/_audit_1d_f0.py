import json, glob, os
from datetime import datetime, timezone

VELAS = os.path.expanduser('~/YouTubeTradingAgent/daily_pilot/datos/velas')

def audit(path):
    try:
        d = json.load(open(path))
    except Exception as e:
        return ('ERR_PARSE', str(e))
    v = d['velas'] if isinstance(d, dict) else d
    if not v:
        return ('EMPTY', 0)
    ts = sorted([x['ts'] for x in v])
    n = len(ts)
    t0 = datetime.fromtimestamp(ts[0]/1000, tz=timezone.utc)
    t1 = datetime.fromtimestamp(ts[-1]/1000, tz=timezone.utc)
    day = 86400000
    gaps = [(i, (ts[i]-ts[i-1])//day) for i in range(1, n) if ts[i]-ts[i-1] > 2*day]
    # cobertura 2024-01-01 .. 2026-12-10
    start2024 = int(datetime(2024,1,1,tzinfo=timezone.utc).timestamp()*1000)
    end2026 = int(datetime(2026,12,10,tzinfo=timezone.utc).timestamp()*1000)
    has2024 = ts[0] <= start2024 + day
    upto2026 = ts[-1] >= end2026 - 2*day
    # meses con datos
    months = set(datetime.fromtimestamp(t/1000, tz=timezone.utc).strftime('%Y-%m') for t in ts)
    n_months = len(months)
    return (n, t0.strftime('%Y-%m-%d'), t1.strftime('%Y-%m-%d'), len(gaps), has2024, upto2026, n_months, gaps[:5])

print(f'{"par":<12}{"n":>6} {"desde":>11} {"hasta":>11} {"gaps":>4} {"desde<=2024":>11} {"hasta2026":>9} {"meses":>5}')
rows = []
for f in sorted(glob.glob(f'{VELAS}/*_1d.json')):
    par = os.path.basename(f).replace('_1d.json','')
    r = audit(f)
    if isinstance(r[0], str):
        print(f'{par:<12} {r[0]} {r[1]}')
        continue
    n,t0,t1,ng,has24,up26,nm,gd = r
    rows.append((par,n,t0,t1,ng,has24,up26,nm))
    print(f'{par:<12}{n:>6} {t0:>11} {t1:>11} {ng:>4} {str(has24):>11} {str(up26):>9} {nm:>5}')

# resumen
clean = [r for r in rows if r[4]==0 and r[3]==1]
stubs = [r for r in rows if r[1]<=5]
short_hist = [r for r in rows if r[5]==False]  # no cubren desde 2024
print(f'\n--- RESUMEN ---')
print(f'total _1d.json: {len(rows)}')
print(f'limpios (0 gaps): {len([r for r in rows if r[4]==0])}')
print(f'stubs (n<=5): {[(r[0],r[1]) for r in stubs]}')
print(f'con gaps (>2d): {[(r[0],r[4]) for r in rows if r[4]>0]}')
print(f'cubren 2024-01 y llegan a 2026-12: {len([r for r in rows if r[5] and r[6]])}')
print(f'NO cubren desde 2024 (historia corta): {[(r[0],r[2],r[3],r[7]) for r in rows if not r[5]]}')
print(f'no llegan a 2026-12-08: {[(r[0],r[3]) for r in rows if not r[6]]}')