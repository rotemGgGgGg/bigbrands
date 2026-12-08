"""NIGHT LAB - follow-up of round 55 (the overnight hold passed all four blocks). Fixed BEFORE the run. NQ 2011-26.
A. OVERNIGHT WINDOWS, long only, one trade a day (pts per NQ after 0.5 cost; blocks 2011-16 | 17-22 | 23-24 | 25-26):
   N0 15:59 -> 09:30 (round 55, reference; NOT prop-legal - most prop firms want you flat 16:59-18:00 NY)
   N1 18:00 open -> 09:30 open  (prop-legal: inside one session)       N2 18:00 -> 03:00 (Asia)      N3 03:00 -> 09:30 (London -> NY)
   N5 = N1 only after a red RTH day                                    DAY 09:30 -> 15:59 (the other half, for contrast)
   KEEP = positive in all four blocks and t >= 2. Risk per window: worst night, longest losing streak, max drawdown.
B. GAP FADE grid (12 variants, all judged on the same four blocks - with 12 tries, ~1 passes by luck at t >= 2):
   threshold 0.2 / 0.3 / 0.5 x the 20-day RTH range | exit 10:30 / 12:00 | target the full gap / half the gap, stop = gap.
C. LUCID PRO 25K with N1 (and N5): 1 / 2 / 3 / 5 MNQ, the worst point of the night counts against the max loss;
   eval window 250 days (propbook.py); start days 2020-25. Zero-edge reference: the same nights with a coin-flip side.
    python prop\\night_lab.py     (~3-8 min) -> prop\\night_lab_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
O930, C1559, N1030, N1200, A0, A3 = J(9, 30), J(15, 59), J(10, 30), J(12, 0), 0, J(3, 0)
BLOCKS = ((2011, 2016), (2017, 2022), (2023, 2024), (2025, 2026))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def hold(S, i, a, b, prev=False, side=1):
    """long (side 1) from the open of minute a to the open of minute b of session i (prev: entry = 15:59 close of i-1)"""
    s = S[i]; e = S[i - 1]["c"][C1559] if prev else s["o"][a]; x = s["o"][b]
    lo = min(s["l"][:b].min(), e) if prev else s["l"][a:b].min(); hi = max(s["h"][:b].max(), e) if prev else s["h"][a:b].max()
    worst = (lo - e) if side == 1 else (e - hi)
    return (x - e) * side - 0.5, worst, e


def windows(S):
    W = {"N0": [], "N1": [], "N2": [], "N3": [], "N5": [], "DAY": []}
    for i in range(21, len(S)):
        y = S[i]["d"].year; p = S[i - 1]
        W["N0"].append((y, i, *hold(S, i, 0, O930, prev=True)))
        W["N1"].append((y, i, *hold(S, i, A0, O930))); W["N2"].append((y, i, *hold(S, i, A0, A3))); W["N3"].append((y, i, *hold(S, i, A3, O930)))
        if p["c"][C1559] < p["o"][O930]: W["N5"].append((y, i, *hold(S, i, A0, O930)))
        s = S[i]; W["DAY"].append((y, i, s["c"][C1559] - s["o"][O930] - 0.5, s["l"][O930:C1559 + 1].min() - s["o"][O930], s["o"][O930]))
    return W


def report(name, T):
    a = np.array([t[2:] for t in T], float); y = np.array([t[0] for t in T]); p, w, px = a[:, 0], a[:, 1], a[:, 2]; r = p / px
    tt = r.mean() / r.std(ddof=1) * np.sqrt(len(r)); blk = [(p[(y >= b0) & (y <= b1)].mean(), r[(y >= b0) & (y <= b1)].mean(), 100 * np.mean(p[(y >= b0) & (y <= b1)] > 0)) for b0, b1 in BLOCKS]
    ls = cur = 0
    for x in p: cur = cur + 1 if x <= 0 else 0; ls = max(ls, cur)
    eq = np.cumsum(r * 20000); dd = (eq - np.maximum.accumulate(eq)).min()                       # pts at a 20,000 index level
    ok = all(b[1] > 0 for b in blk) and tt >= 2
    say(f"  {name:4} n {len(p):5d} t {tt:+5.2f} | " + " | ".join(f"{b0}-{str(b1)[2:]} {pt:+6.2f} ({wr:.0f}%)" for (b0, b1), (pt, _, wr) in zip(BLOCKS, blk))
        + f" | worst night {w.min():+.0f} pts | lose streak {ls} | DD {dd:+.0f} pts@20k -> {'KEEP' if ok else 'no'}")


def gap(S, thr, exit_m, half):
    out = []
    for i in range(21, len(S)):
        pc = S[i - 1]["c"][C1559]; s = S[i]; op = s["o"][O930]; g = op - pc
        atr = np.mean([S[j]["h"][O930:C1559 + 1].max() - S[j]["l"][O930:C1559 + 1].min() for j in range(i - 20, i)])
        if abs(g) < thr * atr: continue
        sd = -np.sign(g); tp = abs(g) * (0.5 if half else 1.0); sl = abs(g); res = None
        for m in range(O930, exit_m):
            adv = (op - s["l"][m]) if sd == 1 else (s["h"][m] - op); fav = (s["h"][m] - op) if sd == 1 else (op - s["l"][m])
            if adv >= sl: res = -sl; break
            if fav >= tp: res = tp; break
        if res is None: res = (s["c"][exit_m - 1] - op) * sd
        out.append((s["d"].year, i, res - 0.5, -sl, op))
    return out


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = [s for s in dfr_zones.load() if s["d"].year >= 2010]
    say(f"NIGHT LAB - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} (pts per NQ after cost; MNQ $ = pts x 2)\n")
    W = windows(S)
    say("A. OVERNIGHT WINDOWS (long only)")
    for k, T in W.items(): report(k, T)
    say("\nB. GAP FADE grid")
    for thr in (0.2, 0.3, 0.5):
        for ex, exn in ((N1030, "10:30"), (N1200, "12:00")):
            for half in (False, True):
                T = gap(S, thr, ex, half); say(f"  gap >= {thr} ATR, out {exn}, target {'half' if half else 'full'} gap:"); report("GAP", T)
    say("\nC. LUCID PRO 25K (net per account bought, start days by year; zero-edge = coin-flip side on the same nights)")
    N = len(S); yr = np.array([s["d"].year for s in S]); acc = A.ACC["Pro"]; rng = np.random.default_rng(6)
    for name in ("N1", "N5"):
        T = W[name]
        for mnq in (1, 2, 3, 5):
            days = [[] for _ in range(N)]; coin = [[] for _ in range(N)]
            for y, i, p, w, e in T:
                days[i].append((p * 2 * mnq, w * 2 * mnq))
                sd = 1 if rng.random() < 0.5 else -1; pp, ww, _ = hold(S, i, A0, O930, side=sd); coin[i].append((pp * 2 * mnq, ww * 2 * mnq))
            row = []
            for y0, y1 in ((2020, 2022), (2023, 2024), (2025, 2025)):
                st = [i for i in range(N) if y0 <= yr[i] <= y1]
                r1, r0 = PB.study(days, st, acc), PB.study(coin, st, acc)
                row.append(f"{y0}-{str(y1)[2:]} {r1['net']:+5.0f}$ (pay {r1['payout']:.0%}) vs coin {r0['net']:+5.0f}$")
            say(f"  {name} {mnq} MNQ | " + " | ".join(row))
    say("\nPro rule check needed: Lucid/most firms close positions 16:59 NY; N1 (18:00 -> 09:30) stays inside one session.")
    open(os.path.join(H, "night_lab_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
