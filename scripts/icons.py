"""The small tiles next to each project in the README. Usage: python3 icons.py <outdir>"""
import math
import random
import sys
from pathlib import Path

from room import _eye, lorenz_orbit
from svg import Canvas, Scene

N = 28
INK, MINT = "#14161c", "#7de8d6"


def tile(name, label):
    sc, c = Scene(N, N, label), Canvas(N, N)
    for y in range(N):
        for x in range(N):
            edge = min(x, N - 1 - x) + min(y, N - 1 - y)
            if edge >= 2:
                c.put(x, y, INK)
    return name, sc, c


def cista():
    t = tile("cista", "A locked wooden chest")
    c = t[2]
    wood, lite, dark, brass, glint, under = "#8f5d43", "#ae7a51", "#4f3030", "#946b32", "#e9be5c", "#664829"
    c.sprite(4, 7, [
        "...llllllllllllll...",
        "..lwwbwwwwwwwwbwwd..",
        ".lwwwbwwwwwwwwbwwwd.",
        "lwwwwbwwwwwwwwbwwwwd",
        "lwwwwbwwwwwwwwbwwwwd",
        "lddddbddddddddbddddd",
        "bbbbbbbbggggbbbbbbbb",
        "uuuuuuubggggbuuuuuuu",
        "lwwwwbwwgkkgwwbwwwwd",
        "lwwwwbwwgkkgwwbwwwwd",
        "lwwwwbwwwggwwwbwwwwd",
        "lwwwwbwwwwwwwwbwwwwd",
        "lwwwwbwwwwwwwwbwwwwd",
        "ddddduddddddddudddddd"[:20],
    ], {"w": wood, "l": lite, "d": dark, "b": brass, "g": glint, "u": under, "k": "#21181c"})
    return t


def atrio():
    """An atrium at night: three arches, and light in the middle one."""
    t = tile("atrio", "Three arches with a light in the middle one")
    c = t[2]
    stone, lite, dark = "#57626c", "#78838a", "#3d4754"
    c.rect(3, 6, 22, 17, stone)
    c.rect(2, 5, 24, 2, lite)
    c.rect(2, 7, 24, 1, dark)
    for k, x0 in enumerate((4, 11, 18)):
        for y in range(10, 23):
            for x in range(x0, x0 + 6):
                if y == 10 and x in (x0, x0 + 1, x0 + 4, x0 + 5) or y == 11 and x in (x0, x0 + 5):
                    continue
                c.put(x, y, INK if k != 1 else ("#ffd6a3" if y > 13 and x0 < x < x0 + 5 else "#ff7a45"))
        c.rect(x0 - 1, 12, 1, 11, lite)
    c.rect(2, 23, 24, 1, lite)
    c.rect(13, 16, 2, 2, "#4f3030")            # someone at the door
    c.rect(12, 18, 4, 5, "#4f3030")
    c.rect(11, 24, 6, 1, "#a5432c")
    return t


def physics():
    t = tile("ising", "An Ising lattice at the critical temperature")
    c, n, beta = t[2], 22, 1 / 2.269
    rnd = random.Random(7)
    s = [[rnd.choice((1, -1)) for _ in range(n)] for _ in range(n)]
    k = 0
    while k < 120 or abs(sum(map(sum, s))) > 70:
        k += 1
        for _ in range(n * n):
            i, j = rnd.randrange(n), rnd.randrange(n)
            e = 2 * s[i][j] * (s[i - 1][j] + s[(i + 1) % n][j] + s[i][j - 1] + s[i][(j + 1) % n])
            if e <= 0 or rnd.random() < math.exp(-beta * e):
                s[i][j] *= -1
    for i in range(n):
        for j in range(n):
            if s[i][j] > 0:
                c.put(3 + j, 3 + i, "#ff7a45")
    return t


def mimo():
    t = tile("mimo", "mimo, two mint eyes that blink")
    _, sc, c = t
    sc.add(c)
    eyes, lids = Canvas(N, N), Canvas(N, N)
    for x in (4, 16):
        _eye(eyes, x, 8, 8, 12)
        lids.rect(x - 1, 15, 10, 1, MINT)
    sc.add(sc.flip([eyes, lids, eyes, lids], [3.1, 0.15, 4.6, 0.15]))
    c.px.clear()
    return t


def lorenz():
    t = tile("lorenz", "The Lorenz attractor")
    c, hits = t[2], {}
    for x, z in lorenz_orbit(760, 0.012, 1180):
        p = round(13.5 + x * 0.62), round(24.5 - (z - 3) * 0.47)
        hits[p] = hits.get(p, 0) + 1
    for (x, y), n in hits.items():
        c.put(x, y, "#3f84a3" if n < 2 else "#58c4dc" if n < 4 else "#bfdfdb")
    return t


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, sc, c in (cista(), atrio(), physics(), mimo(), lorenz()):
        if c.px:
            sc.add(c)
        (out / f"{name}.svg").write_text(sc.render().replace('width="112" height="112"', 'width="56" height="56"'))
