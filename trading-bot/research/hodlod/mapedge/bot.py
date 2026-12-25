"""Idea 4: does the room left on the map help the bot (08:45-10:05, touch, with the day, no Wednesday, target 10, stop 250, one add at -20)? Choose the filter on 2020 - Jun 2023 (distances scaled by price), judge on the raw bot Jul 2023 - Dec 2026, against skipping the same number at random.   python bot.py -> bot.txt"""
import sys, os; H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, "..", "..", "botnq"); sys.path[:0] = [H, B + "/streak", B + "/wide"]
from eng import *; import more as M, oldlevel as L, oldyears as Y
O = Y.O
def bot(sym, how, end=605):
    z = L.data(sym); d = z["days"]; s = 1. if sym == "NQ" else L.dayrange(z) / L.dayrange(L.data("NQ")); lastop = 22000 if sym == "NQ" else np.nanmedian(z["op"][d >= Y.CUT]); f = np.full(len(d), s) if how == "raw" else s * z["op"] / lastop
    g = Y.signals(z, 525, end, 720 - end); di = g[:, 0].astype(int); k = (d[di] >= C0) & np.isfinite(z["op"][di]) & (z["dow"][di] != 2) & ((g[:, 3] - z["op"][di]) * g[:, 1] > 0) & np.isfinite(f[di]); g = g[k]
    p, ex, ad, w = Y.sim(z, g, f, 10, 250, 1, 20, comm=M.FEE if sym == "NQ" else .38, slip=1.25 if sym == "NQ" else .25 / s); T = M.join(np.c_[g, p, ex, ad, w]); di = T[:, 0].astype(int); return d[di], T, p_pts(T[:, 4], f[di]), f[di]
def p_pts(p, f): return p * f                                                              # sim gives scaled units
def marks(sym, day, T, f):
    W = world(sym); q = W["day"].get_indexer(day); ok = q >= 0; mi = T[:, 2].astype(int) + O; l = last(mi); room = np.full(len(T), np.inf); past = {p: np.zeros(len(T), bool) for p in (50, 64, 80)}; best = np.full(len(T), np.inf)
    for (p, s), ln in W["ln"].items():
        sn = 1 if s == "up" else -1; x = (ln[q] - T[:, 3]) * sn; k = T[:, 1] == sn; best = np.where(k & (x > 0), np.minimum(best, x), best)
        if p in past: past[p] |= k & (x <= 0)
    room = np.where(np.isfinite(best), best, 0) / (10 * f); z = 10 * f / W["den"][q, l]; th = W["th"]; odds = 2 - 2 * norm.cdf(np.exp(th[0]) * z / W["w"][q, l] ** th[2]); room[~ok] = np.nan; return room, odds, past, ok
def filters(room, odds, past):
    F = {"no filter": np.ones(len(room), bool)}
    for k in (1, 2, 3, 5, 10, 15): F[f"room to next line >= {k} x target"] = room >= k
    for k in (.9, .93, .95, .97): F[f"map odds of target >= {k:.0%}"] = odds >= k
    for p in past: F[f"not past line {p}"] = ~past[p]
    return F
t_ = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 20 else -9
def desc(p, usd): w = p > 0; return f"n {len(p)} losers {(~w).sum()} win {w.mean():.1%} avg {p.mean():+.2f} pts ${p.mean() * usd:+.1f} avg win {p[w].mean():.0f} avg loss {p[~w].mean():.0f} total ${p.sum() * usd:,.0f}" if len(p) else "n 0"
if __name__ == "__main__":
  for sym in ("NQ", "ES"):
    r = np.random.default_rng(5); us = USD[sym]; D = {}; print(f"=== {sym}")
    for how in ("price", "raw"): day, T, p, f = bot(sym, how); room, odds, past, ok = marks(sym, day, T, f); D[how] = day[ok], p[ok], filters(room[ok], odds[ok], {k: v[ok] for k, v in past.items()}), f[ok], room[ok], odds[ok], len(ok) - ok.sum()
    dy, p, F, f, *_ = D["price"]; a = dy < C1; dr, pr_, Fr, fr, rm, od, miss = D["raw"]; b = dr >= C1; print(f"days without a map: {miss}. raw judge: room in targets, 5/25/50 percentile {np.round(np.nanquantile(rm[b], [.05, .25, .5]), 1)}, odds of target 5/50 % {np.quantile(od[b], [.05, .5]).round(3)}"); best = max(F, key=lambda n: t_((p / f)[a & F[n]]))
    for n in F:
        k, q = a & F[n], b & Fr[n]; sk = b.sum() - q.sum(); x = pr_[b]; tot = x[Fr[n][b]].sum(); lo = (x[Fr[n][b]] <= 0).sum(); idx = np.argsort(r.random((4000, len(x))), 1)[:, :q.sum()]; R = x[idx]; print(f" {'*' if n == best else ' '} {n}\n     choose (scaled): {desc(p[k], us)} t {t_((p / f)[k]):+.1f}\n     JUDGE  (raw):    {desc(pr_[q], us)} | skipped {sk}, better than random skipping: total {np.mean(tot > R.sum(1)):.0%}, fewer losers {np.mean(lo < (R <= 0).sum(1)):.0%}")
    x = p / f * (1. if sym == "NQ" else L.dayrange(L.data("ES")) / L.dayrange(L.data("NQ"))); o, base = [], []
    for c in pd.date_range("2021-07-01", "2026-07-01", freq="6MS"): u = dy < c; v = (dy >= c) & (dy < c + pd.DateOffset(months=6)); n = max(F, key=lambda n: t_(x[u & F[n]])); o.append(x[v & F[n]]); base.append(x[v])
    o, base = np.concatenate(o), np.concatenate(base); R = np.array([r.choice(base, len(o), replace=False).mean() for _ in range(2000)]); print(f" walk-forward of the filter choice, Jul 2021 - Dec 2026, scaled to today's price: with filter {desc(o, us)} | without {desc(base, us)} | beats random skipping {np.mean(o.mean() > R):.0%}")
