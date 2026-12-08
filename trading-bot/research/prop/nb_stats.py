"""NB STATS - the noise band prop version (hard 40, cost 1.0 pt, 1 MNQ) described trade by trade, year by year.
Per year: trades, trades a day, win %, avg win / avg loss (pts), R:R, net $ per MNQ, longest losing / winning streak,
average losing streak, worst / best trade, max drawdown in $ per MNQ (closed trades), losing months.
Also over 2017-26 and 2011-26: streak distribution (how often 5+ / 8+ / 10+ losses in a row).
    python prop\\nb_stats.py     (~2-5 min) -> prop\\nb_stats_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import noise_improve as NI, nb_prop as NP
OUT = NP.OUT; say = NP.say


def streaks(p):
    L, W, cur, sgn = [], [], 0, 0
    for x in p:
        s = 1 if x > 0 else -1
        if s == sgn: cur += 1
        else:
            if sgn == 1: W.append(cur)
            elif sgn == -1: L.append(cur)
            sgn, cur = s, 1
    (W if sgn == 1 else L).append(cur) if sgn else None
    return L or [0], W or [0]


def dd(usd):
    eq = np.cumsum(usd); return (eq - np.maximum.accumulate(np.concatenate([[0], eq]))[1:]).min() if len(eq) else 0


def line(lbl, p, d, nd):
    usd = p * 2; L, W = streaks(p); wn, ls = p[p > 0], p[p <= 0]
    mon = {}
    for x, dt in zip(usd, d): mon[(dt.year, dt.month)] = mon.get((dt.year, dt.month), 0) + x
    say(f"  {lbl:7} {len(p):4d} ({len(p) / max(nd, 1):.2f}/day) win {100 * np.mean(p > 0):3.0f}% | win {wn.mean():+6.1f} loss {ls.mean():+6.1f} R:R {abs(wn.mean() / ls.mean()):.1f} | "
        f"net ${usd.sum():+7.0f} | lose streak max {max(L):2d} avg {np.mean(L):.1f} | win streak max {max(W):2d} | "
        f"worst ${usd.min():+5.0f} best ${usd.max():+5.0f} | DD ${dd(usd):+6.0f} | losing months {sum(v < 0 for v in mon.values())}/{len(mon)}")


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); D = NI.prep(S); NP.COST = 1.0
    rows = []
    idx = {s["d"]: i for i, s in enumerate(S)}
    days_by_year = {}
    for d in D:
        if d["d"] not in idx: continue
        days_by_year[d["d"].year] = days_by_year.get(d["d"].year, 0) + 1
        for p, w in NP.nb_trades(d, S[idx[d["d"]]], 40): rows.append((d["d"], p))
    dt = np.array([r[0] for r in rows]); p = np.array([r[1] for r in rows]); yr = np.array([x.year for x in dt])
    say(f"NB STATS - noise band, hard 40, cost 1.0 pt per NQ, 1 MNQ ($ = pts x 2) | {dt[0].date()} .. {dt[-1].date()}\n")
    say("  year   trades          win    avg win / loss (pts)          net        streaks                         worst / best          drawdown    months")
    for y in sorted(set(yr)): m = yr == y; line(str(y), p[m], dt[m], days_by_year.get(y, 0))
    say("")
    for a, b in ((2017, 2026), (2011, 2026)):
        m = (yr >= a) & (yr <= b); line(f"{a}-{str(b)[2:]}", p[m], dt[m], sum(v for k, v in days_by_year.items() if a <= k <= b))
        L, _ = streaks(p[m]); L = np.array(L)
        say(f"          losing streaks: {len(L)} | 5+ in a row {np.sum(L >= 5)} | 8+ {np.sum(L >= 8)} | 10+ {np.sum(L >= 10)} | 15+ {np.sum(L >= 15)}")
    open(os.path.join(H, "nb_stats_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
