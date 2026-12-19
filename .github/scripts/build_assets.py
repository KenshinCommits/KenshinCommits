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
def hero():
    w, h = 1200, 675
    plate, (pw, ph) = image_uri("samurai-plate.webp", max_w=1100, quality=80)
    ih = 610
    iw = round(pw * ih / ph)
    ix = (w - iw) // 2
    pcss, pels = petals(18, w, h, 1)
    css = f"""
{pcss}
@keyframes bar{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:bar 10s cubic-bezier(.2,.8,.2,1) infinite}}
@keyframes bar{{0%{{transform:scaleX(1)}}2%{{transform:scaleX(0)}}32%,100%{{transform:scaleX(1)}}}}
@keyframes head{{from{{transform:translateX(-400px)}}to{{transform:translateX(0)}}}}
.head{{animation:head 10s cubic-bezier(.2,.8,.2,1) infinite}}
@keyframes head{{0%{{transform:translateX(0)}}2%{{transform:translateX(-400px)}}32%,100%{{transform:translateX(0)}}}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.25}}}}
.pulse{{animation:pulse 1.6s ease-in-out infinite}}
@keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
@keyframes reveal{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes breathe{{0%,100%{{opacity:.92}}50%{{opacity:1}}}}
.plate{{animation:breathe 6s ease-in-out infinite}}
@keyframes ready{{0%{{opacity:1}}2%,30%{{opacity:0}}36%,100%{{opacity:1}}}}
.ready{{animation:ready 10s linear infinite}}
@keyframes load{{0%{{opacity:0}}2%,30%{{opacity:1}}36%,100%{{opacity:0}}}}
.load{{animation:load 10s linear infinite}}
"""
    defs = f"""{PETAL}
<radialGradient id="vig" cx="50%" cy="48%" r="62%"><stop offset=".55" stop-color="{INK}" stop-opacity="0"/><stop offset="1" stop-color="{INK}"/></radialGradient>
<linearGradient id="fadeL" x1="0" x2="1"><stop offset="0" stop-color="#0a0a0a"/><stop offset="1" stop-color="#0a0a0a" stop-opacity="0"/></linearGradient>
<linearGradient id="fadeR" x1="1" x2="0"><stop offset="0" stop-color="#0a0a0a"/><stop offset="1" stop-color="#0a0a0a" stop-opacity="0"/></linearGradient>
<linearGradient id="fadeB" y1="1" y2="0" x1="0" x2="0"><stop offset="0" stop-color="#0a0a0a"/><stop offset="1" stop-color="#0a0a0a" stop-opacity="0"/></linearGradient>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>
<clipPath id="frame"><rect width="{w}" height="{h}" rx="18"/></clipPath>"""
    grid = "".join(f'<line x1="{x}" x2="{x}" y1="0" y2="{h}" stroke="#ffffff" stroke-opacity=".06"/>' for x in (300, 900))
    grid += "".join(f'<line x1="0" x2="{w}" y1="{y}" y2="{y}" stroke="#ffffff" stroke-opacity=".06"/>' for y in (64, 611))
    grid += "".join(cross(x, y) for x in (40, 300, 900, 1160) for y in (64, 611))
    bx0, bx1, by = 400, 800, 588
    body = f"""<g clip-path="url(#frame)">
<rect width="{w}" height="{h}" fill="#0a0a0a"/>
<image class="plate" href="{plate}" x="{ix}" y="40" width="{iw}" height="{ih}" preserveAspectRatio="xMidYMid meet"/>
<rect x="{ix}" y="40" width="90" height="{ih}" fill="url(#fadeL)"/>
<rect x="{ix + iw - 90}" y="40" width="90" height="{ih}" fill="url(#fadeR)"/>
<rect x="{ix}" y="{40 + ih - 120}" width="{iw}" height="120" fill="url(#fadeB)"/>
<rect width="{w}" height="{h}" fill="url(#vig)"/>
{grid}
{t(40, 40, "SYSTEMS // FULL-STACK // APPLIED AI", size=11, extra=' letter-spacing="1.2"')}
{t(600, 41, "RITHWIK CHENDRA THUMMANAPALLY", size=14, fill=CHALK, anchor="middle", extra=' letter-spacing="4.5"')}
<circle class="pulse" cx="1000" cy="36" r="3.5" fill="{SAKURA}"/>
{t(1160, 40, "ONLINE // @KENSHINCOMMITS", size=11, anchor="end", extra=' letter-spacing="1.2"')}

<g class="r1">{t(40, 250, "(01) // HELLO", size=11, fill=SAKURA, extra=' letter-spacing="1.5"')}</g>
<g class="r2">{t(40, 298, "Hi, I'm Rithwik,", cls="serif", size=38, fill=CHALK)}</g>
<g class="r3">{t(40, 340, "a Full-Stack &", cls="italic", size=38, fill=CHALK)}
{t(40, 382, "Systems Engineer.", cls="italic", size=38, fill=CHALK)}</g>
<g class="r4">{t(40, 420, "CS undergrad at MLRIT, student mentor at CIE.", cls="sans", size=13)}
{t(40, 440, "Hackathon builds, campus tools in production,", cls="sans", size=13)}
{t(40, 460, "data pipelines and crafted interfaces.", cls="sans", size=13)}</g>

<g class="r2">{t(1160, 250, "(02) // FIELD NOTES", size=11, fill=SAKURA, anchor="end", extra=' letter-spacing="1.5"')}</g>
<g class="r3">
{t(1160, 284, "SIH 2026  · SIH26117", size=12, fill=CHALK, anchor="end")}
{t(1160, 310, "24H BUILD · CONVERGENCE 2K26", size=12, fill=CHALK, anchor="end")}
{t(1160, 336, "2ND RUNNER UP · PROJECT EXPO", size=12, fill=CHALK, anchor="end")}
{t(1160, 362, "08 BUILDS BELOW", size=12, fill=CHALK, anchor="end")}
</g>
<g class="r4">{t(1160, 400, "剣心", cls="jp", size=40, fill=SAKURA, anchor="end", extra=' opacity=".75" font-family="Hiragino Mincho ProN, Yu Mincho, Noto Serif JP, serif"')}</g>

{pels}

<rect x="{bx0}" y="{by}" width="{bx1 - bx0}" height="2" fill="#ffffff" fill-opacity=".14"/>
<rect class="bar" x="{bx0}" y="{by}" width="{bx1 - bx0}" height="2" fill="{CHALK}"/>
<g class="head"><circle cx="{bx1}" cy="{by + 1}" r="7" fill="{SAKURA}" filter="url(#glow)"/><circle cx="{bx1}" cy="{by + 1}" r="3.2" fill="{SAKURA}"/></g>
<g class="load">{t(600, by + 26, "INITIALIZING PAGODA ENVIRONMENT", size=10, anchor="middle", extra=' letter-spacing="1.5"')}</g>
<g class="ready">{t(600, by + 26, "ENGINE READY // SCROLL TO ENTER", size=10, fill=CHALK, anchor="middle", extra=' letter-spacing="1.5"')}</g>
{t(40, 646, "RITHWIK.DEV // SCROLL ↓", size=10, extra=' letter-spacing="1.2"')}
{t(1160, 646, "© 2026 // KENSHINCOMMITS", size=10, anchor="end", extra=' letter-spacing="1.2"')}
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


# ---------------------------------------------------------------- motifs (from the portfolio's ProjectCard)
def motif(kind, x, y, s):
    g = f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke="{CHALK}" stroke-opacity=".55" stroke-width="{1 / s:.2f}">'
    if kind == "systems":
        g += ('<rect x="62" y="14" width="36" height="20"/><rect x="16" y="56" width="36" height="20"/>'
              '<rect x="62" y="56" width="36" height="20"/><rect x="108" y="56" width="36" height="20"/>'
              '<rect class="dash" x="52" y="94" width="56" height="14" stroke-dasharray="2 3"/>'
              '<path d="M80 34V56M80 34L34 56M80 34L126 56M34 76L66 94M80 76V94M126 76L94 94"/></g>')
        path = "M80 34L34 56L34 76L66 94"
    elif kind == "pipeline":
        g += ('<circle cx="24" cy="60" r="10"/><circle cx="66" cy="38" r="10"/><circle cx="66" cy="82" r="10"/>'
              '<circle cx="108" cy="60" r="10"/><rect x="128" y="50" width="20" height="20"/>'
              '<path d="M34 56L56 42M34 64L56 78M76 42L98 56M76 78L98 64M118 60H128"/>'
              '<path class="dash" d="M14 100C50 110 110 110 148 96" stroke-dasharray="2 3"/></g>')
        path = "M24 60L66 38L108 60L138 60"
    else:
        g += ('<rect x="18" y="14" width="124" height="92"/><path d="M18 26H142M44 26V106"/>'
              '<path d="M54 38H110M54 46H96"/><rect x="54" y="58" width="38" height="36"/>'
              '<rect x="98" y="58" width="34" height="16"/><rect class="dash" x="98" y="78" width="34" height="16" stroke-dasharray="2 3"/>'
              '<path d="M24 34H38M24 42H36M24 50H38"/></g>')
        path = "M132 20L110 38L73 76L115 86"
    # a sakura pulse travels the motif's main path
    g += (f'<g transform="translate({x} {y}) scale({s})"><circle r="{2.6 / s * 1.4:.2f}" fill="{SAKURA}">'
          f'<animateMotion dur="5s" repeatCount="indefinite" path="{path}" keyPoints="0;1;0" keyTimes="0;.5;1" calcMode="linear"/></circle></g>')
    return g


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


def card_feature(p):
    css = CARD_CSS
    lines = wrap(p["desc"], 64)
    tags, end = pills(352, 168 + len(lines) * 21 + 14, p["tags"], 520)
    h = max(300, end + 30)
    desc = "".join(t(352, 168 + i * 21, ln, cls="sans", size=14, fill="#b4b4ba") for i, ln in enumerate(lines))
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{h}" rx="16"/></clipPath>
<pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse"><path d="M16 0H0V16" fill="none" stroke="#ffffff" stroke-opacity=".05"/></pattern></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="{PAPER}"/>
<rect x="14" y="14" width="310" height="{h - 28}" fill="{INK}" stroke="#ffffff" stroke-opacity=".1"/>
<rect x="14" y="14" width="310" height="{h - 28}" fill="url(#grid)"/>
{motif(p["motif"], 54, 64, 1.45)}
{t(26, 34, "PREVIEW // " + p["kind"].upper(), size=9, extra=' letter-spacing="1.2"')}
{t(314, h - 24, p["n"], cls="display", size=64, fill="#ffffff", anchor="end", extra=' fill-opacity=".08"')}
{t(W - 30, 250, p["jp"], cls="jp", size=120, fill=SAKURA, anchor="end", extra=' opacity=".06" font-family="Hiragino Mincho ProN, Yu Mincho, Noto Serif JP, serif"')}
{t(352, 50, f"({p['n']}) // {p['eyebrow'].upper()}", size=11, fill=SAKURA, extra=' letter-spacing="1.3"')}
{t(350, 116, p["title"], cls="serif", size=58, fill=CHALK)}
{desc}
{tags}
{badge(W - 26, 30, p["cta"])}
<rect class="edge" x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="{SAKURA}"/>
</g>"""
    return svg(W, h, f"{p['title']}: {p['desc']} Stack: {', '.join(p['tags'])}.", body, css)


def card_small(p):
    w, h = 440, 250
    lines = wrap(p["desc"], 40)
    desc = "".join(t(26, 122 + i * 19, ln, cls="sans", size=13, fill="#b4b4ba") for i, ln in enumerate(lines))
    body = f"""<defs><clipPath id="c"><rect width="{w}" height="{h}" rx="14"/></clipPath></defs>
<g clip-path="url(#c)">
<rect width="{w}" height="{h}" fill="{PAPER}"/>
{motif(p["motif"], 318, 150, .62)}
{t(26, 40, f"({p['n']}) // {p['eyebrow'].upper()}", size=10, fill=SAKURA, extra=' letter-spacing="1.2"')}
{t(24, 92, p["title"], cls="serif", size=40, fill=CHALK)}
{desc}
{t(26, h - 26, "  ·  ".join(p["tags"]), size=11, fill=MUTE)}
{badge(w - 20, 22, p["cta"])}
<rect class="edge" x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="13.5" fill="none" stroke="{SAKURA}"/>
</g>"""
    return svg(w, h, f"{p['title']}: {p['desc']} Stack: {', '.join(p['tags'])}.", body, CARD_CSS)


FEATURED = [
    dict(slug="synthora", n="01", title="Synthora", jp="合成", motif="pipeline", kind="data lab", cta="LIVE ↗",
         eyebrow="Built in 24h · Convergence 2K26 · VNR VJIET",
         desc="Clinical synthetic data lab, designed and shipped inside a 24-hour hackathon. A multi-stage ML "
              "pipeline learns relationships in small patient samples and generates calibrated, privacy-safe cohorts.",
         tags=["Python", "Pandas", "Scikit-learn", "FastAPI", "React", "TypeScript"]),
    dict(slug="equinox", n="02", title="The Equinox 2.0", jp="春分", motif="systems", kind="live event", cta="LIVE ↗",
         eyebrow="CIE MLRIT · E-Summit 2026",
         desc="Website and slot booking for MLRIT's Equinox festival. I built the scroll-journey landing page, "
              "planet and SVG animations, registration flows, and the booking database with row-level security.",
         tags=["Next.js", "GSAP", "Three.js", "Supabase", "PostgreSQL"]),
    dict(slug="sovra", n="03", title="SOVRA", jp="主権", motif="systems", kind="agentic AI", cta="REPO ↗",
         eyebrow="Smart India Hackathon · SIH26117",
         desc="On-premise, air-gapped agentic AI workbench for confidential industrial workflows. "
              "Local RAG on Qdrant and a model router on Ollama. No data leaves the machine.",
         tags=["Python", "FastAPI", "Ollama", "Qdrant", "React", "TypeScript", "Tailwind"]),
]
SMALL = [
    dict(slug="sartorial", n="04", title="Sartorial", motif="interface", cta="LIVE ↗", eyebrow="2nd Runner Up · Project Expo",
         desc="AI fashion platform: Style DNA feed, a streaming Llama 3.3 stylist and WebAR try-on.",
         tags=["React", "TypeScript", "Supabase"]),
    dict(slug="fizzi", n="05", title="Fizzi", motif="interface", cta="LIVE ↗", eyebrow="Full-stack · 3 apps · one API",
         desc="Craft soda brand: 3D storefront, CRM with lead scoring, and an AI voice sales agent.",
         tags=["Next.js", "Express", "MongoDB"]),
    dict(slug="monolith", n="06", title="Monolith", motif="systems", cta="PORTFOLIO ↗", eyebrow="Local-first desktop app",
         desc="macOS workspace of glass widgets with a headless Claude Code assistant and Ollama fallback.",
         tags=["Electron", "Next.js", "Python"]),
    dict(slug="cube", n="07", title="Cube Solver", motif="interface", cta="PORTFOLIO ↗", eyebrow="3D · algorithms",
         desc="Paint a real Rubik's Cube in 3D, validate it, then follow an animated two-phase solution.",
         tags=["Three.js", "TypeScript", "Kociemba"]),
    dict(slug="unimarket", n="08", title="UniMarket", motif="systems", cta="LIVE ↗", eyebrow="Runner-up · Workshop Carnival",
         desc="Peer-to-peer marketplace for MLRIT students: roll-number auth, an AI chatbot, email flows.",
         tags=["Lyzr.ai", "Resend", "Auth"]),
]


# ---------------------------------------------------------------- stack
STACK = ["TypeScript", "React", "Next.js", "Python", "FastAPI", "Java", "PostgreSQL", "Supabase", "Tailwind CSS", "GSAP"]
ALSO = "Scikit-learn · Pandas · Three.js · Electron · Ollama · Docker · C · UI/UX · Git & Linux · Vercel"


def stack():
    h = 360
    art, (aw, ah) = image_uri("stack-corner.webp", max_w=760, quality=80)
    css = """
@keyframes in{0%,100%{fill:#ffffff;fill-opacity:.1}50%{fill:#f472b6;fill-opacity:.7}}
@keyframes breathe{0%,100%{opacity:.85;transform:scale(1)}50%{opacity:1;transform:scale(1.025)}}
.art{transform-box:fill-box;transform-origin:center;animation:breathe 7s ease-in-out infinite}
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
<g class="art"><image href="{art}" x="520" y="20" width="{aw * 0.5:.0f}" height="{ah * 0.5:.0f}" opacity=".95" style="mix-blend-mode:lighten"/></g>
<rect x="520" y="20" width="{aw * 0.5:.0f}" height="{ah * 0.5:.0f}" fill="url(#fade)"/>
{t(30, 40, "CORE STACK // TOOLS I REACH FOR FIRST", size=11, extra=' letter-spacing="1.4"')}
{''.join(rows)}
{t(30, h - 26, "ALSO // " + ALSO, size=11, fill=MUTE)}
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="#ffffff" stroke-opacity=".1"/>
</g>"""
    return svg(W, h, "Core stack: " + ", ".join(STACK) + ". Also: " + ALSO.replace(" · ", ", ") + ".", body, css)


# ---------------------------------------------------------------- contact / footer
def contact():
    h = 380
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
{t(32, 150, "Let's build", cls="serif", size=76, fill=CHALK)}
{t(32, 222, "something memorable.", cls="italic", size=76, fill=CHALK)}
{t(36, 278, "rithwikthummana826@gmail.com", size=16, fill=CHALK)}
<rect class="ul" x="36" y="288" width="{len('rithwikthummana826@gmail.com') * 9.6:.0f}" height="1.5" fill="{SAKURA}"/>
<line x1="36" x2="{W - 36}" y1="322" y2="322" stroke="#ffffff" stroke-opacity=".1"/>
{t(36, 350, "© 2026 // RITHWIK CHENDRA THUMMANAPALLY", size=10, extra=' letter-spacing="1.2"')}
{t(W - 36, 350, "DESIGNED & BUILT FROM FIRST PRINCIPLES", size=10, anchor="end", extra=' letter-spacing="1.2"')}
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="#ffffff" stroke-opacity=".1"/>
</g>"""
    return svg(W, h, "Let's build something memorable. rithwikthummana826@gmail.com", body, css)


def button(label, w=200):
    h = 44
    css = """@keyframes blink{0%,100%{opacity:1}50%{opacity:.2}}.blink{animation:blink 1.8s ease-in-out infinite}
@keyframes nudge{0%,100%{transform:none}50%{transform:translate(2px,-2px)}}.arrow{animation:nudge 1.6s ease-in-out infinite}"""
    body = f"""<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="22" fill="{PAPER}" stroke="#ffffff" stroke-opacity=".18"/>
<circle class="blink" cx="22" cy="22" r="3.5" fill="{SAKURA}"/>
{t(38, 26.5, label.upper(), size=12, fill=CHALK, extra=' letter-spacing="1.8"')}
<g class="arrow">{t(w - 22, 27, "↗", size=14, fill=SAKURA, anchor="end")}</g>"""
    return svg(w, h, label, body, css)


def main():
    files = {
        "hero.svg": hero(),
        "header-work.svg": header(1, "Selected work", "Built slowly, made with care.", "03 featured", 11),
        "header-builds.svg": header(2, "More builds", "Shipped for campus and hackathons.", "05 builds", 12),
        "header-stack.svg": header(3, "Core stack", "Tools I reach for first.", "10 core", 13),
        "header-activity.svg": header(4, "Languages", "What the code is written in.", "live data", 14),
        "stack.svg": stack(),
        "contact.svg": contact(),
        "btn-portfolio.svg": button("Portfolio"),
        "btn-linkedin.svg": button("LinkedIn"),
        "btn-email.svg": button("Email"),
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
