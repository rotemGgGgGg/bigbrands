"""WINDOW MAP - stage 1 of "our own Chrysos": many small trades need windows that MOVE (range far above the cost of a
trade) and have a CHARACTER - small moves that keep going (momentum -> small breakouts) or come back (reversion -> small
fades with a high win rate). Direction does not matter (time_map tested that). Every 30-minute window of the 24-hour
day (Asia 18:00-02:00, London 02:00-08:00, New York 08:00-17:00, New York clock), three periods, all must agree:
  P1 the last two months (2026-10-01 -> end) | P2 the Chrysos year (2025-12-12 -> 2026-09-30) | P3 2022-2024
Per window: range / cost of a round trip | VR = variance of 5-minute moves / (5 x variance of 1-minute moves): 1 = random,
> 1 = moves continue, < 1 = moves come back | AC = correlation of each 1-minute move with the next.
z for VR from 300 day-bootstraps (whole days resampled). A window is MOMENTUM / REVERSION when VR's z >= 3 (or <= -3)
in all three periods with the same sign. Note: 1-minute closes carry a little bid-ask bounce, which pushes VR below 1
everywhere - the cost-adjusted stage 2 decides, not this map.
    python pipe\\window_map.py [NQ|GOLD|ES]     -> pipe\\out\\window_map_<mk>.md
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, MK
PER = (("last 2 months", "2026-10-01", "2099-01-01"), ("Chrysos year", "2025-12-12", "2026-09-30"), ("2022-24", "2022-01-01", "2024-12-31"))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def clock(m): return f"{(m + 18 * 60) // 60 % 24:02d}:{(m + 18 * 60) % 60:02d}"
def sess(m): h = (m + 18 * 60) // 60 % 24; return "Asia" if (h >= 18 or h < 2) else "London" if h < 8 else "NY"


def main(mk):
    m_ = MK[mk]; cost = m_["slip"] + m_["comm"] / m_["pv"]; S = load(mk, since="2021-12-01"); rng = np.random.default_rng(2)
    W = list(range(0, 1350, 30)); res = {}
    for pn, a, b in PER:
        D = [s for s in S if pd.Timestamp(a) <= s["d"] <= pd.Timestamp(b)]
        if len(D) < 20: continue
        for w in W:
            r1 = np.stack([np.diff(np.log(s["c"][w:w + 31])) for s in D])             # 30 one-minute moves a day
            r5 = r1.reshape(len(D), 6, 5).sum(2)
            live = (np.abs(r1).sum(1) > 0)
            r1, r5 = r1[live], r5[live]
            if len(r1) < 15: continue
            rngs = np.array([s["h"][w:w + 30].max() - s["l"][w:w + 30].min() for s in D])[live]
            v1, v5 = (r1 ** 2).sum(1), (r5 ** 2).sum(1)      # per day sums; 6 five-minute moves vs 30 one-minute: VR = v5 / v1
            vr = v5.sum() / v1.sum(); ac = (r1[:, 1:] * r1[:, :-1]).sum() / v1.sum()
            bs = [v5[k].sum() / v1[k].sum() for k in (rng.integers(0, len(v1), len(v1)) for _ in range(300))]
            z = (vr - 1) / (np.std(bs) + 1e-12)
            res[(pn, w)] = dict(n=len(r1), rc=np.median(rngs) / cost, vr=vr, z=z, ac=ac, rg=np.median(rngs))
    say(f"WINDOW MAP {mk} | cost {cost:.2f} pts a round trip | 30-minute windows, New York clock | VR > 1 = moves continue, < 1 = come back")
    say("   window  sess   | " + " | ".join(f"{p[0]:^34s}" for p in PER))
    found = []
    for w in W:
        cells = [res.get((p[0], w)) for p in PER]
        if any(c is None for c in cells): continue
        zs = [c["z"] for c in cells]; tag = ""
        if all(z >= 3 for z in zs): tag = "  <- MOMENTUM"
        elif all(z <= -3 for z in zs): tag = "  <- REVERSION"
        if tag: found.append((w, tag.strip("<- ").strip(), cells))
        say(f"   {clock(w)}  {sess(w):6s} | " + " | ".join(f"range {c['rg']:6.1f} ({c['rc']:4.0f}x cost) VR {c['vr']:.2f} z {c['z']:+5.1f}" for c in cells) + tag)
    say(f"\n## WINDOWS WITH A CHARACTER IN ALL THREE PERIODS: {len(found)}")
    for w, t, cells in found:
        say(f"   {clock(w)}-{clock(w + 30)} {sess(w)}: {t} | VR " + " / ".join(f"{c['vr']:.2f}" for c in cells) + " | range " + " / ".join(f"{c['rc']:.0f}x" for c in cells) + " cost")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"window_map_{mk}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "NQ")
