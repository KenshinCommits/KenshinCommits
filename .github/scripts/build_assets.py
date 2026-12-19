#!/usr/bin/env python3
"""Build the static profile SVGs in assets/ from design/ (fonts + portfolio art).

Run locally after changing copy or design:
    pip install fonttools brotli pillow
    python .github/scripts/build_assets.py

Every animation is CSS with `animation-fill-mode: both` on a final state that
equals the static one, so renderers without animation still show the full art.
"""
import os
import random

from svgkit import (BLUSH, CHALK, HAIR, INK, MUTE, PAPER, ROOT, SAKURA, cross,
                    image_uri, svg, t)

OUT = os.path.join(ROOT, "assets")
W = 900

PETAL = ('<path id="petal" d="M0 0C3-5 9-7 13-4C15-2 14 1 13 2C9 6 3 5 0 0Z" fill="url(#petalg)"/>'
         '<linearGradient id="petalg" x1="0" y1="0" x2="1" y2="1">'
         f'<stop offset="0" stop-color="{BLUSH}"/><stop offset="1" stop-color="{SAKURA}"/></linearGradient>')


def petals(n, w, h, seed, scale=(0.6, 1.2), dur=(9, 16), opacity=0.85):
    """Falling petals: outer <g> drifts down + sways, inner <use> spins."""
    rnd = random.Random(seed)
    css, els = [], []
    for i in range(n):
        x0 = rnd.uniform(0, w)
        drift = rnd.uniform(-160, 60)
        d = rnd.uniform(*dur)
        delay = -rnd.uniform(0, d)
        s = rnd.uniform(*scale)
        spin = rnd.choice([1, -1]) * rnd.uniform(240, 540)
        css.append(
            f"@keyframes f{seed}_{i}{{0%{{transform:translate({x0:.0f}px,-30px)}}"
            f"50%{{transform:translate({x0 + drift * 0.4 + rnd.uniform(-30, 30):.0f}px,{h * 0.5:.0f}px)}}"
            f"100%{{transform:translate({x0 + drift:.0f}px,{h + 30}px)}}}}"
            f".f{seed}_{i}{{animation:f{seed}_{i} {d:.1f}s linear {delay:.1f}s infinite}}"
            f"@keyframes s{seed}_{i}{{to{{transform:rotate({spin:.0f}deg) scale({s:.2f})}}}}"
            f".s{seed}_{i}{{transform:scale({s:.2f});transform-box:fill-box;transform-origin:center;"
            f"animation:s{seed}_{i} {d / 2:.1f}s ease-in-out {delay:.1f}s infinite alternate}}")
        # static fallback position: scattered across the canvas
        els.append(f'<g class="f{seed}_{i}" transform="translate({x0:.0f} {rnd.uniform(0, h):.0f})" opacity="{opacity * rnd.uniform(0.5, 1):.2f}">'
                   f'<use href="#petal" class="s{seed}_{i}"/></g>')
    return "\n".join(css), "\n".join(els)


# ---------------------------------------------------------------- hero
# The portfolio's own hero: pagoda line-art scene, drifting clouds, twinkling stars,
# the glass headline panel and the handwritten signature (src/components/Hero.tsx).
SCENE_W, SCENE_H = 2678, 1342
CLOUDS = {"cloud-1": (359, 222, 334, 124), "cloud-2": (1042, 103, 277, 106),
          "cloud-3": (2054, 251, 252, 104), "cloud-4": (2538, 271, 140, 95)}
STARS = [(420, 210, CHALK), (880, 330, CHALK), (1300, 140, SAKURA), (2020, 120, CHALK), (2390, 180, SAKURA), (760, 470, CHALK)]


def hero():
    w, h = 1200, 640
    k = w / SCENE_W
    sy = h - SCENE_H * k  # scene sits on the bottom edge, like xMidYMax
    scene, _ = image_uri("hero-scene-dark.webp", max_w=1500, quality=74)
    pcss, pels = petals(10, w, h, 1, scale=(0.6, 1.1), dur=(10, 17), opacity=.8)

    clouds, ccss = [], []
    for i, (name, (x, y, cw, ch)) in enumerate(CLOUDS.items()):
        uri, _ = image_uri(f"{name}-dark.webp")
        dx = 22 if i % 2 == 0 else -18
        ccss.append(f"@keyframes c{i}{{0%,100%{{transform:translateX(0)}}50%{{transform:translateX({dx}px)}}}}"
                    f".c{i}{{animation:c{i} {14 + i * 3}s ease-in-out infinite}}")
        clouds.append(f'<g class="c{i}"><image href="{uri}" x="{x * k:.1f}" y="{sy + y * k:.1f}" width="{cw * k:.1f}" height="{ch * k:.1f}"/></g>')

    stars = "".join(f'<circle class="tw" style="animation-delay:{i * .4:.1f}s" cx="{x * k:.1f}" cy="{sy + y * k:.1f}" r="1.6" fill="{c}"/>'
                    for i, (x, y, c) in enumerate(STARS))

    # signature: outline writes in, ink fills, swash sweeps under, caption rises
    cx, cy = 600, 420
    css = pcss + "".join(ccss) + f"""
@keyframes tw{{0%,100%{{opacity:1}}50%{{opacity:.15}}}}
.tw{{animation:tw 3.2s ease-in-out infinite}}
@keyframes write{{0%{{stroke-dashoffset:2600;fill-opacity:0}}28%{{stroke-dashoffset:0;fill-opacity:0}}38%,100%{{stroke-dashoffset:0;fill-opacity:1}}}}
.sig{{stroke-dasharray:2600;animation:write 9s cubic-bezier(.45,0,.3,1) infinite}}
@keyframes swash{{0%,30%{{stroke-dashoffset:1}}42%,100%{{stroke-dashoffset:0}}}}
.swash{{stroke-dasharray:1;animation:swash 9s ease-out infinite}}
@keyframes cap{{0%,40%{{opacity:0;transform:translateY(8px)}}48%,100%{{opacity:1;transform:none}}}}
.cap{{animation:cap 9s ease-out infinite}}
@keyframes cue{{0%{{transform:translateY(-100%)}}100%{{transform:translateY(200%)}}}}
.cue{{animation:cue 2.2s ease-in-out infinite}}
@keyframes drift{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(-6px,-3px)}}}}
.scene{{animation:drift 16s ease-in-out infinite}}
"""
    defs = f"""{PETAL}
<clipPath id="frame"><rect width="{w}" height="{h}" rx="18"/></clipPath>
<linearGradient id="fadeB" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{INK}"/><stop offset=".55" stop-color="{INK}" stop-opacity=".7"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></linearGradient>
<radialGradient id="dim" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{INK}" stop-opacity=".72"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>
"""
    cap = "FULL-STACK & SYSTEMS ENGINEER"
    capw = len(cap) * 8.9 + 52
    body = f"""<g clip-path="url(#frame)">
<rect width="{w}" height="{h}" fill="{INK}"/>
{stars}
{''.join(clouds)}
<g class="scene"><image href="{scene}" x="-6" y="{sy:.1f}" width="{w + 12}" height="{SCENE_H * k * (w + 12) / w:.1f}"/></g>
<rect x="0" y="{h - 150}" width="{w}" height="150" fill="url(#fadeB)"/>
{pels}

<line x1="40" x2="{w - 40}" y1="64" y2="64" stroke="#ffffff" stroke-opacity=".1"/>
<g class="hud">
{t(40, 42, "(01) // HELLO, I'M", size=11, fill=SAKURA, extra=' letter-spacing="2"')}
{t(w / 2, 42, "RITHWIK CHENDRA THUMMANAPALLY", size=13, fill=CHALK, anchor="middle", extra=' letter-spacing="4.5"')}
{t(w - 40, 42, "CS @ MLRIT '29 · MENTOR @ CIE", size=11, anchor="end", extra=' letter-spacing="2"')}
</g>

<ellipse cx="{cx}" cy="{cy - 10}" rx="380" ry="140" fill="url(#dim)"/>
<text class="script sig" x="{cx}" y="{cy}" font-size="170" text-anchor="middle" fill="{CHALK}" stroke="{CHALK}" stroke-width="1.2">Rithwik</text>
<path class="swash" pathLength="1" d="M{cx - 150} {cy + 28} C{cx - 48} {cy + 14} {cx + 84} {cy + 13} {cx + 192} {cy + 24} C{cx + 216} {cy + 26} {cx + 228} {cy + 31} {cx + 222} {cy + 35}" fill="none" stroke="{SAKURA}" stroke-width="2.2" stroke-linecap="round"/>
<g class="cap">
<rect x="{cx - capw / 2:.0f}" y="{cy + 50}" width="{capw:.0f}" height="34" rx="17" fill="{INK}" fill-opacity=".8" stroke="{SAKURA}" stroke-opacity=".3"/>
{t(cx, cy + 72, cap, size=13, fill=SAKURA, anchor="middle", extra=' letter-spacing="2.3" font-weight="500"')}
</g>

<line x1="40" x2="{w - 40}" y1="{h - 52}" y2="{h - 52}" stroke="#ffffff" stroke-opacity=".1"/>
{t(40, h - 22, "RITHWIK.DEV", size=11, fill=CHALK, extra=' letter-spacing="2"')}
<svg x="{w / 2 - 34:.0f}" y="{h - 37}" width="1" height="20" overflow="hidden"><rect width="1" height="20" fill="#ffffff" fill-opacity=".15"/><rect class="cue" width="1" height="10" fill="{CHALK}"/></svg>
{t(w / 2 - 22, h - 22, "SCROLL", size=11, extra=' letter-spacing="2"')}
{t(w - 40, h - 22, "@KENSHINCOMMITS", size=11, anchor="end", extra=' letter-spacing="2"')}
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="17.5" fill="none" stroke="#ffffff" stroke-opacity=".1"/>
</g>"""
    return svg(w, h, "Rithwik Chendra Thummanapally (@KenshinCommits), Full-Stack & Systems Engineer. "
               "CS undergrad at MLRIT and student mentor at CIE.", body, css, defs)


# ---------------------------------------------------------------- section header
def header(num, label, title, note, seed):
    h = 120
    bloom, (bw, bh) = image_uri("bloom-right-4.webp", max_w=180)
    css = f"""
@keyframes slide{{0%{{transform:translateX(0)}}100%{{transform:translateX({W - 60}px)}}}}
.dot{{animation:slide 7s cubic-bezier(.6,0,.4,1) infinite alternate}}
@keyframes sway{{0%,100%{{transform:rotate(-2deg)}}50%{{transform:rotate(2.5deg)}}}}
.bloom{{transform-box:fill-box;transform-origin:top right;animation:sway 6s ease-in-out infinite}}
"""
    body = f"""<rect width="{W}" height="{h}" fill="{INK}" fill-opacity="0"/>
{t(0, 34, f"({num:02d}) // {label.upper()}", size=12, fill=SAKURA, extra=' letter-spacing="1.6"')}
{t(0, 84, title, cls="serif", size=44, fill=CHALK)}
{t(W - 120, 34, note.upper(), size=11, anchor="end", extra=' letter-spacing="1.4"')}
<image class="bloom" href="{bloom}" x="{W - 100}" y="0" width="100" height="{round(100 * bh / bw)}" opacity=".9"/>
<line x1="0" x2="{W}" y1="{h - 10}" y2="{h - 10}" stroke="#ffffff" stroke-opacity=".12"/>
<g class="dot"><circle cx="30" cy="{h - 10}" r="3" fill="{SAKURA}"/></g>"""
    return svg(W, h, f"{num:02d} {label}: {title}", body, css)


CARD_CSS = f"""
@keyframes dash{{to{{stroke-dashoffset:-20}}}}
.dash{{animation:dash 1.4s linear infinite}}
@keyframes glow{{0%,100%{{stroke-opacity:.12}}50%{{stroke-opacity:.42}}}}
.edge{{animation:glow 5s ease-in-out infinite}}
@keyframes blink{{0%,100%{{opacity:1}}50%{{opacity:.2}}}}
.blink{{animation:blink 1.8s ease-in-out infinite}}
"""


def pills(x, y, tags, maxw):
    out, cx, cy = [], x, y
    for tag in tags:
        wpx = len(tag) * 6.9 + 20
        if cx + wpx > x + maxw:
            cx, cy = x, cy + 34
        out.append(f'<rect x="{cx}" y="{cy}" width="{wpx:.0f}" height="24" rx="12" fill="none" stroke="#ffffff" stroke-opacity=".16"/>')
        out.append(t(cx + wpx / 2, cy + 16, tag, size=11, fill=CHALK, anchor="middle"))
        cx += wpx + 8
    return "".join(out), cy + 24


def badge(x, y, text):
    wpx = len(text) * 7.4 + 34
    return (f'<rect x="{x - wpx}" y="{y}" width="{wpx:.0f}" height="26" rx="13" fill="{SAKURA}" fill-opacity=".08" stroke="{SAKURA}" stroke-opacity=".6"/>'
            f'<circle class="blink" cx="{x - wpx + 14}" cy="{y + 13}" r="3" fill="{SAKURA}"/>'
            + t(x - wpx + 24, y + 17.5, text, size=11, fill=CHALK, extra=' letter-spacing="1"'))


def wrap(text, n):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        if len(cur) + len(wd) + 1 > n:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    return lines + [cur]


SHADE = ('<linearGradient id="shade" x1="0" y1="0" x2="0" y2="1">'
         '<stop offset="0" stop-color="#000" stop-opacity=".75"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>')


def shot(p, x, y, w, h, label_size=9, label=True):
    """Screenshot of the live site (or a diagram), cover-fitted into a framed box."""
    uri, _ = image_uri(f"shot-{p['slug']}.webp", max_w=800, quality=78)
    return (f'<clipPath id="s"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/></clipPath>'
            f'<g clip-path="url(#s)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{INK}"/>'
            f'<image href="{uri}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"/>'
            + (f'<rect x="{x}" y="{y}" width="{w}" height="38" fill="url(#shade)"/>' if label else '') + '</g>'
            f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="6" fill="none" stroke="#ffffff" stroke-opacity=".12"/>'
            + (t(x + 12, y + 22, "PREVIEW // " + p["kind"].upper(), size=label_size, fill=CHALK, extra=' letter-spacing="1.2" opacity=".85"') if label else ''))


def card_feature(p):
    css = CARD_CSS
    pw = 436  # preview is 436 x 272 (16:10) at the minimum card height
    tx = pw + 40
    lines = wrap(p["desc"], 46)
    tags, end = pills(tx, 168 + len(lines) * 21 + 14, p["tags"], W - tx - 24)
    h = max(14 + 272 + 52, end + 30)
    desc = "".join(t(tx, 168 + i * 21, ln, cls="sans", size=14, fill="#b4b4ba") for i, ln in enumerate(lines))
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{h}" rx="16"/></clipPath>{SHADE}</defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="{PAPER}"/>
{shot(p, 14, 14, pw, 272, label=False)}
{t(16, h - 22, "PREVIEW // " + p["kind"].upper(), size=10, extra=' letter-spacing="1.2"')}
{t(pw + 14, h - 16, p["n"], cls="display", size=40, fill="#ffffff", anchor="end", extra=' fill-opacity=".1"')}
{t(W - 30, 250, p["jp"], cls="jp", size=120, fill=SAKURA, anchor="end", extra=' opacity=".06" font-family="Hiragino Mincho ProN, Yu Mincho, Noto Serif JP, serif"')}
{t(tx, 50, f"({p['n']}) // {p['eyebrow'].upper()}", size=11, fill=SAKURA, extra=' letter-spacing="1.3"')}
{t(tx - 2, 116, p["title"], cls="serif", size=50, fill=CHALK)}
{desc}
{tags}
{badge(W - 26, 64, p["cta"])}
<rect class="edge" x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="{SAKURA}"/>
</g>"""
    return svg(W, h, f"{p['title']}: {p['desc']} Stack: {', '.join(p['tags'])}.", body, css)


def card_small(p):
    w = 440
    ih = 258  # 412 x 258 is 16:10
    lines = wrap(p["desc"], 52)
    y0 = 14 + ih
    h = y0 + 128 + len(lines) * 19
    desc = "".join(t(26, y0 + 98 + i * 19, ln, cls="sans", size=13, fill="#b4b4ba") for i, ln in enumerate(lines))
    body = f"""<defs><clipPath id="c"><rect width="{w}" height="{h}" rx="14"/></clipPath>{SHADE}</defs>
<g clip-path="url(#c)">
<rect width="{w}" height="{h}" fill="{PAPER}"/>
{shot(p, 14, 14, w - 28, ih, label=False)}
{t(26, y0 + 34, f"({p['n']}) // {p['eyebrow'].upper()}", size=10, fill=SAKURA, extra=' letter-spacing="1.2"')}
{t(24, y0 + 74, p["title"], cls="serif", size=38, fill=CHALK)}
{desc}
{t(26, h - 22, "  ·  ".join(p["tags"]), size=11, fill=MUTE)}
{badge(w - 20, y0 + 50, p["cta"])}
<rect class="edge" x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="13.5" fill="none" stroke="{SAKURA}"/>
</g>"""
    return svg(w, h, f"{p['title']}: {p['desc']} Stack: {', '.join(p['tags'])}.", body, CARD_CSS)


FEATURED = [
    dict(slug="synthora", n="01", title="Synthora", jp="合成", kind="data lab", cta="LIVE ↗",
         eyebrow="Built in 24h · Convergence 2K26 · VNR VJIET",
         desc="Clinical synthetic data lab, designed and shipped inside a 24-hour hackathon. A multi-stage ML "
              "pipeline learns relationships in small patient samples and generates calibrated, privacy-safe cohorts.",
         tags=["Python", "Pandas", "Scikit-learn", "FastAPI", "React", "TypeScript"]),
    dict(slug="equinox", n="02", title="The Equinox 2.0", jp="春分", kind="live event", cta="LIVE ↗",
         eyebrow="CIE MLRIT · E-Summit 2026",
         desc="Website and slot booking for MLRIT's Equinox festival. I built the scroll-journey landing page, "
              "planet and SVG animations, registration flows, and the booking database with row-level security.",
         tags=["Next.js", "GSAP", "Three.js", "Supabase", "PostgreSQL"]),
    dict(slug="fizzi", n="03", title="Fizzi", jp="泡", kind="3D commerce", cta="LIVE ↗",
         eyebrow="Full-stack · 3 apps · one API",
         desc="Platform for a craft soda brand: a 3D animated storefront, a CRM dashboard with lead scoring, "
              "and an AI voice sales agent, all on one shared REST API.",
         tags=["Next.js", "React", "TypeScript", "Express", "MongoDB", "Socket.IO"]),
]
SMALL = [
    dict(slug="sartorial", n="04", title="Sartorial", kind="AI styling", cta="LIVE ↗", eyebrow="2nd Runner Up · Project Expo",
         desc="AI fashion platform: Style DNA feed, a streaming Llama 3.3 stylist and WebAR try-on.",
         tags=["React", "TypeScript", "Supabase"]),
    dict(slug="cube", n="05", title="Cube Solver", kind="3D solver", cta="LIVE ↗", eyebrow="3D · algorithms",
         desc="Paint a real Rubik's Cube in 3D, validate it, then follow an animated two-phase solution.",
         tags=["Three.js", "TypeScript", "Kociemba"]),
    dict(slug="sovra", n="06", title="SOVRA", kind="agentic AI", cta="REPO ↗", eyebrow="Smart India Hackathon · SIH26117",
         desc="Air-gapped agentic AI workbench: local RAG on Qdrant and a model router on Ollama.",
         tags=["Python", "FastAPI", "Ollama", "Qdrant"]),
]


# ---------------------------------------------------------------- stack
STACK = ["TypeScript", "React", "Next.js", "Python", "FastAPI", "Java", "PostgreSQL", "Supabase", "Tailwind CSS", "GSAP"]
ALSO = "Scikit-learn · Pandas · Three.js · Electron · Ollama · Docker · C · UI/UX · Git & Linux · Vercel"


def corner_sprig(art, aw, ah, sw=460):
    """The site's CornerGrow: the sprig's trunk (top-centre of the art) is pinned to the
    card's top-right corner; it unfurls from a tight bud, swings down into place, then sways.
    SMIL with fill="freeze", so renderers without animation show the settled pose."""
    sh = sw * ah / aw
    tx, ty = sw * 0.5, sh * 0.014  # trunk point inside the art, as on the site
    ease = 'calcMode="spline" keyTimes="0;1" keySplines=".2 .8 .2 1"'
    return f"""<g transform="translate({W} 0)">
<g transform="rotate(48)"><animateTransform attributeName="transform" type="rotate" values="92;48" dur="2.6s" fill="freeze" {ease}/>
<g><animateTransform attributeName="transform" type="rotate" values="0;2.2;0;-1.4;0" dur="8s" begin="2.6s" repeatCount="indefinite"/>
<g transform="scale(1)"><animateTransform attributeName="transform" type="scale" values=".08;1" dur="2.6s" fill="freeze" {ease}/>
<animate attributeName="opacity" values="0;1" dur="1s" fill="freeze"/>
<image href="{art}" x="{-tx:.1f}" y="{-ty:.1f}" width="{sw}" height="{sh:.1f}"/>
</g></g></g></g>"""


def stack():
    h = 360
    art, (aw, ah) = image_uri("stack-corner.webp", max_w=760, quality=80)
    css = """
@keyframes in{0%,100%{fill:#ffffff;fill-opacity:.1}50%{fill:#f472b6;fill-opacity:.7}}
""" + "".join(f".i{i} line{{animation:in 5s ease-in-out {i * 0.5:.1f}s infinite}}" for i in range(10))
    rows = []
    for i, name in enumerate(STACK):
        col, row = i // 5, i % 5
        x, y = 30 + col * 250, 62 + row * 50
        rows.append(f'<g class="i{i}">{t(x, y + 26, f"{i + 1:02d}", size=11, fill=SAKURA)}'
                    f'{t(x + 36, y + 28, name, cls="serif", size=27, fill=CHALK)}'
                    f'<line x1="{x}" x2="{x + 220}" y1="{y + 40}" y2="{y + 40}" stroke="#ffffff" stroke-opacity=".1"/><rect x="{x}" y="{y + 39.5}" width="220" height="1"/></g>')
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{h}" rx="16"/></clipPath>
<radialGradient id="fade" cx=".5" cy=".5" r=".5"><stop offset=".6" stop-color="{PAPER}" stop-opacity="0"/><stop offset="1" stop-color="{PAPER}"/></radialGradient></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="{PAPER}"/>
{corner_sprig(art, aw, ah)}
{t(30, 40, "CORE STACK // TOOLS I REACH FOR FIRST", size=11, extra=' letter-spacing="1.4"')}
{''.join(rows)}
{t(30, h - 26, "ALSO // " + ALSO, size=11, fill=MUTE)}
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="#ffffff" stroke-opacity=".1"/>
</g>"""
    return svg(W, h, "Core stack: " + ", ".join(STACK) + ". Also: " + ALSO.replace(" · ", ", ") + ".", body, css)


# ---------------------------------------------------------------- contact / footer
def contact():
    h = 230
    art, (aw, ah) = image_uri("contact-corner.webp", max_w=900, quality=80)
    pcss, pels = petals(10, W, h, 7, scale=(0.5, 0.9), dur=(10, 18), opacity=.7)
    css = pcss + f"""
@keyframes underline{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
.ul{{transform-box:fill-box;transform-origin:left;animation:underline 1.6s cubic-bezier(.2,.8,.2,1) .6s both}}
@keyframes sway{{0%,100%{{transform:rotate(0)}}50%{{transform:rotate(-1.6deg)}}}}
.branch{{transform-box:fill-box;transform-origin:top right;animation:sway 8s ease-in-out infinite}}
"""
    bw = 560
    body = f"""<defs>{PETAL}<clipPath id="c"><rect width="{W}" height="{h}" rx="16"/></clipPath></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="{INK}"/>
<g class="branch"><image href="{art}" x="{W - bw + 40}" y="-30" width="{bw}" height="{bw * ah / aw:.0f}" opacity=".55"/></g>
{pels}
{t(36, 52, "(05) // CONTACT", size=12, fill=SAKURA, extra=' letter-spacing="1.6"')}
{t(32, 132, "Say hi.", cls="italic", size=76, fill=CHALK)}
<rect class="ul" x="36" y="150" width="180" height="1.5" fill="{SAKURA}"/>
<line x1="36" x2="{W - 36}" y1="178" y2="178" stroke="#ffffff" stroke-opacity=".1"/>
{t(36, 206, "© 2026 // RITHWIK CHENDRA THUMMANAPALLY", size=10, extra=' letter-spacing="1.2"')}
{t(W - 36, 206, "LINKS BELOW ↓", size=10, fill=SAKURA, anchor="end", extra=' letter-spacing="1.2"')}
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="#ffffff" stroke-opacity=".1"/>
</g>"""
    return svg(W, h, "Contact: say hi. Links below.", body, css)


ICONS = {
    # five sakura petals around a centre, for the portfolio
    "portfolio": "".join(f'<use href="#petal" transform="rotate({i * 72} 12 12) translate(12 12) rotate(-90) scale(.62) translate(1 -3)"/>' for i in range(5))
                 + '<circle cx="12" cy="12" r="1.6" fill="#09090b"/>',
    "linkedin": '<path fill="#09090b" d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zm1.78 13.02H3.56V9h3.56v11.45z"/>',
    "github": '<path fill="#09090b" d="M12 .3a12 12 0 0 0-3.8 23.38c.6.11.82-.26.82-.58v-2.03c-3.34.73-4.04-1.6-4.04-1.6-.55-1.39-1.33-1.76-1.33-1.76-1.09-.74.08-.73.08-.73 1.2.09 1.84 1.24 1.84 1.24 1.07 1.83 2.8 1.3 3.49 1 .11-.78.42-1.3.76-1.6-2.67-.3-5.47-1.34-5.47-5.94 0-1.31.47-2.38 1.24-3.22-.14-.3-.54-1.52.1-3.18 0 0 1.01-.32 3.3 1.23a11.5 11.5 0 0 1 6 0c2.29-1.55 3.3-1.23 3.3-1.23.64 1.66.24 2.88.12 3.18.77.84 1.23 1.91 1.23 3.22 0 4.61-2.81 5.63-5.48 5.92.43.37.81 1.1.81 2.22v3.29c0 .32.22.7.83.58A12 12 0 0 0 12 .3"/>',
}


def badge_button(label, icon, petal_fill=None):
    """Badge-style link: a sakura icon tile on the left, the label on paper to its right."""
    h = 36
    lw = len(label) * 9.3 + 46
    w = round(h + lw)
    css = """@keyframes nudge{0%,100%{transform:none}50%{transform:translate(2px,-2px)}}.arrow{animation:nudge 1.8s ease-in-out infinite}
@keyframes sheen{0%,70%{transform:translateX(-60px)}100%{transform:translateX(260px)}}.sheen{animation:sheen 4.5s ease-in-out infinite}"""
    defs = (f'<path id="petal" d="M0 0C3-5 9-7 13-4C15-2 14 1 13 2C9 6 3 5 0 0Z" fill="#09090b"/>'
            f'<clipPath id="r"><rect width="{w}" height="{h}" rx="4"/></clipPath>'
            f'<linearGradient id="sh" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    body = f"""<g clip-path="url(#r)">
<rect width="{w}" height="{h}" fill="{PAPER}"/>
<rect width="{h}" height="{h}" fill="{SAKURA}"/>
<g transform="translate({(h - 20) / 2} {(h - 20) / 2}) scale({20 / 24})">{ICONS[icon]}</g>
<rect class="sheen" x="0" y="0" width="50" height="{h}" fill="url(#sh)"/>
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="3.5" fill="none" stroke="#ffffff" stroke-opacity=".16"/>
{t(h + 14, 23, label.upper(), size=12, fill=CHALK, extra=' letter-spacing="2" font-weight="500"')}
<g class="arrow">{t(w - 12, 23.5, "↗", size=13, fill=SAKURA, anchor="end")}</g>"""
    return svg(w, h, label, body, css, defs)


def main():
    files = {
        "hero.svg": hero(),
        "header-work.svg": header(1, "Selected work", "Built slowly, made with care.", "03 featured", 11),
        "header-builds.svg": header(2, "More builds", "Shipped for campus and hackathons.", "03 builds", 12),
        "header-stack.svg": header(3, "Core stack", "Tools I reach for first.", "10 core", 13),
        "header-activity.svg": header(4, "Languages", "What the code is written in.", "live data", 14),
        "stack.svg": stack(),
        "contact.svg": contact(),
        "btn-portfolio.svg": badge_button("Portfolio", "portfolio"),
        "btn-linkedin.svg": badge_button("LinkedIn", "linkedin"),
        "btn-github.svg": badge_button("Repositories", "github"),
    }
    for p in FEATURED:
        files[f"card-{p['slug']}.svg"] = card_feature(p)
    for p in SMALL:
        files[f"card-{p['slug']}.svg"] = card_small(p)
    os.makedirs(OUT, exist_ok=True)
    for name, data in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(data)
        print(f"{name:24s} {len(data) / 1024:7.1f} KB")


if __name__ == "__main__":
    main()
