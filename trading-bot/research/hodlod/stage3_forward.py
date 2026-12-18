"""HOD / LOD stage 3 - paper forward test of ONE rule (spec: PROMPT_STAGE3.md, registration: PREREG_STAGE3.md).
The rule is stage 2's, with one change: the only level is the 09:30 open (ON high / low removed). Nothing else changes:
stage 1's sweep, data handling and ATR; stage 2's reclaim, entry, stop (0.10-0.35 ATR), 3R target, 15:55 exit, one trade a
day, 0.87 pts cost, stop first in a shared minute.

It NEVER evaluates a day before 21 Dec 2026 (history is loaded only for the ATR of the previous 14 days).
Every run rebuilds FORWARD_LOG.csv from 21.12 onward (deterministic) and prints the status against the stop / decision lines.
Refuses to run if this file, stage2.py or hodlod.py differ from the hashes in PREREG_STAGE3.md.

Daily, after 16:00 New York:
    python hodlod\\stage3_fetch.py --yes      (new NQ bars -> $EDGE_DATA/databento/NQ_forward.npz)
    python hodlod\\stage3_forward.py          (-> hodlod\\FORWARD_LOG.csv + status)"""
import os, sys, csv, hashlib, tempfile, numpy as np, pandas as pd
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_)
import hodlod as S1
import stage2 as S2

START = pd.Timestamp("2026-12-21")
COST = 0.87
EARLY_N, EARLY_AVG = 40, -0.25            # checked once, at the 40th trade
DECIDE_N, LIVE_AVG, LIVE_T = 100, 0.15, 1.65
LOG = os.path.join(H_, "FORWARD_LOG.csv")


def fhash(p):
    return hashlib.sha256(open(p, "rb").read().replace(b"\r", b"")).hexdigest()


def check_hashes():
    pre = open(os.path.join(H_, "PREREG_STAGE3.md"), encoding="utf-8").read()
    for f in ("stage3_forward.py", "stage2.py", "hodlod.py"):
        h = fhash(os.path.join(H_, f))
        if h not in pre: sys.exit(f"{f} differs from the code registered in PREREG_STAGE3.md ({h[:16]}...). Not running.")


def load_nq():
    """NQ.npz (history) + NQ_forward.npz (stage3_fetch.py), the forward copy wins on shared minutes -> stage 1's load()"""
    base = os.path.join(S1.DATA, "databento")
    z = dict(np.load(os.path.join(base, "NQ.npz")))
    fw = os.path.join(base, "NQ_forward.npz")
    if os.path.exists(fw):
        f = dict(np.load(fw)); k = ("t", "o", "h", "l", "c", "v")
        a = np.r_[np.c_[tuple(z[x] for x in k)], np.c_[tuple(f[x] for x in k)]]
        t = a[:, 0].astype(np.int64); _, keep = np.unique(t[::-1], return_index=True); a = a[::-1][keep]
        z = {x: (a[:, i].astype(np.int64) if x == "t" else a[:, i]) for i, x in enumerate(k)}
    tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "databento"))
    np.savez(os.path.join(tmp, "databento", "NQ.npz"), **z)
    return S1.load("NQ", root=os.path.join(tmp, ""))


def day_trade_0930(D, s):
    """stage2.day_trade with ONE change: the 09:30 open is the only level. Returns (trade or None, reason)."""
    H, L, O, C = D["H"], D["L"], D["O"], D["C"]; atr = D["atr"][s]
    Hs, Ls, Cs = H[s], L[s], C[s]
    CPs = np.r_[C[s - 1, -1], Cs[:-1]]
    f, sd, v, a0, a1 = ("OP0930", "O", O[s, 930], 931, S1.N)
    j, d = S1.first_cross(Hs, Ls, CPs, sd, v, a0, a1)
    if not (S2.SW0 <= j < S2.SW1): return None, "first sweep not in 09:35-11:00"
    B = j // 5; rb = None
    for bb in range(B, B + 3):
        cl = Cs[5 * bb + 4]
        if np.isnan(cl): break
        if (d == 1 and cl < v) or (d == -1 and cl > v): rb = bb; break
    if rb is None: return None, "no reclaim"
    em = 5 * rb + 4; e = Cs[em]; side = -d
    if side == 1: stop = np.min(Ls[j:em + 1]) - 2 * S1.TICK; dist = e - stop
    else: stop = np.max(Hs[j:em + 1]) + 2 * S1.TICK; dist = stop - e
    if dist < S2.STOP_MIN * atr: dist = S2.STOP_MIN * atr; stop = e - side * dist
    if dist > S2.STOP_MAX * atr: return None, "stop > 0.35 ATR (skipped)"
    return dict(fam=f, side=side, j=int(j), em=int(em), e=float(e), stop=float(stop), dist=float(dist), level=float(v)), "trade"


def hhmm(m):
    return f"{(m + 1080) // 60 % 24:02d}:{(m + 1080) % 60:02d}"


def main():
    check_hashes()
    D = load_nq()
    days = [s for s in range(2, len(D["C"])) if D["d"][s] >= START and D["valid"][s] and np.isfinite(D["atr"][s])]
    rows, x = [], []
    for s in days:
        assert D["d"][s] >= START                                    # never a day before the start
        t, why = day_trade_0930(D, s)
        r = dict(date=D["d"][s].date().isoformat(), event="no", side="", sweep="", entry_time="", entry="", stop="", stop_pts="",
                 R_net="", result="", note=why, atr=f"{D['atr'][s]:.2f}", level_0930=f"{D['O'][s, 930]:.2f}")
        if t is not None:
            g = S2.resolve(D, s, t, t["side"], 3, False); net = g - COST / t["dist"]; x.append(net)
            r.update(event="yes", side="long" if t["side"] == 1 else "short", sweep=hhmm(t["j"]), entry_time=hhmm(t["em"] + 1),
                     entry=f"{t['e']:.2f}", stop=f"{t['stop']:.2f}", stop_pts=f"{t['dist']:.2f}", R_net=f"{net:+.3f}",
                     result="target 3R" if g == 3.0 else ("stop" if g == -1.0 else "flat 15:55"))
        rows.append(r)
    with open(LOG, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["date"]); w.writeheader(); w.writerows(rows)
    last = D["d"][-1].date()
    print(f"\nFORWARD from {START.date()} | data through {last} | {len(days)} full trading days | {len(x)} trades -> {LOG}")
    x = np.array(x[:DECIDE_N])                                       # no extensions: the first 100 trades decide
    n = len(x); avg = float(x.mean()) if n else 0.0
    tt = float(avg / (x.std(ddof=1) / np.sqrt(n))) if n > 1 and x.std() > 0 else 0.0
    status = "running"
    if n >= EARLY_N and float(x[:EARLY_N].mean()) < EARLY_AVG: status = f"DEAD (early stop: mean of the first 40 = {x[:EARLY_N].mean():+.3f} < {EARLY_AVG})"
    elif n >= DECIDE_N: status = "ALIVE" if (avg > LIVE_AVG and tt >= LIVE_T) else "DEAD"
    print("סיכום:")
    print(f"- עסקאות: {n} מתוך {DECIDE_N}. ממוצע R נטו: {avg:+.3f}, t {tt:+.2f}.")
    if n < EARLY_N: print(f"- עצירה מוקדמת: נבדקת פעם אחת בעסקה ה-{EARLY_N} (מת אם הממוצע < {EARLY_AVG}). עוד {EARLY_N - n} עסקאות.")
    else: print(f"- עצירה מוקדמת (עסקה {EARLY_N}): ממוצע {x[:EARLY_N].mean():+.3f} מול קו {EARLY_AVG}.")
    print(f"- הכרעה בעסקה {DECIDE_N}: חי אם ממוצע > +{LIVE_AVG} וגם t ≥ {LIVE_T}. עוד {max(DECIDE_N - n, 0)} עסקאות.")
    print(f"- מצב: {status}. בלי כסף אמיתי עד 'ALIVE'.")


if __name__ == "__main__":
    main()
