"""Tidewright Phase 3 prototype: the harbor-town lobby (28 Nov 2026). A PROTOTYPE, not in the game.

Run from the command line:
    blender -b --factory-startup --python prototypes/harbor-town/lobby.py

Where players wait between matches (today a bare 60 x 40 wooden deck south of the bay, tools/BuildWorld "Dock").
docs/DESIGN.md 6 (onboarding): "Spawns on the foggy dock facing the Harbormaster's table, which glows. One line: 'Take a
seat.'" So: a stone quay with a row of harbor houses behind it, the round Harbormaster's table in the middle with a sea
chart and a glowing lantern, six chairs round it with cushions in the six captains' colours (a seat per captain), the
Lock bell on its post, a notice board (where the Rules of the bay could hang), lanterns along the edge, crates and
barrels, and steps down to the water.

Same kit and look as the islands (prototypes/phase3-harbor/harbor.py helpers). Writes
tools/Prototypes/LobbyData.luau for the Studio preview (tools/Prototypes/Phase3Harbor.luau, P.buildLobby()).
Front (towards the bay) at -Y, the quay top at z = 4 like the real deck, the origin at the water under its middle.
"""

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "phase3-harbor"))
import harbor as h  # noqa: E402  (the shared kit; its main() only runs when Blender runs harbor.py itself)

REPO = os.path.dirname(os.path.dirname(HERE))
h.DATA = os.path.join(REPO, "tools", "Prototypes", "LobbyData.luau")
BUDGET = 6000  # one place in the whole game, seen up close

SEATS = ["D55E00", "56B4E9", "F0E442", "009E73", "CC79A7", "EDE6D6"]  # shared/Config/Seats, seat 1..6
PARCHMENT = ("Fabric", "E9DDBF")
BRASS = ("Metal", "B08D57")
TOP = 4.0


def chair(m, x, y, facing, cushion):
    """A wooden chair at (x, y) facing `facing` degrees (0 = towards -Y), with a cushion in a captain's colour."""
    rot = (0, 0, facing)
    at = h.mat((x, y, TOP), rot)

    def local_box(key, size, loc):
        p = at @ h.Vector(loc)
        h.box(m, key, size, tuple(p), rot)

    local_box(h.WOOD, (2.2, 2.2, 0.3), (0, 0, 1.6))
    local_box(("Fabric", cushion), (1.9, 1.9, 0.25), (0, 0, 1.85))
    local_box(h.WOOD, (2.2, 0.3, 2.6), (0, 1.0, 3.0))  # the back, away from the table
    for lx, ly in ((-0.9, -0.9), (0.9, -0.9), (-0.9, 0.9), (0.9, 0.9)):
        local_box(h.WOOD_2, (0.25, 0.25, 1.5), (lx, ly, 0.75))


def build_lobby():
    m = h.Model("HarborTown")
    rng = random.Random(28)

    # the quay: stone, a kerb along the front, a tide-dark foot, steps down to the water at the front
    h.box(m, h.STONE_LIGHT, (64, 46, 8), (0, 0, 0))
    h.box(m, h.STONE, (64.4, 0.8, 0.5), (0, -22.8, TOP + 0.25))
    h.box(m, h.WET, (64.6, 46.6, 1.4), (0, 0, -0.4))
    for i in range(4):
        h.box(m, h.STONE, (7, 1.2, 1.0), (0, -23.6 - i * 1.2, TOP - 0.6 - i * 1.0))
    for x in (-4.8, 4.8):
        h.cylinder(m, h.IRON, 0.32, 0.7, (x, -21.6, TOP), n=8, r_top=0.38)

    # the floor (Jakub: "do b", 28 Nov): flagstones in three tones, a little uneven, a lighter round plaza under the
    # Harbormaster's table with a dark border, and a wooden boardwalk along the water's edge
    tx, ty = 0.0, -6.0
    pave = [("Slate", "5F6870"), ("Slate", "6B7279"), ("Slate", "565E66")]
    for ix in range(16):
        for iy in range(8):
            x, y = -30 + ix * 4, -14 + iy * 4
            if (x - tx) ** 2 + (y - ty) ** 2 < 10.5 ** 2 or rng.random() < 0.06:
                continue
            h.box(m, rng.choice(pave), (3.6 + rng.uniform(-0.2, 0.2), 3.6 + rng.uniform(-0.2, 0.2), 0.12),
                  (x + rng.uniform(-0.12, 0.12), y + rng.uniform(-0.12, 0.12), TOP + 0.06 + rng.uniform(-0.02, 0.02)),
                  (0, 0, rng.uniform(-1.5, 1.5)))
    h.cylinder(m, ("Slate", "4D4A45"), 9.7, 0.12, (tx, ty, TOP), n=24)
    h.cylinder(m, ("Slate", "807868"), 9.0, 0.18, (tx, ty, TOP), n=24)
    for i in range(5):
        key = h.WOOD if i % 2 == 0 else h.WOOD_2
        h.box(m, key, (63, 0.95, 0.2), (rng.uniform(-0.2, 0.2), -22.4 + i * 1.05, TOP + 0.1), (0, 0, rng.uniform(-0.15, 0.15)))

    # a row of harbor houses behind the quay, facing the table and the bay
    for x, w, hh, win in ((-26, 9, 5.2, 3), (-15.5, 8, 6.6, 2), (-5.5, 9, 4.8, 3), (5.5, 8, 6.2, 2), (16.5, 10, 5.0, 3), (27, 7, 4.4, 2)):
        h.house(m, x, 18.6, TOP, w=w, d=6.5, h=hh, windows=win, chimney=rng.random() < 0.6)
    for x, y in ((-31, 14), (31.5, 13)):
        h.pine(m, x, y, TOP, 0.9)

    # the Harbormaster's table: round, a sea chart on it, a lantern glowing in the middle, six captains' chairs
    tx, ty = 0.0, -6.0
    h.cylinder(m, h.TRUNK, 0.7, 2.6, (tx, ty, TOP), n=10)
    h.cylinder(m, h.WOOD, 4.3, 0.4, (tx, ty, TOP + 2.6), n=20)
    h.box(m, PARCHMENT, (5.2, 3.8, 0.06), (tx - 0.4, ty + 0.2, TOP + 3.03), (0, 0, 8))
    h.box(m, h.IRON, (0.7, 0.7, 0.12), (tx + 1.6, ty - 1.4, TOP + 3.05))
    h.box(m, h.LAMP, (0.5, 0.5, 0.8), (tx + 1.6, ty - 1.4, TOP + 3.5))
    h.box(m, h.IRON, (0.65, 0.65, 0.12), (tx + 1.6, ty - 1.4, TOP + 3.95))
    m.lamps.append(h.Vector((tx + 1.6, ty - 1.4, TOP + 3.5)))
    for k, colour in enumerate(SEATS):
        a = math.radians(k * 60 + 30)
        r = 6.3
        x, y = tx + r * math.sin(a), ty - r * math.cos(a)
        chair(m, x, y, math.degrees(a) + 180, colour)
    m.anchors["table"] = h.Vector((tx, ty, TOP + 3.0))

    # the Lock bell on its post (it rings when the orders lock)
    bx, by = 10.5, -9.5
    for dx in (-1.6, 1.6):
        h.box(m, h.TRUNK, (0.5, 0.5, 6.4), (bx + dx, by, TOP + 3.2))
    h.box(m, h.TRUNK, (4.0, 0.5, 0.5), (bx, by, TOP + 6.2))
    h.cone(m, BRASS, 1.0, 1.7, (bx, by, TOP + 4.1), n=10)
    h.cylinder(m, BRASS, 0.08, 0.9, (bx, by, TOP + 3.4), n=5)

    # the notice board (the Rules of the bay could hang here); its papers face the spawn, not the sea
    nx, ny = -10.5, -9.0
    for dx in (-1.9, 1.9):
        h.box(m, h.TRUNK, (0.4, 0.4, 4.6), (nx + dx, ny, TOP + 2.3))
    h.box(m, h.WOOD_2, (4.4, 0.3, 2.8), (nx, ny, TOP + 3.0))
    for dx, dz, rot in ((-1.1, 0.3, -4), (0.9, -0.1, 3), (0.1, 0.7, 1)):
        h.box(m, PARCHMENT, (1.4, 0.06, 1.0), (nx + dx, ny + 0.18, TOP + 3.0 + dz), (0, 0, rot))

    # lanterns along the front, crates and barrels by the houses, a rope coil by the steps
    for x in (-26, -13, 13, 26):
        h.lantern(m, (x, -20.8, TOP))
    for i in range(7):
        x = rng.uniform(-28, 28)
        y = rng.uniform(10, 13.5)
        if rng.random() < 0.5:
            h.box(m, h.WOOD_2 if i % 2 else h.WOOD, (1.6, 1.6, 1.4), (x, y, TOP + 0.7), (0, 0, rng.uniform(-20, 20)))
        else:
            h.cylinder(m, h.WOOD_2, 0.6, 1.4, (x, y, TOP), n=10, r_top=0.55)
            h.cylinder(m, h.IRON, 0.62, 0.1, (x, y, TOP + 0.35), n=10, caps=False)
    h.cylinder(m, h.ROPE, 0.8, 0.35, (6.6, -19.8, TOP), n=8)
    return m


def main():
    lobby = build_lobby()
    h.write_luau([lobby], {"HarborTown": (0, 0, 0, 0)})
    t = lobby.triangles()
    print(f"LOBBY REPORT\nHarborTown: {t} triangles (budget {BUDGET}, {'ok' if t <= BUDGET else 'OVER BUDGET'}), {len(lobby.parts)} pieces, {len(lobby.lamps)} lamps")


main()
