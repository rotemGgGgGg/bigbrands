"""The zone drawn after the bounce (first time the map says 80 / 90 %, 03:00-15:00): how often does price come back to it, and does it hold THEN? Zone = the extreme and .1 sigma on each side. Buy the return at the inner edge, stop at the outer edge.   python retest.py -> retest.txt"""
from zones import *
E = pd.read_pickle(f"{TMP}/turn.pkl")
for i, m in enumerate(("NQ", "ES", "GOLD")):
    W = world(m); u = W["u"]
    for th in (.8, .9):
        r = E[(E.mk == i) & (E.b >= th)].sort_values("min").groupby(["d", "side"]).head(1); o = []
        for sn in (-1, 1):
            q = r[r.side == sn]; g = -sn; H, L = (W["X"]["h"], W["X"]["l"]) if g == 1 else (-W["X"]["l"], -W["X"]["h"]); C = W["X"]["c"] * g; d = q.d.values; m0 = q["min"].values; j = np.arange(M1)[None]; lo = np.where(j < m0[:, None], L[d], np.inf).min(1); U = u[d]; k = first((j >= m0[:, None]) & (j < END) & (L[d] <= (lo + .1 * U)[:, None])); back = k < 99999; jj = np.arange(END)[None]; ent = lo + .1 * U; a = first((jj >= k[:, None]) & (L[d][:, :END] <= (lo - .1 * U)[:, None])); D = dict(day=q.day.values, back=back, hold=q.y1.values, u=U)
            for R in (1, 2): b = first((jj > k[:, None]) & (H[d][:, :END] >= (ent + R * .2 * U)[:, None])); D[f"t{R}"] = np.where((a <= b) & (a < 99999), -.2 * U, np.where(b < 99999, R * .2 * U, C[d, END - 1] - ent)) - CO[m]
            o.append(pd.DataFrame(D))
        o = pd.concat(o)
        for n, a, b in (("2016-19", "2016", "2020-01-01"), ("2020-23", "2020-01-01", "2023-07-01"), ("2023-26", "2023-07-01", "2027")): q = o[(o.day >= a) & (o.day < b)]; z = q[q.back]; print(f"{m:4} {th:.0%} {n}: {len(q)} zones, held {q.hold.mean():.0%} | price came back in {q.back.mean():.0%}, and then it held {z.hold.mean():.0%} | buy the return 1R {z.t1.mean():+.1f} pts (win {(z.t1 > 0).mean():.0%}), 2R {z.t2.mean():+.1f} (win {(z.t2 > 0).mean():.0%}, t {(z.t2 / z.u).mean() / (z.t2 / z.u).std() * len(z) ** .5:+.1f}) | by year held " + ", ".join(f"{str(y)[2:]}:{v:.0%}" for y, v in q.groupby(q.day.dt.year).hold.mean().items()))
