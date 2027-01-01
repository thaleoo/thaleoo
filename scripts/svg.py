"""Pixel canvas and a writer for animated SVG that GitHub will show inside <img>.

No scripts, no fonts, no outside files: only <path> pixels and CSS keyframes.
"""


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = {}

    def put(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            if c is None:
                self.px.pop((x, y), None)
            else:
                self.px[x, y] = c

    def rect(self, x, y, w, h, c):
        for j in range(int(y), int(y + h)):
            for i in range(int(x), int(x + w)):
                self.put(i, j, c(i, j) if callable(c) else c)

    def sprite(self, x, y, rows, key):
        """Rows of characters; key maps a character to a colour (or a function)."""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in key:
                    c = key[ch]
                    self.put(x + i, y + j, c(x + i, y + j) if callable(c) else c)

    def pixels(self, pts, c):
        for x, y in pts:
            self.put(x, y, c)


def paths(px):
    """Turn {(x, y): colour} into one <path> per colour, built from merged rectangles."""
    by = {}
    for (x, y), c in px.items():
        by.setdefault(c, set()).add((x, y))
    out = []
    for c in sorted(by, key=lambda k: (-len(by[k]), k)):
        left = by[c]
        d = []
        for x, y in sorted(left, key=lambda p: (p[1], p[0])):
            if (x, y) not in left:
                continue
            w = 1
            while (x + w, y) in left:
                w += 1
            h = 1
            while all((x + i, y + h) in left for i in range(w)):
                h += 1
            for j in range(h):
                for i in range(w):
                    left.discard((x + i, y + j))
            d.append(f"M{x} {y}h{w}v{h}h-{w}z")
        out.append(f'<path fill="{c}" d="{"".join(d)}"/>')
    return "".join(out)


class Scene:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.css, self.defs, self.body = [], [], []
        self.n = 0

    def add(self, canvas_or_str):
        self.body.append(canvas_or_str if isinstance(canvas_or_str, str) else paths(canvas_or_str.px))

    def clip(self, name, x, y, w, h):
        self.defs.append(f'<clipPath id="{name}"><path d="M{x} {y}h{w}v{h}h-{w}z"/></clipPath>')

    def anim(self, seconds, frames, delay=0.0):
        """Frames: [(percent, css)], each held until the next one. Returns a class name."""
        self.n += 1
        k = f"a{self.n}"
        steps = "".join(f"{p:.4g}%{{{css}}}" for p, css in frames)
        self.css.append(f"@keyframes {k}{{{steps}}}")
        d = f" {delay:g}s" if delay else ""
        self.css.append(f".{k}{{animation:{k} {seconds:g}s step-end{d} infinite}}")
        return k

    def flip(self, pictures, times):
        """Flipbook: one picture at a time; the first one is what stays without animation."""
        total = sum(times)
        out, t = [], 0.0
        for i, (pic, dt) in enumerate(zip(pictures, times)):
            a, b = 100 * t / total, 100 * (t + dt) / total
            fr = []
            if a > 0:
                fr.append((0, "opacity:0"))
            fr.append((a, "opacity:1"))
            if b < 99.999:
                fr.append((b, "opacity:0"))
            k = self.anim(total, fr)
            hide = "" if i == 0 else ' opacity="0"'
            out.append(f'<g class="{k}"{hide}>{pic if isinstance(pic, str) else paths(pic.px)}</g>')
            t += dt
        return "".join(out)

    def render(self):
        css = "".join(self.css)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w * 4}" height="{self.h * 4}" role="img" aria-label="{self.label}" '
            f'shape-rendering="crispEdges"><style>{css}'
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
            f'<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>\n'
        )
