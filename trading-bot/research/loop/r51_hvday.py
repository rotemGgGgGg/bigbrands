"""Round 51 - high-VXN days: long 09:30 -> 15:55 (NQ, sister ES)."""
import vxnregime as V
def fn(s, late): return (1, float(s["o"][930 + late]), float(s["c"][1314]))
if __name__ == "__main__": V.run("RTH long on high-VXN days, NQ (sister ES)", 51, fn, "r51_hvday_results.txt")
