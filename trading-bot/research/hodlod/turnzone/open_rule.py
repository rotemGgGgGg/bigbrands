"""A SIMPLE rule for the lead of aimfix.py: in the first hour after the cash open, a shallow new session low with the trend, buy when price is back off it; mirrored for highs.
Fixed before running: grid of 432 (distance off the low x depth under the open x low above the night's low x trend x yesterday fell x exit), chosen on NQ + ES pooled 2020 - Jun 2023 net of costs among rules that also paid gross in 2012-19; judged Jul 2023 - 2026; the whole choice repeated walk-forward;
then the ONE chosen rule on markets not used in this search: DAX at 09:00 Frankfurt (main), silver, GBPUSD, USDJPY at 09:30 New York (controls).   python open_rule.py main | python open_rule.py wf"""
from zones import *; import itertools
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
OP, EN = 930, 1365                                                                        # columns: NQ / ES minutes from 18:00; other markets are laid out so that the open is column 930
def own(m):
    f, cost = {"DAX": ("duka/DEUIDXEUR", 2.0), "XAG": ("duka/XAGUSD", .02), "GBPUSD": ("duka/GBPUSD", .00012), "USDJPY": ("databento/USDJPY", .012)}[m]; z = np.load(f"{HL.DATA}/{f}.npz"); t = z["t"].astype(np.int64)
    if m == "DAX": mm = (t % 1440) - 480 + OP; day = t // 1440                             # file clock: Frankfurt - 1 h all year, open at 08:00
    elif m in ("XAG", "GBPUSD"): x = t - 300; mm = (x % 1440 - 1080) % 1440; day = (x + 360) // 1440     # New York + 5 h all year
    else: ix = pd.to_datetime(t * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None); x = ix.values.astype("datetime64[m]").astype(np.int64); mm = (x % 1440 - 1080) % 1440; day = (x + 360) // 1440
    k = (mm >= 0) & (mm < M1); D, q = np.unique(day[k], return_inverse=True); X = {}
    for c in "ohlc": a = np.full((len(D), M1), np.nan, np.float32); a[q, mm[k]] = z[c][k]; X[c] = a
    ok = (np.isfinite(X["c"][:, OP:OP + 60]).sum(1) > 50) & (np.isfinite(X["c"][:, OP:EN]).sum(1) > 300)
    if m == "DAX": dt = pd.to_datetime(D, unit="D"); ok &= ~((dt >= "2020-06-15") & (dt < "2023-12-04"))            # the file holds another index (prices 3200-4400, Euro Stoxx 50 by its level) in these dates
    X = {c: a[ok] for c, a in X.items()}; D = D[ok]; c = pd.DataFrame(X["c"]).ffill(axis=1).bfill(axis=1).values; pc = np.c_[c[:, :1], c[:, :-1]]; miss = np.isnan(X["c"])
    for y in "ohl": X[y] = np.where(miss, pc, X[y])
    X["c"] = c; l5 = np.log(np.c_[c[:, 0], c[:, 4::5]]); rv = (np.diff(l5, axis=1) ** 2).sum(1); gp = np.log(c[1:, 0] / c[:-1, -1]); cut = np.flatnonzero(np.abs(gp) > .2) + 1; rv[1:] += np.where(np.abs(gp) > .2, 0, gp) ** 2; sg = np.sqrt(pd.Series(rv).ewm(alpha=.1, min_periods=20).mean().shift().values); CO[m] = cost
    for i in cut: sg[i:i + 7] = np.nan
    return dict(day=pd.to_datetime(D, unit="D"), X=X, u=X["o"][:, 0] * sg)
def cand(m, W):
    X = W["X"]; u = W["u"]; day = W["day"]; n = len(u); out = []; ok = np.flatnonzero(np.isfinite(u) & (np.arange(n) >= 6) & (day >= pd.Timestamp("2012-07-01")))
    for sn in (-1, 1):
        g = -sn; H, L = (X["h"], X["l"]) if g == 1 else (-X["l"], -X["h"]); C, O_ = X["c"] * g, X["o"] * g; R = L[:, OP:OP + 62]; run = np.minimum.accumulate(R, 1); new = np.c_[np.ones(n, bool), R[:, 1:] < run[:, :-1]]; la = np.maximum.accumulate(np.where(new, np.arange(62)[None], 0), 1); night = L[:, :OP].min(1)
        for e in range(OP + 10, OP + 61, 5):
            j = e - OP; lo = run[ok, j - 1]; U = u[ok]; c = C[ok, e - 1]; ds = (c - lo) / U; k = (ds >= .1) & (ds < .35) & (j - 1 - la[ok, j - 1] <= 30); q = ok[k]; lo, U = lo[k], u[q]; px = O_[q, e]; st = np.maximum((px - lo) / U + .03, .05); P = px[:, None]; mf = np.maximum.accumulate((H[q, e:EN] - P) / U[:, None], 1); ma = np.maximum.accumulate((P - L[q, e:EN]) / U[:, None], 1); T_ = mf.shape[1]; a = (ma < st[:, None]).sum(1); cl = (C[q, EN - 1] - px) / U; D = {}
            for t in (2, 4, 99): b = (mf < (t * st)[:, None]).sum(1) if t < 99 else np.full(len(q), T_ + 1); D[f"g{t}"] = np.where((a <= b) & (a < T_), -st, np.where(b < T_, t * st, cl))
            out.append(pd.DataFrame(dict(m=m, d=q, day=day[q], sn=sn, e=e, st=st, u=U, ds=ds[k], k=(O_[q, OP] - lo) / U, dayl=(lo - night[q]) / U, up4=(C[q, e - 1] - C[q, max(e - 241, 0)]) / U, y5=(O_[q, 0] - C[q - 5, 0]) / U, y1=(O_[q, 0] - C[q - 1, 0]) / U, **D)))
    E = pd.concat(out, ignore_index=True); E["c"] = CO[m] / E.u; E["per"] = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); return E.sort_values("e", kind="stable")
GR = list(itertools.product((.1, .15, .2), (.15, .3, 9), (-9, .1), ("none", "4h", "5 days", "both"), (False, True), (2, 4, 99)))
def take(E, r):
    d, k, dl, tr, y1, t = r; x = (E.ds >= d) & (E.k <= k) & (E.dayl >= dl)
    if tr in ("4h", "both"): x &= E.up4 > 0
    if tr in ("5 days", "both"): x &= E.y5 > 0
    if y1: x &= E.y1 < 0
    q = E[x]; q = q[~q.duplicated(["m", "d", "sn"])]; return q.assign(x=q[f"g{t}"] - q.c, g=q[f"g{t}"])
def name(r): return f"price {r[0]}+ off, low within {r[1]} of the open, {'above the night low by .1+' if r[2] > 0 else 'any night low'}, trend {r[3]}, {'yesterday against' if r[4] else 'any yesterday'}, {'close' if r[5] == 99 else str(r[5]) + 'R'}"
def line(q):
    s = []
    for n, j in (("2012-19", 0), ("2020-23", 1), ("2023-26", 2)):
        z = q[q.per == j]; v = z.x * z.u
        if len(z) > 9: s.append(f"{n} n {len(z)} win {(z.x > 0).mean():.0%} {v.mean():+.4g} pts ({z.x.mean() * 100:+.1f} % sigma, gross {z.g.mean() * 100:+.1f}, t {tt(z.x):+.1f})")
    return " | ".join(s)
def rnd(q, W, t, n=200):
    g0 = np.random.default_rng(3); X = W["X"]; u = W["u"]; qt = (W["day"].year * 4 + W["day"].quarter).values; good = np.isfinite(u); grp = {a: np.flatnonzero((qt == a) & good) for a in np.unique(qt)}; o = np.empty((len(q), n))
    for i, (d, e, sn, st) in enumerate(zip(q.d, q.e, q.sn, q.st)):
        D = g0.choice(grp[qt[d]], n); s = -sn; p = X["o"][D, e][:, None]; U = u[D][:, None]; h, l = X["h"][D, e:EN], X["l"][D, e:EN]; f, a = ((h - p) / U, (p - l) / U) if s == 1 else ((p - l) / U, (h - p) / U); A = first(a >= st); B = first(f >= t * st) if t < 99 else np.full(n, 99999); o[i] = np.where((A <= B) & (A < 99999), -st, np.where(B < 99999, t * st, (X["c"][D, EN - 1] - p[:, 0]) * s / U[:, 0]))
    return o.mean(0)
if __name__ == "__main__":
    f = f"{TMP}/open_rule.pkl"
    if not os.path.exists(f): pd.to_pickle(pd.concat([cand(m, world(m)) for m in ("NQ", "ES")]).sort_values("e", kind="stable"), f)
    E = pd.read_pickle(f)
    if sys.argv[1] == "main":
        S = []
        for r in GR: q = take(E, r); a = q[q.per == 1]; b = q[q.per == 0]; c = q[q.per == 2]; S.append((tt(a.x), b.g.mean(), tt(b.g), c.x.mean(), tt(c.x), len(a), r))
        ok = sorted([s for s in S if s[1] > 0 and s[5] >= 100], key=lambda s: -s[0]); A = np.array([[s[0], s[2], s[4]] for s in S]); print(f"{len(S)} rules: net positive 2020-23 {np.mean(A[:, 0] > 0):.0%}, gross positive 2012-19 {np.mean(A[:, 1] > 0):.0%}, net positive JUDGE {np.mean(A[:, 2] > 0):.0%}; rank agreement 2020-23 - judge {pd.Series(A[:, 0]).corr(pd.Series(A[:, 2]), method='spearman'):+.2f}, 2012-19 - judge {pd.Series(A[:, 1]).corr(pd.Series(A[:, 2]), method='spearman'):+.2f}")
        print("\nby setting, median t: 2020-23 / 2012-19 gross / judge"); [print(f"  {lab:14}" + " | ".join(f"{v}: " + " / ".join(f"{np.median([s[j] for s in S if s[6][i] == v]):+.1f}" for j in (0, 2, 4)) for v in sorted({r[i] for r in GR}, key=str))) for i, lab in enumerate(("off the low", "depth", "over night low", "trend", "yesterday", "exit"))]
        print("\nfirst five by the rule (first = PICK)"); [print("  " + name(s[6]) + "\n     " + "\n     ".join(f"{m} {line(q[q.m == m])}" for q in [take(E, s[6])] for m in ("NQ", "ES"))) for s in ok[:5]]
        P = ok[0][6]; print("\nPICK against random entries (same minute, side, stop, other days of the quarter)"); q = take(E, P)
        for m in ("NQ", "ES"):
            W = world(m)
            for j, n in ((1, "2020-23"), (2, "2023-26")): z = q[(q.m == m) & (q.per == j)]; b = rnd(z, W, P[5]); print(f"  {m} {n}: real {z.g.mean() * 100:+.1f} random {b.mean() * 100:+.1f} % sigma, beats {np.mean(z.g.mean() > b):.0%}")
        print("\nPICK on markets not used here")
        for m in ("DAX", "XAG", "GBPUSD", "USDJPY"):
            W = own(m); F = cand(m, W); q = take(F, P); b = rnd(q, W, P[5]); print(f"  {m:7}{line(q)}\n          all n {len(q)} gross t {tt(q.g):+.1f}, random {b.mean() * 100:+.1f}, beats {np.mean(q.g.mean() > b):.0%}"); pos = [tt(take(F, r).g) for r in GR]; print(f"          all {len(GR)} rules: gross positive {np.mean(np.array(pos) > 0):.0%}, median t {np.median(pos):+.1f}, best {max(pos):+.1f}")
    else:
        yr = E.day.dt.year; T = {r: take(E, r)[["m", "day", "sn", "x", "u", "g"]].assign(y=lambda q: q.day.dt.year) for r in GR}
        for lab, start, col in (("learn from 2012 on, net", 2012, "x"), ("learn from 2012 on, gross", 2012, "g"), ("learn on the last 5 years, net", None, "x")):
            o = []; pk = []
            for y in range(2017, 2027):
                s0 = start or y - 5; b = max(((tt(q[col][k]), i, r) for i, (r, q) in enumerate(T.items()) for k in [(q.y >= s0) & (q.y < y)] if k.sum() >= 100)); pk.append(b[2]); o.append(T[b[2]][T[b[2]].y == y])
            q = pd.concat(o); print(f"\n{lab}"); [print(f"  {m} n {len(z)} win {(z.x > 0).mean():.0%} {(z.x * z.u).mean():+.2f} pts t {tt(z.x):+.1f} | by year " + ", ".join(f"{y} {(a.x * a.u).mean():+.1f} ({len(a)})" for y, a in z.groupby('y'))) for m in ("NQ", "ES") for z in [q[q.m == m]]]; print("  last pick: " + name(pk[-1]) + f" | different picks {len(set(pk))}")
