"""WALK-FORWARD SELECTION - can we tell WHICH strategy works NOW? A trader does not freeze one setting: he trades what has
been working. This tests that idea honestly, on every variant of every idea in ideas.json (~2,700).
Each quarter from 2023 on: rank every variant by its trailing t (mean / sd x sqrt n of its trades) over the last LB months
(LB = 6 or 12, at least MIN_N trades), take the top K (1, 5, 20, 50), trade them the NEXT quarter, 1 micro each, equal
weight. Out-of-sample only: the pick never sees the quarter it trades.
Checked on random-walk data: picking by trailing t beats random picks even on noise, because it steers away from the
variants that pay the most costs - so a book counts only if it beats random AND its out-of-sample Sharpe is > 0.
NULL: the same K picked at random from the variants with >= MIN_N trades in the look-back, 200 times -> the 95th percentile
of the random books' out-of-sample Sharpe. Also shown: ALL variants equally weighted (the family average).
Out: daily P&L of each book, its daily Sharpe (annualised; the prop target is >= 7), net, by quarter, and LucidFlex on the
Chrysos year (2025-12-12 on) for the best book.
    python pipe\\wf.py      (~15-25 min) -> pipe\\out\\wf_report.md
"""
import os, sys, json, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load
from blocks import variants, trades, dollars
from prop import simulate, meets_bar, meets_bar_no_time
SINCE, START = "2021-06-01", pd.Timestamp("2023-01-01")
LBS, KS, MIN_N, NULLS = (6, 12), (1, 5, 20, 50), 20, 200
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def sharpe(d): d = np.asarray(d, float); return float(d.mean() / d.std(ddof=1) * np.sqrt(252)) if len(d) > 2 and d.std() > 0 else 0.0


def main():
    ideas = json.load(open(os.path.join(H, "ideas.json")))
    names, series = [], []                                      # per variant: Series of trade $ indexed by day (several per day ok)
    days = set()
    for idea in ideas:
        mk = idea.get("market", "NQ"); S = load(mk, since=SINCE); days |= {s["d"] for s in S}
        V, _ = variants(idea)
        for v in V:
            D = dollars(trades(S, v), mk)
            if not D: continue
            names.append(f"[{mk}] {v['name']}"); series.append(pd.Series([u for _, u in D], index=pd.DatetimeIndex([d for d, _ in D])))
        print(f"{idea['name']}: {len(V)} variants", flush=True)
    days = pd.DatetimeIndex(sorted(days)); days = days[days >= pd.Timestamp(SINCE)]
    daily = np.zeros((len(series), len(days)))                  # daily $ per variant (0 when flat)
    pos = {d: i for i, d in enumerate(days)}
    for j, s in enumerate(series):
        g = s.groupby(level=0).sum()
        for d, u in g.items():
            if d in pos: daily[j, pos[d]] = u
    say(f"WALK-FORWARD | {len(series)} variants from {len(ideas)} ideas | days {days[0].date()} -> {days[-1].date()} | out-of-sample from {START.date()}")
    qs = pd.date_range(START, days[-1], freq="QS")
    rng = np.random.default_rng(3); allbook = np.zeros(len(days)); oos = (days >= START)
    allbook = daily.mean(0)
    say(f"ALL variants, equal weight: OOS daily Sharpe {sharpe(allbook[oos]):+.2f} | net per variant ${daily[:, oos].sum(1).mean():,.0f}")
    best = None; cache = {}
    def trailing(lb, q0):
        if (lb, q0) not in cache:
            lb0 = q0 - pd.DateOffset(months=lb); ts = np.full(len(series), -np.inf); elig = []
            for j, s in enumerate(series):
                x = s.values[(s.index >= lb0) & (s.index < q0)]
                if len(x) >= MIN_N and x.std() > 0: ts[j] = x.mean() / x.std(ddof=1) * np.sqrt(len(x)); elig.append(j)
            cache[(lb, q0)] = (ts, elig)
        return cache[(lb, q0)]
    for lb in LBS:
        for K in KS:
            book = np.zeros(len(days)); nullbooks = np.zeros((NULLS, len(days))); picks_log = []
            for q0 in qs:
                q1 = q0 + pd.offsets.QuarterBegin(1, startingMonth=1)
                tr = (days >= q0) & (days < q1)
                if not tr.any(): continue
                ts, elig = trailing(lb, q0)                       # trailing t of each variant's TRADES in the look-back
                if len(elig) < K: continue
                top = np.argsort(-ts)[:K]; book[tr] = daily[top][:, tr].sum(0)
                picks_log.append((q0.date(), names[top[0]], ts[top[0]]))
                for r in range(NULLS):
                    pick = rng.choice(elig, K, replace=False); nullbooks[r, tr] = daily[pick][:, tr].sum(0)
            sh = sharpe(book[oos]); nsh = np.array([sharpe(nb[oos]) for nb in nullbooks]); bar = float(np.percentile(nsh, 95))
            q = pd.Series(book[oos], index=days[oos]).groupby(pd.PeriodIndex(days[oos], freq="Q")).sum()
            say(f"\n## look-back {lb} m, top {K}: OOS daily Sharpe {sh:+.2f} (random picks: median {np.median(nsh):+.2f}, 95% {bar:+.2f}) "
                f"| net ${book[oos].sum():,.0f} | green quarters {int((q > 0).sum())}/{len(q)} -> {'EDGE: beats random AND makes money' if sh > bar and sh > 0 else 'beats random but loses (it only avoids the costliest variants - no edge)' if sh > bar else 'no better than random'}")
            say("   by quarter: " + " ".join(f"{p} {v:+,.0f}" for p, v in q.items()))
            say("   top pick each quarter: " + " | ".join(f"{d} {n[:60]} (t {t:+.1f})" for d, n, t in picks_log[-6:]))
            if best is None or sh > best[0]: best = (sh, lb, K, book.copy(), sh > bar)
    sh, lb, K, book, beat = best
    cy = book[days >= pd.Timestamp("2025-12-12")]
    say(f"\n## best book: look-back {lb} m, top {K} ({'beats' if beat else 'does NOT beat'} random) | Chrysos year daily Sharpe {sharpe(cy):+.2f}, net ${cy.sum():,.0f}")
    if len(cy) > 30:
        for z in sorted({K, min(2 * K, 40), min(4 * K, 40)}):          # z micros spread evenly over the K picks
            m = simulate(cy / K, z, R=1000, seed=7)
            say(f"   LucidFlex on the Chrysos year, {z} micros: pass {m['pass_rate']:.0%} in {m['median_days'] or 0:.0f} d | funded lost {m['funded_lost']:.0%} | paid avg ${m['avg_paid']:,.0f}"
                f"{'  <- BAR' if meets_bar(m) else '  <- bar without days' if meets_bar_no_time(m) else ''}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", "wf_report.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
