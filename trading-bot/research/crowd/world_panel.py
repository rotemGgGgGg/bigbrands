import zipfile,glob,io,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
def rd(sym):
    L=[]
    for f in sorted(glob.glob(f"hd/{sym}_*.zip")):
        if int(f.split("_")[1][:4])>2024 or int(f.split("_")[1][:4])<2015: continue
        try: z=zipfile.ZipFile(f)
        except Exception: continue
        n=[x for x in z.namelist() if x.endswith(".csv")][0]; L.append(pd.read_csv(io.BytesIO(z.read(n)),sep=";",header=None,names=["t","o","h","l","c","v"],usecols=["t","c"]))
    d=pd.concat(L); d["t"]=pd.to_datetime(d.t,format="%Y%m%d %H%M%S"); return d.drop_duplicates("t").set_index("t").c.sort_index().astype(float)
if __name__=="__main__":
    syms=["NSXUSD","SPXUSD","GRXEUR","USDJPY","EURUSD","XAUUSD","WTIUSD"]
    with ProcessPoolExecutor(4) as p: P=dict(zip(syms,p.map(rd,syms)))
    P=pd.DataFrame(P); P.to_pickle("panel.pkl"); print(P.groupby(P.index.year).count())
    R=np.log(P.ffill(limit=10)).diff()
    w=P.index.month.isin([12,1,2]); s=P.index.month.isin([6,7,8]); 
    for c in syms[1:]:
        for nm,k in (("winter",w),("summer",s)):
            for y in ((2015,2019),(2020,2024)):
                q=R[k&(P.index.year>=y[0])&(P.index.year<=y[1])]; a=q["NSXUSD"].fillna(0).values; b=q[c].fillna(0).values
                a=np.clip(a,-.003,.003); b=np.clip(b,-.003,.003); C={l:np.corrcoef(a[500:-500],np.roll(b,l)[500:-500])[0,1] for l in [-360,-300,-120,-60,-2,-1,0,1,2,60,120,300,360]}
                print(c,nm,y,{l:round(v,3) for l,v in C.items() if abs(v)>.02 or l in(-1,0,1)})
