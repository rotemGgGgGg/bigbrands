"""Round 50 - high-VXN days: against the 09:30-10:00 move from 10:00 to 12:00 (NQ, sister ES)."""
import numpy as np, vxnregime as V
def fn(s, late):
    side = -int(np.sign(float(s["c"][959]) - float(s["o"][930])))
    return None if side == 0 else (side, float(s["c"][959 + late]), float(s["c"][1079]))
if __name__ == "__main__": V.run("high-vol morning fade, NQ (sister ES)", 50, fn, "r50_hvmorning_results.txt")
