"""HOD / LOD stage 3b - two tests of the 09:30-open rule that need no waiting, written and registered BEFORE they run.
The paper forward test (stage3_forward.py) keeps running; these do not replace it.

A. ANOTHER MARKET (data the choice never saw): the exact 09:30-open rule (stage3_forward.day_trade_0930) on ES,
   2011-2026. Nobody looked at ES in stage 2. Cost 0.5 ES points a trade (0.5 tick a side + MES commission $1.24 at $5/pt).
   PASS = mean net R > 0 AND t >= 2 over all trades AND positive in >= 3 of the 4 periods.

B. WALK-FORWARD OF THE CHOICE ITSELF (NQ): the 09:30 slice was picked because it looked best among the 7 diagnostic slices
   of stage 2. Here the same picking is done honestly: for every year Y from 2014 on, choose the slice with the best mean
   net R over all years BEFORE Y (at least 30 trades), and take that slice's trades in Y. The picks never see Y.
   PASS = mean net R of all picked trades > 0 AND t >= 2.
   If B fails, "pick the slice that looked best" does not work as a method, whatever the 09:30 slice did.

Both run once:  python hodlod\\stage3b.py   -> hodlod\\RESULTS_STAGE3B.md (refuses if it exists)"""
import os, sys, argparse, numpy as np
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_)
import hodlod as S1
import stage2 as S2
import stage3_forward as F3

ES_COST = 0.5
SLICES = {"09:30 open only": lambda t: t["fam"] == "OP0930", "ON high / low only": lambda t: t["fam"] != "OP0930",
          "long only": lambda t: t["side"] == 1, "short only": lambda t: t["side"] == -1,
          "sweep 09:35-10:00": lambda t: t["j"] < 960, "sweep 10:00-10:30": lambda t: 960 <= t["j"] < 990,
          "sweep 10:30-11:00": lambda t: t["j"] >= 990}
OUT = []


def say(x=""):
    print(x, flush=True); OUT.append(x)


def tstat(x):
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std() > 0 else 0.0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=os.path.join(H_, "RESULTS_STAGE3B.md")); a = ap.parse_args()
    if os.path.abspath(a.out) == os.path.join(H_, "RESULTS_STAGE3B.md") and os.path.exists(a.out):
        sys.exit("RESULTS_STAGE3B.md already exists: this test runs once. Not running.")
    say("# HOD / LOD stage 3b — another market and a walk-forward of the choice (run once)")
    say()
    # ---------------- A: ES
    print("loading ES ...", flush=True)
    E = S1.load("ES")
    xs, ps = [], []
    for s in range(2, len(E["C"])):
        if not (E["valid"][s] and np.isfinite(E["atr"][s]) and E["per"][s] >= 0): continue
        t, _ = F3.day_trade_0930(E, s)
        if t is None: continue
        g = S2.resolve(E, s, t, t["side"], 3, False); xs.append(g - ES_COST / t["dist"]); ps.append(int(E["per"][s]))
    xs, ps = np.array(xs), np.array(ps)
    say("## A. The 09:30-open rule on ES (a market the choice never saw)")
    say("| period | trades | win % | avg R net | t |"); say("|---|---|---|---|---|")
    pos = 0
    for p in range(4):
        x = xs[ps == p]
        if len(x): say(f"| {S1.PN[p]} | {len(x)} | {100 * (x > 0).mean():.1f} | {x.mean():+.3f} | {tstat(x):+.2f} |"); pos += x.mean() > 0
        else: say(f"| {S1.PN[p]} | 0 | - | - | - |")
    tA = tstat(xs) if len(xs) else 0.0; mA = float(xs.mean()) if len(xs) else 0.0
    say(f"| all | {len(xs)} | {100 * (xs > 0).mean():.1f} | {mA:+.3f} | {tA:+.2f} |" if len(xs) else "| all | 0 | - | - | - |")
    passA = len(xs) > 0 and mA > 0 and tA >= 2 and pos >= 3
    say(f"\n**A: {'PASS' if passA else 'FAIL'}** (mean {mA:+.3f}R, t {tA:+.2f}, positive in {pos}/4 periods; needs > 0, t >= 2, >= 3/4)")
    say()
    # ---------------- B: walk-forward of the slice choice on NQ
    print("loading NQ ...", flush=True)
    D = S1.load("NQ")
    tr = S2.run(D, 0.0)
    yr = np.array([D["d"][t["s"]].year for t in tr]); net = S2.net(tr)
    picked, rows = [], []
    for Y in range(2014, int(yr.max()) + 1):
        best, bv = None, -np.inf
        for nm, fn in SLICES.items():
            m = np.array([fn(t) for t in tr]) & (yr < Y)
            if m.sum() >= 30 and net[m].mean() > bv: best, bv = nm, float(net[m].mean())
        if best is None: continue
        m = np.array([SLICES[best](t) for t in tr]) & (yr == Y)
        picked.append(net[m]); rows.append((Y, best, bv, int(m.sum()), float(net[m].mean()) if m.any() else np.nan))
    say("## B. Walk-forward of the choice (NQ): each year, the slice that looked best on the years before it")
    say("| year | slice chosen (from earlier years only) | its mean before | trades that year | mean that year |"); say("|---|---|---|---|---|")
    for Y, nm, bv, n, mv in rows: say(f"| {Y} | {nm} | {bv:+.3f} | {n} | {mv:+.3f} |")
    xb = np.concatenate(picked) if picked else np.zeros(0)
    tB = tstat(xb); mB = float(xb.mean()) if len(xb) else 0.0
    passB = len(xb) > 0 and mB > 0 and tB >= 2
    say(f"\n**B: {'PASS' if passB else 'FAIL'}** ({len(xb)} trades, mean {mB:+.3f}R, t {tB:+.2f}; needs > 0 and t >= 2). "
        f"The 09:30 slice was chosen in {sum(1 for r in rows if r[1] == '09:30 open only')} of {len(rows)} years.")
    say()
    say("## סיכום")
    say(f"- ES (שוק שלא נבדק): {'עבר' if passA else 'נכשל'}. ממוצע {mA:+.3f}R לעסקה, t {tA:+.2f}, חיובי ב-{pos}/4 תקופות.")
    say(f"- walk-forward של הבחירה ב-NQ: {'עבר' if passB else 'נכשל'}. ממוצע {mB:+.3f}R, t {tB:+.2f}.")
    say("- " + ("שניהם עברו: יש סיבה אמיתית להמשיך את הבדיקה קדימה ברצינות." if passA and passB else
                "לפחות אחד נכשל: הגרסה של 09:30 כנראה מזל של בחירה. הבדיקה קדימה ממשיכה רק כדי לסגור את השאלה."))
    with open(a.out, "w", encoding="utf-8") as fh: fh.write("\n".join(OUT) + "\n")
    print(f"\nwritten {a.out}", flush=True)


if __name__ == "__main__":
    main()
