#!/usr/bin/env python3
"""Robustez del carry de funding (long low-funding / short high-funding), solo componente funding.
Prueba ventanas de senal (30/90/180d) x tamanos (k=3/5/10). EDGE si neto>0, todas las franjas WF>0,
nullP<=0.05 y positivo todos los anos. Uso: python scripts/_carry_robust.py"""
import json, os, glob, datetime
import numpy as np
VELAS=os.path.expanduser("~/YouTubeTradingAgent/daily_pilot/datos/velas")
FUND =os.path.expanduser("~/YouTubeTradingAgent/daily_pilot/datos/funding")
rng=np.random.default_rng(0)
def months(s,e):
    out=[]; y,m=s
    while (y,m)<=e:
        out.append((y,m)); m+=1
        if m==13: y+=1; m=1
    return out
def ms(m):
    y,m=m; return int(datetime.datetime(y,m,1,tzinfo=datetime.timezone.utc).timestamp()*1000)
def me(m):
    y,m=m; ny,nm=(y+1,1) if m==12 else (y,m+1)
    return int(datetime.datetime(ny,nm,1,tzinfo=datetime.timezone.utc).timestamp()*1000)-1
def pm(f):
    d=json.load(open(f))["velas"]; b={}
    for c in d:
        dt=datetime.datetime.fromtimestamp(c["ts"]/1000,datetime.timezone.utc); b[(dt.year,dt.month)]=c["close"]
    return b
assets={os.path.basename(f).replace("_1d.json",""):pm(f) for f in glob.glob(VELAS+"/*_1d.json") if "SUSDT" not in f}
def fund(sym):
    p=os.path.join(FUND,f"{sym}_funding.json")
    if not os.path.exists(p): return None,None
    d=json.load(open(p))["funding"]; t=np.array([x["t"] for x in d]); r=np.array([x["rate"] for x in d])
    o=np.argsort(t); return t[o],r[o]
M=months((2020,10),(2026,11)); MS=[ms(m) for m in M]; ME=[me(m) for m in M]
panel=[s for s,pmv in assets.items() if all(m in pmv for m in M) and (lambda t: t is not None and len(t)>=100 and t[0]<=ms((2020,12))+90*86400*1000)(fund(s)[0])]
A=len(panel)
def run(win,k,cost=0.0015,B=400):
    Fmat=np.full((A,len(M)),np.nan); Smat=np.full((A,len(M)),np.nan)
    for i,s in enumerate(panel):
        t,r=fund(s)
        for j,m in enumerate(M):
            b=ME[j]; sel2=(t>=b-win*86400*1000)&(t<=b); Smat[i,j]=r[sel2].mean() if sel2.any() else np.nan
            a=MS[j]; sel=(t>=a)&(t<=b); Fmat[i,j]=r[sel].sum() if sel.any() else 0.0
    n=len(M); pnl=np.zeros(n); wp=np.zeros(A)
    for j in range(1,n):
        sig=Smat[:,j-1]; ok=~np.isnan(sig)
        if ok.sum()<2*k: w=np.zeros(A)
        else:
            s2=np.where(ok,sig,np.inf); o=np.argsort(s2); w=np.zeros(A); w[o[:k]]=1/k; w[o[-k:]]=-1/k
        pnl[j]=-np.nansum(w*Fmat[:,j])-cost*np.sum(np.abs(w-wp)); wp=w
    def nulldraw():
        p=np.zeros(n); w2=np.zeros(A)
        for j in range(1,n):
            pm_=rng.permutation(A); w=np.zeros(A); w[pm_[:k]]=1/k; w[pm_[-k:]]=-1/k
            p[j]=-np.nansum(w*Fmat[:,j])-cost*np.sum(np.abs(w-w2)); w2=w
        return p
    reals=pnl[1:]; folds=np.array_split(reals,4)
    nulls=np.array([nulldraw().mean() for _ in range(B)])
    years_ok=all(np.mean(reals[[j-1 for j in range(1,len(M)) if M[j][0]==yr]])>0 for yr in range(2021,2027) if any(M[j][0]==yr for j in range(1,len(M))))
    return dict(mean=reals.mean(),ann=reals.mean()*12,folds=[f.mean() for f in folds],
                allpos=all(f.mean()>0 for f in folds),p=float((nulls>=reals.mean()).mean()),years_ok=years_ok)
if __name__=="__main__":
    print(f"panel: {A} activos, {len(M)} meses. Carry funding (long low / short high), neto de costs.")
    print(f"{'senal':>6}{'k':>3}{'mean/mes%':>11}{'anual%':>9}{'folds>0':>9}{'nullP':>7}{'anios+':>8}  veredicto")
    for win in [30,90,180]:
        for k in [3,5,10]:
            r=run(win,k)
            v="EDGE" if (r["mean"]>0 and r["allpos"] and r["p"]<=0.05 and r["years_ok"]) else "no"
            print(f"{win:>5}d{k:>3}{r['mean']*100:>+11.3f}{r['ann']*100:>+9.1f}{str(r['allpos']):>9}{r['p']:>7.3f}{str(r['years_ok']):>8}  {v}")
