"""Round 49 - high-VXN days: with the 09:30-15:30 move from 15:30 to 15:59 (NQ, sister ES)."""
import numpy as np, vxnregime as V
def fn(s, late):
    side = int(np.sign(float(s["c"][1289]) - float(s["o"][930])))
    return None if side == 0 else (side, float(s["c"][1289 + late]), float(s["c"][1319]))
if __name__ == "__main__": V.run("short-gamma close, high VXN, NQ (sister ES)", 49, fn, "r49_gammaclose_results.txt")
