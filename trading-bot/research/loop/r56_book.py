"""Round 56c - does the ASIA-VXN leg (round 56) improve the LIVE book (RDM + Gotobi)? Pre-registration: loop/RESULTS.md.
Method = lab/book_build.py (equal risk fixed on 2012-19). Needs loop/r56_trades.csv from r56_deep.py.
    python loop\\r56_book.py      -> loop\\r56_book_results.txt
"""
import os, sys, json, math, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def leg_lab(T, k):
    s = pd.Series(T[k]["r"], index=pd.to_datetime(T[k]["t"]).normalize()); return s.groupby(level=0).sum()


def book(D, legs):
    IS = D.index.year <= 2019; w = {k: 1.0 / D.loc[IS, k].std() for k in legs}
    b = sum(D[k] * w[k] for k in legs); return b / b[IS].abs().mean()


def sharpe(x): return float(x.mean() / x.std() * math.sqrt(252)) if x.std() > 0 else float("nan")
def mdd(x): e = x.cumsum(); return float((e - e.cummax()).min())


if __name__ == "__main__":
    T = json.load(open(os.path.join(H, "..", "lab", "trades.json")))
    A = pd.read_csv(os.path.join(H, "r56_trades.csv"), parse_dates=["session_date"])
    asia = pd.Series((A["net_pts"] / A["entry_18_00"]).values, index=A["session_date"].dt.normalize()).groupby(level=0).sum()
    D = pd.DataFrame({"rdm": leg_lab(T, "rdm"), "gotobi": leg_lab(T, "gotobi"), "asia": asia})
    D = D.reindex(pd.bdate_range("2012-01-01", D.index.max())).fillna(0.0)
    say(f"days {D.index[0].date()} .. {D.index[-1].date()} | active days rdm {int((D.rdm != 0).sum())} gotobi {int((D.gotobi != 0).sum())} asia {int((D.asia != 0).sum())}")
    act = D[(D != 0).any(axis=1)]; say("correlation (active days):\n" + act.corr().round(3).to_string())
    B0, B1 = book(D, ["rdm", "gotobi"]), book(D, ["rdm", "gotobi", "asia"])
    say("\n                     Sharpe 2012-19 | 2020-26 | all   | max DD (book R) | years up")
    for nm, b in (("RDM + Gotobi", B0), ("+ ASIA-VXN", B1), ("ASIA-VXN alone", D.asia / D.asia[D.index.year <= 2019].abs().mean())):
        y = b.groupby(b.index.year).sum()
        say(f"  {nm:18} {sharpe(b[b.index.year <= 2019]):+6.2f}        | {sharpe(b[b.index.year >= 2020]):+5.2f}   | {sharpe(b):+5.2f} | {mdd(b):+8.1f}        | {int((y > 0).sum())}/{len(y)}")
    say("\nyear by year (book R):  year   without   with")
    for y in sorted(set(D.index.year)): say(f"                        {y}  {B0[B0.index.year == y].sum():+8.1f} {B1[B1.index.year == y].sum():+8.1f}")
    say("\nworst 5 book days with the leg: " + " | ".join(f"{d.date()} {v:+.1f}" for d, v in B1.nsmallest(5).items()))
    say("worst 5 book days without it:  " + " | ".join(f"{d.date()} {v:+.1f}" for d, v in B0.nsmallest(5).items()))
    j1 = sharpe(B1[B1.index.year <= 2019]) > sharpe(B0[B0.index.year <= 2019]) and sharpe(B1[B1.index.year >= 2020]) > sharpe(B0[B0.index.year >= 2020])
    j2 = mdd(B1) >= mdd(B0)
    say(f"\n(1) Sharpe higher in both periods: {'PASS' if j1 else 'fail'} | (2) max DD no deeper: {'PASS' if j2 else 'fail'}")
    say("VERDICT round 56c: " + ("JOIN the book (then forward paper before real money)" if j1 and j2 else "does NOT join the book"))
    open(os.path.join(H, "r56_book_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
