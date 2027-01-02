"""Round S12 - real wallets at the moment they break (rules in RESULTS.md).  python crowd/real_people.py <folder w> <nq.pkl> <yahoo NQ=F 5m json>"""
import sys, os, json, glob, numpy as np, pandas as pd
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H_, "..", "prop")); import ftmo_lab as F; OUT = []; IDX = ("xyz:XYZ100", "xyz:SP500")
def say(x=""): print(x, flush=True); OUT.append(x)
def price():
    a = []
    for s in F.sessions(sys.argv[2]):
        if str(s["d"])[:10] >= "2025-10-01": t = pd.Timestamp(str(s["d"])[:10]) - pd.Timedelta(hours=6); a.append(pd.Series(s["c"], pd.date_range(t, periods=1380, freq="min")))
    a = pd.concat(a); a.index = a.index.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC"); a = a[a.index.notna()]
    r = json.load(open(sys.argv[3]))["chart"]["result"][0]; y = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(np.array(r["timestamp"]) + 240, unit="s", utc=True), dtype=float).dropna()
    return a, y[y.index > a.index[-1]]
def trades(R):
    """flat-to-flat trades of one coin: open, close, side, size, entry, pnl, liquidated"""
    T = []; cur = None
    for px, sz, sd, t, sp, pnl, fee, liq in R:
        q = sz if sd == "B" else -sz; e = sp + q
        if abs(sp) < 1e-9 or cur is None or sp * e < -1e-12:
            if cur is not None and abs(sp) > 1e-9: cur[1] = t; cur[5] += pnl - fee; cur[6] |= liq; T.append(cur)
            known = abs(sp) < 1e-9 or sp * e < -1e-12; cur = [t, t, np.sign(e), abs(e), px, 0. if abs(sp) > 1e-9 else pnl - fee, liq] if known and abs(e) > 1e-9 else None; continue
        cur[5] += pnl - fee; cur[6] |= liq; cur[3] = max(cur[3], abs(e))
        if abs(e) < 1e-9: cur[1] = t; T.append(cur); cur = None
    return T
if __name__ == "__main__":
    a, y = price(); E = []; L = []; n = 0; out = 0; fl = 0
    for f in glob.glob(os.path.join(sys.argv[1], "*.json")):
        R = sorted(json.load(open(f)), key=lambda r: r[4]); I = [r for r in R if r[0] in IDX]; n += 1
        if not I: out += 1; continue
        T = []
        for c in IDX: T += [x + [c] for x in trades([(r[1], r[2], r[3], r[4], r[5], r[7], r[8], r[10]) for r in I if r[0] == c])]
        T.sort(); d = {x[0] // 864 // 10**5 for x in T}
        if len(T) < 5 or len(T) / max(len(d), 1) > 30 or np.mean([r[9] for r in I]) < .2: out += 1; continue
        fl += len(I); w = os.path.basename(f)[:-5]; run = 0; last = None
        for r in I:
            if r[10]: L.append((w, r[4], 1 if r[3] == "A" else -1))                        # a liquidated long is sold
        cl = sorted(T, key=lambda x: x[1])
        for x in T:
            pv = [z for z in cl if z[1] <= x[0]][-4:]; k = "other"
            if pv:
                p = pv[-1]; gap = (x[0] - p[1]) / 6e4; same = p[7] == x[7]; loss = [z[5] < 0 and z[1] // 86400000 == x[0] // 86400000 for z in pv]; two = len(loss) > 1 and loss[-1] and loss[-2]
                if p[5] < 0 and gap <= 15 and ((same and x[3] >= 1.5 * p[3]) or two): k = "BROKEN"
                elif p[5] >= 0 or gap > 120: k = "CALM"
            E.append((w, x[0], x[2], k, x[5] > 0, 100 * x[5] / (x[3] * x[4]), x[6], (x[1] - x[0]) / 6e4))
    E = pd.DataFrame(E, columns=["w", "t", "s", "k", "win", "ret", "liq", "hold"]); L = pd.DataFrame(L, columns=["w", "t", "s"]); L["m"] = L.t // 3600000; L = L.drop_duplicates(["w", "m"])
    def fwd(D):
        t = pd.to_datetime(D.t, unit="ms", utc=True)
        for h in (60, 240):
            v = np.full(len(D), np.nan)
            for s, tol in ((a, 2), (y, 7)):
                g = lambda q: s.reindex(pd.DatetimeIndex(q), method="ffill", tolerance=pd.Timedelta(minutes=tol)).values; z = 1e4 * np.log(g(t + pd.Timedelta(minutes=h)) / g(t)); v = np.where(np.isfinite(v), v, z)
            D[f"f{h}"] = v * D.s.values
        D["day"] = t.dt.date.values; return D
    E, L = fwd(E), fwd(L); say(f"{n} wallets, {out} left out (bots, makers, under 5 trades) -> {E.w.nunique()} people, {len(E)} trades, {fl} fills, {pd.to_datetime(E.t.min(), unit='ms').date()} .. {pd.to_datetime(E.t.max(), unit='ms').date()}\n")
    for k in ("CALM", "BROKEN", "other"): q = E[E.k == k]; say(f"  {k:7} {len(q):6d} trades by {q.w.nunique():4d} people | wins {100 * q.win.mean():.0f}% | result per trade: median {q.ret.median():+.3f}%, mean {q.ret.mean():+.3f}% | held {q.hold.median():.0f} min")
    p = E[E.k != "other"].groupby(["w", "k"]).agg(win=("win", "mean"), ret=("ret", "mean"), n=("ret", "size")).unstack(); p = p[(p[("n", "BROKEN")] >= 3) & (p[("n", "CALM")] >= 3)]; dw, dr = (p[(c, "BROKEN")] - p[(c, "CALM")] for c in ("win", "ret")); tt = lambda v: v.mean() / v.std() * np.sqrt(len(v))
    say(f"  SAME PERSON, broken minus calm ({len(p)} people): wins {100 * dw.mean():+.0f} points (t {tt(dw):+.1f}), result {dr.mean():+.3f}% (t {tt(dr):+.1f})")
    def ct(x, g, b=None):
        """mean (or broken minus calm) and its t, days as clusters"""
        k = np.isfinite(x); x, g = x[k], g[k]; X = np.ones((k.sum(), 1)) if b is None else np.column_stack([np.ones(k.sum()), b[k]]); B = np.linalg.solve(X.T @ X, X.T @ x); u = X * (x - X @ B)[:, None]; G = pd.DataFrame(u).groupby(g).sum().values; V = np.linalg.inv(X.T @ X); c = V @ (G.T @ G) @ V; return B[-1], B[-1] / np.sqrt(c[-1, -1]), len(G)
    say("\nWHAT NQ DOES NEXT, in the person's direction (bp; 1 bp = about 2.7 points)")
    q = E[E.k != "other"]
    for h in (60, 240):
        m, t, g = ct(q[f"f{h}"].values, q.day.values, (q.k == "BROKEN").values.astype(float)); mb, tb, _ = ct(q[q.k == "BROKEN"][f"f{h}"].values, q[q.k == "BROKEN"].day.values); say(f"  {h:3d} min: after BROKEN {mb:+.1f} (t {tb:+.1f}), after CALM {q[q.k == 'CALM'][f'f{h}'].mean():+.1f} | difference {m:+.1f}, t {t:+.2f}, {g} days -> {'HINT' if abs(t) >= 2.5 else 'no'}")
    for h in (60, 240):
        if L[f"f{h}"].notna().sum() > 20: m, t, g = ct(L[f"f{h}"].values, L.day.values); say(f"  {h:3d} min after BLOWN ({L[f'f{h}'].notna().sum()} of {L.w.nunique()} people): {m:+.1f}, t {t:+.2f}, {g} days -> {'HINT' if abs(t) >= 2.5 else 'no'}")
    open(os.path.join(H_, "real_people_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
