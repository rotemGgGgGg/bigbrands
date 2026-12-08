"""CANDLE 30 - MANY STOPS. Same trigger as candle30.py (a candle moves 30 pts from its open), target 10, cost 0.5.
Fixed before the run:
  stops    5, 8, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100 pts, none        candles 1 / 3 / 5 / 15 min      RTH / ETH
  WITH     the user's rule: trade in the candle's direction
  FADE     new idea (from round 45: win rates sat below random): the same trigger, the opposite side
Each family on its own: the variant is chosen on 2023-24 only (best avg pts after cost, n >= 100) and judged ONCE on
2025-26: avg > 0, t >= 2, n >= 100, above the 95th pct of 200 random-side twins. 2020-22 = information.
NOTE: 1-min bars cannot tell the order inside a minute; the engine counts the stop first -> small stops (5-10) look
WORSE than they would with tick data, while in the entry minute only a close beyond the stop counts (a small help to
stops of 5-10). The random twins carry the same handling, so the twin test stays fair. FADE enters with a limit order:
it needs a trade 1 tick through the price (no fills on a bare touch).
Engine control (scratchpad rw_control.py): a 1-second random walk built into 1-min bars -> WITH and FADE both come out
at about -cost (5m: -0.5 to -1.4 pts), so neither side is favoured by the engine.

    python prop\\candle30b.py        (uses all CPU cores, ~5-20 min) -> prop\\candle30b_results.txt + candle30b_grid.csv
"""
import os, sys, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import candle30 as C
STOPS = (5, 8, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100, None)
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
S = None


def init():
    global S
    import dfr_zones; os.environ.setdefault("EDGE_SYMBOL", "NQ")
    S = [s for s in dfr_zones.load() if s["d"].year >= 2020]


def run(job):
    fam, sname, tf, st, years = job
    R = C.book(S, years, tf, st, sname, fade=(fam == "FADE"))
    return job, C.stats(R), (R[:, 0].astype(int).tolist(), R[:, 2].tolist())


def twin_job(job):
    sname, tf, st, seed = job
    return C.twins(S, (2025, 2026), tf, st, sname, k=25, seed=seed)


if __name__ == "__main__":
    jobs = [(fam, sname, tf, st, (2023, 2024)) for fam in ("WITH", "FADE") for sname in C.SESS for tf in C.TFS for st in STOPS]
    say(f"CANDLE 30 - many stops: {len(jobs)} variants on 2023-24 (trigger {C.TRIG:.0f}, target {C.TGT:.0f}, cost {C.COST})\n")
    with ProcessPoolExecutor(initializer=init) as ex:
        res = list(ex.map(run, jobs))
        rows = [dict(family=j[0], session=j[1], tf=j[2], stop=j[3] or "none", **st) for j, st, _ in res]
        pd.DataFrame(rows).to_csv(os.path.join(H, "candle30b_grid.csv"), index=False)
        for fam in ("WITH", "FADE"):
            say(f"===== {fam} ({'the rule as given' if fam == 'WITH' else 'opposite side, new idea'}) - avg pts per trade after cost, 2023-24")
            for sname in C.SESS:
                say(f"  {sname}   stop: " + " ".join(f"{str(s or 'none'):>6}" for s in STOPS))
                for tf in C.TFS:
                    say(f"  {sname} {tf:2d}m      " + " ".join(f"{next(st for j, st, _ in res if j[:4] == (fam, sname, tf, s))['avg']:+6.2f}" for s in STOPS))
            ok = [(j, st) for j, st, _ in res if j[0] == fam and st["n"] >= 100]
            if not ok: say("  no variant has 100 trades on 2023-24 -> nothing to judge\n"); continue
            (_, sname, tf, stp, _), A = max(ok, key=lambda x: x[1]["avg"])
            say(f"\n  CHOSEN on 2023-24: {sname} {tf}m, stop {stp or 'none'} -> {C.fmt(A)}")
            (_, B, _), = ex.map(run, [(fam, sname, tf, stp, (2025, 2026))]); (_, B2, _), = ex.map(run, [(fam, sname, tf, stp, (2020, 2022))])
            tw = np.concatenate(list(ex.map(twin_job, [(sname, tf, stp, 100 + i) for i in range(8)]))); p95 = np.nanpercentile(tw, 95)
            say(f"  JUDGE 2025-26 (once): {C.fmt(B)}")
            say(f"  random-side twins (200): median {np.nanmedian(tw):+.2f}, 95th pct {p95:+.2f}")
            gate = B["n"] >= 100 and B["avg"] > 0 and B["t"] >= 2 and B["avg"] > p95
            say(f"  GATE: n>=100 {B['n'] >= 100} | avg>0 {B['avg'] > 0} | t>=2 {B['t'] >= 2} | beats twins {B['avg'] > p95}  ->  {'PASS' if gate else 'FAIL'}")
            say(f"  2020-22 (info only): {C.fmt(B2)}")
            if B["n"]: say(f"  $ per trade: MNQ {2 * B['avg']:+.2f}  NQ {20 * B['avg']:+.2f}\n")
    open(os.path.join(H, "candle30b_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
