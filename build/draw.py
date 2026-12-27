"""Draws the header and project cards.
    pip install fonttools brotli && python build/draw.py
"""
from math import sin, cos, pi, radians, hypot
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"
THEMES = {
    "dark": dict(ink="#f0f3f6", mute="#9aa4af", line="#3b444e", hot="#ff7a45", bg="#0d1117"),
    "light": dict(ink="#1b1f24", mute="#59636e", line="#c4cbd3", hot="#d1440c", bg="#ffffff"),
}
FONTS = {"head": TTFont(HERE / "fonts/barlow-condensed-latin-600-normal.woff2"),
         "body": TTFont(HERE / "fonts/barlow-latin-500-normal.woff2")}


def text(s, x, y, size, color, font="body", anchor="start"):
    """Text as outlines, so it looks the same on every machine."""
    f = FONTS[font]
    gs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f["head"].unitsPerEm
    names = [cmap[ord(c)] for c in s]
    width = sum(gs[n].width for n in names) * k
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for n in names:
        gs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += gs[n].width * k
    return f'<path fill="{color}" d="{pen.getCommands()}"/>'


def anim(attr, values, dur, extra=""):
    return f'<animate attributeName="{attr}" values="{";".join(map(str, values))}" dur="{dur}s" repeatCount="indefinite" {extra}/>'


def move(pts, dur, extra=""):
    v = ";".join(f"{x:.0f} {y:.0f}" if extra else f"{x:.1f} {y:.1f}" for x, y in pts)
    return f'<animateTransform attributeName="transform" type="translate" values="{v}" dur="{dur}s" repeatCount="indefinite" {extra}/>'


def keys(ts):
    return 'keyTimes="' + ";".join(f"{t:.3f}".rstrip("0").rstrip(".") or "0" for t in ts) + '"'


def save(name, theme, w, h, label, body):
    (OUT / f"{name}-{theme}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">{body}</svg>')


# ---- header: one swarm of dots that rebuilds itself into each project ------
def circle(x, y, r, n=40):
    return [(x + r * cos(2 * pi * i / n), y + r * sin(2 * pi * i / n)) for i in range(n + 1)]


def shapes():
    """Each shape is a list of polylines in a box about 240 wide, centred on 0,0."""
    cols = [(-105, 3), (-35, 4), (35, 4), (105, 2)]
    nodes = [[(x, (i - (n - 1) / 2) * 56) for i in range(n)] for x, n in cols]
    net = [circle(x, y, 11, 16) for c in nodes for x, y in c]
    net += [[a, b] for l, r in zip(nodes, nodes[1:]) for i, a in enumerate(l) for j, b in enumerate(r) if abs(a[1] - b[1]) < 60]
    aim = [circle(0, 0, 84), circle(0, 0, 40)] + [[(sx * 58, sy * 58), (sx * 116, sy * 116)] for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1))] + [circle(0, 0, 4, 8)]
    face = [[(sx * 112, sy * 70), (sx * 112, sy * 112), (sx * 70, sy * 112)] for sx in (1, -1) for sy in (1, -1)]
    face += [circle(0, 0, 78), circle(-28, -20, 9, 12), circle(28, -20, 9, 12), [(42 * cos(a), 14 + 34 * sin(a)) for a in [pi * i / 20 for i in range(21)]]]
    drone = []
    for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        drone += [circle(sx * 66, sy * 66, 48), circle(sx * 66, sy * 66, 7, 10), [(sx * 16, sy * 16), (sx * 58, sy * 58)]]
    drone += [[(-16, -24), (16, -24), (16, 24), (-16, 24), (-16, -24)]]
    sq = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r), (-r, -r)]
    chip = [sq(72), sq(38)]
    for p in range(-54, 55, 27):
        chip += [[(p, -80), (p, -110)], [(p, 80), (p, 110)], [(-80, p), (-110, p)], [(80, p), (110, p)]]

    def card(cx, cy, a):
        r = lambda x, y: (cx + x * cos(a) - y * sin(a), cy + x * sin(a) + y * cos(a))
        return [[r(*q) for q in [(-62, -84), (62, -84), (62, 84), (-62, 84), (-62, -84)]]], r
    c1, _ = card(-44, 4, radians(-14))
    c2, r = card(38, 4, radians(10))
    q = [(22 * cos(t), -26 + 22 * sin(t)) for t in [pi + 1.45 * pi * i / 20 for i in range(21)]] + [(0, 12), (0, 26)]
    return [net, aim, face, chip, c1 + c2 + [[r(*p) for p in q], [r(*p) for p in circle(0, 44, 3, 6)]], drone]


def sample(lines, n):
    segs = [(a, b, hypot(b[0] - a[0], b[1] - a[1])) for l in lines for a, b in zip(l, l[1:])]
    total, out, acc, i = sum(s[2] for s in segs), [], 0, 0
    for k in range(n):
        t = (k + .5) * total / n
        while acc + segs[i][2] < t:
            acc += segs[i][2]; i += 1
        a, b, l = segs[i]
        u = (t - acc) / l
        out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


def header(theme, c):
    N, cx, cy, hold, go = 300, 690, 135, 2.4, 1.1
    sets = [sample(s, N) for s in shapes()]
    paths = [[p] for p in sets[0]]
    for s in sets[1:]:                                  # pair each dot with a nearby target
        left = list(s)
        for p in paths:
            q = min(left, key=lambda t: hypot(t[0] - p[-1][0], t[1] - p[-1][1]))
            left.remove(q); p.append(q)
    n = len(sets); D = n * (hold + go)
    ts = [t for i in range(n) for t in (i / n, (i + hold / (hold + go)) / n)] + [1]
    out = []
    for i, p in enumerate(paths):
        pts = [(cx + x, cy + y) for x, y in p]
        seq = [q for q in pts for _ in (0, 1)] + [pts[0]]
        col = c["hot"] if i % 6 == 0 else c["ink"]
        out.append(f'<circle r="2.2" fill="{col}" transform="translate({pts[0][0]:.0f} {pts[0][1]:.0f})">'
                   + move(seq, D, keys(ts) + f' begin="-{(i * 37 % 100) / 250:.2f}s"') + "</circle>")
    save("header", theme, 840, 270, "Matt Kraus. AI models, games, hardware and the software in between.",
         text("Matt Kraus", 0, 140, 112, c["ink"], "head")
         + text("AI models, games, hardware", 2, 186, 26, c["mute"])
         + text("and the software in between.", 2, 219, 26, c["mute"]) + "".join(out))


# ---- project cards ---------------------------------------------------------
def card(name, theme, c, title, line, art):
    save(name, theme, 410, 200, f"{title}: {line}",
         f'<rect x=".75" y=".75" width="408.5" height="198.5" rx="8" fill="none" stroke="{c["line"]}" stroke-width="1.5"/>'
         + text(title, 20, 42, 31, c["ink"], "head") + text(line, 20, 67, 17.5, c["mute"]) + art)


def weights(theme, c):
    a = "".join(f'<rect x="{20 + i * 3.6:.1f}" y="{92 if i in (23, 29) else 102}" width="2" height="{86 if i in (23, 29) else 66}" '
                f'fill="{c["hot"] if i in (23, 29) else c["line"]}">{anim("opacity", (1, .3, 1), 3) if i in (23, 29) else ""}</rect>' for i in range(42))
    a += text("16.0%", 194, 139, 36, c["mute"], "head") + f'<path d="M277 127h22m-7-7l7 7-7 7" fill="none" stroke="{c["mute"]}" stroke-width="2.5"/>'
    a += text("29.1%", 309, 139, 42, c["hot"], "head") + text("tool tasks solved", 194, 165, 17, c["mute"])
    card("weights", theme, c, "Weight-Manipulation", "Fixed a small AI model that gives up too early", a)


def pablo(theme, c):
    steps, D = ["Route", "Write", "Check", "Judge", "You"], 9
    a = f'<path d="M42 122H368" stroke="{c["line"]}" stroke-width="3"/>'
    for i, s in enumerate(steps):
        x, t = 42 + i * 81.5, i * .2
        k = keys([0, max(t, .001), t + .02, t + .15, min(t + .2, .999), 1])
        a += (f'<circle cx="{x}" cy="122" r="13" fill="{c["line"]}"/><circle cx="{x}" cy="122" r="13" fill="{c["hot"]}" opacity="{int(i == 4)}">'
              + anim("opacity", (0, 0, 1, 1, 0, 0), D, k) + "</circle>" + text(s, x, 163, 17.5, c["ink"], anchor="middle"))
    card("pablo", theme, c, "Pablo", "A team of coding models on one home GPU", a)


def zombies(theme, c):
    D, a = 6, ""
    xs = (90, 205, 320)
    for i, x in enumerate(xs):                          # lurching figures, arms out
        t = i / 3 + .2
        k = keys([0, t, t + .02, t + .12, 1])
        a += (f'<g transform="translate({x} 0)"><g fill="none" stroke="{c["mute"]}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">'
              f'<path d="M0 126L-3 152M-3 152L-13 180M-3 152L10 180M-1 131L22 126M-1 135L24 138"/>'
              f'<animateTransform attributeName="transform" type="rotate" values="-5 0 180;6 0 180;-5 0 180" dur="{2.2 + i * .3}s" repeatCount="indefinite"/>'
              f'<circle cx="3" cy="108" r="6" fill="{c["mute"]}"/></g>'
              f'<circle cx="2" cy="110" r="15" fill="{c["hot"]}" opacity="0">{anim("opacity", (0, 0, 1, 0, 0), D, k)}</circle></g>')
    pts = [q for x in xs for q in ((x + 2, 110),) * 2] + [(xs[0] + 2, 110)]
    ts = [0, .24, .42, .57, .75, .92, 1]
    a += (f'<g transform="translate({xs[0] + 2} 110)" fill="none" stroke="{c["hot"]}" stroke-width="2.5">{move(pts, D, keys(ts))}'
          '<circle r="21"/><path d="M0-30V-13M0 30V13M-30 0H-13M30 0H13"/></g>')
    card("zombies", theme, c, "ZombiesOnRails", "Rail shooter in the browser, in Three.js", a)


def emotions(theme, c):
    D = 7.5
    moods = [("Engaged", "#2da44e", "M-15 10Q0 25 15 10", 0), ("Surprise", "#c69026", "M-7 14Q0 4 7 14", -6), ("Frustration", "#e5534b", "M-15 18Q0 5 15 18", 5)]
    a = f'<g transform="translate(118 133)"><circle r="36" fill="none" stroke="{c["ink"]}" stroke-width="3"/>'
    a += f'<circle cx="-12" cy="-7" r="3.5" fill="{c["ink"]}"/><circle cx="12" cy="-7" r="3.5" fill="{c["ink"]}"/></g>'
    for i, (s, col, mouth, brow) in enumerate(moods):
        t = i / 3
        k = keys([0, .333, .334, 1] if i == 0 else [0, t, t + .001, t + .333, min(t + .334, 1)] + ([1] if i == 1 else []))
        o = (1, 1, 0, 0) if i == 0 else (0, 0, 1, 1, 0) + ((0,) if i == 1 else ())
        a += (f'<g opacity="{int(i == 0)}">{anim("opacity", o, D, k)}<g transform="translate(118 133)" fill="none" stroke-linecap="round">'
              f'<path d="{mouth}M-18 {-18 - (brow == -6) * 5}L-7 {-18 + brow}M18 {-18 - (brow == -6) * 5}L7 {-18 + brow}" stroke="{c["ink"]}" stroke-width="3"/>'
              f'<rect x="-50" y="-48" width="100" height="96" rx="3" stroke="{col}" stroke-width="3.5"/></g>' + text(s, 194, 143, 32, col, "head") + "</g>")
    card("emotions", theme, c, "Emotion recognition", "Reads student engagement from a webcam", a)


def drone(theme, c):
    N, D, unit = 48, 11, 28
    t = [2 * pi * i / N for i in range(N + 1)]
    P = [(205 + 130 * sin(a), 102) for a in t]
    Q = [(205 + 129 * sin(a - .12), 102 + 2 * unit) for a in t]
    pair = list(zip(P, Q))
    cone = [f"M{x:.1f} {y:.1f}L{a - 34:.1f} {b - 12}L{a + 34:.1f} {b - 12}Z" for (a, b), (x, y) in pair]
    link = [f"M{a:.1f} {b:.1f}L{x:.1f} {y:.1f}" for (a, b), (x, y) in pair]
    a = f'<path d="{cone[0]}" fill="{c["hot"]}" opacity=".18">{anim("d", cone, D)}</path><path d="{link[0]}" stroke="{c["hot"]}" stroke-width="2" stroke-dasharray="4 4">{anim("d", link, D)}</path>'
    a += f'<g transform="translate({P[0][0]:.1f} {P[0][1]})">{move(P, D)}<ellipse rx="14" ry="7" fill="{c["mute"]}"/><circle r="6.5" fill="{c["ink"]}"/></g>'
    a += f'<g transform="translate({Q[0][0]:.1f} {Q[0][1]})">{move(Q, D)}' + "".join(f'<circle cx="{x}" cy="{y}" r="8" fill="none" stroke="{c["ink"]}" stroke-width="2.5"/>' for x in (-10, 10) for y in (-10, 10)) + f'<rect x="-4" y="-8" width="8" height="16" rx="2" fill="{c["hot"]}"/></g>'
    card("wavelock", theme, c, "Wavelock", "Indoor drone with hand and voice control, in build", a)


def study(theme, c):
    a = "".join(f'<path d="M20 {104 + i * 15}h{w}" stroke="{c["line"]}" stroke-width="5" stroke-linecap="round"/>' for i, w in enumerate((92, 78, 96, 60, 84)))
    a += f'<path d="M140 134h26m-8-8l8 8-8 8" fill="none" stroke="{c["mute"]}" stroke-width="2.5"/>'
    for i in range(3):                                  # cards flip one after another
        D, t = 6, i * .12
        k = keys([0, .1 + t, .14 + t, .18 + t, .72, .76, .8, 1])
        sc = '<animateTransform attributeName="transform" type="scale" values="1 1;1 1;.02 1;1 1;1 1;.02 1;1 1;1 1" dur="6s" repeatCount="indefinite" ' + k + "/>"
        kk = keys([0, .14 + t, .141 + t, .76, .761, 1])
        a += (f'<g transform="translate({218 + i * 69} 134)"><g>{sc}<rect x="-28" y="-38" width="56" height="76" rx="5" fill="{c["bg"]}" stroke="{c["ink"]}" stroke-width="2.5"/>'
              f'<g>{anim("opacity", (1, 1, 0, 0, 1, 1), D, kk)}{text("?", 0, 14, 42, c["mute"], "head", "middle")}</g>'
              f'<g opacity="0">{anim("opacity", (0, 0, 1, 1, 0, 0), D, kk)}<rect x="-28" y="-38" width="56" height="76" rx="5" fill="{c["hot"]}"/><path d="M-11 1l8 9L12-9" fill="none" stroke="{c["bg"]}" stroke-width="5"/></g></g></g>')
    card("study", theme, c, "Study Buddy", "Turns lectures into flashcards and quizzes", a)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for theme, colors in THEMES.items():
        for f in (header, weights, pablo, zombies, emotions, drone, study):
            f(theme, colors)
