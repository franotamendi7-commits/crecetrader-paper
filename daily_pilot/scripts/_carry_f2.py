
import json, os, glob, datetime
import numpy as np
VELAS=os.path.expanduser("~/YouTubeTradingAgent/daily_pilot/datos/velas")
FUND =os.path.expanduser("~/YouTubeTradingAgent/daily_pilot/datos/funding")
rng=np.random.default_rng(0)
def months(s,e):
    out=[]; y,m=s
    while (y,m)<=e:
        out.append((y,m)); m+=1
        if m==13:
            y+=1; m=1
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
panel=[]
for s,pmv in assets.items():
    if not all(m in pmv for m in M): continue
    t,r=fund(s)
    if t is None or len(t)<100: continue
    if t[0]>ms((2020,12))+90*86400*1000: continue
    panel.append(s)
print(f"panel carry: {len(panel)} activos | {M[0]}..{M[-1]} ({len(M)} meses)")
Fmat=np.full((len(panel),len(M)),np.nan); Smat=np.full((len(panel),len(M)),np.nan); Rmat=np.full((len(panel),len(M)),np.nan)
for i,s in enumerate(panel):
    pmv=assets[s]; t,r=fund(s)
    for j,m in enumerate(M):
        a,b=MS[j],ME[j]; sel=(t>=a)&(t<=b); Fmat[i,j]=r[sel].sum() if sel.any() else 0.0
        sel2=(t>=b-90*86400*1000)&(t<=b); Smat[i,j]=r[sel2].mean() if sel2.any() else np.nan
    for j in range(1,len(M)): Rmat[i,j]=pmv[M[j]]/pmv[M[j-1]]-1
A=len(panel)
def run(k,ls,use_price=True,cost=0.0015,B=400):
    n=len(M); pnl=np.zeros(n); wp=np.zeros(A)
    for j in range(1,n):
        sig=Smat[:,j-1]; ok=~np.isnan(sig)
        if ok.sum()<2*k: w=np.zeros(A)
        else:
            s2=np.where(ok,sig,np.inf); o=np.argsort(s2); w=np.zeros(A)
            if ls: w[o[:k]]=1/k; w[o[-k:]]=-1/k
            else:  w[o[:k]]=1/k
        pf=-np.nansum(w*Fmat[:,j]); pp=np.nansum(w*Rmat[:,j]) if use_price else 0.0
        pnl[j]=pp+pf-cost*np.sum(np.abs(w-wp)); wp=w
    def nulldraw():
        p=np.zeros(n); w2=np.zeros(A)
        for j in range(1,n):
            pm_=rng.permutation(A); w=np.zeros(A)
            if ls: w[pm_[:k]]=1/k; w[pm_[-k:]]=-1/k
            else:  w[pm_[:k]]=1/k
            pf=-np.nansum(w*Fmat[:,j]); pp=np.nansum(w*Rmat[:,j]) if use_price else 0.0
            p[j]=pp+pf-cost*np.sum(np.abs(w-w2)); w2=w
        return p
    reals=pnl[1:]; folds=np.array_split(reals,4)
    nulls=np.array([nulldraw().mean() for _ in range(B)])
    return dict(mean=reals.mean(),ann=reals.mean()*12,folds=[f.mean() for f in folds],
                allpos=all(f.mean()>0 for f in folds),p=float((nulls>=reals.mean()).mean()),reals=reals)
def per_year(r):
    out={}
    for yr in range(2021,2027):
        idx=[j for j in range(1,len(M)) if M[j][0]==yr]
        if idx: out[yr]=float(np.mean(r["reals"][[j-1 for j in idx]]))
    return out
print("\n=== CARRY F2: TOTAL (price+funding) vs FUND-ONLY (aislado) ===")
for name,k,ls in [("LS k=5",5,True),("LS k=10",10,True),("LO k=5",5,False)]:
    for up,label in [(True,"TOTAL"),(False,"FUND-ONLY")]:
        r=run(k,ls,up)
        v="EDGE" if (r["mean"]>0 and r["allpos"] and r["p"]<=0.05) else "SIN EDGE"
        print(f"{name:9} {label:9}: mean/mes={r['mean']*100:+.3f}% ann~{r['ann']*100:+.1f}% folds={[round(f*100,2) for f in r['folds']]} allpos={r['allpos']} nullP={r['p']:.3f} -> {v}")
print("\n=== persistencia LS k=5 FUND-ONLY por año (%/mes) ===")
for yr,v in per_year(run(5,True,False)).items(): print(f"  {yr}: {v*100:+.3f}")
print("=== persistencia LS k=5 TOTAL por año (%/mes) ===")
for yr,v in per_year(run(5,True,True)).items(): print(f"  {yr}: {v*100:+.3f}")
