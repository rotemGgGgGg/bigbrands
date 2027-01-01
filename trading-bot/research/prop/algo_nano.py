"""THE ALGO v2 ON A SMALL REAL ACCOUNT - whole contracts and real fees (user, 2027-01-01). Written before the run.

Question: does v2 survive on $10,000 at a normal broker, using the E-nano Nasdaq (NNQ, $0.20 a point)?
The research book assumes any size and 1 point of cost. Here every leg trades WHOLE contracts and pays per contract.

METHOD
  Each leg's gross % return per day (its own rules, untouched) is replayed at TODAY'S NQ price, so the contract size and
  the fee are today's in every year. Size = account x book scale x leg weight (as algo5.combine: 1 / 2012-19 daily std,
  book scaled to the chosen yearly vol on its previous 60 days), rounded to whole NNQ; every 10 NNQ become 1 MNQ.
  Cost per round trip = broker fee + slippage in points. Fixed account size (profits are not added, no compounding).
  Fee $1.22 a round trip (IBKR, NNQ and MNQ alike, second-hand, Aug 2026). Slippage 1.0 pt (base) and 2.0 pt (stress).
  Gotobi: spot FX, its recorded spread cost stays in, plus $2 minimum per order (IBKR); 3 pairs or USDJPY alone.
CHOICE on 2012-22 only, at $10,000 and 1.0 pt: keep a leg if fees and slippage eat at most half of its gross profit.
  Gotobi: the version (3 pairs / USDJPY) with the higher net, kept by the same rule.
JUDGE on 2023-26, the kept legs at $10,000, 10 % vol. PASS only if all hold:
  N1 Sharpe 2023-26 >= 1.0 | N2 max drawdown 2012-26 no deeper than -15 % | N3 2.0 pt slippage: Sharpe 2023-26 >= 0.7
  N4 at least 3 of the 4 years 2023-26 make money
LIMITS the legs were defined on 2012-26, so 2023-26 is not fully unseen. Opposite orders of two legs are NOT netted
  (fees are overstated a little). Odd-lot FX pricing (< $25,000) may be 1-2 bp worse than counted.

    cd C:\\Users\\User\\bigbrands
    git pull
    cd trading-bot\\research
    python prop\\algo_nano.py            (a few minutes)  -> prop\\algo_nano_results.txt
Options: --fee 1.22  --fxmin 2.0  --margin 476 (overnight margin per NNQ, second-hand)
"""
import os, sys, json, argparse, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import algo5 as A5
L5, L31, L40, AC, PF, NI, A3 = A5.L5, A5.L31, A5.L40, A5.AC, A5.PF, A5.NI, A5.A3
NQL = ["RDM-NQ", "NB-NQ", "ASIA-VXN", "R31", "R40", "R54", "R58"]
LABEL = {"RDM-NQ": "RDM", "NB-NQ": "Noise Band", "ASIA-VXN": "Asia VXN", "R31": "Overnight fade", "R40": "Margin-call open",
         "R54": "Post-opex week", "R58": "Month-end night", "FX3": "Gotobi 3 pairs", "FX1": "Gotobi USDJPY"}
FX_TOTAL_USD = 55680 + 72674      # gotobi/RESULTS.md: 1 lot of each pair, 2012-01 .. 2026-11
FX_SET = 348000.0                 # USD notional of 1 lot of each of the three pairs (100k USD + 100k EUR + 100k GBP)
NANO = 0.2
OUT = []


def say(x=""): print(x, flush=True); OUT.append(x)


def sh(r): return float(r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(252)) if len(r) > 40 and r.std() > 0 else float("nan")


def yrs(r, a, b): return r[(r.index.year >= a) & (r.index.year <= b)]


def from_rows(rows):
    """[(day, gross, cost)] -> gross per day, round trips per day"""
    ix = pd.DatetimeIndex([pd.Timestamp(d.date()) for d, _, _ in rows])
    return (pd.Series([g for _, g, _ in rows], index=ix, dtype=float).groupby(level=0).sum(),
            pd.Series([1.0 if c > 0 else 0.0 for _, _, c in rows], index=ix).groupby(level=0).sum())


def from_costs(f, px):
    """f(cost in points) -> net series. Cost enters linearly, so two runs give the gross and the number of round trips."""
    r1, r2 = f(1.0), f(2.0); d = r1 - r2
    return r1 + d, (d * px.reindex(d.index)).round()


def r54_daily(S):
    """the post-opex week marked to market each session; one round trip, paid on the first day"""
    Wd = {}; out = []
    for s in S: Wd.setdefault(L5.wk(s), []).append(s)
    for w in sorted(Wd):
        ss = Wd[w]
        if ss[-1]["d"].year < 2012 or len(ss) < 3 or w not in L5.AFTER: continue
        for j, s in enumerate(ss):
            a = float(s["o"][L5.R0]) if j == 0 else float(s["o"][0]); b = float(s["c"][L5.X1555]) if j == len(ss) - 1 else float(s["c"][-1])
            out.append((s["d"], b / a - 1, 1.0 if j == 0 else 0.0))
    return out


def fx_legs():
    """-> {name: (return on total notional, pairs, orders per pair)}"""
    out = {}
    g = A3.gotobi(); out["FX3"] = (g * (FX_TOTAL_USD / g.sum()) / FX_SET, 3)
    try:
        sys.path.insert(0, os.path.join(H, "..", "gotobi")); import full as GF
        out["FX1"] = (GF.run("USDJPY", GF.trade_days(y0=2012, y1=2026)) / 1e4, 1)
    except Exception as e:
        say(f"(USDJPY alone not available here: {type(e).__name__}; only the 3-pair version is tested)")
    return out


def fx_orders(ix):
    """long then short = buy, flip, buy back (3 orders); Mondays and month ends trade only the short (2 orders)"""
    eom = (ix.day >= 26) | ((ix.month == 2) & (ix.day >= 24))
    return np.where((ix.dayofweek == 0) | eom, 2, 3)


def simulate(G, N, names, full, acct, vol, slip, px, fee, fxmin, pairs, whole=True):
    """-> DataFrame of net $ per leg and day, gross $ per leg and day, NNQ held per NQ leg and day.
    The daily scale always comes from the FULL 8-leg book: a few sparse legs alone can have ~0 vol in 60 days and blow the
    size up (the round 71 bug). A smaller book is lifted once, by the 2012-19 vol ratio full / smaller."""
    X = G[full]; old = X.index.year <= 2019; w = 1 / X[old].std(); p = (X * w).sum(axis=1) / len(full)
    lift = float(p[old].std() / ((X[names] * w[names]).sum(axis=1) / len(full))[old].std())
    pv = p.rolling(60, min_periods=40).std().shift(1); scale = (lift * vol / np.sqrt(252) / pv).replace(np.inf, np.nan)
    days = scale.dropna().index; unit = NANO * px; net, gro, held = {}, {}, {}
    for n in names:
        want = (acct * scale * w[n] / len(full)).reindex(days).values; r = X[n].reindex(days).values
        if n.startswith("FX"):
            k = pairs[n]; size = np.round(want / 1000) * 1000 if whole else want; on = (r != 0) & (size > 0)
            per = np.maximum(fxmin, 0.2e-4 * size / k); gro[n] = size * r
            net[n] = gro[n] - on * fx_orders(days) * k * per * (1 if whole else 0); continue
        t = N[n].reindex(days).fillna(0).values; c = np.zeros(len(days)); cur = 0.0
        for i in range(len(days)):
            if t[i] > 0: cur = np.round(want[i] / unit) if whole else want[i] / unit
            c[i] = cur if (t[i] > 0 or r[i] != 0) else 0.0
        contracts = (c // 10 + c % 10) if whole else 0 * c
        gro[n] = c * unit * r; net[n] = gro[n] - t * (c * slip * NANO + contracts * fee); held[n] = c
    f = lambda d: pd.DataFrame(d, index=days)
    return f(net), f(gro), f(held)


def row(net, acct):
    r = net.sum(axis=1) / acct; eq = r.cumsum(); y = len(r) / 252
    return dict(s1=sh(yrs(r, 2012, 2022)), s2=sh(yrs(r, 2023, 2026)), ann=r.sum() / y, ann2=yrs(r, 2023, 2026).sum() / max(len(yrs(r, 2023, 2026)) / 252, .01),
                dd=float((eq - np.maximum(eq.cummax(), 0)).min()), worst=float(r.min()), vol=float(r.std() * np.sqrt(252)))


def show(lab, q):
    say(f"  {lab:34} | {q['s1']:+5.2f} | {q['s2']:+5.2f} | {100 * q['ann']:+6.1f}% | {100 * q['ann2']:+6.1f}% | {100 * q['dd']:6.1f}% | {100 * q['worst']:5.1f}% | {100 * q['vol']:5.1f}%")


def main():
    a = argparse.ArgumentParser(); a.add_argument("--fee", type=float, default=1.22); a.add_argument("--fxmin", type=float, default=2.0)
    a.add_argument("--margin", type=float, default=476.0); a = a.parse_args()
    print("building the legs (several minutes) ...", flush=True)
    S = L5.S1.load("NQ"); D = NI.prep(S); day = lambda s: pd.Timestamp(s["d"].date())
    pe = pd.Series({day(s): float(s["c"][944]) for s in S}); po = pd.Series({day(s): float(s["o"][930]) for s in S}); px = float(S[-1]["c"][1319])
    raw = {"RDM-NQ": from_costs(lambda c: AC.rdm_series(S, cost=c), pe), "NB-NQ": from_costs(lambda c: AC.nb_series(D, PF.NB_FINAL, cost=c), po),
           "ASIA-VXN": from_rows(L5.r56("NQ")), "R31": from_rows(L31.trades("NQ")), "R40": from_rows(L40.trades("NQ", 2.0, "fell")),
           "R54": from_rows(r54_daily(S)), "R58": from_rows(L5.r58("NQ"))}
    FX = fx_legs(); pairs = {k: v[1] for k, v in FX.items()}
    G = A3.frame({**{k: v[0] for k, v in raw.items()}, **{k: v[0] for k, v in FX.items()}}); N = A3.frame({k: v[1] for k, v in raw.items()}).reindex(G.index).fillna(0)
    fx0 = "FX3"
    sim = lambda names, acct=10000, vol=0.10, slip=1.0, whole=True: simulate(G, N, names, NQL + [next((k for k in names if k in FX), fx0)], acct, vol, slip, px, a.fee, a.fxmin, pairs, whole)
    say(f"THE ALGO v2, WHOLE CONTRACTS | data {S[0]['d'].date()} .. {S[-1]['d'].date()} | NQ {px:,.2f}: 1 NNQ = ${NANO * px:,.0f}, 1 MNQ = ${2 * px:,.0f}")
    say(f"fee ${a.fee:.2f} a round trip = {a.fee / NANO:.1f} NNQ points = {1e4 * a.fee / (NANO * px):.1f} bp | FX minimum ${a.fxmin:.2f} an order\n")

    fxs = {}
    for k in FX:
        n, g, _ = sim(NQL + [k]); fxs[k] = (n, g)
    fx0 = fx = max(FX, key=lambda k: yrs(fxs[k][0][k], 2012, 2022).sum()); net, gro, held = sim(NQL + [fx]); ny = net.index.year
    say("LEGS at $10,000, 10 % vol, all 8 legs, $ a year (CHOICE uses 2012-22 only)")
    say(f"  {'leg':17} | {'NNQ avg/max':>11} | {'trades/yr':>9} | 2012-22 gross -> net | eaten | 2023-26 gross -> net | keep?"); keep = []
    Y1, Y2 = (ny <= 2022).sum() / 252, (ny >= 2023).sum() / 252
    for n in list(NQL) + list(FX):
        nn, gg = (net, gro) if n in net else fxs[n]
        g1, n1 = gg[n][gg.index.year <= 2022].sum() / Y1, nn[n][nn.index.year <= 2022].sum() / Y1
        g2, n2 = gg[n][gg.index.year >= 2023].sum() / Y2, nn[n][nn.index.year >= 2023].sum() / Y2
        ok = g1 > 0 and n1 >= 0.5 * g1 and (n in NQL or n == fx); keep += [n] if ok else []
        h = held[n][held[n] > 0] if n in held else None
        sz = f"{h.mean():.1f} / {h.max():.0f}" if h is not None and len(h) else "FX" if n in FX else "0"
        ty = N[n].reindex(net.index).sum() / (Y1 + Y2) if n in NQL else (G[n] != 0).sum() / (Y1 + Y2)
        eaten = f"{100 * (1 - n1 / g1):4.0f}%" if g1 > 0 else "  -  "
        say(f"  {LABEL[n]:17} | {sz:>11} | {ty:9.0f} | {g1:+8,.0f} -> {n1:+7,.0f} | {eaten} | {g2:+8,.0f} -> {n2:+7,.0f} | {'KEEP' if ok else 'drop'}")
    if not keep: say("\nNo leg survives the fee -> FAIL"); return
    say(f"\nKEPT: {', '.join(LABEL[k] for k in keep)}")

    say(f"\nBOOKS (% of the account, no compounding)\n  {'':34} | 12-22 | 23-26 |  %/yr   | 23-26/yr | max DD | worst  | real vol   (first two = Sharpe)")
    allk = NQL + [fx]; A = 10000
    show("v2, any size, no fee, no slippage", row(sim(allk, whole=False, slip=0.0)[0], A))
    show("v2, any size, 1 pt (the research)", row(sim(allk, whole=False)[0], A))
    show("v2, all 8 legs, $10,000 real", row(net, A))
    base = row(sim(keep)[0], A); show("KEPT legs, $10,000 real", base)
    st = row(sim(keep, slip=2.0)[0], A); show("KEPT legs, 2 pt slippage", st)
    say("\nKEPT LEGS by yearly vol at $10,000")
    for v in (0.05, 0.10, 0.15, 0.20): show(f"vol {100 * v:.0f} %", row(sim(keep, vol=v)[0], A))
    say("\nKEPT LEGS by account size at 10 % vol (from 10 NNQ up, MNQ is used)")
    for ac in (5000, 10000, 15000, 25000, 50000, 100000): show(f"${ac:,}", row(sim(keep, acct=ac)[0], ac))

    say("\nALL 8 LEGS by account size at 10 % vol (reported, not judged; added after the first run) - how much money keeps the research result?")
    for ac in (10000, 25000, 50000, 75000, 100000, 150000, 200000, 300000): show(f"${ac:,}", row(sim(allk, acct=ac)[0], ac))

    kn, _, kh = sim(keep); r = kn.sum(axis=1)
    say("\nKEPT LEGS at $10,000, $ per year: " + " | ".join(f"{y} {v:+,.0f}" for y, v in r.groupby(r.index.year).sum().items()))
    if kh.shape[1]:
        tot = kh.sum(axis=1); m = tot.max()
        say(f"EXPOSURE, every leg of a day counted as open together: median {tot[tot > 0].median():.0f} NNQ, max {m:.0f} NNQ = ${m * NANO * px:,.0f} "
            f"| margin at the max ~${m * a.margin:,.0f} (${a.margin:.0f} per NNQ)")
    up = sum(r[r.index.year == y].sum() > 0 for y in (2023, 2024, 2025, 2026))
    T = {"N1 Sharpe 2023-26 >= 1.0": base["s2"] >= 1.0, "N2 max DD >= -15 %": base["dd"] >= -0.15, "N3 2 pt Sharpe >= 0.7": st["s2"] >= 0.7, "N4 3 of 4 years up": up >= 3}
    say("\nJUDGE: " + " | ".join(f"{k} {'yes' if v else 'NO'}" for k, v in T.items()))
    say(f"VERDICT: {'PASS -> demo on the real broker, same sizes' if all(T.values()) else 'FAIL -> not on a $10,000 account as it is'}")


if __name__ == "__main__":
    main(); open(os.path.join(H, "algo_nano_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
