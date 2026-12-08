"""NB PROP 4 - round 66: the noise band on Flex passed the real plan (+$11,661 2018-26 vs coin 95th +$2,705) but a fill
ONE minute later (lag 2) already fails the prop gate. Is the edge in the first minute after the check, or is the
xx:00 / xx:30 clock an artifact? Fixed BEFORE the run:
A. WHERE THE LAG HURTS - pts per NQ trade after 1.0 cost (2017-22 | 2023-24 | 2025-26 | t over 2017-26):
   entry lag 1/2/3/5 with exit lag 1, and exit lag 1/2/3/5 with entry lag 1.
B. CLOCK SHIFT - the whole schedule moved by -2 / -1 / 0 / +1 / +2 minutes (signal at the close of minute t+s, fill at the
   open of t+s+1). If only s = 0 works, the edge is tied to the exact half-hour clock (fragile / data-specific).
   Pass = s = -1 and +1 both keep t >= 2 over 2017-26.
C. Flex 1 MNQ net for each shift (start 2020-22 | 2023-24 | 2025) vs 20 coin twins' 95th.
    python prop\\nb_prop4.py     (~20-40 min) -> prop\\nb_prop4_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import noise_improve as NI, nb_prop as NP, nb_prop2 as N2
J, O930, FLAT, P = NP.J, NP.O930, NP.FLAT, NP.P
OUT = NP.OUT; say = NP.say


def nb_gen(d, s, hard=40, le=1, lx=1, sh=0, cost=1.0, rng=None):
    """noise band with entry lag le, exit lag lx (minutes after the signal minute), schedule shifted by sh minutes"""
    o, c, vw = d["o"], d["c"], d["vw"]; up = d["ub"] * (1 + P["k"] * d["sig"]); lo = d["lb_"] * (1 - P["k"] * d["sig"])
    hi, lw = s["h"][O930:], s["l"][O930:]; out = []; pos = 0; e = 0.0; t0 = 0; sr = 0; last = len(o) - 1
    def close(tx, px):
        w = (lw[t0:tx + 1].min() - e) if pos == 1 else (e - hi[t0:tx + 1].max())
        out.append((-hard - cost, -hard) if w <= -hard else ((px - e) * pos - cost, min(w, 0)))
    for mk in range(J(10, 0), J(15, 31), 30):
        t = mk - O930 - 1 + sh; px = c[t]
        if pos:
            if (px < up[t]) if sr == 1 else (px > lo[t]): tf = min(t + lx, last); close(tf, o[tf]); pos = 0
        if pos == 0:
            sd = 1 if px > up[t] else -1 if px < lo[t] else 0
            if sd and ((px <= vw[t]) if sd == 1 else (px >= vw[t])): sd = 0
            if sd: tf = min(t + le, last); sr = sd; pos = sd if rng is None else (1 if rng.random() < 0.5 else -1); e = o[tf]; t0 = tf
    if pos: close(FLAT - O930 - 1, c[FLAT - O930 - 1])
    return out


def stats(T, yr):
    cell = []
    for b0, b1 in ((2017, 2022), (2023, 2024), (2025, 2026)):
        p = [x[0] for i, L in T.items() if b0 <= yr[i] <= b1 for x in L]; cell.append(np.mean(p))
    p = np.array([x[0] for i, L in T.items() if yr[i] >= 2017 for x in L]); t = p.mean() / p.std(ddof=1) * np.sqrt(len(p))
    return " | ".join(f"{v:+6.2f}" for v in cell) + f" | t {t:+5.2f}", t


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = dfr_zones.load(); D = NI.prep(S); idx = {s["d"]: i for i, s in enumerate(S)}; N = len(S); yr = np.array([s["d"].year for s in S])
    run = lambda **k: {idx[d["d"]]: nb_gen(d, S[idx[d["d"]]], **k) for d in D if d["d"] in idx}
    say(f"NB PROP 4 - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | noise band, hard 40, cost 1.0 (pts per NQ trade: 2017-22 | 2023-24 | 2025-26)\n")
    say("A. WHERE THE LAG HURTS")
    for le in (1, 2, 3, 5): say(f"  entry lag {le}, exit lag 1   " + stats(run(le=le), yr)[0])
    for lx in (2, 3, 5): say(f"  entry lag 1, exit lag {lx}   " + stats(run(lx=lx), yr)[0])
    say("\nB + C. CLOCK SHIFT (whole schedule) - trade stats | Flex 1 MNQ net (start 2020-22 | 2023-24 | 2025) vs coin 95th")
    tt = {}
    for sh in (-2, -1, 0, 1, 2):
        T = run(sh=sh); line, t = stats(T, yr); tt[sh] = t
        rng = np.random.default_rng(30 + sh); C = [run(sh=sh, rng=rng) for _ in range(20)]
        days = N2.book(T, N, 1); coins = [N2.book(c, N, 1) for c in C]; beat = 0; row = []
        for y0, y1 in ((2020, 2022), (2023, 2024), (2025, 2025)):
            r1, cm, c95 = N2.vs_coin(PB, A.ACC["Flex"], days, coins, [i for i in range(N) if y0 <= yr[i] <= y1]); beat += r1["net"] > c95 + 1
            row.append(f"{r1['net']:+5.0f} ({c95:+4.0f})")
        say(f"  shift {sh:+d}  {line}  ||  " + " | ".join(row) + f"  beats 95th {beat}/3")
    say(f"\n  shift -1 and +1 both t >= 2: {'PASS' if tt[-1] >= 2 and tt[1] >= 2 else 'FAIL'}")
    open(os.path.join(H, "nb_prop4_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
