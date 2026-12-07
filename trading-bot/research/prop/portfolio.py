"""THE ALGO v2 - a portfolio of the legs that survived (round 42). Everything below is fixed BEFORE the run.
LEGS (day returns at 1x notional, costs in points per round trip):
  NB-NQ   noise band, final rule (round 41: band AND VWAP entry, band trailing stop), cost 0.5     <- core, always in
  RDM-NQ  The Algo v1 (lab/algo_build.py: 09:45 today vs yesterday disagree -> today's side, 1% stop, 15:45), cost 1.0
  NB-ES / NB-RTY / NB-YM   the same noise band, untouched, on other index futures (if their data exists)
  RDM-ES  The Algo rule on ES, untouched
  AVP-NQ  AVP pierce v1 (avp_proof.py), R x 0.5% a trade                                           <- not proven (round 38)
WEIGHTS: risk parity - each leg sized by 1 / its own daily volatility over the PREVIOUS 60 days (nothing from the future,
  no optimisation). The portfolio is then scaled to 10% a year volatility with its own previous-60-day volatility.
SELECTION (forward, in the order above, each leg tried once): a leg joins only if the portfolio Sharpe rises on
  2011-24 (choose) AND on 2025-26 (judge). Shown also: 2011-22 / 2023-24 / 2025-26 separately.
REPORTS: correlation matrix | each leg alone | the chosen portfolio per year | 5,000-path block Monte Carlo (20-day
  blocks, 2023-26 days) | dollars on a $50,000 account at 10% vol.
    python prop\\portfolio.py     (~20-40 min)  -> prop\\portfolio_results.txt + lab\\portfolio.json
"""
import os, sys, json, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "lab"))
import avp_engine2 as E2
import noise_improve as NI
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
NB_FINAL = dict(NI.BASE, trail="band", confirm=True)
NB_COST = {"NQ": 0.5, "ES": 0.5, "RTY": 0.3, "YM": 2.0}
RDM_COST = {"NQ": 1.0, "ES": 0.75}
ORDER = ["NB-NQ", "RDM-NQ", "NB-ES", "NB-RTY", "NB-YM", "RDM-ES", "AVP-NQ"]
PER = [("2011-22", 2011, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026), ("2011-24", 2011, 2024), ("2011-26", 2011, 2026)]
VOL_LB, TARGET = 60, 0.10


def load(sym):
    try: return E2.load(sym)
    except Exception as e: say(f"   ({sym}: no data - {type(e).__name__})"); return None


def nb_leg(S, sym):
    D = NI.prep(S)
    return pd.Series([NI.day(d, NB_FINAL, NB_COST[sym]) for d in D], index=pd.DatetimeIndex([pd.Timestamp(d["d"].date()) for d in D]))


def rdm_leg(S, sym):
    import algo_build as AB
    AB.COST = RDM_COST[sym]
    r = pd.Series(0.0, index=pd.DatetimeIndex([pd.Timestamp(s["d"].date()) for s in S]))
    for i, d in AB.signals(S):
        e, x, pts, _ = AB.trade(S[i], d); r[pd.Timestamp(S[i]["d"].date())] += pts / e
    return r


def avp_leg(S):
    import avp_proof as AP
    B = AP.book(S, AP.BASE, years=(2000, 2100))
    r = pd.Series(0.0, index=pd.DatetimeIndex([pd.Timestamp(s["d"].date()) for s in S]))
    for i, R in zip(B.i, B.R): r[pd.Timestamp(S[i]["d"].date())] += R * 0.005
    return r


def combine(L, names):
    """risk parity on previous-60-day vol, then scaled to TARGET a year with the portfolio's previous-60-day vol"""
    X = L[names]; w = 1 / X.rolling(VOL_LB, min_periods=40).std().shift(1).replace(0, np.nan)
    p = (X * w).sum(axis=1, min_count=1) / w.notna().sum(axis=1).replace(0, np.nan)
    pv = p.rolling(VOL_LB, min_periods=40).std().shift(1)
    return (p * (TARGET / np.sqrt(252)) / pv).dropna()


def sh(r, a, b):
    x = r[(r.index.year >= a) & (r.index.year <= b)]
    return x.mean() / (x.std(ddof=1) + 1e-12) * np.sqrt(252) if len(x) > 40 else np.nan


def stats(r):
    if len(r) < 2: return dict(ann=np.nan, sh=np.nan, dd=np.nan)
    eq = (1 + r).cumprod(); dd = (eq / eq.cummax() - 1).min()
    return dict(ann=eq.iloc[-1] ** (252 / len(r)) - 1, sh=r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(252), dd=dd)


def line(nm, r): return f"{nm:34} | " + " | ".join(f"{sh(r, a, b):+5.2f}" for _, a, b in PER)


if __name__ == "__main__":
    say("THE ALGO v2 - portfolio of surviving legs. Cells: Sharpe (daily, annualised).")
    data = {s: load(s) for s in ("NQ", "ES", "RTY", "YM")}
    legs = {}
    say("building legs ...")
    for sym in ("NQ", "ES", "RTY", "YM"):
        if data[sym] is not None: legs[f"NB-{sym}"] = nb_leg(data[sym], sym)
    for sym in ("NQ", "ES"):
        if data[sym] is not None: legs[f"RDM-{sym}"] = rdm_leg(data[sym], sym)
    legs["AVP-NQ"] = avp_leg(data["NQ"])
    L = pd.DataFrame(legs).sort_index(); L = L[L.index.year >= 2011]
    L = L[L["NB-NQ"].notna()].fillna(0.0)                             # NQ days; a missing market = flat that day

    say(f"\n## legs alone (risk-parity scaling only) {L.index[0]:%Y-%m-%d} .. {L.index[-1]:%Y-%m-%d}")
    say(f"{'leg':34} | " + " | ".join(f"{p:^5}"[:7] for p, _, _ in PER))
    for n in ORDER:
        if n in L: say(line(n, combine(L, [n])))
    say("\n## daily correlation 2011-26")
    C = L[[n for n in ORDER if n in L]].corr(); say(C.round(2).to_string())

    say("\n## forward selection (leg joins only if Sharpe rises on 2011-24 AND 2025-26)")
    chosen = ["NB-NQ"]; cur = combine(L, chosen); say(line("NB-NQ", cur))
    for n in ORDER[1:]:
        if n not in L: say(f"{n:34} | no data"); continue
        new = combine(L, chosen + [n]); up1 = sh(new, 2011, 2024) > sh(cur, 2011, 2024); up2 = sh(new, 2025, 2026) > sh(cur, 2025, 2026)
        ok = up1 and up2
        say(line("+ " + n, new) + f"   -> {'JOIN' if ok else 'no' + (' (2011-24)' if not up1 else '') + (' (2025-26)' if not up2 else '')}")
        if ok: chosen.append(n); cur = new

    say(f"\n######## CHOSEN: {' + '.join(chosen)}  (10% a year target volatility)")
    say(f"{'year':>4} | {'return':>7} | {'Sharpe':>6} | {'maxDD':>6}")
    years = []
    for y in sorted(set(cur.index.year)):
        s = stats(cur[cur.index.year == y]); years.append(dict(year=int(y), ret=round(s["ann"] * 100, 1), sh=round(s["sh"], 2), dd=round(s["dd"] * 100, 1)))
        say(f"{y:4d} | {s['ann']:+7.1%} | {s['sh']:+6.2f} | {s['dd']:+6.1%}")
    a, b = stats(cur[cur.index.year <= 2022]), stats(cur[cur.index.year >= 2023])
    say(f"2011-22: {a['ann']:+.1%} a year, Sharpe {a['sh']:+.2f}, maxDD {a['dd']:+.1%} | 2023-26: {b['ann']:+.1%} a year, Sharpe {b['sh']:+.2f}, maxDD {b['dd']:+.1%}")
    nb = stats(combine(L, ["NB-NQ"])[lambda r: r.index.year >= 2023])
    say(f"vs NB-NQ alone at the same 10% vol, 2023-26: {nb['ann']:+.1%} a year, Sharpe {nb['sh']:+.2f}, maxDD {nb['dd']:+.1%}")

    say("\n## Monte Carlo: 5,000 one-year paths, 20-day blocks of 2023-26 days")
    r = cur[cur.index.year >= 2023].values; rng = np.random.default_rng(5); yr, dd = [], []
    for _ in range(5000):
        x = np.concatenate([r[s:s + 20] for s in rng.integers(0, len(r) - 20, 13)])[:252]; eq = np.cumprod(1 + x)
        yr.append(eq[-1] - 1); dd.append((eq / np.maximum.accumulate(eq) - 1).min())
    yr, dd = np.array(yr), np.array(dd)
    mcres = dict(median=round(float(np.median(yr)) * 100, 1), bad=round(float(np.percentile(yr, 5)) * 100, 1), losing=round(float(np.mean(yr < 0)) * 100, 1),
                 dd_med=round(float(np.median(dd)) * 100, 1), dd_bad=round(float(np.percentile(dd, 5)) * 100, 1))
    say(f"median year {mcres['median']:+.1f}% | bad (5%) year {mcres['bad']:+.1f}% | losing years {mcres['losing']:.0f}% | "
        f"median maxDD {mcres['dd_med']:+.1f}% | bad (5%) maxDD {mcres['dd_bad']:+.1f}%")
    for vol in (0.10, 0.15, 0.20):
        k = vol / TARGET
        say(f"   at {vol:.0%} vol on $50,000: median year ${50000 * np.median(yr) * k:+,.0f} | "
            f"bad year ${50000 * np.percentile(yr, 5) * k:+,.0f} | bad drawdown ${50000 * np.percentile(dd, 5) * k:+,.0f}  (linear approx.)")
    eq = (1 + cur).cumprod()
    json.dump(dict(generated=pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), legs=chosen, target_vol=TARGET, years=years, mc=mcres,
                   corr={a: {b: round(float(C.loc[a, b]), 2) for b in C.columns} for a in C.index},
                   curve=[[d.strftime("%Y-%m-%d"), round(float(v), 4)] for d, v in eq.iloc[::5].items()]),
              open(os.path.join(H, "..", "lab", "portfolio.json"), "w"))
    open(os.path.join(H, "portfolio_results.txt"), "w").write("\n".join(OUT) + "\n")
