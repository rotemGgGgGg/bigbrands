"""Independent second implementation of the account rules (pandas records, plain loops), compared with sim.mjs on random cases
from the selection bars, plus a theory check: a fair coin cannot pass more often than the exp(-target / loss) bound of a trailing floor."""
import json, os, random, subprocess, math, numpy as np, datetime as dt
H = os.path.dirname(os.path.abspath(__file__)); T = os.environ["BT_TMP"]; M = json.load(open(f"{T}/pay_bars.json")); X = np.fromfile(f"{T}/pay_bars.bin", np.float32).reshape(-1, 9).astype(float)
P = json.load(open(f"{H}/rules_mffu.json"))["profiles"]; V = lambda p, k: P[p][k]["value"]; days = [dt.date.fromisoformat(d) for d in M["days"]]; random.seed(5); cases = []
for _ in range(400):
    s = random.choice([q for q in M["sets"] if q["kind"] == "bot"] if random.random() < .6 else M["sets"]); cases.append(dict(set=f"{s['kind']}|{s['seed']}|{s['tp']}|{s['sl']}|{s['tx']}", a=s["a"], b=s["b"], sl=s["sl"], prof=random.choice(list(P)), ec=[random.randrange(k) for k in (6, 3, 3, 2)], fc=[random.randrange(k) for k in (6, 3, 3, 3, 3)], d=random.randrange(len(days))))
json.dump(cases, open(f"{T}/cases.json", "w"))
js = "import{loadRules,loadData,evalLife,fundLife}from'./sim.mjs';import fs from'fs';const W=loadData('bars'),R=loadRules(),o=[0,0,0,0,0];const C=JSON.parse(fs.readFileSync(process.env.BT_TMP+'/cases.json'));console.log(JSON.stringify(C.map(c=>{const S=W.sets.get(c.set);evalLife(W,S,R[c.prof],c.ec,c.d,o);const e=o.slice(0,2);fundLife(W,S,R[c.prof],c.fc,c.d,o);return[e,o.slice(0,5)]})))"
J = json.loads(subprocess.run(["node", "--input-type=module", "-e", js], cwd=H, capture_output=True, text=True, check=True).stdout)
FR = (.1, .2, .35, .5, .75, 1); MT = (99, 2, 1)
def play(c, funded):
    p = c["prof"]; ml = V(p, "fund_max_loss" if funded else "eval_max_loss"); typ = V(p, "fund_loss_type" if funded else "eval_loss_type"); lock = V(p, "fund_lock" if funded else "eval_lock"); capn = V(p, "fund_max_micros" if funded else "eval_max_micros"); cf = c["fc"] if funded else c["ec"]
    risk = 2 * (c["sl"] + .67); size = min(capn, max(1, int(FR[cf[0]] * ml * .98 / risk))); stop = [None, 1e-9, V(p, "payout_min") if funded else V(p, "eval_target") / 2][cf[1]]
    eq, top, floor, best, traded, paid, k, first, start = 0., 0., -ml, 0., 0, 0., 0, -1, None
    def lift(v):
        nonlocal top, floor; top = max(top, v); f = top - ml; f = f if lock is None else min(f, lock); floor = max(floor, f)
    rows = X[c["a"]:c["b"]]
    for d in range(c["d"], len(days)):
        pnl, cnt, busy = 0., 0, -1
        for _, m0, m1, pt, mf, ma, bl, win, _b in rows[rows[:, 0] == d]:
            if (funded and bl) or m0 < busy: continue
            if cnt >= MT[cf[2]] or (stop is not None and pnl >= stop): break
            if not funded and eq >= V(p, "eval_target") and traded + (cnt > 0) >= V(p, "eval_min_days") and max(best, pnl) <= V(p, "eval_consistency") * eq: break
            n = size; fit = cf[4] == 1 if funded else cf[3] == 1
            if fit: n = max(1, min(n, int((eq - floor) * .98 // risk)))
            if funded and cf[4] == 2 and k: n = max(1, n // 2)
            if typ == "intraday" and not win: lift(eq + 2 * n * mf)
            if eq - 2 * n * (ma + .67) <= floor: return [d, 0] if not funded else [d, paid, k, first, 0]
            if typ == "intraday" and win: lift(eq + 2 * n * mf)
            eq += 2 * n * (pt - .67); pnl += 2 * n * (pt - .67); cnt += 1; busy = m1
            if typ == "intraday": lift(eq)
            if eq <= floor: return [d, 0] if not funded else [d, paid, k, first, 0]
        if cnt: traded += 1; start = start or days[d]
        best = max(best, pnl)
        if typ == "eod": lift(eq)
        if not funded:
            if eq >= V(p, "eval_target") and traded >= V(p, "eval_min_days") and best <= V(p, "eval_consistency") * eq: return [d, 1]
            continue
        extra = ml / 2 if cf[3] == 2 else 0; need = max(V(p, "payout_min"), ml / 2) if cf[3] == 1 else V(p, "payout_min"); amt = min(V(p, "payout_cap") or 1e18, eq - V(p, "buffer") - extra)
        if start and (days[d] - start).days >= V(p, "payout_every_days") and amt >= need:
            eq -= amt; paid += amt * V(p, "split"); k += 1; start = days[d]; first = d if first < 0 else first
            if lock is None: lock = 100; floor = 100
            if k >= (V(p, "max_payouts") or 1e9): return [d, paid, k, first, 1]
        if "rapid" in p and pnl >= 10000: return [d, paid, k, first, 1]
    return [len(days) - 1, -1] if not funded else [len(days) - 1, paid, k, first, -1]
bad = 0; st = []
for c, (e, f) in zip(cases, J):
    a, b = play(c, False), play(c, True); ok = a == e and all(abs(x - y) < .5 for x, y in zip(b, f)); bad += not ok; st.append((e[1], f[4], f[2] > 0))
    if not ok and bad < 6: print(c, a, e, b, f)
print("cases", len(cases), "mismatches", bad, "| evaluations passed / broke / open", [sum(x[0] == k for x in st) for k in (1, 0, -1)], "| funded broke / finished / open", [sum(x[1] == k for x in st) for k in (0, 1, -1)], "| paid", sum(x[2] for x in st))
print("theory: a trailing floor lets a fair coin reach +$3,000 on $2,000 at most about", round(math.exp(-1.5), 3))
