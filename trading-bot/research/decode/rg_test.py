"""rg_trades1 decoding, step 3: test the one pattern the screenshots share, on 15 years, against chance. Run once.
    python decode\\rg_test.py      -> decode\\rg_test.md

What step 2 showed (decode/rg_context.md, 17 dated trades): entries cluster on Quarterly-Theory cycle boundaries -
09:45 New York (5 of 6 NY trades = the 3rd quarter of the 09:00-10:30 cycle), ~03:00 London (start of the 03:00-04:30
cycle), 18:00-18:22 Asia (the day open) - mostly AFTER a sharp move into the boundary, traded against it (the "soup").
SMT was present once in 17, a 1-minute FVG is too common to mean anything, premium / discount was mixed.

The rule tested (fixed before the run; nothing tuned):
  at T in {18:15, 03:00, 09:45} New York, look at the 15 minutes before T. If that move took out the low (high) of the
  hour before it, trade AGAINST the move at the price at T: long after a sweep of the low, short after a sweep of the
  high. Stop = the 15-minute extreme -/+ 2 ticks (skip if under 3 points or over 0.5 ATR). Target 3R and 5R, each
  reported; time exit T + 120 minutes. Cost 0.87 points. NQ 2011-2026 (Databento), stage 1's data and ATR.
Controls, same rule, same days:
  coin     - the same trades with the side chosen by a fair coin (exact expectation: mean of the two sides)
  off-time - the same rule at a random minute 20-80 minutes away from T (not on a cycle boundary), seed 7
PASS (per time, 3R and 5R reported, judged on 5R): mean net R > 0 in all three periods (2011-19, 2020-22, 2023-26),
  t >= 2.5 overall, and >= +0.10R above both the coin and the off-time twin. Otherwise: the timing is not the edge."""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "hodlod"))
import hodlod as S1

TIMES = {"Asia 18:15": 15, "London 03:00": 540, "NY 09:45": 945}       # session minutes (18:00 = 0)
TARGETS = (3, 5); HOLD = 120; COST = 0.87; TICK = 0.25
PERS = [("2011-19", 2011, 2019), ("2020-22", 2020, 2022), ("2023-26", 2023, 2100)]
OUT = []


def say(x=""): print(x, flush=True); OUT.append(x)


def trade(D, s, T):
    """-> (side, entry, dist, outcomes for each target for side and -side) or None"""
    O, Hh, L, C = D["O"][s], D["H"][s], D["L"][s], D["C"][s]
    g = s * S1.N + T                                                   # flat index: the look-back may reach into the
    Lf, Hf, Of, Cf = (D[k].ravel() for k in ("L", "H", "O", "C"))      # previous session (for 18:15, its last hour)
    if g < 75: return None
    pre_lo, pre_hi = Lf[g - 75:g - 15].min(), Hf[g - 75:g - 15].max()
    lo, hi = Lf[g - 15:g].min(), Hf[g - 15:g].max()
    move = Cf[g - 1] - Of[g - 15]
    if move < 0 and lo < pre_lo: side, ext = 1, lo
    elif move > 0 and hi > pre_hi: side, ext = -1, hi
    else: return None
    e = Cf[g - 1]; st = ext - side * 2 * TICK; dist = abs(e - st)
    atr = D["atr"][s]
    if dist < 3 or not np.isfinite(atr) or dist > 0.5 * atr: return None
    end = min(T + HOLD, S1.N)
    res = {}
    for sd in (side, -side):
        stp = e - sd * dist
        for R_ in TARGETS:
            tg = e + sd * R_ * dist; r = None
            for i in range(T, end):
                if (sd == 1 and L[i] <= stp) or (sd == -1 and Hh[i] >= stp): r = -1.0; break
                if (sd == 1 and Hh[i] >= tg) or (sd == -1 and L[i] <= tg): r = float(R_); break
            if r is None: r = sd * (C[end - 1] - e) / dist
            res[(sd == side, R_)] = r - COST / dist
    return side, e, dist, res


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std() > 0 else 0.0


def main():
    D = S1.load("NQ"); rng = np.random.default_rng(7)
    days = [s for s in range(2, len(D["C"])) if D["valid"][s] and np.isfinite(D["atr"][s]) and 2011 <= D["d"][s].year]
    say("# rg_trades1 step 3 — is the Quarterly-Theory boundary the edge? (run once, rules in the file's docstring)")
    say(f"NQ {D['d'][days[0]].date()} to {D['d'][days[-1]].date()}, {len(days)} full days. Net R per trade, cost {COST} pts.")
    say()
    verdict = []
    for nm, T in TIMES.items():
        rows = {"rule": [], "coin": [], "off": []}
        for s in days:
            y = D["d"][s].year; p = next(i for i, (_, a, b) in enumerate(PERS) if a <= y <= b)
            t = trade(D, s, T)
            if t is not None:
                rows["rule"].append((p, t[3][(True, 3)], t[3][(True, 5)]))
                rows["coin"].append((p, (t[3][(True, 3)] + t[3][(False, 3)]) / 2, (t[3][(True, 5)] + t[3][(False, 5)]) / 2))
            Tr = T + int(rng.choice([-1, 1])) * int(rng.integers(20, 81))
            if 0 <= Tr < S1.N - 10:
                tr = trade(D, s, Tr)
                if tr is not None: rows["off"].append((p, tr[3][(True, 3)], tr[3][(True, 5)]))
        A = {k: np.array(v, float).reshape(-1, 3) for k, v in rows.items()}
        say(f"## {nm}")
        say("| | trades | 3R mean | 5R mean | 5R t | 5R " + " | 5R ".join(p for p, _, _ in PERS) + " |"); say("|---|---|---|---|---|---|---|---|")
        for k, lab in (("rule", "rule"), ("coin", "coin side"), ("off", "off-time twin")):
            a = A[k]
            if not len(a): say(f"| {lab} | 0 | | | | | | |"); continue
            say(f"| {lab} | {len(a)} | {a[:, 1].mean():+.3f} | {a[:, 2].mean():+.3f} | {tstat(a[:, 2]):+.2f} | " +
                " | ".join(f"{a[a[:, 0] == p, 2].mean():+.3f}" if (a[:, 0] == p).any() else "-" for p in range(3)) + " |")
        a, c, o = A["rule"], A["coin"], A["off"]
        ok = (len(a) > 0 and all((a[:, 0] == p).any() and a[a[:, 0] == p, 2].mean() > 0 for p in range(3)) and tstat(a[:, 2]) >= 2.5
              and a[:, 2].mean() - c[:, 2].mean() >= 0.10 and (not len(o) or a[:, 2].mean() - o[:, 2].mean() >= 0.10))
        verdict.append((nm, ok)); say(f"\n**{nm}: {'PASS' if ok else 'FAIL'}**"); say()
    say("## סיכום")
    for nm, ok in verdict: say(f"- {nm}: {'עבר: יש יתרון בזמן הזה, מעל מטבע ומעל זמן אקראי' if ok else 'נכשל: הזמן הזה לא נותן יתרון מעל מטבע או זמן אקראי'}")
    open(os.path.join(H, "rg_test.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
