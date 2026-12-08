"""NB PROP - the noise band (NB_FINAL, a proven CORE leg, Sharpe-tested rounds 40-44) has never been run through the Lucid
sim. Intraday, flat by 15:55, ~1 trade a day -> prop-legal. Fixed BEFORE the run:
  rule      NB_FINAL as in portfolio.py (band trail + VWAP confirm), checks every 30 min 10:00-15:30, fill = next minute open
  cost      1.0 pt per NQ round trip (realistic; the book used 0.5)
  stops     PLAIN (exit only by the 30-min trail / 15:55) | HARD 40 = also a 40-pt stop checked every minute
  sizes     1 / 2 / 3 MNQ on Lucid Pro and Flex; the worst point of each trade counts against the max loss
  control   20 coin twins: the same entry / exit minutes with a random side (mean / 95th pct of net per account)
  PASS      beats the coin's 95th in >= 2 of 3 start periods (2020-22 | 2023-24 | 2025) at TWO adjacent sizes
Also: trade stats per block (pts per NQ after cost, win %, avg win / avg loss, trades a day).
    python prop\\nb_prop.py     (~15-30 min) -> prop\\nb_prop_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import noise_improve as NI, portfolio as PF
J, O930, FLAT = NI.J, NI.O930, NI.FLAT
P = PF.NB_FINAL; COST = 1.0
BLOCKS = ((2011, 2016), (2017, 2022), (2023, 2024), (2025, 2026))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def nb_trades(d, s, hard=None, rng=None):
    """-> list of (pts after cost, worst pts) for one day; s = the full session (for minute highs / lows)"""
    o, c, vw = d["o"], d["c"], d["vw"]; up = d["ub"] * (1 + P["k"] * d["sig"]); lo = d["lb_"] * (1 - P["k"] * d["sig"])
    hi, lw = s["h"][O930:], s["l"][O930:]; out = []; pos = 0; e = 0.0; t0 = 0; sd_real = 0

    def close(t_exit, px):
        a, b = t0, t_exit
        w = (lw[a:b + 1].min() - e) * pos if pos == 1 else (e - hi[a:b + 1].max())
        if hard is not None and w <= -hard:
            out.append((-hard - COST, -hard)); return
        out.append(((px - e) * pos - COST, min(w, 0)))

    for mk in range(J(10, 0), J(15, 31), 30):
        t = mk - O930 - 1; px, nxt = c[t], o[t + 1]
        if pos:
            stp = up[t] if sd_real == 1 else lo[t]
            if (px < stp) if sd_real == 1 else (px > stp): close(t + 1, nxt); pos = 0
        if pos == 0:
            sd = 1 if px > up[t] else -1 if px < lo[t] else 0
            if sd and ((px <= vw[t]) if sd == 1 else (px >= vw[t])): sd = 0
            if sd:
                sd_real = sd; pos = sd if rng is None else (1 if rng.random() < 0.5 else -1); e = nxt; t0 = t + 1
    if pos: close(FLAT - O930 - 1, c[FLAT - O930 - 1])
    return out


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = dfr_zones.load(); D = NI.prep(S); idx = {s["d"]: i for i, s in enumerate(S)}; N = len(S); yr = np.array([s["d"].year for s in S])
    say(f"NB PROP - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | noise band final rule, cost {COST} pt per NQ\n")
    for hard, hn in ((None, "PLAIN"), (40, "HARD 40")):
        T = {idx[d["d"]]: nb_trades(d, S[idx[d["d"]]], hard) for d in D if d["d"] in idx}
        say(f"{hn} - trade stats (pts per NQ after cost)")
        for b0, b1 in BLOCKS:
            p = np.array([x[0] for i, L in T.items() if b0 <= yr[i] <= b1 for x in L]); nd = sum(1 for i in T if b0 <= yr[i] <= b1)
            if len(p) < 20: continue
            wn, ls = p[p > 0], p[p <= 0]
            say(f"  {b0}-{str(b1)[2:]}  n {len(p):5d} ({len(p) / max(nd, 1):.2f}/day)  avg {p.mean():+6.2f} (MNQ ${2 * p.mean():+6.2f})  win {100 * np.mean(p > 0):3.0f}%  "
                f"avg win {wn.mean():+6.1f} / loss {ls.mean():+6.1f}  t {p.mean() / p.std(ddof=1) * np.sqrt(len(p)):+5.2f}  worst {min(x[1] for i, L in T.items() if b0 <= yr[i] <= b1 for x in L):+.0f}")
        rng = np.random.default_rng(15)
        CO = [{idx[d["d"]]: nb_trades(d, S[idx[d["d"]]], hard, rng) for d in D if d["d"] in idx} for _ in range(20)]
        say(f"{hn} - LUCID (net per account; coin 20 twins mean / 95th)")
        for an in ("Pro", "Flex"):
            acc = A.ACC[an]; passes = []
            for mnq in (1, 2, 3):
                def book(TT):
                    dd = [[] for _ in range(N)]
                    for i, L in TT.items(): dd[i] = [(p * 2 * mnq, w * 2 * mnq) for p, w in L]
                    return dd
                days = book(T); coins = [book(c) for c in CO]; row = []; beat = 0
                for y0, y1 in ((2020, 2022), (2023, 2024), (2025, 2025)):
                    st = [i for i in range(N) if y0 <= yr[i] <= y1]; r1 = PB.study(days, st, acc); cn = np.array([PB.study(c, st, acc)["net"] for c in coins])
                    p95 = np.percentile(cn, 95); beat += r1["net"] > p95
                    row.append(f"{y0}-{str(y1)[2:]} {r1['net']:+5.0f}$ (pay {r1['payout']:.0%}) coin {cn.mean():+4.0f}/{p95:+4.0f}")
                passes.append(beat >= 2)
                say(f"  {an:4} {mnq} MNQ | " + " | ".join(row) + f" | beats coin 95th {beat}/3")
            ok = any(passes[k] and passes[k + 1] for k in range(2))
            say(f"  {an} -> {'PASS (two adjacent sizes)' if ok else 'no'}")
        say("")
    open(os.path.join(H, "nb_prop_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
