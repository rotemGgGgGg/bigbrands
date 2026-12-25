"""Fixed lines at 18:00: how often does each really hold, seller's recipe against ours, 2020-2026 only.   python levels.py -> levels.txt"""
import sys; from core import *
P = (58, 64, 80, 88); G = dict(zip(P, (.8064, .9154, 1.2816, 1.5548))); pin = lambda y, q, t: np.mean(np.maximum(t * (y - q), (t - 1) * (y - q)))
if __name__ == "__main__":
    for m in sys.argv[1:] or ("NQ", "ES", "GOLD"):
        S, A, r = frame(m); te = S.index >= SPLIT; print(f"\n=== {m}: {len(S)} days {S.index[0].date()} to {S.index[-1].date()}, judged on {te.sum()} days from 2020"); K = {}
        for how in ("seller", "ewma", "smart"):
            sg, b = forecast(S, how); ok = sg.notna(); tr = ok & ~te
            for side in ("up", "dn"):
                y = S[side] / sg
                for kind in ("bell curve", "learned", "learned, rolling 750 days"):
                    if (how == "seller") != (kind == "bell curve"): continue
                    q = {p: (np.full(len(S), G[p]) if kind == "bell curve" else np.full(len(S), np.quantile(y[tr], p / 100)) if kind == "learned" else y.rolling(750, min_periods=400).quantile(p / 100).shift().values) for p in P}
                    hold = [np.mean((y.values <= q[p])[te]) * 100 for p in P]; loss = np.mean([pin(S[side].values[te], (q[p] * sg.values)[te], p / 100) for p in P]) * 1e4
                    tz = pd.qcut(sg[te].rank(), 3, labels=False).values; hv = [np.mean((y.values <= q[80])[te][tz == i]) * 100 for i in range(3)]; ev = (S.NFP | S.FOMC).values[te]
                    print(f"  {how:6} {kind:26} {side}: 58/64/80/88 line held {hold[0]:.0f}/{hold[1]:.0f}/{hold[2]:.0f}/{hold[3]:.0f} % | 80 line in calm/mid/wild days {hv[0]:.0f}/{hv[1]:.0f}/{hv[2]:.0f} | on Fed+jobs days {np.mean((y.values <= q[80])[te][ev]) * 100:.0f} | loss {loss:.3f}")
                    if kind == "learned" and how == "smart": K[side] = {p: round(float(q[p][0]), 3) for p in P}
            if how == "smart": print("  weights", {k: float(v) for k, v in b.items()}, "\n  distances", K); z = np.log(np.sqrt(S.rv) / sg)[te]; print("  day type on 2020+ (real volatility / forecast): " + ", ".join(f"{n} {np.exp(z[S[n][te].values].mean()):.2f}" for n in ("NFP", "FOMC")), f"| forecast correlation with real {np.corrcoef(np.log(sg[te]), np.log(np.sqrt(S.rv[te])))[0, 1]:.2f}")
