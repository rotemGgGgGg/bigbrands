"""Ideas 1-3. python ideas.py choose NQ -> choose_NQ.pkl (looks only at 2020 - Jun 2023); python ideas.py judge -> ideas.txt"""
from eng import *; import time; from concurrent.futures import ThreadPoolExecutor
HR = {"all day": (1, 1290), "before 09:30": (1, 930), "09:30-10:30": (930, 990), "10:30-15:30": (990, 1290)}
def versions(W):                                                                          # yields idea, name, entries, [(stop, target)]
    for how in ("touch", "close"):
        E0 = e_break(W, 80, how, 1, 1290); d, l = E0[:, 0].astype(int), last(E0[:, 1].astype(int)); opp = np.where(E0[:, 2] > 0, W["pl"][d, l], W["ph"][d, l])
        for fn, k in (("no filter", opp > -1), ("opposite <50%", opp < .5), ("opposite >=50%", opp >= .5)):
            for hn, (a, b) in HR.items(): E = E0[k & (E0[:, 1] >= a) & (E0[:, 1] < b)]; yield 1, f"80 {how} | {fn} | {hn}", E, [(s, t) for s in (.1, .15, .25, .4) for t in (2, 4, CL)]
    for start in (1080, 1200):
        for thr in (.9, .95):
            for latch in (True, False):
                for x in (.05, .1, .15): yield 2, f"fade {thr:.0%} from {'12:00' if start == 1080 else '14:00'} {'stays' if latch else 'while true'} | {x} back", e_fade(W, thr, start, x, latch), [(round(x + y, 2), t) for y in (.03, .07, .12) for t in (1, 2, CL)]
    for cut, cn in ((870, "08:30"), (930, "09:30"), (990, "10:30"), (1080, "12:00")):
        for how in ("touch", "close", "pullback"): yield 3, f"88 before {cn} | {how}", e_pull(W, cut) if how == "pullback" else e_break(W, 88, how, 1, cut), [(s, t) for s in (.15, .25, .4, .8) for t in (4, CL)]
def tstat(x): return x.mean() / x.std() * len(x) ** .5 if len(x) > 2 and x.std() > 0 else -9
def build(m):
    W = world(m); V = []
    for idea, n, E, cs in versions(W):
        P = paths(W, E); d = E[:, 0].astype(int)
        for s, t in cs: g, _ = pay(P, s, t); V.append(dict(idea=idea, name=n, st=s, tg=t, d=d, m=E[:, 1].astype(int), sn=E[:, 2].astype(int), g=g, x=g - CO[m] / W["u"][d]))
    return W, V
nm = lambda v: f"{v['name']} | stop {v['st']} target {'close' if v['tg'] == CL else str(v['tg']) + 'R'}"
if __name__ == "__main__" and sys.argv[1] == "choose":
    m = sys.argv[2]; t0 = time.time(); W, V = build(m); day = W["day"]; out = []
    print(f"=== {m} CHOOSING, 2020 - Jun 2023, {len(V)} versions")
    for i in (1, 2, 3):
        R = []
        for j, v in enumerate(V):
            if v["idea"] == i: k = day[v["d"]] < C1; x = v["x"][k]; R.append((tstat(x) if len(x) >= 60 else -9, j, len(x), (x * W["u"][v["d"][k]]).mean() if len(x) else 0, (x > 0).mean() if len(x) else 0))
        R.sort(reverse=True); print(f" idea {i}: {np.mean([r[3] > 0 for r in R]):.0%} of versions make money"); [print(f"   t {r[0]:+.1f} n {r[2]} win {r[4]:.0%} {r[3]:+.1f} pts | {nm(V[r[1]])}") for r in R[:4]]; out.append(R[0][1])
    pd.to_pickle(out, f"{TMP}/mapedge_pick_{m}.pkl"); open(f"picks_{m}.txt", "w").write("\n".join(nm(V[j]) for j in out)); print(f"{time.time() - t0:.0f}s")
