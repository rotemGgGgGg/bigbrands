"""Known-answer tests for avp_time.py (run: python dfr/test_avp_time.py)."""
import numpy as np, pandas as pd
import avp_time as A

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def sess(path, C=10000.0, M=10000.0, Sx=100.0, date="2024-10-21"):
    """1-minute session from {minute: price}; flat between the given points (h = l = c = price)."""
    p = np.empty(1380); last = 10500.0
    for m in range(1380):
        last = path.get(m, last); p[m] = last
    return dict(d=pd.Timestamp(date), o=p.copy(), h=p.copy(), l=p.copy(), c=p.copy(), C=C, M=M, Sx=Sx)

print("avp_time tests")
# zones with C=M=10000, Sx=100: blue 9985-10015, L1 +-(100+-10), L2 +-(200+-10), L3 +-(300+-10)
s = sess({})
Z = A.zones(s)
check("zone names merged", [n for n, _, _ in Z], ["blue", "L1", "L1", "L2", "L2", "L3", "L3"])
check("blue low", float(Z[0][1]), 9985.0)
check("+L1 low", float(Z[1][1]), 10090.0)
check("shift moves zones", float(A.zones(s, 500.0)[0][1]), 10485.0)

# 1. price 10500 -> drops into +L3 (10290-10310) at minute 930 from above, then back up to 10400 at 960
s = sess({930: 10300.0, 940: 10350.0, 960: 10400.0})
T = A.touches(s, A.zones(s))
check("1 one touch", len(T), 1)
check("1 touch = (L3, 930, from above, first)", T[0], ("L3", 930, 1, 0))
V = A.values(s, T)
check("1 slot of 09:30 = 31", V[0][1], 31)
check("1 15 min later 10350: raw bounce +50", float(V[0][4]), 50.0)
check("1 30 min later 10400: +100", float(V[1][4]), 100.0)
check("1 zone index L3 = 3", V[0][0], 3)

# 2. from below into blue, then through: 9900 -> 10000 at 100 -> 10100 at 115
s = sess({0: 9900.0, 100: 10000.0, 115: 10100.0})
T = A.touches(s, A.zones(s))
check("2 first touch blue from below", T[0], ("blue", 100, -1, 0))
check("2 then -L1 is never touched (start inside? no: 9900 is inside -L1 at minute 0)", sum(1 for t in T if t[0] == "L1" and t[1] < 100), 0)
check("2 went through: -100 after 15m", float(A.values(s, T[:1])[0][4]), -100.0)

# 3. repeat touch: in blue, out, back in
s = sess({0: 10050.0, 10: 10000.0, 20: 10050.0, 30: 10000.0})
T = [t for t in A.touches(s, A.zones(s)) if t[0] == "blue"]
check("3 two touches of blue", [(t[1], t[3]) for t in T], [(10, 0), (30, 1)])

# 4. horizon past the session end is clamped to the last minute
s = sess({1370: 10300.0, 1379: 10320.0})
T = A.touches(s, A.zones(s)); v = A.values(s, T)
check("4 120m after 1370 -> close of 1379: from above, +20", float(v[3][4]), 20.0)

# 5. cells: t on daily sums, n per touch, survivors join
rows = []
rng = np.random.default_rng(0)
for k, d in enumerate(pd.bdate_range("2012-01-02", periods=3000)):
    rows.append((d, d.year, 0, 31, 0, 0, 5.0 + rng.normal()))              # a strong, real cell
    rows.append((d, d.year, 1, 10, 0, 0, rng.normal()))                    # pure noise
D = pd.DataFrame(rows, columns=["day", "year", "z", "slot", "rep", "h", "v"])
C = A.cells(D, 2012, 2019)
check("5 strong cell t > 30", bool(C.loc[(0, 31, 0, 0)].t > 30), True)
J = A.survivors(D)
check("5 strong cell survives and is kept", bool(J.loc[(0, 31, 0, 0)].keep), True)
check("5 hm(31) = 09:30, hm(0) = 18:00", (A.hm(31), A.hm(0)), ("09:30", "18:00"))

# 6. cost is charged AFTER the direction: a cell that always goes through by exactly 0.5 pt is a FOLLOW worth -0.5 after cost
rows = [(d, d.year, 2, 5, 1, 1, -0.5 + 0.01 * np.sin(k)) for k, d in enumerate(pd.bdate_range("2012-01-02", periods=3000))]
J = A.survivors(pd.DataFrame(rows, columns=["day", "year", "z", "slot", "rep", "h", "v"]))
r = J.loc[(2, 5, 1, 1)]
check("6 follow cell: pts after cost = 0.5 - 1 = -0.5", round(float(r.oos_pts), 2), -0.5)
check("6 not kept (cost eats it)", bool(r.keep), False)
check("6 raw values carry no cost", float(A.values(sess({930: 10300.0, 945: 10350.0}), [("L3", 930, 1, 0)])[0][4]), 50.0)

print(f"\n{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)
