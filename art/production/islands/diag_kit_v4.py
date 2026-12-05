"""Diagnostic for the kit v4 town planner: why plots are rejected (counts per reason), per island. Read only."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = [sys.argv[0]]
import importlib.util
spec = importlib.util.spec_from_file_location("bk", os.path.join(HERE, "build_kit_v4.py"))
src = open(os.path.join(HERE, "build_kit_v4.py"), encoding="utf8").read().split("\nfacts = {}")[0]
ns = {"__file__": os.path.join(HERE, "build_kit_v4.py"), "__name__": "bk"}
exec(compile(src, "build_kit_v4.py", "exec"), ns)
S, LF = ns["S"], ns["LF"]
for kind in ("home", "great", "cove"):
    L, plan = ns[kind]()
    rng = random.Random(1)
    x0, x1, y0, y1 = plan["town_box"]
    hlo, hhi = plan["town_h"]
    why = {}
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            p = LF.V(x, y)
            h = L.natural(x, y)
            g = L.grad(x, y)
            g2 = L.grad(x, y, 1.2)
            r = "ok"
            if not (hlo <= h <= hhi):
                r = "height %.1f" % h if h > hhi else "low"
            elif L.coast(p) < 1.6:
                r = "coast"
            elif g.length > 0.75:
                r = "grad0.5 %.2f (1.2: %.2f)" % (g.length, g2.length)
            why[r.split(" ")[0]] = why.get(r.split(" ")[0], 0) + 1
            x += 2.6
        y += 2.6
    print("DIAG", kind, why)
    # gradient field summary over the town box
    gs = []
    for i in range(200):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if L.natural(x, y) > 0.8:
            gs.append((L.grad(x, y).length, L.grad(x, y, 1.2).length))
    gs.sort()
    print("GRAD", kind, "n", len(gs), "median e0.5 %.2f" % gs[len(gs) // 2][0], "median e1.2 %.2f" % sorted(g[1] for g in gs)[len(gs) // 2])
