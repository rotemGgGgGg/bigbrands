"""Five best on the judgement from both tracks, with one random control: 500 random entries per trade (random day of the judged period, same hours, side, stop and exit).
    python report.py -> report.json"""
import os, json, numpy as np, base as B, flow as L, tick_engine as T
g = lambda f: json.load(open(os.path.join(B.H, f))); J, P2, FJ, FS, PK, FP = g("judge.json"), g("placebo2.json"), g("flow_judge.json"), g("flow_stability.json"), g("picks.json"), g("flow_picks.json")
A = [dict(j, track="main", beats2=p["beats2"], pick=k) for j, p, k in zip(J, P2, PK)] + [dict(j, track="flow", parent=s["parent"], parent26=s["parent26"], pick=k) for j, s, k in zip(FJ, FS, FP)]; A.sort(key=lambda r: -r["mean"]); top = A[:5]; rng = np.random.default_rng(77); Z = []
for r in top:
    p = r["pick"]; ex = p["ex"]; j = B.EX[ex][1]
    if r["track"] == "flow": st = L.SETS[p["set"]]; D = L.DEL[p["d"]]; e1, e2 = L.events(st, L.H1), L.events(st, L.H2); ok = L.cond(e2, D, L.cut(e1, D))[p["c"]]; w = p["w"]; tr = [(x[1] if w == 0 else -x[1], float(x[6 + w][j])) for x, y in zip([x for x in e2 if x[2] == D], ok) if y]; pool = L.H2; a, b, u, k = st
    else: a, b, u, k, w = B.SETS[p["set"]]; sg = B.signals(a, b, u, k, w, L.R); F = B.filters(sg, a, b, w); c = B.COMBO[p["f"]]; sg = sg[F[c[0]] & F[c[1]]]; SL = B.stops(sg, w); tr = [(int(x[1]) if w == "follow" else -int(x[1]), float(s[j])) for x, s in zip(sg, SL)]; pool = L.R
    z = []
    for s, sl in tr:
        for d, c in zip(rng.choice(pool, 500), rng.integers(b * 60, min(b + u, 930) * 60, 500)): t, q, t0, _ = T.day(int(d)); ns = t0 + int(c) * 10**9; i = max(np.searchsorted(t, ns, "right") - 1, 0); z.append(T.trade(int(d), ns, float(q[i, 2] if s > 0 else q[i, 1]), s, sl, ex))
    Z.append(np.array(z))
say = lambda n, x: dict(name=n, win=float(np.mean([(z > 0).mean() for z in x])), mean=float(np.mean([z.mean() for z in x])), w=float(np.mean([z[z > 0].mean() for z in x])), l=float(np.mean([-z[z <= 0].mean() for z in x]))); C = say("random", Z)
json.dump(dict(top=top, control=C), open(os.path.join(B.H, "report.json"), "w"), indent=1)
for r in top: print(f"{r['track']} n {r['n']} win {r['win']:.0%} mean {r['mean']:+.2f} ${2*r['mean']:+.1f} | risk:reward 1:{r['avg_win']/r['avg_loss']:.2f} | t {r['t']:.2f} | beats same days {r['beats']:.1%} random days {r['beats2']:.1%} | {r['name']}")
print(f"control win {C['win']:.0%} mean {C['mean']:+.2f} ${2*C['mean']:+.1f} 1:{C['w']/C['l']:.2f}"); print("positive on judgement: main", sum(j["mean"] > 0 for j in J), "of 20, flow", sum(j["mean"] > 0 for j in FJ), "of 20")
