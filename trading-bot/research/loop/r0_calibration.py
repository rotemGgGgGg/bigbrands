"""Round 0 - calibration of battery.py: RDM must come out CANDIDATE, candle30 must come out DEAD.
    python loop\r0_calibration.py   -> loop\r0_calibration_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__))
for p in ("dfr", "lab", "prop"): sys.path.insert(0, os.path.join(H, "..", p))
sys.path.insert(0, H)
import battery as B
import algo_build as AB
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = [s for s in dfr_zones.load()]
    return _S[sym]


def rdm(data="main", cost_mult=1.0, late=0, control=False, stop=0.01):
    sym = "NQ" if data == "main" else "ES"; S = load(sym); cost = COSTS[sym] * cost_mult; ent = 944 + late; out = []
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]
        if s["d"].year < 2012 or (s["d"] - y["d"]).days > 4: continue
        ys = np.sign(float(y["c"][1319]) - float(y["o"][930])); ts = np.sign(float(s["c"][944]) - float(s["o"][900]))
        if ys == 0 or ts == 0 or ((ts == ys) != control): continue
        d = int(ts); e = float(s["c"][ent]); st = e * (1 - d * stop)
        lo, hi = s["l"][ent + 1:AB.EOD + 1], s["h"][ent + 1:AB.EOD + 1]
        hit = np.flatnonzero(lo <= st) if d > 0 else np.flatnonzero(hi >= st)
        x = st - d * AB.TICK if len(hit) else float(s["c"][AB.EOD + late])
        out.append((s["d"], d * (x - e) / e, cost / e))
    return out


J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440


def candle30(data="main", cost_mult=1.0, late=0, control=False, tf=3):
    sym = "NQ" if data == "main" else "ES"; S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    rng = np.random.default_rng(7) if control else None; a, b = 0, J(15, 55)
    if sym == "ES": nq = {s["d"]: float(s["o"][0]) for s in load("NQ")}
    for s in S:
        if s["d"].year < 2012: continue
        o, h, l, c = s["o"], s["h"], s["l"], s["c"]
        k = 1.0 if sym == "NQ" else (float(o[0]) / nq[s["d"]] if s["d"] in nq else None)
        if k is None: continue
        trig, tgt = 30.0 * k, 10.0 * k; m = a
        while m < b - 1:
            c0 = a + (m - a) // tf * tf; op = o[c0]; up, dn = h[m] - op >= trig, op - l[m] >= trig
            if not (up or dn) or (up and dn): m += 1; continue
            side = (1 if up else -1) if rng is None else (1 if rng.random() < 0.5 else -1)
            e = float(o[m + 1]) if late else float(op + (1 if up else -1) * trig); tp = e + side * tgt; res = None; j = m + 1
            while res is None and j < b:
                if (h[j] >= tp) if side == 1 else (l[j] <= tp): res = tgt
                j += 1
            if res is None: res = (float(c[b - 1]) - e) * side; j = b
            out.append((s["d"], res / e, cost / e))
            m = a + -(-(max(j, c0 + tf) - a) // tf) * tf
    return out


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    ref = AB.build(S)["all"]; mine = rdm(); say(f"RDM reproduces lab/algo_build.py: trades {len(mine)} vs {ref['trades']} | t {B._t(np.array([g - c for _, g, c in mine])):+.2f} vs {ref['t']:+.2f} (algo_build t is on $)")
    v1 = B.run("RDM (NQ, sister ES)", rdm, sister=True, say=say); say()
    v2 = B.run("candle30 (NQ ETH 3m, no stop, sister ES)", candle30, sister=True, say=say); say()
    ok = v1 == "CANDIDATE" and v2 == "DEAD"
    say(f"CALIBRATION: RDM -> {v1} (expected CANDIDATE) | candle30 -> {v2} (expected DEAD)  =>  {'OK' if ok else 'BATTERY NEEDS A LOOK'}")
    open(os.path.join(H, "r0_calibration_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
