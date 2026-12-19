#!/usr/bin/env python3
"""Render languages.svg for the profile README.

Runs in GitHub Actions. Data comes from the GitHub GraphQL API.

Env:
  GH_USER         GitHub login (default: KenshinCommits)
  OUT_DIR         output folder (default: dist)
  METRICS_TOKEN   optional PAT: private repos then count too
  GITHUB_TOKEN    fallback token: public repos only
  EXCLUDE_REPOS   comma list of repo names to skip
  HIDE_LANGS      comma list of languages to skip (e.g. "HTML,CSS,Shell")
"""
import datetime as dt
import json
import os
import sys
import urllib.request

from svgkit import CHALK, INK, MUTE, PAPER, SAKURA, svg, t

USER = os.environ.get("GH_USER", "KenshinCommits")
OUT = os.environ.get("OUT_DIR", "dist")
PAT = os.environ.get("METRICS_TOKEN", "").strip()
TOKEN = PAT or os.environ.get("GITHUB_TOKEN", "").strip()
EXCLUDE = {s.strip().lower() for s in os.environ.get("EXCLUDE_REPOS", "").split(",") if s.strip()}
HIDE = {s.strip().lower() for s in os.environ.get("HIDE_LANGS", "").split(",") if s.strip()}
SCOPE = "all repos" if PAT else "public repos"

W = 900
PALETTE = [SAKURA, "#fbcfe8", "#e6e6ea", "#a3a3ab", "#6b6b73", "#3f3f46"]


def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                 "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]


def fetch_repos():
    privacy = "" if PAT else ", privacy: PUBLIC"
    q = """query($login:String!, $after:String){ user(login:$login){ id
      repositories(first: 50, after: $after, ownerAffiliations: OWNER, isFork: false%s){
        pageInfo{ hasNextPage endCursor }
        nodes{ name languages(first: 20, orderBy:{field: SIZE, direction: DESC}){ edges{ size node{ name } } } } } } }""" % privacy
    repos, after, uid = [], None, None
    while True:
        u = gql(q, {"login": USER, "after": after})["user"]
        uid = u["id"]
        repos += [r for r in u["repositories"]["nodes"] if r["name"].lower() not in EXCLUDE]
        if not u["repositories"]["pageInfo"]["hasNextPage"]:
            return uid, repos
        after = u["repositories"]["pageInfo"]["endCursor"]


def render_languages(totals, stamp):
    total = sum(totals.values()) or 1
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    top, rest = ranked[:5], sum(v for _, v in ranked[5:])
    if rest:
        top.append(("Other", rest))
    x0, bw, h = 36, W - 72, 200
    css = ("@keyframes grow{0%{transform:scaleX(1)}3%{transform:scaleX(0)}20%,100%{transform:scaleX(1)}}"
           ".grow{transform-box:fill-box;transform-origin:left;animation:grow 12s cubic-bezier(.2,.8,.2,1) infinite}")
    segs, x = [], x0
    for i, (name, size) in enumerate(top):
        w = bw * size / total
        segs.append(f'<rect x="{x:.2f}" y="66" width="{max(w - 2, 1):.2f}" height="10" rx="2" fill="{PALETTE[i]}"/>')
        x += w
    legend = []
    for i, (name, size) in enumerate(top):
        col, row = i % 3, i // 3
        lx, ly = 36 + col * 284, 122 + row * 38
        legend.append(t(lx, ly, f"{i + 1:02d}", size=10, fill=SAKURA))
        legend.append(t(lx + 28, ly + 1, name, cls="serif", size=24, fill=CHALK))
        legend.append(t(lx + 250, ly, f"{100 * size / total:.1f}%", size=11, anchor="end"))
        legend.append(f'<rect x="{lx + 28}" y="{ly + 10}" width="222" height="1" fill="{PALETTE[i]}" fill-opacity=".5"/>')
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{h}" rx="16"/></clipPath></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="{PAPER}"/>
{t(36, 40, "LANGUAGES // BY CODE SIZE", size=11, fill=SAKURA, extra=' letter-spacing="1.5"')}
{t(W - 36, 40, f"{SCOPE.upper()} · UPDATED {stamp}", size=9, anchor="end", extra=' letter-spacing="1.1"')}
<rect x="{x0}" y="66" width="{bw}" height="10" rx="2" fill="{INK}"/>
<g class="grow">{''.join(segs)}</g>
{''.join(legend)}
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="#ffffff" stroke-opacity=".1"/>
</g>"""
    desc = ", ".join(f"{n} {100 * s / total:.1f}%" for n, s in top)
    return svg(W, h, f"Top languages ({SCOPE}): {desc}", body, css)


def main():
    if not TOKEN:
        sys.exit("No token: set GITHUB_TOKEN or METRICS_TOKEN")
    os.makedirs(OUT, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc)
    stamp = now.strftime("%Y-%m-%d")
    _, repos = fetch_repos()
    totals = {}
    for repo in repos:
        for e in repo["languages"]["edges"]:
            if e["node"]["name"].lower() not in HIDE:
                totals[e["node"]["name"]] = totals.get(e["node"]["name"], 0) + e["size"]
    if not totals:
        sys.exit("No language data returned; keeping previous output")
    with open(os.path.join(OUT, "languages.svg"), "w", encoding="utf-8") as f:
        f.write(render_languages(totals, stamp))
    print(f"wrote languages.svg ({len(totals)} languages, {len(repos)} repos)")


if __name__ == "__main__":
    main()
