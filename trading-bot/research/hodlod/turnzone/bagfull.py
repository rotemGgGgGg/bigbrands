"""The full machine of aimfix.py (the +7.4 points lead) as an average of 12 models on resampled learning days; 09:30-10:30, same bar 1 %; against random entries with the same minute, side, stop and quarter.   python bagfull.py part K | python bagfull.py sum"""
import sys; A = sys.argv[1:]; sys.argv = ["x", "none"]; src = open("aimfix.py", encoding="utf-8").read().split('if sys.argv[1] == "main"')[0]; exec(src)
if A[0] == "part":
    dd = pd.factorize(E.day)[0]; o = np.zeros(len(E)); y = E.g4.clip(-1, 2).values
    for k in range(int(A[1]) * 3, int(A[1]) * 3 + 3):
        w = np.random.default_rng(100 + k).poisson(1, dd.max() + 1)[dd].astype(float)
        for t in range(2017, 2027): a, b = (yr < t) & (w > 0), yr == t; o[b] += HR(max_iter=60, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=4000, l2_regularization=100, early_stopping=False, random_state=1).fit(X[a], y[a], sample_weight=w[a]).predict(X[b]) / 12
    np.save(f"{TMP}/bagfull_{A[1]}.npy", o)
else:
    h = sum(np.load(f"{TMP}/bagfull_{k}.npy") for k in range(4)); h[yr < 2017] = -9; from open_rule import rnd
    for bar in (0, .01, .02): print(f"expects {bar:.0%}+"); [print(f"  {m:4} {line(pick(h, m, '09:30-10:30', bar))}") for m in ms]
    for m in ("NQ", "ES"):
        q = pick(h, m, "09:30-10:30"); print(f"{m} bar 1 %: all n {len(q)} win {(q.x > 0).mean():.0%} {(q.x * q.u).mean():+.1f} pts t {tt(q.x):+.1f}")
        for s, n in ((-1, "buy lows"), (1, "sell highs")): z = q[q.sn == s]; b = rnd(z, world(m), 4); print(f"   {n} n {len(z)} {(z.x * z.u).mean():+.1f} pts; gross {z.g4.mean() * 100:+.1f} random {b.mean() * 100:+.1f} % sigma, beats {np.mean(z.g4.mean() > b):.0%}")
