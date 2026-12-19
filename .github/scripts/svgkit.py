"""Shared helpers for the profile SVGs: palette, embedded fonts, images.

GitHub shows README images through <img>, so an SVG cannot load web fonts or
external files. Fonts and art are therefore embedded as base64 data URIs, with
each font subset to the characters the SVG uses so files stay small.

Needs: fonttools, brotli (woff2), pillow (images, build_assets.py only).
"""
import base64
import io
import os
import re
from xml.sax.saxutils import escape

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FONTS = os.path.join(ROOT, "design", "fonts")
ART = os.path.join(ROOT, "design", "art")

# Portfolio palette (rithwik-portfolio, src/index.css)
INK = "#09090b"
PAPER = "#111113"
CHALK = "#fafafa"
MUTE = "#8e8e93"
HAIR = "#26262b"
SAKURA = "#f472b6"
BLUSH = "#fbcfe8"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

# family name used in SVG -> font file
FAMILIES = {
    "Anton": "Anton-Regular.ttf",
    "Instrument Serif": "InstrumentSerif-Regular.ttf",
    "Instrument Serif Italic": "InstrumentSerif-Italic.ttf",
    "JetBrains Mono": "JetBrainsMono.ttf",
    "Mrs Saint Delafield": "MrsSaintDelafield-Regular.ttf",
}
STACKS = {
    "display": "'Anton', Impact, sans-serif",
    "serif": "'Instrument Serif', Georgia, serif",
    "italic": "'Instrument Serif Italic', Georgia, serif",
    "mono": "'JetBrains Mono', ui-monospace, Menlo, monospace",
    "script": "'Mrs Saint Delafield', cursive",
}

_cache = {}


def _load_font(family):
    from fontTools.ttLib import TTFont

    if family not in _cache:
        font = TTFont(os.path.join(FONTS, FAMILIES[family]))
        if "fvar" in font:
            from fontTools.varLib import instancer

            font = instancer.instantiateVariableFont(font, {"wght": 400})
        buf = io.BytesIO()
        font.save(buf)
        _cache[family] = buf.getvalue()
    return _cache[family]


def _subset(family, chars):
    from fontTools import subset
    from fontTools.ttLib import TTFont

    font = TTFont(io.BytesIO(_load_font(family)))
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text=chars + " ")
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def _text_by_family(body):
    """Map each embedded family to the characters drawn with it."""
    from html import unescape

    used = {}
    for m in re.finditer(r'<text[^>]*class="([^"]*)"[^>]*>(.*?)</text>', body, re.S):
        classes, inner = m.group(1).split(), unescape(re.sub(r"<[^>]+>", "", m.group(2)))
        for cls, fam in (("display", "Anton"), ("serif", "Instrument Serif"),
                         ("italic", "Instrument Serif Italic"), ("mono", "JetBrains Mono"),
                         ("script", "Mrs Saint Delafield")):
            if cls in classes:
                used[fam] = used.get(fam, "") + inner
    return used


def svg(w, h, label, body, css="", defs=""):
    faces = []
    for fam, chars in sorted(_text_by_family(body).items()):
        chars = "".join(sorted(set(chars)))
        faces.append(f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{_subset(fam, chars)}) format('woff2');}}")
    base = f"""
    .display{{font-family:{STACKS['display']};}}
    .serif{{font-family:{STACKS['serif']};}}
    .italic{{font-family:{STACKS['italic']};}}
    .mono{{font-family:{STACKS['mono']};}}
    .script{{font-family:{STACKS['script']};}}
    .sans{{font-family:{SANS};}}
    @media (prefers-reduced-motion: reduce){{*{{animation:none!important;}}}}
"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">
<title>{escape(label)}</title>
<style>
{''.join(faces)}
{base}
{css}
</style>
<defs>
{defs}
</defs>
{body}
</svg>
"""


def t(x, y, text, cls="mono", size=11, fill=MUTE, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}"{extra}>{escape(str(text))}</text>')


def cross(x, y, s=6, color="#3a3a40"):
    return f'<path d="M{x - s} {y}H{x + s}M{x} {y - s}V{y + s}" stroke="{color}" stroke-width="1"/>'


def image_uri(name, max_w=None, fmt="WEBP", quality=82, bg=None):
    from PIL import Image

    im = Image.open(os.path.join(ART, name))
    if max_w and im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    if bg is not None:
        flat = Image.new("RGB", im.size, bg)
        flat.paste(im, mask=im.split()[-1] if im.mode == "RGBA" else None)
        im = flat
    buf = io.BytesIO()
    im.save(buf, fmt, quality=quality, method=6) if fmt == "WEBP" else im.save(buf, fmt, quality=quality)
    mime = "image/webp" if fmt == "WEBP" else "image/" + fmt.lower()
    return f"data:{mime};base64,{base64.b64encode(buf.getvalue()).decode()}", im.size
