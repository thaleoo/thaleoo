"""A small proportional pixel font: 5 px capitals, 4 px lowercase, 8 px line."""

# Each glyph: (row where it starts, rows). Row 1 is the top of a capital, row 5 the baseline.
_G = {}


def _add(top, table):
    for entry in table.strip().split("\n"):
        ch, rows = entry.strip().split(" ", 1)
        _G[ch] = (top, rows.split("/"))


_add(1, """
A .#./#.#/###/#.#/#.#
B ##./#.#/##./#.#/##.
C .##/#../#../#../.##
D ##./#.#/#.#/#.#/##.
E ###/#../##./#../###
F ###/#../##./#../#..
G .###/#.../#.##/#..#/.###
H #.#/#.#/###/#.#/#.#
I #/#/#/#/#
J ..#/..#/..#/#.#/.#.
K #.#/#.#/##./#.#/#.#
L #../#../#../#../###
M #...#/##.##/#.#.#/#...#/#...#
N #..#/##.#/#.##/#..#/#..#
O .##./#..#/#..#/#..#/.##.
P ##./#.#/##./#../#..
Q .##./#..#/#..#/#.#./.#.#
R ##./#.#/##./#.#/#.#
S .##/#../.#./..#/##.
T ###/.#./.#./.#./.#.
U #.#/#.#/#.#/#.#/.##
V #.#/#.#/#.#/#.#/.#.
W #...#/#...#/#.#.#/##.##/#...#
X #.#/#.#/.#./#.#/#.#
Y #.#/#.#/.#./.#./.#.
Z ###/..#/.#./#../###
0 ###/#.#/#.#/#.#/###
1 .#/##/.#/.#/.#
2 ##./..#/.#./#../###
3 ##./..#/.#./..#/##.
4 #.#/#.#/###/..#/..#
5 ###/#../##./..#/##.
6 .##/#../###/#.#/###
7 ###/..#/.#./.#./.#.
8 ###/#.#/###/#.#/###
9 ###/#.#/###/..#/##.
b #../##./#.#/#.#/##.
d ..#/.##/#.#/#.#/.##
f .#/#./##/#./#.
h #../##./#.#/#.#/#.#
i #/./#/#/#
k #../#.#/##./##./#.#
l #/#/#/#/#
t #./##/#./#./.#
! #/#/#/./#
? ##./..#/.#./.../.#.
/ ..#/..#/.#./#../#..
\\ #../#../.#./..#/..#
( .#/#./#./#./.#
) #./.#/.#/.#/#.
[ ##/#./#./#./##
] ##/.#/.#/.#/##
' #/#
" #.#/#.#
# .#.#./#####/.#.#./#####/.#.#.
% #.#/..#/.#./#../#.#
$ .##/##./.#./.##/##.
& .#../#.#./.#../#.#./.#.#
@ .##./#.##/#.##/#.../.##.
| #/#/#/#/#
""")
_add(2, """
a .##/#.#/#.#/.##
c .##/#../#../.##
e .#./###/#../.##
g .##/#.#/#.#/.##/..#/##.
m ####./#.#.#/#.#.#/#.#.#
n ##./#.#/#.#/#.#
o .#./#.#/#.#/.#.
p ##./#.#/#.#/##./#../#..
q .##/#.#/#.#/.##/..#/..#
r #.#/##./#../#..
s .##/##./.##/##.
u #.#/#.#/#.#/.##
v #.#/#.#/#.#/.#.
w #.#.#/#.#.#/#.#.#/.#.#.
x #.#/.#./.#./#.#
y #.#/#.#/#.#/.##/..#/##.
z ###/.#./#../###
: #/././#
; .#/../../.#/#.
+ .../.#./###/.#.
* #.#/.#./#.#
< ..#/.#./#../.#./..#
> #../.#./..#/.#./#..
« .#.#/#.#./#.#./.#.#
» #.#./.#.#/.#.#/#.#.
❯ #../.#./..#/.#./#..
""")
_add(3, """
- ###
– ###
— ####
= ###/.../###
~ .#.#/#.#.
· #
""")
_add(5, """
. #
, .#/#.
_ ###
… #.#.#
""")
_G["j"] = (1, [".#", "..", ".#", ".#", ".#", "#."])
_G[" "] = (1, [".."])
_G["’"] = _G["'"]
_G["¿"] = (1, [".#.", "...", ".#.", "#..", ".##"])
_G["¡"] = (1, ["#", ".", "#", "#", "#"])

_BASE = dict(zip("áéíóúüñÁÉÍÓÚÑàèòçãõâêôäö", "aeiouunAEIOUNaeocaoaeoao"))


def glyph(ch):
    """Pixels of one character as (width, [(x, y), ...]) in an 8 px tall cell."""
    base = _BASE.get(ch, ch)
    top, rows = _G.get(base) or _G.get(base.lower()) or _G["?"]
    px = [(x, top + y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#"]
    w = max(len(r) for r in rows)
    if base != ch:
        if base == "i":                      # the accent takes the place of the dot
            px = [p for p in px if p[1] != 1]
            w = 2
            px += [(1, 0), (0, 1)]
        elif ch in "ñãõÑ":
            px += [(0, 0), (1, 0), (2, 0)]
        elif ch in "üäö":
            px += [(0, 0), (2, 0)]
        elif ch == "ç":
            px += [(1, 6)]
        else:
            px += [(2, 0), (1, 1)] if base.islower() else [(2, 0)]
    return w, px


def clean(text):
    """Drop what the font cannot draw, such as emoji."""
    return " ".join("".join(c for c in text if c in _G or c in _BASE or c.isspace()).split()) or "…"


def measure(text):
    return sum(glyph(c)[0] + 1 for c in text) - 1 if text else 0


def text_pixels(text, x=0, y=0):
    out = []
    for c in text:
        w, px = glyph(c)
        out += [(x + a, y + b) for a, b in px]
        x += w + 1
    return out


def wrap(text, width, max_lines):
    """Break text to a pixel width; the last line ends in an ellipsis if it does not fit."""
    lines, cur = [], ""
    for word in text.split():
        while measure(word) > width:         # a word longer than the line
            k = len(word)
            while measure(word[:k]) > width:
                k -= 1
            word = word[:k]
        trial = f"{cur} {word}".strip()
        if measure(trial) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    if len(lines) > max_lines:
        last = lines[max_lines - 1]
        while measure(last + "…") > width or last.endswith((" ", ",", ":", ".")):
            last = last[:-1]
        lines = lines[:max_lines - 1] + [last + "…"]
    return lines
