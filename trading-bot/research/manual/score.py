"""Scorer for the blind replay (PLAYBOOK_V1.md sections 5-6). Reads journal.csv + key/days_key.csv.
    python manual\\score.py                 the report (only once there are >= 40 trades: no numbers from your trades before that)
    python manual\\score.py --baseline-check  the baseline engine on all RDM days vs research/allo/CONVEX_RESULTS.md
    python manual\\score.py --selftest        a fake journal that takes the baseline trade every day: paired difference must be ~0
Every traded row is re-resolved from the real data (entry index, entry and stop from the journal, prices un-shifted with the
key's offset); the page's own R is only cross-checked."""
import os, sys, csv, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import common as K

PREV = K.M1600 - K.M0930          # the day file starts with the previous RTH (390 bars): index - PREV = session minute


def load_key():
    k = pd.read_csv(os.path.join(H, "key", "days_key.csv")); k["date"] = pd.to_datetime(k["date"])
    return k.set_index("day_id")


def replay_R(D, s, row, off):
    side = 1 if row["direction"] == "long" else -1
    m = int(row["entry_index"]) - PREV
    e, st = float(row["entry"]) - off, float(row["stop"]) - off
    return K.resolve(D, s, side, e, st, m + 1, 10.0)


def report(J, key, D, force=False):
    idx = {d: s for s, d in enumerate(D["d"])}
    rows = []
    for _, r in J.iterrows():
        kk = key.loc[r["day_id"]]; s = idx[kk["date"]]; side = int(kk["side"])
        b15 = K.baseline(D, s, side, 0.15); b25 = K.baseline(D, s, side, 0.25, runner=True)
        pr = replay_R(D, s, r, float(kk["offset"])) if r["traded"] == "Y" else np.nan
        rows.append(dict(day=r["day_id"], year=kk["date"].year, traded=r["traded"] == "Y", R=pr, page_R=float(r["result_R"]) if r["traded"] == "Y" else np.nan,
                         conf=int(r["confidence"]) if r["traded"] == "Y" else 0, b15=b15, b25=b25))
    T = pd.DataFrame(rows); tr = T[T.traded]
    n = len(tr)
    print(f"journal: {len(T)} signal days, {n} trades, {len(T) - n} skipped")
    if n < 40 and not force:
        print("No numbers from your trades before 40 trades (playbook rule). Keep replaying."); return T
    mism = (tr.R - tr.page_R).abs() > 0.01
    if mism.any(): print(f"WARNING: {int(mism.sum())} trades where the page's R differs from the re-resolved R (the re-resolved one is used)")
    x = tr.R.values; streak = cur = 0
    for v in x: cur = cur + 1 if v < 0 else 0; streak = max(streak, cur)
    print(f"\nPLAYBOOK  n {n} | win {100 * (x > 0).mean():.1f}% | mean {x.mean():+.3f}R | t {K.tstat(x):+.2f} | worst losing run {streak}")
    for nm in ("b15", "b25"):
        allb = T[nm].values; d = tr.R.values - tr[nm].values
        print(f"BASELINE {'0.15 ATR 10R ' if nm == 'b15' else '0.25 ATR runner'} | all signal days mean {np.nanmean(allb):+.3f}R (n {np.isfinite(allb).sum()}) | "
              f"taken days {np.nanmean(tr[nm]):+.3f} vs skipped {np.nanmean(T[~T.traded][nm]) if (~T.traded).any() else float('nan'):+.3f} | "
              f"paired (playbook - baseline, taken days) {np.nanmean(d):+.3f}R t {K.tstat(d):+.2f}")
    print("\nmean R by confidence: " + " | ".join(f"{c}: {tr[tr.conf == c].R.mean():+.3f} (n {int((tr.conf == c).sum())})" for c in (1, 2, 3)))
    print("mean R by year (years shown only here): " + " | ".join(f"{y}: {g.R.mean():+.3f} (n {len(g)})" for y, g in tr.groupby("year")))
    if n >= 40 and x[:40].mean() < -0.30: print(f"\nEARLY STOP FLAG: the first 40 trades average {x[:40].mean():+.3f}R < -0.30R -> stop and review (playbook 6).")
    base = np.nanmean(T.b15.values)
    r1 = x.mean() >= base + 0.15 and x.mean() > 0 and K.tstat(x) >= 1.65
    r2 = (~T.traded).any() and np.nanmean(tr.b15) > np.nanmean(T[~T.traded].b15)
    r3 = (tr.conf == 3).any() and (tr.conf == 1).any() and tr[tr.conf == 3].R.mean() > tr[tr.conf == 1].R.mean()
    print(f"\nRULES (judged at 100 trades; now n {n}):")
    print(f"  1 main: mean {x.mean():+.3f} >= baseline {base:+.3f} + 0.15, mean > 0, t >= 1.65 -> {'PASS' if r1 else 'fail'}")
    print(f"  2 filter: baseline on taken days > on skipped days -> {'PASS' if r2 else 'fail'}")
    print(f"  3 dose: confidence 3 > confidence 1 -> {'PASS' if r3 else 'fail'}")
    if n >= 100:
        v = ("your discretion adds value -> paper trading in real time" if r1 else
             "you pick days well but your entry hurts -> try the baseline entry on the days you pick" if r2 else
             "trade the baseline, or nothing")
        print(f"\nVERDICT (100+ trades): {v}")
    return T


def baseline_check():
    D = K.load()
    out = {}
    for s in range(15, len(D["C"])):
        d = K.signal(D, s, fomc_skip=False)
        if not d: continue
        y = D["d"][s].year
        for nm, k, run in (("0.15 ATR 10R", 0.15, False), ("0.25 ATR 10R", 0.25, False), ("0.25 ATR runner", 0.25, True)):
            e = D["O"][s, K.M0945]; st = e - d * k * D["atr14"][s]
            if abs(e - st) <= 3: continue                                   # convex.py skips stops of 3 points or less
            out.setdefault(nm, []).append((y, K.resolve(D, s, d, e, st, K.M0945, 10.0, run)))
    print("Baseline engine on Databento 1m vs CONVEX_RESULTS.md (Dukascopy 5m CFD); same rules, no FOMC skip, stops > 3 pts:")
    ref = {"0.15 ATR 10R": "-0.02 / +0.34 (t 3.1)", "0.25 ATR 10R": "-0.07 / +0.28 (t 3.3)", "0.25 ATR runner": "-0.03 / +0.22 (t 3.1)"}
    for nm, v in out.items():
        a = pd.DataFrame(v, columns=["y", "R"]); i_, o_ = a[(a.y >= 2012) & (a.y <= 2019)].R, a[a.y >= 2020].R
        print(f"  {nm:16s} 2012-19 {i_.mean():+.3f} | 2020-26 {o_.mean():+.3f} (t {K.tstat(o_):+.2f}) | n {len(a)}   ref {ref[nm]}")


def selftest():
    key = load_key(); D = K.load(); idx = {d: s for s, d in enumerate(D["d"])}
    rows = []
    for did, kk in key.iterrows():
        s = idx[kk["date"]]; side = int(kk["side"]); e = D["O"][s, K.M0945]; st = e - side * 0.15 * D["atr14"][s]
        R = K.baseline(D, s, side, 0.15)
        rows.append(dict(day_id=did, direction="long" if side == 1 else "short", traded="Y", entry=e + kk["offset"], stop=st + kk["offset"],
                         entry_index=K.M0945 - 1 + PREV, confidence=2, result_R=R))
    J = pd.DataFrame(rows)
    T = report(J, key, D, force=True)
    d = (T.R - T.b15).values
    print(f"\nSELFTEST: paired difference mean {np.nanmean(d):+.6f}R, max |diff| {np.nanmax(np.abs(d)):.6f} -> {'OK (~0)' if np.nanmax(np.abs(d)) < 1e-9 else 'MISMATCH'}")


if __name__ == "__main__":
    if "--baseline-check" in sys.argv: baseline_check()
    elif "--selftest" in sys.argv: selftest()
    else:
        J = pd.read_csv(os.path.join(H, "journal.csv")); report(J, load_key(), K.load())
