"""night5.py's search on trades held up to 10 days (contract jumps taken out, see swing.py). python nightswing.py ex K ; run NAME HOURS real|shuffled ; report"""
import inspect; import night5 as N5; from night5 import *; from swing import rolls
SS = (20, 25, 30, 40); EX = [(be, tg, h) for be in (0, 1) for tg, h in ((4, 10), (10, 10), (20, 10), (999, 3), (999, 10))]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nightswing")
def ex(k, lim_n=None):
    W = world("NQ"); A, _, _ = pd.read_pickle(f"{TMP}/n5E.pkl"); A = A if lim_n is None else A.sample(lim_n, random_state=1); X = W["X"]; N = X["o"].shape[0]; off = np.zeros(N * M1)
    for a, m, j in rolls(W): off[a * M1 + m:] += j
    off = off.reshape(N, M1); O, H, L, C = ((X[c].astype(float) - off) for c in "ohlc"); d, m, g, lim = A.d.values, A.m.values, A.g.values, A.lim.values; p = A.P.values - off[d, m]; st = np.floor(np.minimum(SS[k], .2 * W["u"][d]) * 4) / 4; n = len(A); V = np.zeros((len(EX), n), np.float32); XT = np.zeros((len(EX), n), np.int32)
    for be in (0, 1):
        for tg in (4, 10, 20, 999):
            v = np.full(n, np.nan); xt = np.zeros(n, np.int32); lv = np.full(n, -1.); live = np.ones(n, bool)
            for h in range(11):
                for s in (1, -1):
                    i = np.flatnonzero(live & (g == s) & (d + h < N))
                    for b in range(0, len(i), 4000):
                        j = i[b:b + 4000]; dd = d[j] + h; e = lambda a: (a[dd] - p[j][:, None]) * s / st[j][:, None]; hh, ll, oo = (e(H), e(L), e(O)) if s == 1 else (e(L), e(H), e(O))
                        if h == 0: f = np.arange(M1)[None] < m[j][:, None]; hh[f] = -999; ll[f] = 999; r = np.flatnonzero(lim[j]); hh[r, m[j][r]] = -999
                        a = ll <= lv[j][:, None]; u = hh >= tg + TK / st[j][:, None]; ia = np.where(a.any(1), a.argmax(1), 9999); ib = np.where(u.any(1), u.argmax(1), 9999); r = np.arange(len(j)); w = ib < ia; l = (ia < 9999) & ~w; x = np.where(l, np.minimum(lv[j], np.where((h > 0) | (ia > m[j]), oo[r, np.minimum(ia, M1 - 1)], 9)), tg); q = w | l; v[j[q]] = x[q]; xt[j[q]] = h * M1 + np.minimum(ia, ib)[q]; live[j[q]] = False
                e_ = np.minimum(d + h, N - 1); cl = (C[e_, END - 1] - p) * g / st
                if be and h == 0: q = live & (cl < 2); v[q] = cl[q]; xt[q] = END; live[q] = False; lv[live] = 0
                for c, (b_, t_, h_) in enumerate(EX):
                    if (b_, t_, h_) == (be, tg, h): V[c] = np.where(live, cl, v) * st - CO["NQ"]; XT[c] = np.where(live, h * M1 + END, xt)
    if lim_n is None: np.savez(f"{TMP}/nsx_{k}.npz", V=V, X=XT)
    return A, V, XT
src = inspect.getsource(N5.run); a_, b_ = "if dd != pdx: pdx, fr_ = dd, 0", "n5x_{k}.npz"; assert a_ in src and b_ in src
src = src.replace(a_, "mm, xx = dd * M1 + mm, dd * M1 + xx").replace(b_, "nsx_{k}.npz"); G = dict(N5.__dict__); G.update(OUT5=OUT, ST=SS, MG5=[("be" if b else "all", t, h) for b, t, h in EX]); exec(src, G)
rp = dict(N5.__dict__); rp["OUT5"] = OUT; exec(inspect.getsource(N5.report), rp)
if __name__ == "__main__":
    a = sys.argv
    if a[1] == "ex": ex(int(a[2]))
    if a[1] == "run": G["run"](a[2], float(a[3]), a[4])
    if a[1] == "report": rp["report"]()
    if a[1] == "check":                                                                   # same trades walked minute by minute, one by one
        A, V, XT = ex(3, 400); W = world("NQ"); X = W["X"]; N = len(W["u"]); off = np.zeros(N * M1)
        for q, m, j in rolls(W): off[q * M1 + m:] += j
        fo = {c: X[c].astype(float).ravel() - off for c in "ohlc"}; bad = 0
        for c, (be, tg, h) in enumerate(EX):
            for i, r in enumerate(A.itertuples()):
                s0 = r.d * M1 + r.m; p = r.P - off[s0]; st = np.floor(min(40, .2 * W["u"][r.d]) * 4) / 4; g = r.g; lv = p - g * st; tp = p + g * (tg * st + TK); end = min(r.d + h, N - 1); res = None; t = s0
                while res is None:
                    dy, mi = divmod(t, M1); lo, hi = (fo["l"][t], fo["h"][t]) if g == 1 else (fo["h"][t], fo["l"][t])
                    if (lo - lv) * g <= 1e-9: res = min((lv - p) * g, (fo["o"][t] - p) * g) if t > s0 else (lv - p) * g
                    elif (hi - tp) * g >= -1e-9 and not (r.lim and t == s0): res = tg * st
                    elif mi == M1 - 1:
                        c0 = (fo["c"][dy * M1 + END - 1] - p) * g
                        if dy == end: res = c0
                        elif dy == r.d and be:
                            if c0 < 2 * st: res = c0
                            else: lv = p
                    t += 1
                bad += abs(res - CO["NQ"] - V[c, i]) > .02
        print("different results:", bad, "of", V.size)
