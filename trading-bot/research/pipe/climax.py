"""CLIMAX - reversal_vol found the day's real high / low comes on 1.3-1.9x normal volume (shuffled days 1.1-1.3x; z 16-27
in 2018-21 AND 2022-26, NQ and ES). The trap: maybe EVERY new day high comes on volume (stops, breakouts) and the final
one is just the last. So in real time: at every minute from 10:00 to 15:00 that makes a NEW RTH day high (low), knowing
only the past -
  ratio = that minute's volume / its 20-day median at that time of day
  final = it stays the day's high (low) | fade = points against it over the next 30 minutes
QUESTION 1 (no trade): do high-volume new highs end up final more often than low-volume new highs? (by ratio fifths)
QUESTION 2 (trade, written before the run): FADE a new high (low) whose ratio >= R, entered at the next minute's open,
  stop = the extreme +/- S x ADR, out after M minutes or at 15:55; R 2 / 3 / 4, S 0.05 / 0.10, M 30 / 60 (12 variants);
  one trade per side per day, the first that qualifies. Chosen on 2018-21, judged once on 2022-26.
  NULL = the same new-high minutes WITHOUT the volume condition, matched count, random picks (does volume add anything?)
  and the family max over the 12 variants. Costs: MNQ 0.5 pt + $1.24, MES 0.5 pt + $1.24.
    python pipe\\climax.py [NQ|ES]     -> pipe\\out\\climax_<mk>.md
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm, MK
T0, T1 = hm("09:30"), hm("16:00"); A, B, X = hm("10:00"), hm("15:00"), hm("15:55")
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def events(mk):
    S = load(mk, since="2017-10-01"); hist, rg, ev = [], [], []
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]; rg.append(y["h"][T0:T1].max() - y["l"][T0:T1].min()); v = s["v"].astype(float)
        if len(hist) >= 20 and len(rg) >= 20 and s["d"].year >= 2018 and v[T0:T1].sum() > 0:
            norm = np.maximum(np.median(np.stack(hist[-20:]), 0), 1.0); adr = float(np.mean(rg[-20:]))
            h, l, c, o = s["h"], s["l"], s["c"], s["o"]; dh = np.maximum.accumulate(h[T0:T1]); dl = np.minimum.accumulate(l[T0:T1])
            fh, fl = h[T0:T1].max(), l[T0:T1].min()
            for m in range(A, B):
                k = m - T0
                for side in (1, -1):                                # 1 = new high (fade short), -1 = new low (fade long)
                    new = h[m] > dh[k - 1] if side == 1 else l[m] < dl[k - 1]
                    if not new: continue
                    ext = h[m] if side == 1 else l[m]
                    ev.append(dict(d=s["d"], m=m, side=side, ratio=v[m] / norm[m - T0], final=(ext >= fh) if side == 1 else (ext <= fl),
                                   speed=abs(c[m] - c[m - 5]) / adr,
                                   ext=ext, adr=adr, i=i))
        if v[T0:T1].sum() > 0: hist.append(v[T0:T1])
    return S, pd.DataFrame(ev)


def trade(S, e, Sk, M, m_):
    s = S[int(e.i)]; sd = -int(e.side); a = int(e.m) + 1; ent = s["o"][a]; stp = e.ext + e.side * Sk * e.adr
    end = min(a + M, X)
    for t in range(a, end + 1):
        if (s["h"][t] >= stp) if sd == -1 else (s["l"][t] <= stp): x = stp; break
    else: x = s["c"][end]
    return ((x - ent) * sd - m_["slip"]) * m_["pv"] - m_["comm"]


def main(mk):
    m_ = MK[mk]; S, E = events(mk); E["yr"] = pd.DatetimeIndex(E.d).year
    say(f"CLIMAX {mk} | {len(E):,} new day highs / lows between 10:00 and 15:00, {E.d.nunique()} days")
    say("\n## 1 - does a high-volume new extreme end up final more often? (fifths of the volume ratio)")
    for pn, P in (("2018-21", E[E.yr <= 2021]), ("2022-26", E[E.yr >= 2022])):
        q = pd.qcut(P.ratio, 5, labels=False, duplicates="drop")
        say(f"   {pn}: " + " | ".join(f"Q{j + 1} ratio {P.ratio[q == j].median():.2f}: final {100 * P.final[q == j].mean():4.1f}%" for j in range(int(q.max()) + 1)))
    days = pd.DatetimeIndex(sorted(E.d.unique())); rng = np.random.default_rng(8)
    def book(R, Sk, M, pick=None):
        Q = E[E.ratio >= R] if pick is None else pick
        Q = Q.sort_values(["d", "m"]).groupby(["d", "side"]).head(1)
        u = np.array([trade(S, e, Sk, M, m_) for e in Q.itertuples()]); return Q, u
    def stat(Q, u, sel):
        k = sel(pd.DatetimeIndex(Q.d)); x = u[np.asarray(k)]
        return (len(x), float(x.sum()), float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else 0.0)
    ch, ju = (lambda d: d.year <= 2021), (lambda d: d.year >= 2022)
    say("\n## 2 - FADE the high-volume new extreme (12 variants, chosen on 2018-21)")
    res = []
    for R, Sk, M in itertools.product((2, 3, 4), (0.05, 0.10), (30, 60)):
        Q, u = book(R, Sk, M); a, b = stat(Q, u, ch), stat(Q, u, ju)
        # null: same days / sides / count, a random new extreme of that day-side regardless of volume
        nt = []
        for _ in range(100):
            pk = E.merge(Q[["d", "side"]], on=["d", "side"]).groupby(["d", "side"]).sample(1, random_state=int(rng.integers(1e9)))
            Qn, un = book(0, Sk, M, pick=pk); nt.append(stat(Qn, un, ch)[2])
        res.append(((R, Sk, M), a, b, np.array(nt)))
        say(f"   ratio >= {R}, stop {Sk} ADR, {M} min: 2018-21 n {a[0]:4d} ${a[1]:>8,.0f} t {a[2]:+5.2f} (random new extremes 95% t {np.percentile(nt, 95):+.2f})"
            f" | 2022-26 n {b[0]:4d} ${b[1]:>8,.0f} t {b[2]:+5.2f}")
    fam = np.percentile(np.max(np.stack([r[3] for r in res]), 0), 95)
    best = max(res, key=lambda r: r[1][2]); (R, Sk, M), a, b, _ = best
    ok = a[2] > fam and a[1] > 0 and b[1] > 0 and b[2] >= 1.5
    say(f"\n## VERDICT: best on 2018-21 = ratio >= {R}, stop {Sk} ADR, {M} min: t {a[2]:+.2f} vs family bar {fam:+.2f} -> judged on 2022-26: n {b[0]}, ${b[1]:+,.0f}, t {b[2]:+.2f}"
        f" -> {'ALIVE - build it further' if ok else 'DEAD'}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"climax_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "NQ")
