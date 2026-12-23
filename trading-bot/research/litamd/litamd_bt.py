"""LIT AMD indicator -> strategy backtest (23 Dec 2026).
Faithful port of the Pine script's SIGNAL logic (chart-TF OB/FVG, pivots, bias from protected levels, AMD state machine,
IDM, R-BOS, POI retest, OB chain, SMT OB). Drawing-only parts (HTF boxes, A box, targets, weekly PO3, SMT divergence)
do not change signals and are left out. Strategy = the Pine add-on: enter next bar open after a signal (09:30-15:30 NY),
stop beyond the POI (else the signal bar's extreme) + pad, target rr x risk, flat 15:55. Costs: $2.5/side + 1 tick/side.
Run: python3 litamd_bt.py [tf_minutes ...]"""
import sys, csv, math
from datetime import datetime

HERE = "/home/user/bigbrands/trading-bot/research/botnq/"
def load():
    rows = {}
    for f in ("nov_full_1m.csv", "recent_all_1m.csv"):
        for r in csv.DictReader(open(HERE + f)):
            t = datetime.strptime(r["date"] + " " + r["ny"], "%Y-%m-%d %H:%M")
            rows[t] = (float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]))
    ks = sorted(rows); return ks, [rows[k] for k in ks]

def resample(ts, bars, m):
    if m == 1: return ts, bars
    T, B = [], []
    for t, b in zip(ts, bars):
        k = t.replace(minute=(t.minute // m) * m)
        if T and T[-1] == k: o, h, l, c = B[-1]; B[-1] = (o, max(h, b[1]), min(l, b[2]), b[3])
        else: T.append(k); B.append(b)
    return T, B

def run(ts, bars, P):
    O = [b[0] for b in bars]; H = [b[1] for b in bars]; L = [b[2] for b in bars]; C = [b[3] for b in bars]; n = len(bars)
    piv, ext, accLen, maxStop, maxChain, maxZ = P["piv"], 20, 10, 20.0, 3, 10
    # ATR(14) RMA
    atr = [0.0] * n; a = None
    for i in range(n):
        tr = H[i] - L[i] if i == 0 else max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1]))
        a = tr if a is None else (a * 13 + tr) / 14 if i >= 14 else (a * i + tr) / (i + 1); atr[i] = a
    def pivlow(i):
        j = i - piv
        if j - piv < 0: return None
        v = L[j]
        if all(L[k] > v for k in range(j - piv, j)) and all(L[k] >= v for k in range(j + 1, i + 1)): return v
    def pivhigh(i):
        j = i - piv
        if j - piv < 0: return None
        v = H[j]
        if all(H[k] < v for k in range(j - piv, j)) and all(H[k] <= v for k in range(j + 1, i + 1)): return v
    uz, dz = [], []; swL = swH = None
    lastSH = lastSL = None; bosDir = 0; loLv = []; hiLv = []
    protLo = protHi = None; protLoMade = protHiMade = None
    amd = 0; cycDir = 0; searchStart = None; idmBar = None; mExt = mOpp = None; cycPoi = False; rbosBar = None
    poiTop = poiBot = poiEntry = None; poiDir = 0; poiBar = None; poiRet = False
    chainN = 0; linkTop = linkBot = None; linkBar = None; linkTap = True
    smtTop = smtBot = None; smtBar = None; smtSig = 0
    sigs = []
    for i in range(2, n):
        # ---- f_ob (chart TF)
        bu = buS = be = beS = False
        if C[i - 1] < O[i - 1] and C[i] > O[i] and C[i] > O[i - 1]:
            if any(zb < i - 1 and L[i - 1] <= zt and H[i - 1] >= zbt for zt, zbt, zb in uz): bu = True
            if not bu and P["sweep"] and swL is not None and L[i - 1] < swL: bu = buS = True
        if C[i - 1] > O[i - 1] and C[i] < O[i] and C[i] < O[i - 1]:
            if any(zb < i - 1 and H[i - 1] >= zbt and L[i - 1] <= zt for zt, zbt, zb in dz): be = True
            if not be and P["sweep"] and swH is not None and H[i - 1] > swH: be = beS = True
        if swL is not None and L[i - 1] < swL: swL = None
        if swH is not None and H[i - 1] > swH: swH = None
        if bu: uz.append((H[i - 1], L[i - 1], i))
        if be: dz.append((H[i - 1], L[i - 1], i))
        if L[i] > H[i - 2]: uz.append((L[i], H[i - 2], i))
        if H[i] < L[i - 2]: dz.append((L[i - 2], H[i], i))
        uz = [z for z in uz if not C[i] < z[1]][-maxZ:]; dz = [z for z in dz if not C[i] > z[0]][-maxZ:]
        pl = pivlow(i); ph = pivhigh(i); plIn = phIn = False
        inz = lambda p: any(zbt <= p <= zt for zt, zbt, _ in uz) or any(zbt <= p <= zt for zt, zbt, _ in dz)
        if pl is not None: swL = pl; plIn = inz(pl)
        if ph is not None: swH = ph; phIn = inz(ph)
        cXh, cXl, xBar = H[i - 1], L[i - 1], i - 1
        leftLo = min(L[max(0, i - piv - ext):i - piv]) if i - piv > 0 else None
        leftHi = max(H[max(0, i - piv - ext):i - piv]) if i - piv > 0 else None
        # ---- protected levels / bias
        if protLo is not None and C[i] < protLo: protLo = None
        if protHi is not None and C[i] > protHi: protHi = None
        bias = bosDir
        if protLo is not None and protHi is not None: bias = 1 if protLoMade > protHiMade else -1
        elif protLo is not None: bias = 1
        elif protHi is not None: bias = -1
        # ---- AMD cycle start (18:00 NY) / restart after D
        t, tp = ts[i], ts[i - 1]
        newSearch = False; newStart = None
        cross = (t.hour * 60 + t.minute >= 1080) and ((tp.hour * 60 + tp.minute) < 1080 or tp.date() != t.date())
        if amd == 0 and cross: newSearch, newStart = True, i
        if amd == 3 and ((ph is not None) if cycDir == 1 else (pl is not None)) and i - piv >= rbosBar: newSearch, newStart = True, i - piv + 1
        if newSearch: amd, cycDir, cycPoi, searchStart = 1, 0, False, newStart
        # ---- inducement
        idmU = idmD = False; keep = []
        for lv, b, e in loLv:
            if L[i] < lv:
                if C[i] > lv and bias == 1 and not idmU: idmU = True
            else: keep.append((lv, b, e))
        loLv = keep; keep = []
        for lv, b, e in hiLv:
            if H[i] > lv:
                if C[i] < lv and bias == -1 and not idmD: idmD = True
            else: keep.append((lv, b, e))
        hiLv = keep
        if (idmU or idmD) and amd == 1:
            amd, cycDir, idmBar = 2, (1 if idmU else -1), i; mExt = L[i] if idmU else H[i]; mOpp = H[i] if idmU else L[i]
        # ---- OB categories
        catU = catD = 0
        if bu:
            if bias == -1: catU = 2
            elif amd == 2 and cycDir == 1 and not cycPoi and xBar >= idmBar - 1: catU = 3
            elif amd == 3 and cycPoi and poiDir == 1 and poiTop is not None and chainN < maxChain and xBar > poiBar and (chainN == 0 or (cXl <= linkTop and cXh >= linkBot)): catU = 4
            else: catU = 1
        if be:
            if bias == 1: catD = 2
            elif amd == 2 and cycDir == -1 and not cycPoi and xBar >= idmBar - 1: catD = 3
            elif amd == 3 and cycPoi and poiDir == -1 and poiTop is not None and chainN < maxChain and xBar > poiBar and (chainN == 0 or (cXl <= linkTop and cXh >= linkBot)): catD = 4
            else: catD = 1
        newPoi = 1 if catU == 3 else -1 if catD == 3 else 0
        if newPoi:
            poiTop, poiBot, poiDir, poiBar, poiRet, cycPoi, chainN, linkTap = cXh, cXl, newPoi, xBar, False, True, 0, True
            sz = cXh - cXl; poiEntry = (cXh + cXl) / 2 if sz > maxStop else (cXh if newPoi == 1 else cXl)
        if catU == 4 or catD == 4: chainN += 1; linkTop, linkBot, linkBar, linkTap = cXh, cXl, i, False
        if (catD == 2 and bias == 1) or (catU == 2 and bias == -1): smtTop, smtBot, smtBar, smtSig = cXh, cXl, i, (-1 if catD == 2 else 1)
        # ---- BOS
        rbos = 0
        if lastSH is not None and C[i] > lastSH:
            if amd == 2 and cycDir == 1 and i > idmBar: rbos = 1
            lastSH = None; bosDir = 1
        if lastSL is not None and C[i] < lastSL:
            if amd == 2 and cycDir == -1 and i > idmBar: rbos = -1
            lastSL = None; bosDir = -1
        if rbos:
            amd, rbosBar = 3, i
            if rbos == 1: protLo, protLoMade = mExt, i
            else: protHi, protHiMade = mExt, i
        if amd == 2 and i > idmBar:
            if (L[i] < mExt) if cycDir == 1 else (H[i] > mExt): mExt = L[i] if cycDir == 1 else H[i]
            mOpp = max(mOpp, H[i]) if cycDir == 1 else min(mOpp, L[i])
        # ---- signals
        sP = sC = sS = 0
        if not linkTap and poiTop is not None and amd == 3 and chainN > 0 and i > linkBar and ((L[i] <= linkTop) if poiDir == 1 else (H[i] >= linkBot)): linkTap = True; sC = poiDir
        if smtSig and i > smtBar:
            if (C[i] > smtTop) if smtSig == -1 else (C[i] < smtBot): smtSig = 0
            elif (H[i] >= smtBot) if smtSig == -1 else (L[i] <= smtTop):
                if poiTop is not None and poiDir == -smtSig and not poiRet: sS = smtSig
                smtSig = 0
        if poiTop is not None:
            if (C[i] < poiBot) if poiDir == 1 else (C[i] > poiTop): poiTop = poiBot = None; chainN = maxChain
            elif not poiRet and amd == 3 and cycPoi and i > rbosBar and ((L[i] <= poiEntry) if poiDir == 1 else (H[i] >= poiEntry)): poiRet = True; sP = poiDir
        # ---- pivots
        if pl is not None:
            lastSL = pl; isExt = leftLo is not None and pl < leftLo
            if isExt or plIn: loLv.append((pl, i - piv, isExt)); loLv = loLv[-20:]
        if ph is not None:
            lastSH = ph; isExt = leftHi is not None and ph > leftHi
            if isExt or phIn: hiLv.append((ph, i - piv, isExt)); hiLv = hiLv[-20:]
        d = 1 if (sP == 1 or sC == 1 or sS == 1) else -1 if (sP == -1 or sC == -1 or sS == -1) else 0
        if d: sigs.append((i, d, "poi" if sP else "chain" if sC else "smt", poiBot if (d == 1 and poiDir == 1) else poiTop if (d == -1 and poiDir == -1) else None))
    return O, H, L, C, sigs

def backtest(ts, O, H, L, C, sigs, rr=2.0, pad=1.0, kinds=("poi", "chain", "smt")):
    PV, cost = 20.0, 2 * 2.5 + 2 * 0.25 * 20   # $ per NQ round trip: commission + 1 tick slippage each side
    mins = lambda t: t.hour * 60 + t.minute
    S = {i: (d, k, z) for i, d, k, z in sigs if k in kinds}; trades = []; i = 0; n = len(C)
    while i < n - 1:
        if i in S and 570 <= mins(ts[i]) < 930:
            d, k, z = S[i]; st = ((z if z is not None else L[i]) - pad) if d == 1 else ((z if z is not None else H[i]) + pad)
            rk = (C[i] - st) * d
            if rk > 0:
                tg = C[i] + d * rr * rk; e = O[i + 1]; j = i + 1; x = None
                while j < n:
                    if not (570 <= mins(ts[j]) < 955) or ts[j].date() != ts[i].date(): x = O[j]; break   # flat 15:55
                    if (L[j] <= st) if d == 1 else (H[j] >= st): x = st if ((st <= O[j]) if d == 1 else (st >= O[j])) else O[j]; break
                    if (H[j] >= tg) if d == 1 else (L[j] <= tg): x = tg if ((tg >= O[j]) if d == 1 else (tg <= O[j])) else O[j]; break
                    j += 1
                if x is None: x = C[-1]; j = n - 1
                pnl = (x - e) * d * PV - cost; trades.append((ts[i], k, d, pnl, pnl / (rk * PV))); i = j; continue
        i += 1
    return trades

def report(tag, tr):
    if not tr: print(f"{tag:34s} no trades"); return
    w = [t for t in tr if t[3] > 0]; g = sum(t[3] for t in w); ls = -sum(t[3] for t in tr if t[3] <= 0)
    eq = pk = dd = 0
    for t in tr: eq += t[3]; pk = max(pk, eq); dd = max(dd, pk - eq)
    print(f"{tag:34s} n={len(tr):3d}  win {100*len(w)/len(tr):4.0f}%  avg ${sum(t[3] for t in tr)/len(tr):7.1f} ({sum(t[4] for t in tr)/len(tr):+.2f}R)  PF {g/ls if ls else float('inf'):4.2f}  total ${sum(t[3] for t in tr):8.0f}  maxDD ${dd:6.0f}")

if __name__ == "__main__":
    ts1, b1 = load(); print(f"data {ts1[0]} -> {ts1[-1]} ({len(ts1)} 1m bars), 1 NQ, costs incl.")
    for m in [int(a) for a in sys.argv[1:]] or [1, 5]:
        ts, bars = resample(ts1, b1, m)
        for piv in (3,):
            O, H, L, C, sigs = run(ts, bars, {"piv": piv, "sweep": True})
            print(f"-- {m}m chart, swing {piv}: {len(sigs)} raw signals")
            for rr in (1.0, 2.0):
                report(f"{m}m all signals, {rr}R", backtest(ts, O, H, L, C, sigs, rr))
                report(f"{m}m POI retest only, {rr}R", backtest(ts, O, H, L, C, sigs, rr, kinds=("poi",)))
