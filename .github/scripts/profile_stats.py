#!/usr/bin/env python3
"""Render activity.svg and languages.svg for the profile README.

Runs inside GitHub Actions. Standard library only. Data comes from the GitHub
GraphQL API, so no third-party stats service is involved at render time.

Env:
  GH_USER         GitHub login (default: KenshinCommits)
  OUT_DIR         output folder (default: dist)
  METRICS_TOKEN   optional PAT (repo scope): languages then include private repos
  GITHUB_TOKEN    fallback token: public repos only
  EXCLUDE_REPOS   comma list of repo names to skip in the language count
  HIDE_LANGS      comma list of languages to skip (e.g. "HTML,CSS,Shell")
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "KenshinCommits")
OUT = os.environ.get("OUT_DIR", "dist")
PAT = os.environ.get("METRICS_TOKEN", "").strip()
TOKEN = PAT or os.environ.get("GITHUB_TOKEN", "").strip()
EXCLUDE = {s.strip().lower() for s in os.environ.get("EXCLUDE_REPOS", "").split(",") if s.strip()}
HIDE = {s.strip().lower() for s in os.environ.get("HIDE_LANGS", "").split(",") if s.strip()}

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
PALETTE = ["#FF4D6D", "#FFB3C6", "#E6B450", "#C9184A", "#8A8A9A", "#5C5C6E"]


def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                 "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]


def fetch_calendar():
    q = """query($login:String!){ user(login:$login){ contributionsCollection{
      contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } } } }"""
    cal = gql(q, {"login": USER})["user"]["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], days


def fetch_languages():
    privacy = "" if PAT else ", privacy: PUBLIC"
    q = """query($login:String!, $after:String){ user(login:$login){
      repositories(first: 100, after: $after, ownerAffiliations: OWNER, isFork: false%s){
        pageInfo{ hasNextPage endCursor }
        nodes{ name languages(first: 20, orderBy:{field: SIZE, direction: DESC}){ edges{ size node{ name } } } } } } }""" % privacy
    totals, after = {}, None
    while True:
        repos = gql(q, {"login": USER, "after": after})["user"]["repositories"]
        for repo in repos["nodes"]:
            if repo["name"].lower() in EXCLUDE:
                continue
            for e in repo["languages"]["edges"]:
                name = e["node"]["name"]
                if name.lower() not in HIDE:
                    totals[name] = totals.get(name, 0) + e["size"]
        if not repos["pageInfo"]["hasNextPage"]:
            return totals
        after = repos["pageInfo"]["endCursor"]


def frame(w, h, label, inner):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">
  <title>{escape(label)}</title>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#16161F"/><stop offset="1" stop-color="#0E0E15"/></linearGradient>
    <linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF4D6D" stop-opacity="0.35"/><stop offset="1" stop-color="#FF4D6D" stop-opacity="0"/></linearGradient>
    <clipPath id="frame"><rect width="{w}" height="{h}" rx="14"/></clipPath>
  </defs>
  <g clip-path="url(#frame)">
    <rect width="{w}" height="{h}" fill="url(#bg)"/>
{inner}
    <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="13.5" fill="none" stroke="#2A2A36"/>
  </g>
</svg>
"""


def label(x, y, text, size=11, fill="#8A8A9A", anchor="start", font=MONO, extra=""):
    return (f'    <text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}"{extra}>{escape(str(text))}</text>')


def render_languages(totals, stamp):
    total = sum(totals.values()) or 1
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    top, rest = ranked[:5], sum(v for _, v in ranked[5:])
    if rest:
        top.append(("Other", rest))
    scope = "all repos" if PAT else "public repos"
    x0, bw = 36, 828
    parts = [label(36, 40, f"LANGUAGES · BY CODE SIZE · {scope.upper()}", fill="#E6B450", extra=' letter-spacing="1.5"'),
             '    <clipPath id="grow"><rect x="36" y="58" height="14" width="828">'
             '<animate attributeName="width" values="0;828" dur="1.4s" calcMode="spline" keySplines="0.2 0.8 0.2 1" keyTimes="0;1"/></rect></clipPath>',
             f'    <rect x="{x0}" y="58" width="{bw}" height="14" rx="7" fill="#0B0B10"/>',
             '    <g clip-path="url(#grow)">']
    x = x0
    for i, (name, size) in enumerate(top):
        w = bw * size / total
        parts.append(f'      <rect x="{x:.2f}" y="58" width="{max(w, 0.5):.2f}" height="14" fill="{PALETTE[i % len(PALETTE)]}"/>')
        x += w
    parts.append("    </g>")
    parts.append(f'    <rect x="{x0}" y="58" width="{bw}" height="14" rx="7" fill="none" stroke="#0E0E15" stroke-width="3"/>')
    for i, (name, size) in enumerate(top):
        col, row = i % 3, i // 3
        lx, ly = 36 + col * 280, 110 + row * 30
        parts.append(f'    <circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{PALETTE[i % len(PALETTE)]}"/>')
        parts.append(label(lx + 18, ly, name, size=14, fill="#EDEDF2", font=SANS))
        parts.append(label(lx + 240, ly, f"{100 * size / total:.1f}%", size=13, anchor="end"))
    parts.append(label(864, 166, f"updated {stamp}", size=10, anchor="end", fill="#5C5C6E"))
    desc = ", ".join(f"{n} {100 * s / total:.1f}%" for n, s in top)
    return frame(900, 180, f"Top languages ({scope}): {desc}", "\n".join(parts))


def render_activity(year_total, days, stamp):
    days = days[-30:]
    counts = [d["contributionCount"] for d in days]
    peak = max(counts) or 1
    left, right, top, bottom = 64, 864, 74, 214
    step = (right - left) / (len(days) - 1)
    pts = [(left + i * step, bottom - c / peak * (bottom - top)) for i, c in enumerate(counts)]
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{line} L{right},{bottom} L{left},{bottom} Z"
    month = sum(counts)
    parts = [label(36, 40, "CONTRIBUTIONS · LAST 30 DAYS", fill="#E6B450", extra=' letter-spacing="1.5"'),
             label(864, 40, f"{month} this month · {year_total} in the last year", size=12, anchor="end", fill="#EDEDF2")]
    for frac in (0, 0.5, 1):
        y = bottom - frac * (bottom - top)
        parts.append(f'    <line x1="{left}" x2="{right}" y1="{y:.1f}" y2="{y:.1f}" stroke="#2A2A36" stroke-dasharray="3 5"/>')
        parts.append(label(left - 12, y + 4, round(peak * frac), size=10, anchor="end"))
    parts.append(f'    <path d="{area}" fill="url(#area)" opacity="1"><animate attributeName="opacity" values="0;0;1" keyTimes="0;0.5;1" dur="2.4s"/></path>')
    parts.append(f'    <path d="{line}" fill="none" stroke="#FF4D6D" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" '
                 f'pathLength="1" stroke-dasharray="1" stroke-dashoffset="0"><animate attributeName="stroke-dashoffset" values="1;0" dur="2s"/></path>')
    for (x, y), c in zip(pts, counts):
        if c:
            parts.append(f'    <circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#0B0B10" stroke="#FFB3C6" stroke-width="1.5"/>')
    pi = counts.index(max(counts))
    if counts[pi]:
        px, py = pts[pi]
        parts.append(f'    <circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="none" stroke="#FF4D6D">'
                     '<animate attributeName="r" values="5;12" dur="2s" repeatCount="indefinite"/>'
                     '<animate attributeName="opacity" values="1;0" dur="2s" repeatCount="indefinite"/></circle>')
    for i in (0, len(days) // 2, len(days) - 1):
        d = dt.date.fromisoformat(days[i]["date"])
        parts.append(label(pts[i][0], 236, d.strftime("%b %d"), size=10, anchor="middle"))
    parts.append(label(864, 252, f"updated {stamp}", size=10, anchor="end", fill="#5C5C6E"))
    return frame(900, 264, f"{month} contributions in the last 30 days, {year_total} in the last year", "\n".join(parts))


def main():
    if not TOKEN:
        sys.exit("No token: set GITHUB_TOKEN or METRICS_TOKEN")
    os.makedirs(OUT, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    year_total, days = fetch_calendar()
    totals = fetch_languages()
    if not totals:
        sys.exit("No language data returned; keeping previous output")
    with open(os.path.join(OUT, "activity.svg"), "w", encoding="utf-8") as f:
        f.write(render_activity(year_total, days, stamp))
    with open(os.path.join(OUT, "languages.svg"), "w", encoding="utf-8") as f:
        f.write(render_languages(totals, stamp))
    print(f"wrote activity.svg ({year_total} contributions/yr) and languages.svg ({len(totals)} languages)")


if __name__ == "__main__":
    main()
