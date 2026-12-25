"""Two zone ideas, fixed before the results. Choose Jan 2020 - Jun 2023, judge Jul 2023 - Dec 2026; 2012 - 2019 is a second judge. Minute bars, costs in.
S = SWEEP WITH A GAP BETWEEN NQ AND ES: the traded market takes out its low of the day that is at least 30 / 90 minutes old, and a 5-minute candle within 30 minutes closes back above that old low. Split by the other market: it did NOT take its own low of the day (gap) / it did too (no gap) / any. Hours: 03:00-09:30, 09:30-12:00, 12:00-15:00, all. Buy next open, stop .02u under the new low, target 1R 2R 4R or 16:45. Mirror for highs. First one a day and side.
P = PULLBACK WITH THE HELD ZONE AS THE STOP: first time (03:00-15:00) the map says 70 / 80 / 90 % that the low is in, buy limit .3 .5 .7 of the way back down to the low, until 15:00, stop .05u under the low, target 1R, 2R, the high of the day so far, or 16:45. All, or only with the day (price above the 18:00 open).
Pick = best t, at least 60 trades. PASS = both judges above 0 after costs, t >= 2 on the judge, beats 95 % of random entries (same minute, side, stop, target, other days of the quarter), and the same version above 0 on the other market.   python pair.py NQ -> pair_NQ.txt"""
from zones import *; JJ = np.arange(END)[None]
def sim(H, L, C, d, m, px, st, tg, u, lim=False):                                        # prices seen from the buyer's side; st, tg in points from px (tg inf = hold)
    h, l = H[d][:, :END], L[d][:, :END]; k = JJ >= m[:, None]; a = first(k & (l <= (px - st)[:, None])); b = first((JJ > m[:, None] if lim else k) & (h >= (px + tg)[:, None])); return np.where((a <= b) & (a < 99999), -st, np.where(b < 99999, tg, C[d, END - 1] - px))
def view(W, g): X = W["X"]; return ((X["h"], X["l"]) if g == 1 else (-X["l"], -X["h"])) + (X["c"] * g, X["o"] * g)
def sweeps(W, V, g, age):
    H, L, C, O_ = view(W, g); n = len(H); run = np.minimum.accumulate(L, 1); prev = np.c_[np.full(n, np.inf), run[:, :-1]]; new = L < prev; ix = np.where(new, np.arange(M1)[None], 0); la = np.maximum.accumulate(ix, 1); la = np.c_[np.zeros(n, int), la[:, :-1]]; old = np.arange(M1)[None] - la; hit = new & (old >= age); hit[:, :540] = False; hit[:, 1200:] = False; oth = np.full(n, -1); oi = V["day"].get_indexer(W["day"]); _, L2, _, _ = view(V, g); r2 = np.minimum.accumulate(L2, 1); out = []
    d, m = np.nonzero(hit); seen = set()
    for a, t in zip(d, m):
        if a in seen or oi[a] < 0: continue
        lv = prev[a, t]; c5 = np.arange(t // 5 * 5 + 5, min(t + 31, 1200), 5); ok = C[a, c5 - 1] > lv
        if not ok.any(): continue
        e = c5[ok.argmax()]; s0 = la[a, t]; b = oi[a]; gap = r2[b, e - 1] >= r2[b, max(t - 15, s0)]          # the other market has no new low from 15 minutes before the sweep up to the entry
        seen.add(a); out.append((a, e, run[a, e - 1], gap))
    return np.array(out, float).reshape(-1, 4)
def build(m):
    W, V = world(m), world("ES" if m == "NQ" else "NQ"); u = W["u"]; R = []; VW = {g: view(W, g) for g in (1, -1)}
    for age in (30, 90):
        S = [(g, sweeps(W, V, g, age)) for g in (1, -1)]
        for gn, gf in (("gap", lambda x: x == 1), ("no gap", lambda x: x == 0), ("any", lambda x: x > -1)):
            for hn, a, b in (("03-09:30", 540, 930), ("09:30-12", 930, 1080), ("12-15", 1080, 1260), ("all", 540, 1260)):
                for t in (1, 2, 4, np.inf):
                    o = []
                    for g, s in S: s = s[gf(s[:, 3]) & (s[:, 1] >= a) & (s[:, 1] < b)]; d, e = s[:, 0].astype(int), s[:, 1].astype(int); H, L, C, O_ = VW[g]; px = O_[d, e]; st = np.maximum(px - s[:, 2] + .02 * u[d], .01 * u[d]); o.append(np.stack([d, np.full(len(d), g), e, st, st * t, sim(H, L, C, d, e, px, st, st * t, u), (L[d][:, :END].min(1) >= s[:, 2] - .02 * u[d])], 1))
                    R.append((f"S | old low {age}+ min | {gn} | {hn} | target {t}R", np.concatenate(o), False))
    for th in (.7, .8, .9):
        for f in (.3, .5, .7):
            for wd in (False, True):
                for t in (1, 2, "high", np.inf):
                    o = []
                    for g in (1, -1):
                        H, L, C, O_ = VW[g]; P = (W["pl"] if g == 1 else W["ph"]).copy(); P[:, :107] = 0; P[:, 252:] = 0; k5 = first(P >= th); q = np.flatnonzero(k5 < 999); e = (k5[q] + 1) * 5; lo = np.minimum.accumulate(L, 1)[q, e - 1]; hi = np.maximum.accumulate(H, 1)[q, e - 1]; c = C[q, e - 1]; lim = c - f * (c - lo); mm = first((JJ >= e[:, None]) & (L[q][:, :END] <= lim[:, None] - TK)); k = mm < 1260
                        if wd: k &= lim > O_[q, 0]
                        q, mm, lo, hi, lim = q[k], mm[k], lo[k], hi[k], lim[k]; px = np.minimum(lim, O_[q, mm]); st = np.maximum(px - lo + .05 * u[q], .05 * u[q]); tg = np.maximum(hi - px, .02 * u[q]) if t == "high" else st * t; o.append(np.stack([q, np.full(len(q), g), mm, st, tg, sim(H, L, C, q, mm, px, st, tg, u, True), (L[q][:, :END].min(1) >= lo - .05 * u[q])], 1))
                    R.append((f"P | map {th:.0%} | back {f} | {'with the day' if wd else 'all'} | target {t if t == 'high' else str(t) + 'R'}", np.concatenate(o), True))
    return W, VW, R
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
if __name__ == "__main__":
    m = sys.argv[1]; W, VW, R = build(m); u, day = W["u"], W["day"]; c = CO[m]; rng = np.random.default_rng(6); per = lambda d: np.where(day[d] < "2012-07-01", -1, np.where(day[d] < C0, 0, np.where(day[d] < C1, 1, 2))); qt = (day.year * 4 + day.quarter).values; grp = {q: np.flatnonzero(qt == q) for q in np.unique(qt)}; Q = []
    for n, T, lim in R: d = T[:, 0].astype(int); Q.append((n, T, lim, d, per(d), (T[:, 5] - c) / u[d]))
    def show(n, T, lim, d, p, x, rnd=True):
        s = f"  {n}"
        for i, pn in ((1, "choose"), (0, "2012-19"), (2, "JUDGE")):
            k = p == i; y = T[k, 5] - c; s += f"\n      {pn:8} n {k.sum()} win {(y > 0).mean():.0%} avg {y.mean():+.1f} pts ${y.mean() * USD[m]:+.1f} avg win {y[y > 0].mean():.0f} loss {y[y <= 0].mean():.0f} t {tt(x[k]):+.1f} zone held {T[k, 6].mean():.0%}"
            if rnd and i != 1:
                b = []
                for _ in range(40):
                    dd = np.array([rng.choice(grp[qt[a]]) for a in d[k]]); y2 = np.zeros(k.sum())
                    for g in (1, -1): z = T[k, 1] == g; H, L, C, O_ = VW[g]; e = T[k, 2].astype(int)[z]; D = dd[z]; f = u[D] / u[d[k][z]]; y2[z] = (sim(H, L, C, D, e, O_[D, e], T[k, 3][z] * f, T[k, 4][z] * f, u) - c) / u[D]
                    b.append(y2.mean())
                b = np.array(b); s += f" | random {b.mean() * 100:+.1f}, real {x[k].mean() * 100:+.1f} (% of sigma), z {(x[k].mean() - b.mean()) / b.std():+.1f}"
        return s
    print(f"=== {m}: {len(Q)} versions")
    for I in "SP":
        A = sorted([q for q in Q if q[0][0] == I and (q[4] == 1).sum() >= 60], key=lambda q: -tt(q[5][q[4] == 1])); mk = lambda i: np.mean([q[5][q[4] == i].mean() > 0 for q in A]); co = pd.Series([q[5][q[4] == 1].mean() for q in A]); print(f"\n{I}: make money choose {mk(1):.0%}, 2012-19 {mk(0):.0%}, judge {mk(2):.0%}; rank agreement choose-judge {co.corr(pd.Series([q[5][q[4] == 2].mean() for q in A]), method='spearman'):+.2f}, 2012-19 - judge {pd.Series([q[5][q[4] == 0].mean() for q in A]).corr(pd.Series([q[5][q[4] == 2].mean() for q in A]), method='spearman'):+.2f}. First = PICK"); [print(show(*q, rnd=i == 0)) for i, q in enumerate(A[:3])]
    print("\nGap against no gap (all hours, 2R), zone held and points: choose / 2012-19 / judge"); [print("  " + n + ": " + " / ".join(f"n {(p == i).sum()} held {T[p == i, 6].mean():.0%} {(T[p == i, 5] - c).mean():+.1f} (t {tt(x[p == i]):+.1f})" for i in (1, 0, 2))) for n, T, _, d, p, x in Q if n[0] == "S" and "| all |" in n and "target 2R" in n]
    pd.to_pickle({n: [((T[p == i, 5] - c).mean(), tt(x[p == i])) for i in (1, 0, 2)] for n, T, _, d, p, x in Q}, f"{TMP}/pair_{m}.pkl")
