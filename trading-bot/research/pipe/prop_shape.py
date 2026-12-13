"""PROP SHAPE - an account-management algo for LucidFlex 50K. Not a new entry: the daily P&L of edges we already have,
traded with day-level rules that react to the account (how far the trailing floor is, how far the target is).
Policy (decided at the close, for the next day):
  size = base x cushion_factor x target_factor
  cushion_factor = min(1, (cushion / 2,000) ^ k)     cushion = balance - trailing floor; k = 0 means fixed size
  target_factor  = min(1, remaining_to_target / (g x base_sd))   g = 0 means off: near the target, slow down so
                   one bad day does not undo it and one big day does not break the 40 % consistency rule
  funded: the same rule with its own base (payouts as in prop.py)
Judged directly on the bar: evaluation pass, median days to pass, funded lost.
    python pipe\\prop_shape.py synth            the ceiling on synthetic daily P&L of known Sharpe (no data needed)
    python pipe\\prop_shape.py                  the real book (PC): Lucid-legal intraday legs RDM, Noise Band, R31, R40
    python pipe\\prop_shape.py RDM-NQ NB-NQ     any subset of legs
    python pipe\\prop_shape.py RDM-NQ NB-NQ R31 R40 ASIA-VXN R54L RDM-ES NB-ES     + RDM and Noise Band on ES (MES), unchanged rules
Lucid: flat by 16:45 ET = no position through the 17:00 daily close. Asia VXN (18:00 -> 03:00) is INSIDE one trading
day, so it is legal (v1 left it out by mistake). The post-opex week is made legal as R54L (flat 15:55, back at 18:00).
Month-end night (15:59 -> 09:30) and Gotobi (Tokyo morning = New York 13:00-21:30) cross the close: left out.
v2 (13 Dec 2026, after v1's judge run - so 2022-26 is a SECOND look): + Asia VXN + R54L, and equal $ risk per day TRADED.
v3 (third look): sized on the book's trailing 250-day volatility, not on a fixed 2012-21 size (NQ's price tripled).
CHOOSE the rule on 2012-2021 (reshuffled days), JUDGE it once on 2022-2026: reshuffled AND every real start day. NULL: the
same rule on the judge days with their average removed = what the rule gets with no edge at all.
Synthetic ceiling (fat-tailed daily P&L, 13 Dec 2026): with the best rule Sharpe 1 -> pass 88 % in 221 days; 2 -> 89 % in
92 d; 3 -> 90 % in 48 d; 4 -> 86 % in 20 d = THE BAR. Without a rule, at the same size: 54 % / 72 % / 58 % / 83 %.
The cushion rule buys pass rate with time; the 20-day cap still needs a daily Sharpe near 4.
"""
import os, sys, json, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from prop import RULES
E, F = RULES["eval"], RULES["funded"]


def run_eval(p, base, k, g, unit_sd):
    bal = peak = best = 0.0
    for i, x in enumerate(p):
        floor = peak - E["max_loss_eod_trailing"]; cush = bal - floor
        s = base * min(1.0, (cush / E["max_loss_eod_trailing"]) ** k if k else 1.0)
        if g: s *= min(1.0, max(E["target"] - bal, 1.0) / (g * base * unit_sd))
        x = x * s; bal += x; peak = max(peak, bal); best = max(best, x)
        if bal <= peak - E["max_loss_eod_trailing"]: return None
        if bal >= E["target"] and best <= E["consistency_best_day_max"] * bal and i + 1 >= E["min_days"]: return i + 1
    return None


def run_funded(p, base, k, unit_sd, horizon=250):
    bal = peak = 0.0; green = n = 0
    for i, x1 in enumerate(p[:horizon]):
        floor = min(peak - F["max_loss_eod_trailing"], F["trail_locks_at"]); cush = bal - floor
        s = base * min(1.0, (cush / F["max_loss_eod_trailing"]) ** k if k else 1.0)
        x = x1 * s; bal += x; peak = max(peak, bal)
        if bal <= min(peak - F["max_loss_eod_trailing"], F["trail_locks_at"]): return True, n
        if x >= F["payout_green_day_min"]: green += 1
        if green >= F["payout_green_days"] and bal > 0:
            req = min(F["payout_share_of_profit"] * bal, F["payout_cap"])
            if req >= F["payout_min"]:
                bal -= req; n += 1; green = 0
                if n >= F["max_payouts"]: return False, n
    return False, n


def score(daily, base, k, g, fbase, fk, R=600, seed=0):
    """daily = P&L in units with sd 1 per unit of size; base = $ sd per day in the evaluation."""
    d = np.asarray(daily, float); rng = np.random.default_rng(seed); ps, days, lost, pay = [], [], [], []
    for _ in range(R):
        p = d[rng.permutation(len(d))]
        r = run_eval(p, base, k, g, 1.0); ps.append(r is not None)
        if r is not None: days.append(r)
        l, n = run_funded(d[rng.permutation(len(d))], fbase, fk, 1.0); lost.append(l); pay.append(n)
    return dict(pass_=float(np.mean(ps)), days=float(np.median(days)) if days else None, lost=float(np.mean(lost)), pay=float(np.mean(pay)))


def bar(m): return m["pass_"] >= 0.85 and m["days"] is not None and m["days"] <= 20 and m["lost"] <= 0.12


if __name__ == "__main__" and sys.argv[1:2] == ["synth"]:
    rng = np.random.default_rng(1)
    for S in (1.0, 2.0, 3.0, 4.0):
        daily = rng.standard_t(4, 1500) / np.sqrt(2) + S / np.sqrt(252)        # fat tails, sd ~1, annual Sharpe S
        best = None
        for base in (150, 250, 350, 500, 700):
            for k in (0, 0.5, 1.0):
                for g in (0, 2, 4):
                    m = score(daily, base, k, g, 150, 1.0, R=300)
                    key = (m["pass_"] >= 0.85 and m["days"] is not None, -(m["days"] or 999), m["pass_"])
                    if best is None or key > best[0]: best = (key, base, k, g, m)
        _, base, k, g, m = best
        plain = score(daily, base, 0, 0, 150, 1.0, R=300)
        print(f"Sharpe {S}: best rule base ${base} k {k} g {g} -> pass {m['pass_']:.0%} in {m['days']} d, funded lost {m['lost']:.0%}"
              f" | same size, no rule: pass {plain['pass_']:.0%} in {plain['days']} d {'<- BAR' if bar(m) else ''}", flush=True)


def real_order(daily, base, k, g, fbase, fk):
    d = np.asarray(daily, float); H_ = 250; ps, days, lost, pay = [], [], [], []
    for s0 in range(0, len(d) - 60):
        p = d[s0:s0 + H_]; r = run_eval(p, base, k, g, 1.0); ps.append(r is not None)
        if r is not None: days.append(r)
        l, n = run_funded(p, fbase, fk, 1.0); lost.append(l); pay.append(n)
    return dict(pass_=float(np.mean(ps)), days=float(np.median(days)) if days else None, lost=float(np.mean(lost)), pay=float(np.mean(pay)))


def key(m):
    ok = m["days"] is not None
    return (bar(m), m["pass_"] >= 0.85 and m["lost"] <= 0.12, -(m["days"] or 9999) if ok else -9999, m["pass_"] - m["lost"])


def fmt(m): return f"pass {m['pass_']:4.0%} in {m['days'] or 0:4.0f} d | funded lost {m['lost']:4.0%}, payouts in a year {m.get('pay', 0):.1f}" + ("  <- BAR" if bar(m) else "  <- bar without days" if m["pass_"] >= 0.85 and m["lost"] <= 0.12 else "")


def r54_lucid():
    """R54 made Lucid-legal: long NQ the week after monthly opex, but flat every day at 15:55 and back in at the 18:00
    open (the original held through the daily close). Same exposure minus 15:55-18:00; one round trip a day."""
    import pandas as pd
    sys.path.insert(0, os.path.join(H, "..", "loop")); import r54_58 as L5, r21_s1_poc_ifvg as S1
    S = S1.load("NQ"); cost = S1.COSTS["NQ"]; out = {}
    for s in S:
        if s["d"].year < 2012 or L5.wk(s) not in L5.AFTER: continue
        e = float(s["o"][0]); x = float(s["c"][L5.X1555]); out[pd.Timestamp(s["d"].date())] = x / e - 1 - cost / e
    return pd.Series(out)


def dump_legs(sym):
    """RDM and Noise Band on another index future, rules and settings exactly as on NQ (nothing re-tuned), in $ per
    micro (MES $5 a point), 0.5 point round-trip cost. Written to out/legs_<sym>.csv for book()."""
    os.environ["EDGE_SYMBOL"] = sym
    import pandas as pd
    for q in ("prop", "dfr", "lab", "loop"): sys.path.insert(0, os.path.join(H, "..", q))
    import dfr_zones, algo5 as A5
    from data import load, MK
    S = dfr_zones.load(); D = A5.NI.prep(S)
    X = pd.DataFrame({f"RDM-{sym}": A5.AC.rdm_series(S, cost=0.5), f"NB-{sym}": A5.AC.nb_series(D, A5.PF.NB_FINAL, cost=0.5)}).fillna(0.0)
    px = pd.Series({s["d"]: s["c"][-1] for s in load(sym, since="2011-06-01")}).sort_index()
    U = X.mul(px.reindex(X.index, method="ffill").shift(1).bfill() * MK[sym]["pv"], axis=0)
    os.makedirs(os.path.join(H, "out"), exist_ok=True); U.to_csv(os.path.join(H, "out", f"legs_{sym}.csv"))
    print(f"legs_{sym}.csv: {len(U)} days {U.index.min().date()} -> {U.index.max().date()}", flush=True)


def book(names):
    import pandas as pd
    P = os.path.join(H, "..", "prop"); sys.path.insert(0, P)
    for q in ("dfr", "lab", "loop"): sys.path.insert(0, os.path.join(H, "..", q))
    import dfr_zones, algo5 as A5
    from data import load
    S = dfr_zones.load(); D = A5.NI.prep(S); L = A5.legs(S, D, 1.0)
    if "R54L" in names: L["R54L"] = r54_lucid()
    px = pd.Series({s["d"]: s["c"][-1] for s in load("NQ", since="2011-06-01")}).sort_index()
    nq = [n for n in names if not n.endswith("-ES")]; es = [n for n in names if n.endswith("-ES")]
    X = A5.A3.frame({n: L[n] for n in nq})
    pxd = px.reindex(X.index, method="ffill").shift(1).bfill()
    U = X.mul(pxd * 2.0, axis=0)                                   # fraction of NQ -> $ per MNQ at the previous close
    if es:
        import subprocess
        subprocess.run([sys.executable, os.path.abspath(__file__), "--dump-legs", "ES"], check=True)
        E_ = pd.read_csv(os.path.join(H, "out", "legs_ES.csv"), index_col=0, parse_dates=True)
        U = U.join(E_[es], how="left").fillna(0.0)
    for n in names:
        t = U[n][U[n] != 0]
        print(f"   leg {n:9s}: {len(t):5d} days traded, $ per MNQ per day traded: mean {t.mean():+7.2f}, sd {t.std():7.2f}", flush=True)
        if len(t) and not (5 < t.abs().median() < 5000): sys.exit(f"leg {n}: a typical day is ${t.abs().median():.2f} a micro - not a fraction of price? check the units")
    ch = U.index.year <= 2021
    w = 1 / U[ch].replace(0.0, np.nan).std()        # equal $ risk PER DAY TRADED (v1 used all days: a leg that trades
    b = (U * w).sum(axis=1)                          # 78 days in 15 years got 16 micros and fat-tailed the whole book)
    # v3: $ per micro grows with the price of NQ (x2-3 from 2012-21 to 2022-26), so a size fixed in micros on the choose
    # years is 2-3x the risk on the judge years - v1 / v2 judged a different size than they chose (funded lost 62 %).
    # The trader sizes like this instead: tomorrow's micros from the book's own last 250 days (known at the close).
    sd = b.rolling(250, min_periods=120).std().shift(1)
    b = (b / sd).dropna()
    return b, w


if __name__ == "__main__" and sys.argv[1:2] == ["--dump-legs"]:
    dump_legs(sys.argv[2]); sys.exit(0)

if __name__ == "__main__" and sys.argv[1:2] != ["synth"]:
    import pandas as pd
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or ["RDM-NQ", "NB-NQ", "R31", "R40", "ASIA-VXN", "R54L"]
    OUT = []
    def say(x=""): print(x, flush=True); OUT.append(x)
    if "--fake" in sys.argv:
        rng = np.random.default_rng(3); idx = pd.bdate_range("2012-01-02", "2026-11-27")
        b = pd.Series(rng.standard_t(4, len(idx)) / np.sqrt(2) + 1.5 / np.sqrt(252), index=idx); w = None
    else: b, w = book(names)
    ch, ju = b[b.index.year <= 2021].values, b[b.index.year >= 2022].values
    sr = lambda x: x.mean() / x.std() * np.sqrt(252)
    say(f"PROP SHAPE | legs {', '.join(names)} | days: choose 2012-21 {len(ch)}, judge 2022-26 {len(ju)} | daily Sharpe choose {sr(ch):+.2f}, judge {sr(ju):+.2f}")
    if w is not None: say("   equal-risk weights (micros per unit of book): " + ", ".join(f"{n} {w[n]:.4f}" for n in names))
    grid = [(bs, k, g, fb, fk) for bs in (150, 250, 350, 500, 700, 900) for k in (0, 0.5, 1.0, 1.5) for g in (0, 2, 4)
            for fb in (100, 150, 250, 350) for fk in (0.5, 1.0)]
    best, plain = None, None
    for i, (bs, k, g, fb, fk) in enumerate(grid):
        m = score(ch, bs, k, g, fb, fk, R=150, seed=1)
        if best is None or key(m) > key(best[1]): best = ((bs, k, g, fb, fk), m)
        if k == 0 and g == 0 and (plain is None or key(m) > key(plain[1])): plain = ((bs, k, g, fb, fk), m)
        if i % 100 == 0: print(f"  {i}/{len(grid)} rules", flush=True)
    (bs, k, g, fb, fk), m = best
    say(f"\nCHOSEN on 2012-21: evaluation ${bs} a day (sd), cushion k {k}, target slow-down g {g}; funded ${fb}, k {fk}")
    say(f"   choose 2012-21, reshuffled : " + fmt(score(ch, bs, k, g, fb, fk, R=1000, seed=2)))
    say(f"   JUDGE 2022-26, reshuffled  : " + fmt(score(ju, bs, k, g, fb, fk, R=1000, seed=3)))
    say(f"   JUDGE 2022-26, real order  : " + fmt(real_order(ju, bs, k, g, fb, fk)))
    say(f"   NULL - judge days, no edge  : " + fmt(score(ju - ju.mean(), bs, k, g, fb, fk, R=1000, seed=4)))
    (pb, _, _, pfb, pfk), _ = plain
    say(f"   no rule (best fixed size ${pb}, funded ${pfb}), judge reshuffled: " + fmt(score(ju, pb, 0, 0, pfb, 0, R=1000, seed=3)))
    if w is not None:
        say("   in micros at the chosen evaluation size: " + ", ".join(f"{n} {bs * w[n] / 1:.1f}" for n in names) + "  (per $1 of book sd: weight x size)")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", "prop_shape.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
