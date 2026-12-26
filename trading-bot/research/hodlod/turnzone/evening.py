"""Simple and readable: enter in the evening / night by the clock, both sides, after a day that went against us or not; stop 20-40, target 1:4 ... hold to 16:45. NQ and ES. Luck = sign-flipped days; drift control = the other side.
python evening.py NQ"""
from zones import *; from spike import outcomes, STP, TGT
mk = sys.argv[1]; W = world(mk); X = W["X"]; u = W["u"]; day = W["day"]; n = len(u); ok = np.flatnonzero(np.isfinite(u) & (day >= pd.Timestamp("2016-01-01"))); D = day[ok]; blk = np.where(D < C0, 0, np.where(D < C1, 1, 2)); mo = np.bincount(blk) / 21; wd = D.weekday.values
cl = X["c"][:, END - 1]; op = X["o"][:, 0]; r1 = np.r_[0, (cl - op)[:-1] / u[:-1]][ok]; ny = np.r_[0, (cl - X["o"][:, 930])[:-1] / u[:-1]][ok]; lh = np.r_[0, (cl - X["c"][:, 1259])[:-1] / u[:-1]][ok]; d5 = np.r_[np.zeros(5), cl[4:-1] - op[:-5]][ok] / u[ok]; d20 = np.r_[np.zeros(20), cl[19:-1] - op[:-20]][ok] / u[ok]; sg = W["sg"][ok]; med = pd.Series(W["sg"]).rolling(250, min_periods=60).median().shift().values[ok]; gap = np.r_[0, op[1:] - cl[:-1]][ok] / u[ok]
rows, TT = [], []; rng = np.random.default_rng(1); FL = rng.choice([-1., 1.], (100, len(ok)))
for t in (5, 30, 60, 90, 120, 180, 240, 300, 360, 420, 480, 540, 600, 660, 720, 810, 870):
    for g in (1, -1):
        H, L, C, O = (X["h"], X["l"], X["c"], X["o"]) if g == 1 else (-X["l"], -X["h"], -X["c"], -X["o"]); m = np.full(len(ok), t); V, Y = outcomes(H, L, C, O, ok, m, O[ok, t], u[ok], False, mk); mv = (C[ok, t - 1] - O[ok, 0]) / u[ok]; m30 = (C[ok, t - 1] - C[ok, max(t - 31, 0)]) / u[ok]
        A = {"any": r1 < 99, "yesterday against": r1 * g < 0, "yesterday hard against": r1 * g < -.5, "yesterday with": r1 * g > 0, "NY session against": ny * g < 0, "NY session hard against": ny * g < -.4, "last hour against": lh * g < -.1, "5 days against": d5 * g < 0, "20 days with": d20 * g > 0, "20 days with + yesterday against": (d20 * g > 0) & (r1 * g < 0)}
        B = {"": r1 < 99, "down since 18:00": mv < -.05, "up since 18:00": mv > .05, "dip last 30m": m30 < -.05, "wild times": sg > med, "calm times": sg <= med, "Sunday": wd == 0, "gap against": gap * g < -.05}
        for a, x in A.items():
            for b, z in B.items():
                k = x & z; c = np.bincount(blk[k], minlength=3)
                if (c < 60).any(): continue
                v = V[k].reshape(k.sum(), -1); G = np.eye(3)[blk[k]]; mu = G.T @ v / c[:, None]; h = G.T @ Y[k].reshape(k.sum(), -1) / c[:, None]; cen = v - mu[blk[k]]; sd = np.sqrt(G.T @ cen ** 2) + 1e-9; T = mu * c[:, None] / sd; F = (np.einsum("sd,db,dq->sbq", FL[:, k], G[:, :2], cen) / sd[None, :2]).min(1); TT.append(F.T)
                for q in range(v.shape[1]): rows.append((t, g, a, b, q // 5, q % 5, *(c / mo), *h[:, q], *mu[:, q], *T[:, q]))
R = pd.DataFrame(rows, columns=["t", "g", "a", "b", "s", "q", "n0", "n1", "n2", "h0", "h1", "h2", "p0", "p1", "p2", "t0", "t1", "t2"]); R["e"] = R[["t0", "t1"]].min(axis=1); F = np.concatenate(TT).max(0)
print(f"{mk}: {len(R)} rules | best early {R.e.max():.2f} | luck median {np.median(F):.2f}, share of 100 runs at or above {np.mean(F >= R.e.max()):.0%} | rank agreement {R.e.corr(R.t2, method='spearman'):+.2f}"); hh = lambda t: f"{((t + 1080) // 60) % 24:02d}:{t % 60:02d}"
for nm, Q in (("best by early", R.nlargest(15, "e")), ("long only best", R[R.g == 1].nlargest(6, "e")), ("short only best", R[R.g == -1].nlargest(6, "e")), ("plain long by clock, stop 40 hold", R[(R.g == 1) & (R.a == "any") & (R.b == "") & (R.s == 3) & (R.q == 4)]), ("long after a hard-against day, stop 40 hold", R[(R.g == 1) & (R.a == "yesterday hard against") & (R.b == "") & (R.s == 3) & (R.q == 4)]), ("short, the same", R[(R.g == -1) & (R.a == "yesterday hard against") & (R.b == "") & (R.s == 3) & (R.q == 4)])):
    print(nm)
    for r in Q.itertuples(): print(f"  {hh(r.t)} {'long ' if r.g == 1 else 'short'} {r.a} | {r.b or '-'} | stop {STP[r.s]} 1:{TGT[r.q]} | a month {r.n0:.0f}/{r.n1:.0f}/{r.n2:.0f} | wins {r.h0:.0%}/{r.h1:.0%}/{r.h2:.0%} | pts {r.p0:+.1f}/{r.p1:+.1f}/{r.p2:+.1f} | t {r.t0:.1f}/{r.t1:.1f}/{r.t2:.1f}")
