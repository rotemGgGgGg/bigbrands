"""FIB 10:42 - user idea (08.12.2026). Israel time. The leg from the 10:42 candle to the 10:49 candle (1-min):
up (10:49 close > 10:42 close) -> fib from the 10:42 LOW to the 10:49 HIGH, buy limit at the 0.5 retrace;
down -> fib from the 10:42 HIGH to the 10:49 LOW, sell limit at 0.5. Limit live 10:50-11:30 Israel, one trade a day.
(10:42 Israel = 03:42 NY, 04:42 NY in the weeks the clocks differ by 6 h.) Fixed BEFORE the run:
  entry   0.382 / 0.5 / 0.618 / 0.705 retrace
  stop    at the leg's start (fib 1.0), or 2 / 5 pts beyond it
  target  back to the leg's end (fib 0) | extension 0.272 / 0.618 beyond it | fixed +10 / +20 from the entry
  end     out at 11:30 Israel, or let it run to 15:55 NY
  -> 4 x 3 x 5 x 2 = 120 variants. Cost 0.5 pt. The fill minute's whole adverse range counts against the trade.
JUDGE: the highest t on 2023-24 (n >= 80) -> once on 2025-26 and on 2020-22: avg > 0, t >= 2, above the 95th pct of 200
random-side twins. PLACEBO TIMES: the same chosen rule with 30 random 7-minute anchor pairs inside 10:00-11:20 Israel
(is 10:42 -> 10:49 special, or does any pair do the same?) -> real must beat >= 90 % of them.
    python prop\\fib1042.py     (~3-8 min) -> prop\\fib1042_results.txt + prop\\fib1042_grid.csv
"""
import os, sys, itertools, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
FLAT, COST = J(15, 55), 0.5
ENT, STOPB, TGTS, ENDS = (0.382, 0.5, 0.618, 0.705), (0, 2, 5), ("fib0", "ext272", "ext618", "p10", "p20"), ("1130IL", "flatNY")
NYZ, ILZ = ZoneInfo("America/New_York"), ZoneInfo("Asia/Jerusalem")
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def il(d, hh, mm):
    """NY session minute of hh:mm Israel time on trading day d"""
    t = pd.Timestamp(d.date()).replace(hour=9).tz_localize(NYZ); off = int((t.tz_convert(ILZ).utcoffset() - t.utcoffset()).total_seconds() // 3600)
    return J((hh - off) % 24, mm)


def trade(s, a_min, b_min, ent, stopb, tgt, end, side_rng=None):
    """-> pts before cost, or None (no leg / no fill)"""
    o, h, l, c = s["o"], s["h"], s["l"], s["c"]; d = s["d"]
    up = c[b_min] > c[a_min]; A = l[a_min] if up else h[a_min]; B = h[b_min] if up else l[b_min]; leg = abs(B - A)
    if leg < 2: return None
    sd = 1 if up else -1; L = B - sd * ent * leg
    sl = abs(L - A) + stopb
    tp = {"fib0": abs(B - L), "ext272": abs(B - L) + 0.272 * leg, "ext618": abs(B - L) + 0.618 * leg, "p10": 10.0, "p20": 20.0}[tgt]
    a, b = b_min + 1, il(d, 11, 30); xend = b if end == "1130IL" else FLAT
    f = np.nonzero((l[a:b] <= L) if sd == 1 else (h[a:b] >= L))[0]
    if not len(f): return None
    k = a + int(f[0])
    if side_rng is not None: sd = 1 if side_rng.random() < 0.5 else -1     # random-side twin: same fill, same distances
    if ((L - l[k]) if sd == 1 else (h[k] - L)) >= sl: return -sl
    if k >= xend: return (c[k] - L) * sd
    hh, ll = h[k + 1:xend + 1], l[k + 1:xend + 1]; adv = (L - ll) if sd == 1 else (hh - L); fav = (hh - L) if sd == 1 else (L - ll)
    js = np.argmax(adv >= sl) if (adv >= sl).any() else 10 ** 6; jt = np.argmax(fav >= tp) if (fav >= tp).any() else 10 ** 6
    if js == jt == 10 ** 6: return (c[xend] - L) * sd
    return -sl if js <= jt else tp


def book(S, days, P, anchors=None, side_rng=None):
    out = []
    for i in days:
        s = S[i]; am, bm = (il(s["d"], 10, 42), il(s["d"], 10, 49)) if anchors is None else (il(s["d"], *anchors[0]), il(s["d"], *anchors[1]))
        r = trade(s, am, bm, *P, side_rng=side_rng)
        if r is not None: out.append(r - COST)
    return np.array(out)


def st(r):
    if len(r) < 2: return dict(n=len(r), win=np.nan, avg=np.nan, t=np.nan)
    sd = r.std(ddof=1); return dict(n=len(r), win=100 * np.mean(r > 0), avg=r.mean(), t=r.mean() / sd * np.sqrt(len(r)) if sd > 0 else np.nan)


def fm(x): return f"n {x['n']:4d} win {x['win']:5.1f}% avg {x['avg']:+6.2f} (MNQ ${2 * x['avg']:+6.2f}) t {x['t']:+5.2f}" if x["n"] > 1 else f"n {x['n']}"


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); yr = np.array([s["d"].year for s in S])
    P_ = {"23-24": [i for i in range(len(S)) if 2023 <= yr[i] <= 2024], "25-26": [i for i in range(len(S)) if yr[i] >= 2025], "20-22": [i for i in range(len(S)) if 2020 <= yr[i] <= 2022]}
    say("FIB 10:42 - 0.5 of the 10:42 -> 10:49 Israel leg, limit until 11:30 Israel (pts per NQ after 0.5 cost)\n")
    rows = []
    for P in itertools.product(ENT, STOPB, TGTS, ENDS):
        a, b = st(book(S, P_["23-24"], P)), st(book(S, P_["25-26"], P))
        rows.append(dict(entry=P[0], stop=P[1], target=P[2], end=P[3], n_a=a["n"], win_a=a["win"], avg_a=a["avg"], t_a=a["t"], n_b=b["n"], win_b=b["win"], avg_b=b["avg"], t_b=b["t"]))
    G = pd.DataFrame(rows); G.to_csv(os.path.join(H, "fib1042_grid.csv"), index=False)
    pos = G[(G.n_a >= 80) & (G.avg_a > 0)]
    say(f"{len(pos)} of {len(G)} variants positive on 2023-24; {int((pos.avg_b > 0).sum())} of them positive on 2025-26 (noise ~50 %)")
    say("top 10 by t on 2023-24:")
    for _, r in G[G.n_a >= 80].sort_values("t_a", ascending=False).head(10).iterrows():
        say(f"  {r.entry:.3f} stop+{r.stop} {r.target:6} {r.end:6} | 23-24 n {r.n_a} win {r.win_a:.0f}% avg {r.avg_a:+.2f} t {r.t_a:+.2f} | 25-26 n {r.n_b} win {r.win_b:.0f}% avg {r.avg_b:+.2f} t {r.t_b:+.2f}")
    ok = G[G.n_a >= 80]
    if not len(ok): say("fewer than 80 trades on 2023-24 -> nothing to judge")
    else:
        r = ok.sort_values("t_a", ascending=False).iloc[0]; P = (r.entry, int(r.stop), r.target, r.end)
        B = book(S, P_["25-26"], P); C = book(S, P_["20-22"], P); sb = st(B)
        rng = np.random.default_rng(4); tw = [st(book(S, P_["25-26"], P, side_rng=rng))["avg"] for _ in range(200)]; p95 = np.nanpercentile(tw, 95)
        allp = P_["23-24"] + P_["25-26"]; real = st(book(S, allp, P))["avg"]; rp = np.random.default_rng(5); pl = []
        for _ in range(30):
            m0 = int(rp.integers(0, 73)); a0 = (10 * 60 + m0); b0 = a0 + 7
            pl.append(st(book(S, allp, P, anchors=((a0 // 60, a0 % 60), (b0 // 60, b0 % 60))))["avg"])
        pl = np.array(pl); beat = np.nanmean(real > pl)
        gate = sb["n"] >= 40 and sb["avg"] > 0 and sb["t"] >= 2 and sb["avg"] > p95 and beat >= 0.9
        say(f"\nCHOSEN on 2023-24: entry {P[0]}, stop {P[1]} beyond the leg start, target {P[2]}, end {P[3]}")
        say(f"  2023-24: {fm(st(book(S, P_['23-24'], P)))}")
        say(f"  2025-26 JUDGE: {fm(sb)} | random side 95th {p95:+.2f}")
        say(f"  2020-22 second judge: {fm(st(C))}")
        say(f"  placebo times (30 random 7-min pairs 10:00-11:20 Israel, 2023-26): real {real:+.2f} beats {beat:.0%} (mean {np.nanmean(pl):+.2f})")
        say(f"  GATE -> {'PASS' if gate else 'FAIL'}   | ~{sb['n'] / 1.9:.0f} trades a year")
    open(os.path.join(H, "fib1042_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
