#!/usr/bin/env python3
"""The engraving of Bond Paper: guilloche, the woven line work of share certificates and
banknotes, drawn from a few lines of trigonometry. Original work, no traced artwork.

  python3 tools/art.py        writes theme/art/*.svg and the watermark inside theme/userContent.css

Every round curve is r(t) = R + a*sin(n*t) + b*sin(2*n*t + phi), copied round its own period,
so the copies weave. Every band is the same idea unrolled along a straight line.
The method and the first drawings (the rosette and the ground) come from the author's earlier
look "Wertpapier". The files are checked in; run this only when a drawing changes.
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "theme" / "art"
GREEN, RED, PALE, PAPER = "#14553a", "#9c1d30", "#eaf5e6", "#fbfdf7"


def f(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def closed(points):
    """A closed smooth curve through the points: Catmull-Rom turned into cubic Beziers."""
    n, d = len(points), ""
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        if i == 0:
            d += f"M{f(p1[0])} {f(p1[1])}"
        d += (f"C{f(p1[0] + (p2[0] - p0[0]) / 6)} {f(p1[1] + (p2[1] - p0[1]) / 6)} "
              f"{f(p2[0] - (p3[0] - p1[0]) / 6)} {f(p2[1] - (p3[1] - p1[1]) / 6)} {f(p2[0])} {f(p2[1])}")
    return d + "Z"


def curve(R, a, n, b=0.0, phi=0.0, per=10):
    pts = []
    for i in range(n * per):
        t = 2 * math.pi * i / (n * per)
        r = R + a * math.sin(n * t) + b * math.sin(2 * n * t + phi)
        pts.append((r * math.cos(t), r * math.sin(t)))
    return closed(pts)


def family(id, R, a, n, copies, b=0.0, phi=0.0, per=10):
    """The curve once, then copies of it turned through one period: the weave."""
    out = f'<path id="{id}" d="{curve(R, a, n, b, phi, per)}"/>'
    for k in range(1, copies):
        out += f'<use href="#{id}" transform="rotate({f(360 / n / copies * k)})"/>'
    return out


def ring(r):
    return f'<circle r="{f(r)}"/>'


HAIR = "<style>path,circle,use{vector-effect:non-scaling-stroke}</style>"


def svg(body, box, size, extra=""):
    w, h = size
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" width="{w}" height="{h}"{extra}>'
            f"{body}</svg>\n")


def lines(body, stroke, opacity, width, hairline=True):
    return (f'<g fill="none" stroke="{stroke}" stroke-opacity="{opacity}" stroke-width="{width}">'
            f'{HAIR if hairline else ""}{body}</g>')


# ---------- the great rosette: rim, lace band, flower ----------

RIM = [ring(98.6), ring(97.4), family("k", 93.6, 2.6, 72, 2, per=6), ring(89.8), ring(89)]
KRANZ = [family("a", 79.5, 8.2, 24, 8), family("b", 79.5, 5.2, 24, 4, b=2.6, phi=math.pi / 2), ring(70), ring(69.2)]
BODY = [family("c", 48, 20, 12, 10), family("d", 48, 12.5, 16, 6, b=4), ring(26.6), ring(25.8),
        family("e", 16.5, 8, 10, 7), family("g", 5.6, 2.4, 6, 3, per=8)]
ROSETTE = "".join(RIM + KRANZ + BODY)

# The stamp by the date of a letter: open enough to stay clear at 150 px.
STAMP = "".join([ring(98.4), ring(95.6), family("a", 86, 6.4, 20, 4, per=8), ring(76.4), ring(74.6),
                 family("c", 52, 18.5, 10, 6, per=8), ring(29.5), family("e", 17, 8.5, 8, 4, per=8), ring(5)])

def ground():
    """The fine wave lattice printed under a certificate's text. One tile, 96 x 48."""
    W = 96

    def wave(amp, phase, y0):
        d = ""
        for x in range(-8, W + 9, 4):
            d += f"{'M' if x == -8 else 'L'}{x} {f(y0 + amp * math.sin(2 * math.pi * x / W + phase))}"
        return f'<path d="{d}"/>'
    body = ""
    for y0 in (0, 24, 48):
        for ph in (0, math.pi):
            body += wave(9, ph, y0)
    for y0 in (12, 36):
        for ph in (math.pi / 2, 3 * math.pi / 2):
            body += wave(9, ph, y0)
    return body


# ---------- bands: guilloche unrolled along a line ----------

def wave_path(length, y0, amp, period, phase, b=0.0, step=1.0, vertical=False):
    pts, x = [], -period
    while x <= length + period:
        y = y0 + amp * math.sin(2 * math.pi * x / period + phase) + b * math.sin(4 * math.pi * x / period + phase)
        pts.append((y, x) if vertical else (x, y))
        x += step
    return "<path d=\"M" + "L".join(f"{f(px)} {f(py)}" for px, py in pts) + "\"/>"


def ribbon(length=32, height=11):
    """A chain between two rules: the border of a certificate. Tiles along x every `length`.
    Three strands, wide enough to stay a chain on a plain screen at 1x."""
    mid, body = height / 2, ""
    for k in range(2):
        body += wave_path(length, mid, 3.1, 16, math.pi * k, step=0.5)
    for k in range(2):
        body += wave_path(length, mid, 1.5, 16, math.pi * k + math.pi / 2, step=0.5)
    body += f'<path d="M0 0.5H{length}M0 {height - 0.5}H{length}"/>'
    return body


def scallop(R, a, n, per=8):
    return curve(R, a, n, per=per)


def seal(fill, rim, inner, lace=None):
    """A notary's seal: a scalloped disc, one fine ring inside, optionally a lace band."""
    out = f'<path d="{scallop(46.4, 1.7, 28)}" fill="{fill}" stroke="{rim}" stroke-width="1" vector-effect="non-scaling-stroke"/>'
    out += f'<circle r="39.6" fill="none" stroke="{inner}" stroke-width="0.75" vector-effect="non-scaling-stroke"/>'
    if lace:
        out += lines(family("l", 33.4, 4.2, 20, 4, per=8) + ring(27.2), lace[0], lace[1], 0.75)
    return out


# ---------- the frame of a blank certificate, cut in nine for border-image ----------

def frame(cell=60):
    """Three by three cells. Corners carry a small rosette, edges a chain between rules."""
    size, mid = cell * 3, cell / 2
    chain = ""
    # one edge band, drawn along x at the top; the other three are the same, turned.
    band = ""
    for k in range(4):
        band += wave_path(cell, mid, 5.2, 15, 2 * math.pi * k / 4, step=0.75)
    for k in range(2):
        band += wave_path(cell, mid, 2.2, 7.5, math.pi * k, step=0.5)
    band += f'<path d="M0 {mid - 9}H{cell}M0 {mid + 9}H{cell}M0 {mid - 11.5}H{cell}M0 {mid + 11.5}H{cell}"/>'
    clip = f'<clipPath id="e"><rect width="{cell}" height="{cell}"/></clipPath>'
    edge = f'<g id="edge" clip-path="url(#e)">{band}</g>'
    chain += f'<g transform="translate({cell} 0)">{edge}</g>'
    chain += f'<g transform="translate({cell} {2 * cell})"><use href="#edge"/></g>'
    chain += f'<g transform="translate({cell} {cell}) rotate(90)"><use href="#edge"/></g>'
    chain += f'<g transform="translate({size} {cell}) rotate(90)"><use href="#edge"/></g>'
    # a corner: the rules turn, a rosette sits on the turn.
    r = 20.5
    rosette = family("p", r * 0.66, r * 0.26, 10, 6, per=8) + ring(r) + ring(r * 0.93) + family("q", r * 0.3, r * 0.14, 6, 3, per=8) + ring(r * 0.42)
    corner = (f'<g id="corner"><path d="M{cell} {mid - 9}H{mid - 9}V{cell}M{cell} {mid + 9}H{mid + 9}V{cell}'
              f'M{cell} {mid - 11.5}H{mid - 11.5}V{cell}M{cell} {mid + 11.5}H{mid + 11.5}V{cell}"/>'
              f'<circle cx="{mid}" cy="{mid}" r="{r + 1.5}" fill="{PAPER}" stroke="none"/>'
              f'<g transform="translate({mid} {mid})">{rosette}</g></g>')
    chain += corner
    chain += f'<use href="#corner" transform="translate({size} 0) scale(-1 1)"/>'
    chain += f'<use href="#corner" transform="translate(0 {size}) scale(1 -1)"/>'
    chain += f'<use href="#corner" transform="translate({size} {size}) scale(-1 -1)"/>'
    return clip + chain, size


def data_uri(text):
    """An SVG as a data: address a stylesheet can carry (a message may load nothing else)."""
    text = text.strip().replace('"', "'")
    for a, b in (("%", "%25"), ("#", "%23"), ("<", "%3C"), (">", "%3E")):
        text = text.replace(a, b)
    return f'url("data:image/svg+xml,{text}")'


def inline(sheet, name, value):
    """Puts a value between the markers /* name */ ... /* end name */ of a stylesheet."""
    path = OUT.parent / sheet
    text = path.read_text()
    a, b = f"/* {name} */", f"/* end {name} */"
    if a in text and b in text:
        path.write_text(text[:text.index(a) + len(a)] + " " + value + " " + text[text.index(b):])
        print(f"{sheet}: {name} {len(value) / 1024:.1f} KiB")


def write(name, text):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(text)
    print(f"{name:22} {len(text) / 1024:5.1f} KiB")


if __name__ == "__main__":
    box = "-100 -100 200 200"
    write("rosette-pale.svg", svg(lines(ROSETTE, PALE, 0.2, 0.9), box, (200, 200)))
    write("rosette-deep.svg", svg(lines(ROSETTE, GREEN, 0.26, 0.9), box, (200, 200)))
    write("stamp.svg", svg(lines(STAMP, "#a31f33", 0.5, 0.9), box, (200, 200)))
    write("grund.svg", svg(lines(ground(), GREEN, 0.075, 0.5, hairline=False), "0 0 96 48", (96, 48)))
    write("grund-pale.svg", svg(lines(ground(), PALE, 0.07, 0.5, hairline=False), "0 0 96 48", (96, 48)))
    write("ribbon.svg", svg(lines(ribbon(), GREEN, 0.42, 0.7, hairline=False), "0 0 32 11", (32, 11)))
    sbox = "-50 -50 100 100"
    write("seal-read.svg", svg(seal("#f2f6ec", "#9fb596", "#d3dfca"), sbox, (72, 72)))
    write("seal-unread.svg", svg(seal(GREEN, "#0d4430", "rgba(248,253,245,0.5)"), sbox, (72, 72)))
    write("seal-new.svg", svg(seal(RED, "#7c1425", "rgba(255,246,244,0.55)"), sbox, (72, 72)))
    write("seal-sender.svg", svg(seal(GREEN, "#0d4430", "rgba(248,253,245,0.55)", lace=(PALE, 0.5)), sbox, (96, 96)))
    body, size = frame()
    write("frame.svg", svg(lines(body, GREEN, 0.42, 0.7, hairline=False), f"0 0 {size} {size}", (size, size)))
    # last, because it shortens the numbers: the watermark of a plain-text letter
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")  # noqa: E731
    MARK = "".join([ring(98), ring(95), family("a", 84, 8, 16, 3, per=6), ring(72), family("c", 46, 21, 8, 5, per=6),
                    ring(21), family("e", 12, 6, 6, 3, per=6)])
    inline("userContent.css", "watermark", data_uri(svg(lines(MARK, GREEN, 0.13, 0.8), box, (200, 200))))
