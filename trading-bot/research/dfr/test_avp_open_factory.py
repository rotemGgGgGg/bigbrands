"""Known-answer tests + random-walk smoke for avp_open_factory.py (run: python dfr/test_avp_open_factory.py)."""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import avp_open_factory as F
def sess(path, start, Sx=100.0):
    p = np.empty(1380); last = start
    for m in range(1380): last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp("2024-10-21"), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), C=10000.0, M=10000.0, Sx=Sx)
ok=[]
def chk(n,g,w): print(("PASS" if g==w else "FAIL"),n,g,w); ok.append(g==w)
c = F.candidates(sess({932:10080.0,934:10040.0,950:10014.0,1000:10095.0},10050.0),5,0.75)
chk("user's trade: long, entry blue, target red, rr 75/105.5, fill 950, pts 75", [(d,ce,ct,round(rr,4),j,pts) for d,ce,ct,rr,j,pts,_ in c], [(1,"blue","red",round(75/105.5,4),950,75.0)])
c = F.candidates(sess({932:9920.0,934:9960.0,950:9986.0,1000:9905.0},9950.0),5,0.75)
chk("mirror short: entry blue, target green", [(d,ce,ct) for d,ce,ct,*_ in c], [(-1,"blue","green")])
chk("merged blue+L1 -> colour blue", [z[2] for z in F.zones(sess({},10000.0,Sx=10.0))], ["green","green","blue","red","red"])
rng = np.random.default_rng(3); S=[]; px=10000.0
for d in pd.bdate_range("2012-01-02", periods=3900):
    c = px + np.cumsum(rng.normal(0,3,1380)); S.append(dict(d=d,o=c,h=c+1.5,l=c-1.5,c=c,C=px,M=px+rng.normal(0,10),Sx=float(rng.uniform(15,40)))); px=c[-1]
t=time.time(); T=F.table(S,range(len(S))); r=F.search(T); print("table+search s",round(time.time()-t,1), "settings",len(r))
j=F.judge(T,r[0][1]); print("random walk: best IS t",round(r[0][0],2),"-> OOS",j)
chk("random walk: chosen OOS |t| < 3", abs(j["t"])<3 if j["t"]==j["t"] else True, True)
print(sum(ok),"/",len(ok))
raise SystemExit(0 if all(ok) else 1)
