"""HOUR LAB - the round-59 hour map flagged NY hours with the same sign in all four blocks: 10:00 down; 11:00 and 16:00 up.
That map looked at 23 hours, so these are DATA-MINED until shown elsewhere. Fixed BEFORE the run:
  H10  short 10:00 -> 11:00      H11  long 11:00 -> 12:00      H16  long 16:00 -> 16:45 (flat before the prop cutoff)
  REV  both H10 and H11 every day (2 trades a day)
Judges (never looked at): ES with the same rules; and NQ 2011-26 year by year (how many losing years).
Cost 1.0 pt per NQ round trip (0.25 per ES). Pass = ES positive in all four blocks with t >= 2 AND NQ t >= 2 after cost.
Placebo: every other 1-hour window 09:30-15:30 (half-hour starts), long and short -> where does each rule rank?
Lucid Pro / Flex 1 and 2 MNQ with REV vs 20 coin twins (95th pct), start periods 2020-22 | 2023-24 | 2025.
    python prop\\hour_lab.py     (~10-20 min) -> prop\\hour_lab_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import asia_lab as AL
J, BLOCKS, OUT, say = AL.J, AL.BLOCKS, AL.OUT, AL.say
RULES = {"H10": (J(10, 0), J(11, 0), -1), "H11": (J(11, 0), J(12, 0), 1), "H16": (J(16, 0), J(16, 45), 1)}


def leg(s, a, b, side, cost):
    e = s["o"][a]; x = s["o"][b]; w = (s["l"][a:b].min() - e) if side == 1 else (e - s["h"][a:b].max())
    return (x - e) * side - cost, w, e


def rows(S, names, cost, rng=None):
    out = []
    for i in range(21, len(S)):
        for n in names:
            a, b, sd = RULES[n]; sd = sd if rng is None else (1 if rng.random() < 0.5 else -1)
            out.append((S[i]["d"].year, i, *leg(S[i], a, b, sd, cost)))
    return out


def tv(R):
    r = np.array([x[2] / x[4] for x in R]); return r.mean() / r.std(ddof=1) * np.sqrt(len(r))


if __name__ == "__main__":
    import dfr_zones, propbook as PB, accounts as A
    S = [s for s in dfr_zones.load() if s["d"].year >= 2010]; N = len(S); yr = np.array([s["d"].year for s in S])
    dfr_zones.SYMBOL = "ES"; SE = [s for s in dfr_zones.load() if s["d"].year >= 2010]; dfr_zones.SYMBOL = "NQ"
    say(f"HOUR LAB - NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | ES as judge (pts after cost)\n")
    say("A. RULES - NQ (cost 1.0) and ES (cost 0.25)")
    res = {}
    for n in ("H10", "H11", "H16", "REV"):
        nm = ["H10", "H11"] if n == "REV" else [n]
        AL.report(f"NQ {n}", rows(S, nm, 1.0)); AL.report(f"ES {n}", rows(SE, nm, 0.25))
        E = rows(SE, nm, 0.25); y = np.array([r[0] for r in E]); r_ = np.array([r[2] / r[4] for r in E])
        res[n] = tv(rows(S, nm, 1.0)) >= 2 and tv(E) >= 2 and all(r_[(y >= b0) & (y <= b1)].mean() > 0 for b0, b1 in BLOCKS)
    say("  PASS (NQ t>=2 and ES t>=2 with all four ES blocks up): " + ", ".join(f"{k} {'PASS' if v else 'no'}" for k, v in res.items()))
    say("\nB. NQ YEAR BY YEAR (pts per trade after cost)")
    for n in ("H10", "H11", "REV"):
        R = rows(S, ["H10", "H11"] if n == "REV" else [n], 1.0); ys = sorted(set(r[0] for r in R))
        av = [np.mean([r[2] for r in R if r[0] == y]) for y in ys]
        say(f"  {n:4} " + " ".join(f"{str(y)[2:]}:{a:+.1f}" for y, a in zip(ys, av)) + f" | losing years {sum(a < 0 for a in av)}/{len(av)}")
    say("\nC. PLACEBO - every 1-hour window 09:30-15:30 on NQ (cost 1.0), long and short, ranked by t")
    pl = []
    for m in range(J(9, 30), J(15, 31), 30):
        for sd in (1, -1):
            R = [(S[i]["d"].year, i, *leg(S[i], m, m + 60, sd, 1.0)) for i in range(21, N)]
            hh, mm = divmod((m + 18 * 60) % 1440, 60); pl.append((f"{'L' if sd == 1 else 'S'} {hh:02d}:{mm:02d}", tv(R)))
    pl.sort(key=lambda x: -x[1])
    for k, (nm, t) in enumerate(pl[:8]): say(f"  {k + 1:2d}. {nm}  t {t:+5.2f}")
    rk = {nm: k + 1 for k, (nm, _) in enumerate(pl)}
    say(f"  ranks: short 10:00 = {rk.get('S 10:00')}, long 11:00 = {rk.get('L 11:00')} of {len(pl)}")
    say("\nD. LUCID - REV (2 trades a day), cost 1.0 pt (coin = 20 twins, mean / 95th)")
    for an in ("Pro", "Flex"):
        acc = A.ACC[an]
        for mnq in (1, 2):
            days = [[] for _ in range(N)]
            for _, i, p, w, e in rows(S, ["H10", "H11"], 1.0): days[i].append((p * 2 * mnq, w * 2 * mnq))
            rng = np.random.default_rng(14); coins = []
            for _ in range(20):
                c = [[] for _ in range(N)]
                for _, i, p, w, e in rows(S, ["H10", "H11"], 1.0, rng=rng): c[i].append((p * 2 * mnq, w * 2 * mnq))
                coins.append(c)
            row = []; beat = 0
            for y0, y1 in ((2020, 2022), (2023, 2024), (2025, 2025)):
                st = [i for i in range(N) if y0 <= yr[i] <= y1]; r1 = PB.study(days, st, acc); cn = np.array([PB.study(c, st, acc)["net"] for c in coins])
                p95 = np.percentile(cn, 95); beat += r1["net"] > p95
                row.append(f"{y0}-{str(y1)[2:]} {r1['net']:+5.0f}$ (pay {r1['payout']:.0%}) coin {cn.mean():+4.0f}/{p95:+4.0f}")
            say(f"  {an:4} {mnq} MNQ | " + " | ".join(row) + f" | beats coin 95th {beat}/3 -> {'PASS' if beat >= 2 else 'no'}")
    open(os.path.join(H, "hour_lab_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
