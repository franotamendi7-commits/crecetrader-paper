#!/usr/bin/env python3
"""AGENTE PAPER - rebalanceo mensual del carry de funding (long k funding-bajo / short k funding-alto).
Cada mes: senal = funding trailing (90d) al cierre del mes anterior; reacomoda a pesos target (long +1/(2K),
short -1/(2K) del NAV), costos por turnover, acumula funding del mes, aplica retorno de precio; registra
statement mensual y equity. Ejecucion SIMULADA (paper) con datos de la API de Binance. Sin dinero real.
Uso: python scripts/carry_agent.py [--start 2021-01] [--end 2026-11] [--capital 500] [--k 5]"""
import json, os, glob, datetime, argparse, csv
import numpy as np
BASE=os.path.expanduser("~/YouTubeTradingAgent/daily_pilot")
FUND=os.path.join(BASE,"datos/funding"); VELAS=os.path.join(BASE,"datos/velas")
OUT=os.path.join(BASE,"datos/paper"); os.makedirs(OUT,exist_ok=True)

def months(s,e):
    out=[]; y,m=s
    while (y,m)<=e:
        out.append((y,m)); m+=1
        if m==13: y+=1; m=1
    return out
def mstart(m):
    y,m=m; return int(datetime.datetime(y,m,1,tzinfo=datetime.timezone.utc).timestamp()*1000)
def mend(m):
    y,m=m; ny,nm=(y+1,1) if m==12 else (y,m+1)
    return int(datetime.datetime(ny,nm,1,tzinfo=datetime.timezone.utc).timestamp()*1000)-1
def load_fund(sym):
    p=os.path.join(FUND,f"{sym}_funding.json")
    if not os.path.exists(p): return None,None
    d=json.load(open(p))["funding"]
    t=np.array([x["t"] for x in d]); r=np.array([float(x["rate"]) for x in d]); o=np.argsort(t)
    return t[o],r[o]
def load_px(sym):
    p=os.path.join(VELAS,f"{sym}_1d.json")
    if not os.path.exists(p): return None
    d=json.load(open(p))["velas"]; b={}
    for c in d:
        dt=datetime.datetime.fromtimestamp(c["ts"]/1000,datetime.timezone.utc); b[(dt.year,dt.month)]=c["close"]
    return b

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--start",default="2021-01"); ap.add_argument("--end",default="2026-11")
    ap.add_argument("--capital",type=float,default=500.0); ap.add_argument("--k",type=int,default=5)
    ap.add_argument("--lookback",type=int,default=90); ap.add_argument("--cost",type=float,default=0.0005)
    args=ap.parse_args(); K=args.k; cap=args.capital
    M=months(tuple(map(int,args.start.split("-"))),tuple(map(int,args.end.split("-"))))
    syms=[]
    for f in glob.glob(os.path.join(FUND,"*_funding.json")):
        sym=os.path.basename(f).replace("_funding.json","")
        t,r=load_fund(sym); px=load_px(sym)
        if t is None or px is None: continue
        if not all(m in px for m in M): continue
        if not any(mstart(M[0])-args.lookback*86400*1000 <= x <= mend(M[0]) for x in t): continue
        syms.append(sym)
    A=len(syms); print(f"panel: {A} monedas | meses {M[0]}..{M[-1]} ({len(M)}) | capital={cap} USDT k={K}")
    Fmat=np.full((A,len(M)),np.nan); Pmat=np.full((A,len(M)),np.nan); Smat=np.full((A,len(M)),np.nan)
    for i,s in enumerate(syms):
        t,r=load_fund(s); px=load_px(s)
        for j,m in enumerate(M):
            lo,hi=mstart(m),mend(m)
            sel=(t>=lo)&(t<=hi); Fmat[i,j]=r[sel].sum() if sel.any() else 0.0
            sel2=(t>=hi-args.lookback*86400*1000)&(t<=hi); Smat[i,j]=r[sel2].mean() if sel2.any() else np.nan
            Pmat[i,j]=px.get(m,np.nan)
    NAV=cap; wcur=np.zeros(A); rows=[]; detail=[]
    for j in range(1,len(M)):
        sig=Smat[:,j-1]; ok=~np.isnan(sig)
        if ok.sum()<2*K:
            w=np.zeros(A)
        else:
            s2=np.where(ok,sig,np.inf); o=np.argsort(s2); w=np.zeros(A)
            w[o[:K]]=1/(2*K); w[o[-K:]]=-1/(2*K)
        turnover=np.abs(w-wcur).sum()
        cost=turnover*NAV*args.cost
        r=np.nan_to_num(Pmat[:,j]/Pmat[:,j-1]-1,nan=0.0)
        pos=w>0; neg=w<0
        price_long=NAV*np.nansum(np.where(pos,w*r,0.0))
        price_short=NAV*np.nansum(np.where(neg,w*r,0.0))
        fund_long=-NAV*np.nansum(np.where(pos,w*Fmat[:,j],0.0))
        fund_short=-NAV*np.nansum(np.where(neg,w*Fmat[:,j],0.0))
        price_pnl=price_long+price_short
        fund_pnl=fund_long+fund_short
        total=price_pnl+fund_pnl-cost
        NAV=NAV+total; wcur=w
        rows.append((M[j], NAV, turnover*NAV, cost, fund_pnl, price_pnl, total))
        detail.append((M[j], NAV, turnover*NAV, cost, fund_pnl, price_pnl, total, price_long, price_short, fund_long, fund_short))
    print(f"\n=== RESULTADO PAPER (capital {cap:.0f}, k={K}, {M[0]}..{M[-1]}) ===")
    print(f"equity final: {rows[-1][1]:.2f}  | retorno total: {(rows[-1][1]/cap-1)*100:+.1f}%  (~{(rows[-1][1]/cap-1)/len(rows)*12*100:+.1f}%/año aprox)")
    print(f"suma funding: {sum(x[4] for x in rows):+.2f} | suma precio: {sum(x[5] for x in rows):+.2f} | suma costos: {sum(x[3] for x in rows):+.2f}")
    print(f"mejor mes: {max(rows,key=lambda x:x[6])[0]} ({max(x[6] for x in rows):+.2f}) | peor mes: {min(rows,key=lambda x:x[6])[0]} ({min(x[6] for x in rows):+.2f})")
    with open(os.path.join(OUT,"monthly.csv"),"w",newline="") as fh:
        wtr=csv.writer(fh); wtr.writerow(["month","nav","traded","cost","funding_pnl","price_pnl","total_pnl","long_pnl","short_pnl","funding_long","funding_short"])
        for m,nav,tr,cost,fp,pp,totp,pl,ps,fl,fs in detail:
            wtr.writerow([f"{m[0]}-{m[1]:02d}",round(nav,2),round(tr,2),round(cost,4),round(fp,4),round(pp,4),round(totp,4),round(pl,4),round(ps,4),round(fl,4),round(fs,4)])
    # resumen anual con desglose long/short
    print("\n=== RESUMEN ANUAL (paper) ===")
    print("anio  NETO     FUNDING  PRICE    LONG     SHORT   COST")
    for y in sorted(set(m[0] for m, *_ in detail)):
        rr=[d for d in detail if d[0][0]==y]
        neto=sum(d[6] for d in rr); fu=sum(d[4] for d in rr); pr=sum(d[5] for d in rr)
        lo=sum(d[7] for d in rr); sh=sum(d[8] for d in rr); co=sum(d[3] for d in rr)
        print(f"{y}  {neto:+8.2f} {fu:+8.2f} {pr:+7.2f} {lo:+8.2f} {sh:+8.2f} {co:+6.2f}")
    print(f"\nstatement mensual -> {os.path.join(OUT,'monthly.csv')}")
    print("\nmes        equity     traded    cost    funding   price    total")
    step=max(1,len(rows)//18)
    for m,nav,tr,cost,fp,pp,totp in rows[::step]:
        print(f"{m[0]}-{m[1]:02d}  {nav:9.2f} {tr:8.2f} {cost:7.3f} {fp:8.2f} {pp:8.2f} {totp:8.2f}")
if __name__=="__main__": main()
