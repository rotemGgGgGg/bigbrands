"""MEGA BOOK - everything still alive after 53 rounds, in one book. Fixed BEFORE the run.
LEGS (daily return per leg; risk parity on the previous 60 days' vol, book scaled to 10 % a year = portfolio.combine):
  proven      RDM-NQ (The Algo rule) | GOTOBI (JPY fix flow, lab/trades.json) | NB-NQ (noise band final rule)
  satellites  KZ    Kill-zone wall, fade the nearest NY-lunch level, +20 / -100          (round 50 base)
              AF    Asia fib + AVP, +20 / -60                                           (round 17 frozen)
              AV11  AVP reversal limit 11:00-11:30 NY, near edge, stop zone + 5, +40   (round 53 chosen)
              PIERCE AVP Pierce book v1                                                 (round 38)
BOOKS   OLD   RDM + GOTOBI (= The Algo today)          CORE  OLD + NB
        SAT   OLD + the four satellites                MEGA  OLD + NB + the four satellites
GATE    a book replaces OLD only if its Sharpe beats OLD on 2012-22 AND 2023-24 AND 2025-26 (the satellites only
        work since 2023 in their own tests - 2012-22 is where they must not hurt). Also shown: drawdown, return at 10 %
        vol, leg correlations, how often the book trades.
    python prop\\megabook.py     (~15-30 min) -> prop\\megabook_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "lab"))
import avp_engine2 as E2, noise_improve as NI, portfolio as PF, algo_checks as AC, algo3 as A3
import kz_validate as KZ, af_validate as AF, avp1100 as AV
from hunt2 import paths, trade
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
PERS = ((2012, 2022), (2023, 2024), (2025, 2026), (2012, 2026))


def day_ix(S): return pd.DatetimeIndex([pd.Timestamp(s["d"].date()) for s in S])


def leg_events(S, mod, P):
    r = pd.Series(0.0, index=day_ix(S)); ev = mod.events(S, 2012, 2026, P); Pt = paths(S, ev)
    for e, p in zip(ev, Pt):
        if p[0] is None: continue
        r.iloc[e[0]] += trade(p[0], P["tp"], P["sl"])[0] / e[3]
    return r


def leg_av11(S):
    wd = [s["d"].weekday() for s in S]; r = pd.Series(0.0, index=day_ix(S))
    for i in range(30, len(S)):
        if S[i]["d"].year < 2012: continue
        Z = AV.zone_sets(S, i, wd)["Z5"]
        if not Z: continue
        a, b = AV.window(S[i]["d"], "NY"); x = AV.setup(S[i], Z, a, b, "near", 5)
        if x is None: continue
        k, sd, e, sl = x; r.iloc[i] += (AV.run(S[i], k, sd, e, sl, 40) - AV.COST) / e
    return r


def sh(r, a, b):
    x = r[(r.index.year >= a) & (r.index.year <= b)]
    return x.mean() / (x.std(ddof=1) + 1e-12) * np.sqrt(252) if len(x) > 40 else np.nan


if __name__ == "__main__":
    S = E2.load("NQ"); D = NI.prep(S)
    say("MEGA BOOK - building legs (daily returns) ...")
    L = {"RDM-NQ": AC.rdm_series(S), "GOTOBI": A3.gotobi(), "NB-NQ": AC.nb_series(D, PF.NB_FINAL)}
    L["KZ"] = leg_events(S, KZ, KZ.BASE); L["AF"] = leg_events(S, AF, AF.BASE); L["AV11"] = leg_av11(S); L["PIERCE"] = PF.avp_leg(S)
    F = A3.frame(L)
    say(f"\nlegs 2012-26: active days per year " + " | ".join(f"{k} {int((F[k] != 0).sum() / 15)}" for k in F))
    say("\nSharpe of each leg alone (at its own risk)")
    for k in F: say(f"  {k:7} " + " | ".join(f"{a}-{str(b)[2:]} {sh(F[k], a, b):+5.2f}" for a, b in PERS))
    C = F[(F.index.year >= 2015)].replace(0, np.nan).corr(min_periods=30).round(2)
    say("\ncorrelations of the legs (days both trade, 2015-26):\n" + C.to_string())
    BOOKS = {"OLD": ["RDM-NQ", "GOTOBI"], "CORE": ["RDM-NQ", "GOTOBI", "NB-NQ"],
             "SAT": ["RDM-NQ", "GOTOBI", "KZ", "AF", "AV11", "PIERCE"], "MEGA": ["RDM-NQ", "GOTOBI", "NB-NQ", "KZ", "AF", "AV11", "PIERCE"]}
    R = {b: PF.combine(F, n) for b, n in BOOKS.items()}
    say("\nBOOKS (10 % vol target) - Sharpe by period | return / year | max drawdown | days with a trade")
    for b, r in R.items():
        st = PF.stats(r); act = (F[BOOKS[b]] != 0).any(axis=1).mean()
        say(f"  {b:5} " + " | ".join(f"{a}-{str(c)[2:]} {sh(r, a, c):+5.2f}" for a, c in PERS) + f" | {100 * st['ann']:+5.1f} %/yr | DD {100 * st['dd']:5.1f} % | {100 * act:.0f} % of days")
    say("\nGATE (beat OLD on 2012-22 AND 2023-24 AND 2025-26):")
    for b in ("CORE", "SAT", "MEGA"):
        ok = all(sh(R[b], a, c) > sh(R["OLD"], a, c) for a, c in PERS[:3])
        say(f"  {b:5} " + " | ".join(f"{a}-{str(c)[2:]} {sh(R[b], a, c) - sh(R['OLD'], a, c):+5.2f}" for a, c in PERS[:3]) + f"  -> {'REPLACES OLD' if ok else 'no'}")
    open(os.path.join(H, "megabook_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
