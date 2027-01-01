"""Draw the desk. Everything sits on one 256 x 124 pixel grid and one palette.

draw(data) takes the dict that update.py builds (or a sample one) and returns SVG text.
"""
import math
import random

from pixelfont import clean, measure, text_pixels, wrap
from svg import Canvas, Scene, paths

W, H = 256, 124

# Each material is one ramp, cold in the shadows and warm in the light.
# Night, rain and the lamp only move a pixel along its ramp.
RAMPS = {
    "wall":   "#12151f #191e2b #222a38 #303a47 #465055 #666b64 #8f8a75 #b9ab8a #d8c8a2 #eadcb8",
    "wood":   "#15111a #221820 #36222a #4f3030 #6f4438 #8f5d43 #ae7a51 #cb9a68 #e3bb88",
    "paper":  "#1a1d28 #2b303d #444853 #66665f #8f8875 #b7aa8b #d9cba6 #f0e5c8 #fbf5e2",
    "metal":  "#0b0d14 #131720 #1d232e #2a323f #3d4754 #57626c #78838a #a0a7a5 #c9cabf",
    "mint":   "#0e1d24 #16343a #20524f #33807a #53b3a5 #7de8d6 #cbfff2",
    "orange": "#21131b #431d22 #702e26 #a5432c #d85f38 #ff7a45 #ffa871 #ffd6a3",
    "brass":  "#21181c #3f2b24 #664829 #946b32 #c3933f #e9be5c #fbe29a",
    "green":  "#0e171b #152a29 #1f4234 #31603f #4f854a #7daa57 #b0cb74",
    "blue":   "#10162a #18264a #234170 #356694 #5391b5 #85bccb #bfdfdb",
    "red":    "#1c1119 #381a23 #5f2730 #8b3b3c #b4574b #d67f67 #efb293",
    "plum":   "#15121c #271d2e #3f2d45 #5b435c #7d6175 #a38893 #ccb7b5",
}
RAMPS = {k: v.split() for k, v in RAMPS.items()}

SKY = {  # top to horizon, then far range, snow on it, hills, trees, tree light
    ("day", 0): "#4a97c9 #63a9d2 #83bed9 #a8d3db #d3e6d3 | #7f9fb0 #eef3ea #6b9277 #3f6b45 #5f8c4d",
    ("day", 1): "#8499a5 #93a6ae #a4b3b6 #b5bfbc #c8cdc2 | #8596a0 #d5d9d3 #6b8474 #41604a #587551",
    ("day", 2): "#5d6c78 #687782 #75848c #839095 #939d9d | #66757f #a9b1b0 #54695f #33493f #435c49",
    ("gold", 0): "#3f6285 #6f8699 #b99c8d #eda06c #ffd08a | #76707c #ffd9b0 #6a5f58 #3b4338 #77653f",
    ("gold", 1): "#566273 #73757c #94857f #b59880 #cfae88 | #6c6b74 #d9c1a8 #5c5b55 #363f38 #545440",
    ("gold", 2): "#454f5e #535c68 #636970 #757675 #87837b | #535a64 #96948f #454f4c #2a3534 #3a443b",
    ("night", 0): "#0c1330 #101a3d #16234b #1f3059 #2c4268 | #223252 #8fa6bf #17273a #0d1822 #152633",
    ("night", 1): "#121824 #161d2a #1b2432 #222c3b #2a3644 | #1d2735 #566475 #151f2a #0c141b #121d24",
    ("night", 2): "#0e131c #111722 #151c28 #1a222f #202936 | #171f2b #37424f #111923 #0a1017 #0f171d",
}

# Window glass, in grid pixels
GX, GY, GW, GH = 107, 9, 140, 73
LAMP = (60, 64)


class Light:
    """How many steps up or down a ramp the light moves a pixel."""

    def __init__(self, phase, dull):
        self.phase = phase
        self.base = {"day": 0.0, "gold": -1.6, "night": -3.6}[phase] - {0: 0, 1: 0.6, 2: 1.2}[dull] * (
            0.3 if phase == "night" else 1)
        self.lamp = phase != "day" or dull == 2
        self.power = {"day": 1.3, "gold": 2.2, "night": 3.9}[phase]

    def at(self, x, y):
        v = self.base
        if self.lamp:
            lx, ly = LAMP
            dx, dy = abs(x - lx), y - ly
            r = math.hypot(dx * 0.92, dy)
            spread = 7 + 1.25 * (dy - 3) if dy > 0 else 4 + 0.95 * (-dy - 5)
            inside = dx < spread
            fall = max(0.0, 1 - r / (74 if dy > 0 else 62))
            v += self.power * fall * (1.0 if inside else 0.42)
        return v

    def shade(self, ramp, idx, x, y, soft=True):
        v = idx + self.at(x, y)
        lo = math.floor(v)
        f = v - lo
        if soft and 0.42 < f < 0.58:          # a one-step checker where two bands meet
            lo += (x + y) & 1
        elif f >= 0.5:
            lo += 1
        r = RAMPS[ramp]
        return r[max(0, min(len(r) - 1, lo))]


def _noise(seed, n):
    rnd = random.Random(seed)
    return [rnd.random() for _ in range(n)]


def _ridge(seed, pts, rough):
    """Interpolate a skyline through (x, y) points and roughen it."""
    n = _noise(seed, 400)
    out = {}
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for x in range(x0, x1 + 1):
            t = (x - x0) / (x1 - x0)
            wob = (n[x // 7] - 0.5) * 2.2 + (n[200 + x // 3] - 0.5) * 1.2
            out[x] = round(y0 + (y1 - y0) * t + wob * rough)
    return out


# --------------------------------------------------------------- outside

def _sky(d):
    dull = {"clear": 0, "partly": 0, "cloudy": 1, "fog": 1, "snow": 1, "rain": 2, "storm": 2}[d["sky"]]
    a, b = SKY[d["phase"], dull].split(" | ")
    return dull, a.split(), b.split()


def outside(sc, d):
    dull, sky, land = _sky(d)
    night = d["phase"] == "night"
    c = Canvas(W, H)
    edges = [GY + 15, GY + 29, GY + 41, GY + 51]
    for y in range(GY, GY + GH):
        for x in range(GX, GX + GW):
            band = sum(y >= e for e in edges)
            for i, e in enumerate(edges):     # two dithered rows at each step
                if y == e - 1 and (x + y) % 2 == 0 or y == e - 2 and x % 4 == (0 if i % 2 else 2):
                    band = i + 1
            c.put(x, y, sky[band])
    sc.add(f'<g clip-path="url(#glass)">')
    sc.add(c)

    open_sky = d["sky"] in ("clear", "partly")
    if night and open_sky:
        rnd = random.Random(28)
        still, blink = Canvas(W, H), [Canvas(W, H), Canvas(W, H)]
        for i in range(34):
            x, y = rnd.randrange(GX + 2, GX + GW - 2), GY + 1 + int(rnd.random() ** 1.5 * 46)
            tone = ["#5f7799", "#8fa6bf", "#d9e2dc"][min(2, i % 4)]
            (blink[i % 2] if i % 7 == 0 else still).put(x, y, tone)
        sc.add(still)
        for i, b in enumerate(blink):
            k = sc.anim(5 + 2 * i, [(0, "opacity:1"), (70, "opacity:.35"), (78, "opacity:1")])
            sc.add(f'<g class="{k}">{paths(b.px)}</g>')
    if open_sky:
        body = Canvas(W, H)
        t = d.get("arc", 0.5)                 # 0 rising on the left, 1 setting on the right
        cx = round(GX + 12 + t * (GW - 26))
        if abs(cx - 197) < 11:                # not behind the mullion
            cx = 186 if cx < 197 else 208
        cy = round(GY + 25 - math.sin(math.pi * t) * 14)
        if night:
            _moon(body, cx, cy, d.get("moon", 0.5))
        else:
            tone = ("#fff3cf", "#ffe3a0") if d["phase"] == "day" else ("#fff0c8", "#ffc677")
            for y in range(-6, 7):
                for x in range(-6, 7):
                    if x * x + y * y <= 30:
                        body.put(cx + x, cy + y, tone[0] if (x + 1) ** 2 + (y + 1) ** 2 <= 20 else tone[1])
        sc.add(body)

    _clouds(sc, d, dull, sky)
    _land(sc, d, land, sky)
    _falling(sc, d)
    sc.add("</g>")


def _moon(c, cx, cy, phase):
    """phase: 0 new, .25 first quarter, .5 full, .75 last quarter."""
    k = math.cos(2 * math.pi * phase)
    for y in range(-6, 7):
        half = math.sqrt(max(0, 36 - y * y))
        for x in range(-6, 7):
            if x * x + y * y > 34:
                continue
            lit = x > k * half if phase <= 0.5 else x < -k * half
            crater = (x, y) in {(-2, -2), (-1, -2), (-2, -1), (2, 1), (2, 2), (3, 1), (-1, 3), (0, -4)}
            c.put(cx + x, cy + y, ("#cfd0bd" if crater else "#f3eed6") if lit else "#1d2a4c")


def _cloud(seed, w, h):
    """A flat-bottomed heap of round lumps: 2 lit, 1 body, 0 underside."""
    rnd = random.Random(seed)
    top = 0.36 + 0.24 * rnd.random()           # where along the cloud the tallest lump sits
    lumps, x = [], h * 0.22
    while x < w - h * 0.2:
        near = max(0, 1 - abs(x / w - top) * 2.1)
        r = h * (0.2 + 0.36 * near ** 0.8 + 0.07 * rnd.random())
        lumps.append((x, h - max(r * 0.8, h * 0.98 * near * 0.62 + 1), r))
        x += r * (0.75 + 0.35 * rnd.random())
    out = {}
    for x in range(w):
        tops = [b - math.sqrt(r * r - (x - a) ** 2) for a, b, r in lumps if abs(x - a) < r]
        if not tops:
            continue
        # light comes from the upper left: each lump shades what lies to its right
        shade = [b + 0.25 * r + 0.3 * (a - x) for a, b, r in lumps if abs(x - a) < r]
        y0, lit = max(0, round(min(tops))), min(shade)
        edge = min(x, w - 1 - x) < 3
        for y in range(y0, h - edge):
            under = y >= h - 1 - ((x + seed) % 13 > 5)
            out[x, y] = 0 if under else 2 if y < max(y0 + 1, min(lit, h * 0.62)) else 1
    return out


def _clouds(sc, d, dull, sky):
    kind, phase = d["sky"], d["phase"]
    n = {"clear": 0, "partly": 3, "cloudy": 7, "fog": 4, "snow": 6, "rain": 7, "storm": 7}[kind]
    if not n:
        return
    tones = {
        ("day", 0): ("#b9d3d8", "#e6f0ea", "#fffdf3"), ("gold", 0): ("#a8736e", "#e79d78", "#ffdba6"),
        ("night", 0): ("#1b2a4c", "#2a3b5f", "#40557a"),
        ("day", 1): ("#8b9aa1", "#aab5b6", "#c9cfc9"), ("gold", 1): ("#6f6c72", "#948580", "#bd9f87"),
        ("night", 1): ("#151c28", "#202a38", "#2e3a4a"),
        ("day", 2): ("#4d5a66", "#5f6d78", "#74828a"), ("gold", 2): ("#3b444f", "#4b545e", "#606870"),
        ("night", 2): ("#0b1018", "#131a25", "#1d2634"),
    }[phase, dull]
    rnd = random.Random(7 if kind == "partly" else 11)
    span = GW + 70
    for lane in range(2):
        c = Canvas(3 * span, H)
        for i in range(lane, n, 2):
            big = kind != "partly"
            w, h = (rnd.randrange(46, 66), rnd.randrange(13, 19)) if big else (rnd.randrange(28, 40), rnd.randrange(9, 13))
            x = (i * span / n + rnd.randrange(0, 12)) % span
            y = GY + (rnd.randrange(-5, 14) if big else 5 + 13 * (i % 3) - 2 * lane)
            for (a, b), t in _cloud(i * 5 + lane + 3, w, h).items():
                for shift in (0, span):
                    c.put(int(x + a + shift), y + b, tones[t])
        secs = (260 if lane == 0 else 170) * (0.6 if kind == "storm" else 1)
        k = sc.anim(secs, [(100 * s / span, f"transform:translate({s}px,0)") for s in range(0, span)])
        sc.add(f'<g transform="translate({GX - span} 0)"><g class="{k}">{paths(c.px)}</g></g>')


def _land(sc, d, land, sky):
    far, snow, hills, trees, leaf = land
    night = d["phase"] == "night"
    c = Canvas(W, H)
    peak = _ridge(5, [(100, 64), (128, 58), (150, 60), (170, 50), (184, 52), (200, 37), (207, 32), (214, 36),
                      (222, 44), (232, 43), (256, 57)], 0.9)
    near = _ridge(9, [(100, 70), (140, 66), (176, 69), (196, 63), (214, 66), (236, 61), (256, 66)], 0.8)
    shade = _mix(far, hills, 0.35)
    cut = _noise(3, 300)
    for x in range(GX, GX + GW):
        for y in range(peak[x], GY + GH):
            slope = peak[min(x + 2, 255)] - peak[x - 1] if x < 254 else 1
            tone = shade if slope > 0 and y < peak[x] + 9 - slope else far
            if y < 42 + int(cut[x // 3] * 6) and y - peak[x] < 9:
                tone = snow if slope <= 0 or y == peak[x] else _mix(snow, far, 0.45)
            c.put(x, y, tone)
        for y in range(near[x], GY + GH):
            c.put(x, y, hills)
    if d["sky"] == "fog":
        for y in range(GY + 20, GY + GH):
            for x in range(GX, GX + GW):
                if (y // 5) % 2 == 0 or (x + y) % 2:
                    c.put(x, y, _mix(c.px.get((x, y), sky[3]), sky[3], 0.75))
    # the line of trees at the edge of the valley
    rnd = random.Random(14)
    dark = _mix(trees, "#0a1014", 0.35)
    for x in range(GX, GX + GW):
        for y in range(77, GY + GH):
            c.put(x, y, trees)
    x = GX - 4
    while x < GX + GW + 4:
        r = rnd.randrange(3, 7)
        top = 78 - r // 2
        for j in range(-r, r + 1):
            for i in range(-r - 1, r + 2):
                if (i / (r + 1)) ** 2 + (j / r) ** 2 <= 1 and GY <= top + j < GY + GH and GX <= x + i < GX + GW:
                    lit = i + 2 * j < -r * 0.7
                    low = j > r * 0.35
                    c.put(x + i, top + j, leaf if lit else dark if low else trees)
        x += r + rnd.randrange(1, 4)
    sc.add(c)
    if night or d["phase"] == "gold":
        lights, soft = Canvas(W, H), Canvas(W, H)
        for x, y in [(180, 72), (183, 73), (189, 71), (219, 71), (221, 72), (226, 70), (203, 73), (112, 74), (119, 73)]:
            lights.put(x, y, "#f6c66b")
        soft.put(186, 73, "#f6c66b")
        soft.put(223, 72, "#f6c66b")
        sc.add(lights)
        k = sc.anim(23, [(0, "opacity:1"), (41, "opacity:0"), (83, "opacity:1")])
        sc.add(f'<g class="{k}">{paths(soft.px)}</g>')


def _falling(sc, d):
    kind = d["sky"]
    if kind in ("rain", "storm"):
        night = d["phase"] == "night"
        for lane, (n, ln, secs, tone) in enumerate([
            (34, 3, 0.9, "#3c5068" if night else "#8fa3ad"), (26, 5, 0.6, "#63809b" if night else "#c3d0d2"),
        ]):
            rnd = random.Random(40 + lane)
            c = Canvas(W + 60, H * 3)
            for i in range(n):
                x, y = rnd.randrange(GX, GX + GW + 24), rnd.randrange(0, 72)
                for s in range(ln):
                    for rep in (0, 72, 144):
                        c.put(x - s // 3 - rep // 6, y + s + rep, tone)
            # one 72 px tile per loop, moving 12 px to the left as it falls
            fr = [(100 * s / 12, f"transform:translate({-s}px,{6 * s}px)") for s in range(12)]
            k = sc.anim(secs, fr)
            sc.add(f'<g transform="translate(12 {GY - 72})"><g class="{k}">{paths(c.px)}</g></g>')
        if kind == "storm":
            flash = f'<path fill="#dfe8ea" opacity=".28" d="M{GX} {GY}h{GW}v{GH}h-{GW}z"/>'
            bolt = Canvas(W, H)
            x, y = 205, GY + 10
            for dx, dy in [(-2, 6), (2, 3), (-3, 7), (1, 3), (-3, 8), (-1, 4)]:
                for s in range(dy):
                    bolt.put(round(x + dx * s / dy), y + s, "#fff6d8")
                    bolt.put(round(x + dx * s / dy) + 1, y + s, "#fff6d8" if s < dy - 2 else None)
                x, y = x + dx, y + dy
            k = sc.anim(11, [(0, "opacity:0"), (62, "opacity:1"), (63.6, "opacity:0")])
            sc.add(f'<g class="{k}" opacity="0">{flash}{paths(bolt.px)}</g>')
    if kind == "snow":
        for lane, (n, secs) in enumerate([(40, 9), (26, 6)]):
            rnd = random.Random(60 + lane)
            c = Canvas(W + 20, H * 3)
            for i in range(n):
                x, y = rnd.randrange(GX - 2, GX + GW + 2), rnd.randrange(0, 72)
                for rep in (0, 72, 144):
                    c.put(x, y + rep, "#f4f4ea" if lane else "#cfd6d6")
            fr = [(100 * s / 36, f"transform:translate({round(2 * math.sin(s / 36 * 2 * math.pi))}px,{2 * s}px)")
                  for s in range(36)]
            k = sc.anim(secs, fr)
            sc.add(f'<g transform="translate(0 {GY - 72})"><g class="{k}">{paths(c.px)}</g></g>')


def _mix(a, b, t):
    pa, pb = (tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in (a, b))
    return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(pa, pb))


# ---------------------------------------------------------------- inside

def wall(c, L):
    for y in range(0, 102):
        for x in range(W):
            if GX <= x < GX + GW and GY <= y < GY + GH:
                continue
            c.put(x, y, L.shade("wall", 7.0, x, y))


def window(c, L):
    """Painted wooden frame, one mullion, and a sill."""
    def w(idx):
        return lambda x, y: L.shade("paper", idx, x, y, soft=False)
    x0, y0, x1, y1 = GX - 4, GY - 4, GX + GW + 4, GY + GH + 4
    for y in range(y0, y1):
        for x in range(x0, x1):
            inx, iny = GX <= x < GX + GW, GY <= y < GY + GH
            if inx and iny:
                continue
            idx = 6.4
            if x in (GX - 1, ) or y == GY - 1:
                idx = 4.2                      # the edge that turns away from us
            elif x == GX + GW or y == GY + GH:
                idx = 7.4
            elif y == y0 or x == x0:
                idx = 7.4
            c.put(x, y, w(idx)(x, y))
    for y in range(GY, GY + GH):
        for i, idx in enumerate((7.2, 6.3, 6.3, 4.2)):
            c.put(195 + i, y, w(idx)(195 + i, y))
    c.rect(x0 + 1, y1, x1 - x0 - 1, 1, lambda x, y: L.shade("wall", 5.2, x, y))
    c.rect(x0 - 3, y1 - 3, x1 - x0 + 6, 1, w(8))
    c.rect(x0 - 3, y1 - 2, x1 - x0 + 6, 3, w(6.4))
    c.rect(x0 - 3, y1 + 1, x1 - x0 + 6, 1, w(4.2))
    c.rect(x0 - 2, y1 + 2, x1 - x0 + 4, 2, lambda x, y: L.shade("wall", 5.4, x, y))


BOOKS = {  # language: (ramp, spine label)
    "Rust": ("orange", "RUST"), "TypeScript": ("blue", "TS"), "Python": ("brass", "PYTHON"),
    "Typst": ("mint", "TYPST"), "PLpgSQL": ("plum", "SQL"), "SQL": ("plum", "SQL"), "JavaScript": ("brass", "JS"),
    "Astro": ("red", "ASTRO"), "Shell": ("green", "SH"), "C": ("blue", "C"), "C++": ("blue", "C++"),
    "Go": ("mint", "GO"), "TeX": ("green", "TEX"), "Julia": ("plum", "JULIA"), "Lean": ("paper", "LEAN"),
    "R": ("blue", "R"), "Jupyter Notebook": ("orange", "NOTES"), "HTML": ("red", "HTML"), "CSS": ("plum", "CSS"),
}


def shelf(c, L, langs):
    def col(ramp, idx):
        return lambda x, y: L.shade(ramp, idx, x, y, soft=False)
    top = 35
    c.rect(5, top, 94, 1, col("wood", 7))
    c.rect(5, top + 1, 94, 2, col("wood", 5.6))
    c.rect(5, top + 3, 94, 1, col("wood", 3.6))
    for bx in (13, 86):                        # brackets
        c.rect(bx, top + 4, 2, 5, col("metal", 4))
        c.rect(bx + 2, top + 4, 2, 1, col("metal", 3))
    c.rect(6, top + 4, 91, 1, lambda x, y: L.shade("wall", 5.2, x, y)
           if (x, y) in c.px and not (13 <= x < 17 or 86 <= x < 90) else c.px.get((x, y)))

    x, big = 9, max([s for _, s in langs] or [1])
    used = set()
    for i, (name, size) in enumerate(langs[:6]):
        ramp, label = BOOKS.get(name, ("paper", name.upper()[:6]))
        if ramp in used:
            ramp = next(r for r in ("red", "green", "plum", "paper", "mint", "blue") if r not in used)
        used.add(ramp)
        share = math.sqrt(size / big)
        wd = 7 + round(3 * share)
        need = measure(label) + 6
        ht = max(need, [25, 22, 27, 21, 24, 20][i])
        y0 = top - ht
        for yy in range(y0, top):
            for xx in range(x, x + wd):
                idx = 4.6
                if xx == x:
                    idx = 5.4
                elif xx == x + wd - 1:
                    idx = 3.2
                if yy == y0:
                    idx += 0.8
                if yy in (y0 + 2, top - 3):
                    idx = 5.9 if xx not in (x, x + wd - 1) else idx
                c.put(xx, yy, col(ramp, idx)(xx, yy))
        pts = text_pixels(label)
        ln = measure(label)
        ox, oy = x + (wd - 5) // 2, y0 + 3 + (ht - 6 - ln) // 2
        for px, py in pts:                     # read downwards, like a spine
            xx, yy = ox + (5 - py), oy + px
            c.put(xx, yy, col("paper" if ramp != "paper" else "metal", 7.6 if ramp != "paper" else 2)(xx, yy))
        x += wd + (1 if i == 1 else 0)
    return x


def chest(c, L, x, y):
    """Cista is Latin for chest. It sits on the shelf, locked."""
    def col(ramp, idx):
        return lambda a, b: L.shade(ramp, idx, x + 7, y + 6, soft=False)
    rows = [
        "..hhhhhhhhhh..",
        ".hwwbwwwwbwwd.",
        "hwwwbwwwwbwwwd",
        "hwwwbwwwwbwwwd",
        "BBBBBBllBBBBBB",
        "hwwwbwllwbwwwd",
        "hwwwbwkkwbwwwd",
        "hwwwbwwwwbwwwd",
        "ddddqddddqdddd",
    ]
    c.sprite(x, y, rows, {"h": col("wood", 6.2), "w": col("wood", 4.9), "d": col("wood", 3.2), "b": col("brass", 4),
                          "B": col("brass", 3), "l": col("brass", 5.4), "k": col("brass", 0.6), "q": col("brass", 2.4)})


def lorenz_orbit(n, dt=0.01, skip=900):
    x, y, z = 1.0, 1.0, 1.05
    f = lambda a, b, c: (10 * (b - a), a * (28 - c) - b, a * b - 8 / 3 * c)
    out = []
    for i in range(n + skip):
        k1 = f(x, y, z)
        k2 = f(*(p + dt / 2 * k for p, k in zip((x, y, z), k1)))
        k3 = f(*(p + dt / 2 * k for p, k in zip((x, y, z), k2)))
        k4 = f(*(p + dt * k for p, k in zip((x, y, z), k3)))
        x, y, z = (p + dt / 6 * (a + 2 * b + 2 * c + e) for p, a, b, c, e in zip((x, y, z), k1, k2, k3, k4))
        if i >= skip:
            out.append((x, z))
    return out


def poster(sc, c, L, x0, y0):
    """A print of the Lorenz attractor, with one point still walking along it."""
    w, h = 42, 46
    def col(ramp, idx):
        return lambda x, y: L.shade(ramp, idx, x, y, soft=False)
    c.rect(x0 + 1, y0 + 1, w, h, lambda x, y: L.shade("wall", 5.2, x, y))
    c.rect(x0, y0, w, h, col("paper", 7))
    c.rect(x0, y0 + h - 1, w, 1, col("paper", 5))
    c.rect(x0 + w - 1, y0, 1, h, col("paper", 5.6))
    for tx, ty in ((x0 + w // 2 - 3, y0 - 1),):     # a strip of tape
        c.rect(tx, ty, 7, 3, col("brass", 4.6))
    pts = lorenz_orbit(1500, 0.01, 1180)
    at = lambda p: (round(x0 + w / 2 - 0.5 + p[0] * 0.95), round(y0 + 32.5 - (p[1] - 3) * 0.66))
    hits = {}
    for p in pts:
        hits[at(p)] = hits.get(at(p), 0) + 1
    for (x, y), n in hits.items():
        c.put(x, y, col("blue", 4.6 if n < 2 else 3.2 if n < 4 else 1.9)(x, y))
    name = "THALEO"
    ln = measure(name) + len(name) - 1         # letter-spaced by one more pixel
    x = x0 + (w - ln) // 2
    for ch in name:
        for a, b in text_pixels(ch, x, y0 + 36):
            c.put(a, b, col("metal", 1.8)(a, b))
        x += measure(ch) + 2
    walk, last = [], None
    for p in lorenz_orbit(900)[::4]:
        q = at(p)
        if q != last:
            walk.append(q)
            last = q
    walk = walk[:150]
    fr = [(100 * i / len(walk), f"transform:translate({x}px,{y}px)") for i, (x, y) in enumerate(walk)]
    secs = len(walk) * 0.12
    dot = RAMPS["orange"][5 if L.phase != "day" else 4]
    k = sc.anim(secs, fr)
    sx, sy = walk[0]
    return f'<g class="{k}" transform="translate({sx} {sy})"><path fill="{dot}" d="M0 -1h1v1h1v1h-1v1h-1v-1h-1v-1h1z"/></g>'


def ising(sc, c, L, x0, y0):
    """A little LED panel running a 16 x 16 Ising lattice at its critical temperature."""
    n, beta = 16, 1 / 2.269
    def col(ramp, idx):
        return lambda x, y: L.shade(ramp, idx, x, y, soft=False)
    c.rect(x0, y0, n + 4, n + 4, col("metal", 3.4))
    c.rect(x0, y0, n + 4, 1, col("metal", 5))
    c.rect(x0 + n + 3, y0, 1, n + 4, col("metal", 2.2))
    c.rect(x0 + 2, y0 + 2, n, n, "#171219")
    c.rect(x0 + 2, y0 + n + 4, 2, 1, col("metal", 2))
    c.rect(x0 + n, y0 + n + 4, 2, 1, col("metal", 2))
    rnd = random.Random(2269)
    s = [[1 if rnd.random() < 0.5 else -1 for _ in range(n)] for _ in range(n)]
    def sweep():
        for _ in range(n * n):
            i, j = rnd.randrange(n), rnd.randrange(n)
            e = 2 * s[i][j] * (s[i - 1][j] + s[(i + 1) % n][j] + s[i][j - 1] + s[i][(j + 1) % n])
            if e <= 0 or rnd.random() < math.exp(-beta * e):
                s[i][j] *= -1
    for _ in range(60):
        sweep()
    pics = []
    while len(pics) < 9:
        sweep()
        up = sum(map(sum, s))
        if abs(up) > 0.45 * n * n:
            continue
        p = Canvas(W, H)
        for i in range(n):
            for j in range(n):
                if s[i][j] > 0:
                    p.put(x0 + 2 + j, y0 + 2 + i, "#e0693c" if L.phase != "day" else "#d85f38")
        pics.append(p)
    return sc.flip(pics, [0.9] * len(pics))


def lamp(c, L):
    lx, ly = LAMP
    on = L.lamp
    def col(ramp, idx):
        return lambda x, y: RAMPS[ramp][max(0, min(8, round(idx + (L.base * 0.55 if on else 0))))]
    g = col("green", 3.6), col("green", 5), col("green", 2.4)
    m = col("brass", 4), col("brass", 3)
    base = 106
    for y in range(ly - 5, base - 2):          # stem
        c.put(lx, y, m[0](0, 0))
        c.put(lx + 1, y, m[1](0, 0))
    c.rect(lx - 5, base - 3, 12, 1, m[0])
    c.rect(lx - 6, base - 2, 14, 2, m[1])
    rows = [(-4, 9), (-6, 13), (-8, 17), (-9, 19), (-10, 21), (-11, 23)]
    for i, (dx, w) in enumerate(rows):
        for k in range(w):
            tone = g[1] if k < w * 0.28 else g[2] if k > w * 0.74 else g[0]
            c.put(lx + dx + k, ly - 7 + i, tone(0, 0))
    c.rect(lx - 1, ly - 9, 4, 2, m[0])
    if on:
        c.rect(lx - 10, ly - 1, 21, 1, "#ffe9b0")
        c.rect(lx - 3, ly, 7, 2, "#fff6d8")
    else:
        c.rect(lx - 10, ly - 1, 21, 1, col("green", 1.5))
        c.rect(lx - 2, ly, 5, 2, col("paper", 6))


GRAIN = [(16, 104, 11), (70, 102, 22), (88, 109, 30), (150, 103, 14), (163, 108, 21), (196, 110, 26), (112, 104, 7),
         (228, 102, 5), (20, 111, 9), (186, 102, 3), (3, 101, 8)]


def desk(c, L, d):
    night = L.phase == "night"
    for y in range(99, H):
        for x in range(W):
            glow = 0.0
            if 74 <= x < 184 and y < 112 and night:       # the monitor lights the desk below it
                glow = 1.1 * (1 - abs(x - 129) / 60) * (1 - (y - 99) / 18)
            if GX + 8 <= x + (y - 99) < GX + GW - 4 and y < 112 and L.phase != "night" and d["sky"] in ("clear", "partly"):
                if not 196 <= x + (y - 99) < 201:
                    glow = 1.0                 # window light falling across the top
            grain = -1 if any(y == gy and gx <= x < gx + gn for gx, gy, gn in GRAIN) else 0
            if y == 99:
                idx = 4.0
            elif y < 112:
                idx = 5.0 + grain
            elif y == 112:
                idx = 7.0
            elif y < 116:
                idx = 5.0
            elif y == 116:
                idx = 1.6
            else:
                idx = 3.6
                for a, b in ((14, 88), (94, 168), (174, 248)):        # drawer fronts
                    if a <= x < b and y >= 118:
                        idx = 4.3 if y > 118 else 5.1
                        if x in (a, b - 1):
                            idx = 3
                if y >= 121 and min(abs(x - m) for m in (51, 131, 211)) < 5:
                    c.put(x, y, L.shade("brass", 4 if y == 121 else 3, x, y, soft=False))
                    continue
            c.put(x, y, L.shade("wood", idx + glow, x, y, soft=99 < y < 112))


def contact(c, L, x, y, w):
    """The dark line where a thing touches the desk."""
    c.rect(x, y, w, 1, lambda a, b: L.shade("wood", 3.4, a, b, soft=False))


SCR = (78, 40, 106, 50)       # monitor glass


def monitor(c, L):
    x, y, w, h = SCR
    def col(idx):
        return lambda a, b: L.shade("metal", idx, 150, 70, soft=False) if L.phase == "night" else L.shade("metal", idx, a, b, soft=False)
    c.rect(x - 3, y - 3, w + 6, h + 9, col(2.6))
    c.rect(x - 3, y - 3, w + 6, 1, col(4.4))
    c.rect(x - 3, y - 3, 1, h + 9, col(3.6))
    c.rect(x - 3, y + h + 5, w + 6, 1, col(1.4))
    c.rect(x - 1, y - 1, w + 2, h + 2, col(1))
    c.rect(x, y, w, h, "#0d1117")
    c.rect(x + w - 5, y + h + 3, 2, 1, "#7de8d6")
    mid = x + w // 2
    c.rect(mid - 6, y + h + 6, 12, 8, col(2))
    c.rect(mid - 6, y + h + 6, 12, 1, col(1))
    c.rect(mid - 6, y + h + 6, 2, 8, col(3))
    c.rect(mid - 17, y + h + 14, 34, 2, col(3.2))
    c.rect(mid - 17, y + h + 14, 34, 1, col(4.6))
    contact(c, L, mid - 18, y + h + 16, 36)


def screen(sc, log):
    """`git log`, one commit every few seconds: repository and date, then the message."""
    x, y, w, h = SCR
    cyan, text, muted, orange = "#58c4dc", "#dfe6e6", "#77828e", "#ff7a45"
    head = Canvas(W, H)
    hx = x + 3
    for s, tone in (("thaleo", cyan), ("~", muted), ("❯", orange), ("git log", text)):
        head.pixels(text_pixels(s, hx, y + 2), tone)
        hx += measure(s) + 3
    head.rect(x, y + 11, w, 1, "#1d2530")
    pane_y, pane_h = y + 12, h - 12
    sc.clip("log", x, pane_y, w, pane_h)

    entries, oy = [], 0
    for e in log:
        lines = wrap(clean(e["message"]), w - 10, 2)
        entries.append((oy, e, lines))
        oy += 8 * (1 + len(lines)) + 4
    total = oy
    body = Canvas(W, total + 400)
    for rep in range(0, 2):
        for top, e, lines in entries:
            t = top + rep * total
            if t > total + pane_h:
                continue
            tx, ty = x + 3, pane_y + 2 + t
            body.rect(tx, ty + 2, 2, 3, orange)
            body.pixels(text_pixels(e["repo"], tx + 5, ty), cyan)
            dw = measure(e["date"])
            if measure(e["repo"]) + dw + 14 < w:
                body.pixels(text_pixels(e["date"], x + w - 3 - dw, ty), muted)
            for i, ln in enumerate(lines):
                body.pixels(text_pixels(ln, tx + 5, ty + 8 * (i + 1)), text)
    hold, move = 3.6, 0.32
    cyc = (hold + move) * len(entries)
    fr, t = [], 0.0
    tops = [e[0] for e in entries] + [total]
    for a, b in zip(tops, tops[1:]):
        fr.append((100 * t / cyc, f"transform:translate(0,{-a}px)"))
        t += hold
        for s in range(1, 5):
            fr.append((100 * t / cyc, f"transform:translate(0,{-round(a + (b - a) * (1 - (1 - s / 5) ** 2))}px)"))
            t += move / 4
    k = sc.anim(cyc, fr)
    return paths(head.px) + f'<g clip-path="url(#log)"><g class="{k}">{paths(body.px)}</g></g>'


# mimo, as it looks in its own terminal: two mint eyes, nothing else
def _eye(c, x, y, w, h, tone="#7de8d6"):
    for j in range(h):
        cut = {0: 2, 1: 1, h - 2: 1, h - 1: 2}.get(j, 0)
        for i in range(cut, w - cut):
            c.put(x + i, y + j, tone)
    for p in ((1, 2), (2, 2), (1, 3), (2, 3)):
        c.put(x + p[0], y + p[1], "#d9fff6")


def mimo(sc, c, L, d):
    """mimo lives in a small terminal of its own. At night it sleeps, nightcap on."""
    x0, y0, w, h = 190, 72, 42, 30
    def col(idx, ramp="paper"):
        return lambda a, b: L.shade(ramp, idx, a, b, soft=False)
    for j in range(h):                         # the shell, with its corners cut
        cut = {0: 2, 1: 1, h - 1: 1}.get(j, 0)
        for i in range(cut, w - cut):
            idx = 6.2
            if j == 0 or i == cut:
                idx = 7.4
            elif i >= w - cut - 2 or j >= h - 2:
                idx = 4.6
            c.put(x0 + i, y0 + j, col(idx)(x0 + i, y0 + j))
    gx, gy, gw, gh = x0 + 4, y0 + 4, w - 9, 20
    c.rect(gx - 1, gy - 1, gw + 2, gh + 2, col(3.4))
    c.rect(gx, gy, gw, gh, "#14161c")
    for p in ((gx, gy), (gx + gw - 1, gy), (gx, gy + gh - 1), (gx + gw - 1, gy + gh - 1)):
        c.put(*p, col(3.4)(*p))
    for i in range(5):                         # vents, a knob, a light
        c.rect(x0 + 6 + 3 * i, y0 + h - 3, 2, 1, col(2.8))
    c.rect(x0 + w - 9, y0 + h - 4, 3, 2, col(4.6, "orange"))
    c.rect(x0 + 5, y0 + h, 5, 2, col(3))
    c.rect(x0 + w - 10, y0 + h, 5, 2, col(3))
    contact(c, L, x0 + 3, y0 + h + 2, w - 6)

    sc.clip("mimo", gx, gy, gw, gh)
    ex, ey = gx + 6, gy + (6 if d["sky"] == "snow" and d["phase"] != "night" else 4)
    asleep = d["phase"] == "night" and d.get("asleep", True)
    if asleep:
        lids = Canvas(W, H)
        for a in (ex - 1, ex + 12):
            for i in range(8):
                lids.put(a + i, ey + 9 + (1 if 0 < i < 7 else 0), "#7de8d6")
        cap = Canvas(W, H)
        cap.sprite(ex + 1, ey - 4, [
            "......nnNn..........",
            "....nnnnnNNnn.......",
            "...nnNNnnnnnNnnn....",
            "..nnnnNNnnnnnnNnn...",
            "..nNnnnnNNnnn..nnn..",
            ".nnNNnnnnnNnnn..npp.",
            ".tttttttttttttt.pppp",
            ".TTTTTTTTTTTTTT..pp.",
        ], {"n": "#4f6fb0", "N": "#8fb0dc", "t": "#f0e5c8", "T": "#b7aa8b", "p": "#f0e5c8"})
        k = sc.anim(4.8, [(0, "transform:translate(0,0)"), (46, "transform:translate(0,1px)")])
        art = f'<g class="{k}">{paths(lids.px)}{paths(cap.px)}</g>'
        zs = []
        for i, (zx, zy) in enumerate(((gx + 25, gy + 7), (gx + 27, gy + 3), (gx + 28, gy))):
            z = Canvas(W, H)
            for a, b in text_pixels("z", zx, zy - 1):
                z.put(a, b, "#53b3a5" if i else "#7de8d6")
            zs.append(z)
        art += sc.flip(zs + [Canvas(W, H)], [1.1, 1.1, 1.1, 1.5])
    else:
        opened, lid = Canvas(W, H), Canvas(W, H)
        for a in (ex, ex + 12):
            _eye(opened, a, ey, 8, 12)
            lid.rect(a - 1, ey + 7, 10, 1, "#7de8d6")
        wink = [0, 24, 51, 53.2, 82]
        shut, fr_o, fr_l = 1.7, [], []
        for i, t in enumerate(wink[1:]):
            fr_o += [(t, "opacity:0"), (t + shut, "opacity:1")]
            fr_l += [(t, "opacity:1"), (t + shut, "opacity:0")]
        o = sc.anim(9, [(0, "opacity:1")] + fr_o)
        s = sc.anim(9, [(0, "opacity:0")] + fr_l)
        look = sc.anim(18, [(0, "transform:translate(0,0)"), (14, "transform:translate(-3px,0)"),
                            (30, "transform:translate(-4px,1px)"), (38, "transform:translate(0,0)"),
                            (58, "transform:translate(3px,-2px)"), (76, "transform:translate(0,0)")])
        hat = ""
        if d["phase"] == "night":              # late, still up: lo-fi and headphones
            e = Canvas(W, H)
            e.sprite(ex - 4, ey - 3, [
                "......hhhhhhhhhhhhhhhh......", "...hhhHHHHHHHHHHHHHHHHhhh...", "..hh....................hh..",
                "..h......................h..", ".oo......................oo.", "ooo......................ooo",
                "oOo......................oOo", "oOo......................oOo", "oOo......................oOo",
                "ooo......................ooo", ".oo......................oo.",
            ], {"h": "#57626c", "H": "#78838a", "o": "#d85f38", "O": "#ffa871"})
            hat = paths(e.px)
        elif d["sky"] == "snow":
            e = Canvas(W, H)
            e.sprite(ex + 1, ey - 6, ["........ww........", ".......wwww.......", ".....rrrrrrrr.....",
                                      "...rrrRrrrRrrrr...", "..rrrRrrrRrrrrrr..", ".wwwwwwwwwwwwwwww.",
                                      ".WwWwWwWwWwWwWwWw."], {"r": "#d85f38", "R": "#ffa871", "w": "#f0e5c8", "W": "#b7aa8b"})
            hat = paths(e.px)
        art = (f'<g class="{look}"><g class="{o}">{paths(opened.px)}</g>'
               f'<g class="{s}" opacity="0">{paths(lid.px)}</g>{hat}</g>')
    return f'<g clip-path="url(#mimo)">{art}</g>'


def plant(c, L):
    """A snake plant at the end of the desk, in front of the glass."""
    def col(ramp, idx):
        return lambda x, y: L.shade(ramp, idx, x, y, soft=False)
    leaves = [  # root x, lean, height, width, tone
        (239, -6, 30, 4.4, -0.7), (247, 7, 33, 4.6, -0.7), (242, 1, 43, 5.2, -0.2), (238, -9, 20, 4.0, 0.2),
        (246, 3, 27, 4.8, 0.3), (242, -3, 24, 4.6, 0.6),
    ]
    for n, (rx, lean, ht, wd, tone) in enumerate(leaves):
        for s in range(ht):
            t = s / ht
            cx = rx + lean * t ** 1.6 + 0.8 * math.sin(3 * t + n)
            half = wd / 2 * (0.72 + 0.5 * math.sin(math.pi * min(1, t * 1.05))) * (1 if t < 0.72 else max(0.12, (1 - t) / 0.28))
            y = 91 - s
            a, b = math.floor(cx - half + 0.5), math.floor(cx + half + 0.5)
            for x in range(a, max(a + 1, b)):
                band = (s + (x % 3) + n * 2) % 7 < 2
                idx = 3.4 + tone - (0.9 if band else 0)
                if x == a or x == b - 1 and half > 1.2:
                    idx = 5.6 + tone * 0.6 if x == a else 4.8 + tone
                c.put(x, y, col("green", idx)(x, y))
    for j in range(15):                        # the pot
        inset = 0 if j < 4 else (j - 2) // 4
        for i in range(inset, 20 - inset):
            idx = 4.3 if i - inset > 2 else 5.2
            if i > 14 - inset // 2:
                idx = 3.3
            if j == 0:
                idx += 0.8
            if j == 4:
                idx = 2.6
            c.put(233 + i, 91 + j, col("orange", idx)(233 + i, 91 + j))
    contact(c, L, 236, 106, 14)


def mug(sc, c, L):
    """ζ on the mug, for the zeta function."""
    x0, y0 = 36, 97
    def col(ramp, idx):
        return lambda x, y: L.shade(ramp, idx, x, y, soft=False)
    c.rect(x0, y0, 11, 13, col("paper", 6.6))
    c.rect(x0, y0, 2, 13, col("paper", 7.8))
    c.rect(x0 + 9, y0, 2, 13, col("paper", 4.8))
    c.rect(x0, y0, 11, 1, col("paper", 8))
    c.rect(x0 + 1, y0 + 1, 9, 1, col("wood", 2.4))
    c.rect(x0 + 1, y0 + 12, 9, 1, col("paper", 4.2))
    for p in ((-1, 3), (-2, 3), (-3, 4), (-3, 5), (-3, 6), (-3, 7), (-2, 8), (-1, 8)):
        c.put(x0 + p[0], y0 + p[1], col("paper", 5.8)(x0 + p[0], y0 + p[1]))
    c.sprite(x0 + 3, y0 + 3, ["###.", ".#..", "#...", "#...", ".##.", "...#", "..#."], {"#": col("orange", 4.4)})
    contact(c, L, x0, y0 + 13, 11)
    steam = []
    for shape in (["..#..", ".#...", ".#...", "..#..", "...#.", "..#.."], [".#...", "..#..", "..#..", ".#...", ".#...", "..#.."],
                  ["...#.", "..#..", ".#...", ".#...", "..#..", "..#.."]):
        s = Canvas(W, H)
        s.sprite(x0 + 3, y0 - 8, shape, {"#": lambda x, y: L.shade("paper", 7.2 if L.phase == "day" else 6.2, x, y, soft=False)})
        steam.append(s)
    return f'<g opacity=".7">{sc.flip(steam, [0.8, 0.8, 0.8])}</g>'


def notebook(c, L):
    """Open notebook with a sketch of |ζ| and a pencil."""
    def col(ramp, idx):
        return lambda x, y: L.shade(ramp, idx, x, y, soft=False)
    for j in range(7):
        a, b = 5 - j // 2, 31 - j // 3
        c.rect(a, 102 + j, b - a, 1, col("paper", 7 if j else 7.8))
        mid = (a + b) // 2
        c.put(mid, 102 + j, col("paper", 4.6)(mid, 102 + j))
        if j in (1, 3, 5):
            for x in range(a + 3, mid - 2):
                if (x * 5 + j) % 11 > 2:
                    c.put(x, 102 + j, col("metal", 5)(x, 102 + j))
    for i, yy in enumerate((5, 4, 3, 1, 1, 2, 4, 5, 4, 2)):
        c.put(18 + i, 102 + yy, col("orange", 4)(18 + i, 102 + yy))
    c.rect(2, 109, 27, 1, col("wood", 3.4))


def draw(d):
    sc = Scene(W, H, d["label"])
    sc.clip("glass", GX, GY, GW, GH)
    dull, _, _ = _sky(d)
    L = Light(d["phase"], dull)
    outside(sc, d)
    c = Canvas(W, H)
    wall(c, L)
    window(c, L)
    x = shelf(c, L, d["languages"])
    chest(c, L, 62 if x < 61 else x + 1, 26)
    dot = poster(sc, c, L, 7, 43)
    panel = ising(sc, c, L, 78, 14)
    desk(c, L, d)
    monitor(c, L)
    lamp(c, L)
    contact(c, L, LAMP[0] - 6, 106, 14)
    notebook(c, L)
    steam = mug(sc, c, L)
    eyes = mimo(sc, c, L, d)
    plant(c, L)
    sc.add(c)
    for s in (dot, panel, steam, eyes, screen(sc, d["log"])):
        sc.add(s)
    return sc.render()
