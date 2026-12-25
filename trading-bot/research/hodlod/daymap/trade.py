"""Can the lines be traded? Touch of a line (or touch + coloured candle, touch + close back inside, both), then against it or with it, stop and target in shares of the day's volatility, out 16:45.
144 x 2 versions, best five picked on 2011-2019, judged on 2020-2026, and the same rule on 60 random lines.   python trade.py NQ -> trade_NQ.txt"""
import sys; from core import *; from live import bars15, zscore
LV = {"seller near": (.745, .56), "our 64": (.897, .889), "our 80": (1.259, 1.347), "seller far": (1.35, 1.35)}; CO = ("touch", "coloured", "closed back", "coloured, closed back")
def setup(m):
    S, A, r = frame(m); sg, _ = forecast(S, "smart"); q = sg.notna().values; S = S[q]; sg = sg[q].values; A = {k: v[q] for k, v in A.items()}; b = bars15(A); z = zscore(b["c"]); o = S.o.values[:, None]; u = o * sg[:, None]; X = {}
    for sn in (1, -1): e = np.maximum.accumulate(b["h"], 1) if sn == 1 else np.minimum.accumulate(b["l"], 1); zz = z * sn; X[sn] = dict(k=(e - o) * sn / u, ck=(b["c"] - o) * sn / u, col=zz > 2, rec=pd.DataFrame((zz > 2).T.astype(float)).rolling(8, min_periods=1).max().values.T > 0, ext=e)
    return S, A, u[:, 0], X
def entries(X, sn, L, co):
    x = X[sn]; t = x["k"] >= L; f = np.where(t.any(1), t.argmax(1), 999)[:, None]; j = np.arange(t.shape[1])[None]; w = (j >= f) & (j < f + 8) & (j >= 4) & (j < 88)
    if co == "touch": w &= j == f
    if co == "coloured": w &= x["col"]
    if co == "closed back": w &= x["ck"] < L
    if co == "coloured, closed back": w &= (x["ck"] < L) & x["rec"]
    d = np.flatnonzero(w.any(1)); return d, w[d].argmax(1)
def run(S, A, u, X, L2, co, way, st, tg, cost):
    out = []
    for sn, L in ((1, L2[0]), (-1, L2[1])):
        d, j = entries(X, sn, L, co); 
        if not len(d): continue
        side = -sn if way == "against" else sn; b = j * 3 + 3; e = A["o"][d, b]; 
        if way == "against": stop = np.maximum((X[sn]["ext"][d, j] - e) * sn, 0) + st * u[d]
        else: stop = np.full(len(d), 0.) + st * 2 * u[d]
        T = np.arange(N)[None]; live = (T >= b[:, None]) & (T < 273); fav = np.where(side == 1, A["h"][d] - e[:, None], e[:, None] - A["l"][d]); adv = np.where(side == 1, e[:, None] - A["l"][d], A["h"][d] - e[:, None]); hs = live & (adv >= stop[:, None]); ht = live & (fav >= tg * stop[:, None]); a = np.where(hs.any(1), hs.argmax(1), 999); c = np.where(ht.any(1), ht.argmax(1), 999); pnl = np.where((a <= c) & (a < 999), -stop, np.where(c < 999, tg * stop, (A["c"][d, 272] - e) * side)) - cost; out.append(pd.DataFrame(dict(day=S.index[d], pnl=pnl, u=u[d], stop=stop)))
    return pd.concat(out).sort_values("day")
if __name__ == "__main__":
    m = sys.argv[1]; S, A, u, X = setup(m); g = np.random.default_rng(3); res = []; f = lambda t, q: (q.pnl / q.u)
    for ln, L in LV.items():
        for co in CO:
            for way in ("against", "with"):
                for st in (.05, .12, .25):
                    for tg in (1, 2, 4): t = run(S, A, u, X, L, co, way, st, tg, COST[m]); a, b = t[t.day < SPLIT], t[t.day >= SPLIT]; x = a.pnl / a.u; res.append((x.mean() / x.std() * np.sqrt(len(x)), ln, co, way, st, tg, a, b))
    res.sort(key=lambda x: -x[0]); print(f"=== {m}: {len(res)} versions; {sum((r_[7].pnl.mean() > 0) for r_ in res)} of them make money on 2020-2026"); print("  line | signal | direction | stop | target || 2011-19 t || 2020-26: trades, win %, points a trade, $ per micro, t, beats random lines")
    pick = res[:5] + [max((r_ for r_ in res if r_[3] == "against" and r_[2] == c), key=lambda x: x[0]) for c in CO]
    R = g.uniform(.4, 1.7, 60)
    for tt, ln, co, way, st, tg, a, b in pick:
        x = b.pnl / b.u; pl = [(lambda q: (q.pnl / q.u).mean())(run(S, A, u, X, (k, k), co, way, st, tg, COST[m]).query("day >= @SPLIT")) for k in R]; print(f"  {ln:11} | {co:21} | {way:7} | {st:4} | {tg}R || {tt:+.1f} || {len(b):4} trades, {np.mean(b.pnl > 0) * 100:.0f} %, {b.pnl.mean():+6.1f} pts, ${b.pnl.mean() * USD[m]:+.1f}, t {x.mean() / x.std() * np.sqrt(len(x)):+.1f}, beats {np.mean(x.mean() > np.array(pl)) * 100:.0f} %")
