"""Shared drawing primitives for the self-contained README images."""

from pathlib import Path
from base64 import b64encode
from html import escape
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ICE = "#eff7ff"
BLUE = "#8bbaff"
MINT = "#73e4dc"


def data(path):
    return b64encode(path.read_bytes()).decode("ascii")


def font(name):
    encoded = data(ASSETS / "fonts" / (name + ".ttf"))
    return f"@font-face{{font-family:{name};src:url(data:font/ttf;base64,{encoded});font-weight:200 800}}"


FONTS = font("SpaceGrotesk")
CSS = """
text{font-family:SpaceGrotesk,Arial,sans-serif}
.mono{font-family:Consolas,'Liberation Mono',monospace;letter-spacing:1.5px}
.pulse{animation:pulse 2.8s ease-in-out infinite alternate}
@keyframes pulse{to{opacity:.23}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def txt(x, y, value, size, weight=600, color=ICE, style="", align="start", spacing=0):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" '
        f'class="{style}" text-anchor="{align}" letter-spacing="{spacing}">{escape(str(value))}</text>'
    )


def line(d, color="#426791", width=1.5, attr=""):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {attr}/>'


def box(x, y, w, h, r, fill, stroke="none", attr=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" {attr}/>'


def dot(x, y, r, fill, attr=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {attr}/>'


def group(x, y, inner, scale=1):
    return f'<g transform="translate({x} {y}) scale({scale})">{inner}</g>'


def write(name, w, h, title, art, css=""):
    frame = box(1, 1, w - 2, h - 2, 25, "none", "#294267", 'stroke-width="2"')
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<title>{escape(title)}</title><style>{FONTS}{css}{CSS}</style>
<defs><clipPath id="frame"><rect width="{w}" height="{h}" rx="26"/></clipPath></defs>
<g clip-path="url(#frame)">{art}</g>{frame}</svg>"""
    ElementTree.fromstring(svg)
    (ASSETS / (name + ".svg")).write_text(svg, encoding="utf-8", newline="\n")
