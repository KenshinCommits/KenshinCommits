#!/usr/bin/env python3
"""Render ledger.svg (commit heatmap) and languages.svg for the profile README.

Runs in GitHub Actions. Data comes from the GitHub GraphQL API.

The heatmap counts commits authored by the user on each repo's default branch,
read straight from repo history, so it works even when the profile's
contribution calendar shows nothing.

Env:
  GH_USER         GitHub login (default: KenshinCommits)
  OUT_DIR         output folder (default: dist)
  METRICS_TOKEN   optional PAT: private repos are then counted too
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
LEVELS = ["#18181b", "#4a1d36", "#86285c", "#d9468f", "#f9a8d4"]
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


def fetch_commit_days(uid, repos, since):
    q = """query($owner:String!, $name:String!, $uid:ID!, $since:GitTimestamp!, $after:String){
      repository(owner:$owner, name:$name){ defaultBranchRef{ target{ ... on Commit{
        history(first: 100, after: $after, since: $since, author:{id: $uid}){
          pageInfo{ hasNextPage endCursor } nodes{ authoredDate } } } } } } }"""
    days = {}
    for repo in repos:
        after = None
        while True:
            data = gql(q, {"owner": USER, "name": repo["name"], "uid": uid, "since": since, "after": after})
            ref = (data["repository"] or {}).get("defaultBranchRef")
            if not ref:
                break
            hist = ref["target"]["history"]
            for n in hist["nodes"]:
                d = n["authoredDate"][:10]
                days[d] = days.get(d, 0) + 1
            if not hist["pageInfo"]["hasNextPage"]:
                break
            after = hist["pageInfo"]["endCursor"]
    return days


def render_ledger(days, today, stamp):
    weeks = 53
    start = today - dt.timedelta(days=today.weekday() + 1 + 7 * (weeks - 1))  # a Sunday
    grid = [start + dt.timedelta(days=i) for i in range((today - start).days + 1)]
    counts = [days.get(d.isoformat(), 0) for d in grid]
    total = sum(counts)
    active = sum(1 for c in counts if c)
    peak = max(counts) or 1
    best = longest = 0
    for c in counts:
        best = best + 1 if c else 0
        longest = max(longest, best)
    streak = 0
    for c in reversed(counts):
        if not c:
            break
        streak += 1
    busiest = max(range(len(counts)), key=lambda i: counts[i]) if total else None

    def level(c):
        if not c:
            return 0
        return min(4, 1 + int(3 * c / peak))

    cell, gap = 12, 3
    x0, y0 = 54, 92
    css = ["@keyframes bloom{0%,100%{transform:scale(1)}50%{transform:scale(1.35)}}",
           ".hot{transform-box:fill-box;transform-origin:center;animation:bloom 2.4s ease-in-out infinite}",
           "@keyframes sweep{from{transform:translateX(0)}to{transform:translateX(%dpx)}}" % (weeks * (cell + gap)),
           ".sweep{animation:sweep 9s linear infinite}"]
    rects, months, last_m = [], [], None
    for i, (d, c) in enumerate(zip(grid, counts)):
        wk, dow = i // 7, (d.weekday() + 1) % 7
        x, y = x0 + wk * (cell + gap), y0 + dow * (cell + gap)
        lv = level(c)
        cls = ' class="hot"' if i == busiest else ""
        rects.append(f'<rect{cls} x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{LEVELS[lv]}">'
                     f'<title>{d.isoformat()}: {c} commit{"s" if c != 1 else ""}</title></rect>')
        if dow == 0 and d.month != last_m and d.day <= 7:
            months.append(t(x, y0 - 10, d.strftime("%b").upper(), size=9))
            last_m = d.month
    for dow, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
        months.append(t(x0 - 10, y0 + dow * (cell + gap) + 10, name, size=9, anchor="end"))
    gh = 7 * (cell + gap)
    legend_x = W - 36 - 5 * 15 - 70
    legend = [t(legend_x, 230, "LESS", size=9)]
    for i, col in enumerate(LEVELS):
        legend.append(f'<rect x="{legend_x + 34 + i * 15}" y="221" width="11" height="11" rx="2.5" fill="{col}"/>')
    legend.append(t(legend_x + 34 + 5 * 15 + 4, 230, "MORE", size=9))

    stats = [("COMMITS · 12 MO", total), ("ACTIVE DAYS", active), ("LONGEST STREAK", f"{longest}d"), ("CURRENT STREAK", f"{streak}d")]
    stat_els = []
    for i, (k, v) in enumerate(stats):
        sx = 36 + i * 212
        stat_els.append(t(sx, 284, k, size=10, extra=' letter-spacing="1.3"'))
        stat_els.append(t(sx, 330, v, cls="display", size=40, fill=CHALK if i else SAKURA))
    note = f"{SCOPE.upper()} · DEFAULT BRANCHES · UPDATED {stamp}"
    h = 368
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{h}" rx="16"/></clipPath>
<clipPath id="gridclip"><rect x="{x0}" y="{y0 - 4}" width="{weeks * (cell + gap)}" height="{gh + 2}"/></clipPath>
<linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="{SAKURA}" stop-opacity="0"/><stop offset="1" stop-color="{SAKURA}" stop-opacity=".35"/></linearGradient></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="{PAPER}"/>
{t(36, 40, "COMMIT LEDGER // LAST 12 MONTHS", size=11, fill=SAKURA, extra=' letter-spacing="1.5"')}
{t(W - 36, 40, note, size=9, anchor="end", extra=' letter-spacing="1.1"')}
{''.join(months)}
{''.join(rects)}
<g clip-path="url(#gridclip)"><g class="sweep"><rect x="{x0 - 40}" y="{y0 - 4}" width="40" height="{gh + 2}" fill="url(#beam)"/></g></g>
{''.join(legend)}
<line x1="36" x2="{W - 36}" y1="252" y2="252" stroke="#ffffff" stroke-opacity=".1"/>
{''.join(stat_els)}
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="#ffffff" stroke-opacity=".1"/>
</g>"""
    label = (f"Commit ledger: {total} commits on {active} days in the last 12 months ({SCOPE}), "
             f"longest streak {longest} days, current streak {streak} days")
    return svg(W, h, label, body, "\n".join(css))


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
    uid, repos = fetch_repos()
    totals = {}
    for repo in repos:
        for e in repo["languages"]["edges"]:
            if e["node"]["name"].lower() not in HIDE:
                totals[e["node"]["name"]] = totals.get(e["node"]["name"], 0) + e["size"]
    if not totals:
        sys.exit("No language data returned; keeping previous output")
    since = (now - dt.timedelta(days=380)).strftime("%Y-%m-%dT00:00:00Z")
    days = fetch_commit_days(uid, repos, since)
    with open(os.path.join(OUT, "ledger.svg"), "w", encoding="utf-8") as f:
        f.write(render_ledger(days, now.date(), stamp))
    with open(os.path.join(OUT, "languages.svg"), "w", encoding="utf-8") as f:
        f.write(render_languages(totals, stamp))
    print(f"wrote ledger.svg ({sum(days.values())} commits, {len(repos)} repos) and languages.svg ({len(totals)} languages)")


if __name__ == "__main__":
    main()
