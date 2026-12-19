#!/usr/bin/env python3
"""Render languages.svg and telemetry.svg for the profile README.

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
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request

from svgkit import BLUSH, CHALK, HAIR, INK, MUTE, PAPER, SAKURA, svg, t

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


def rest(path, tries=6):
    """GET from the REST API, waiting out the search rate limit. Sent without a token when
    SEARCH_AUTH is unset: the Actions token cannot search a user's commits (422), while
    anonymous search can, at 10 requests a minute."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"}
    if os.environ.get("SEARCH_AUTH", "1" if PAT else "") or not os.environ.get("GITHUB_ACTIONS"):
        headers["Authorization"] = f"bearer {TOKEN}"
    req = urllib.request.Request("https://api.github.com/" + path, headers=headers)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (403, 429) or attempt == tries - 1:
                raise
            reset = e.headers.get("Retry-After") or (int(e.headers.get("X-RateLimit-Reset", 0)) - time.time())
            time.sleep(min(max(float(reset), 5), 65))
        except (http.client.IncompleteRead, urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
            time.sleep(3)


def fetch_activity(today):
    """A year of public commits, counted day by day from the search API. The
    profile's contribution calendar is hidden, so it cannot be read; search still can."""
    since = (today - dt.timedelta(days=364)).isoformat()
    per_day, page = {}, 1
    while page <= 10:  # search serves at most 1,000 results per query
        r = rest(f"search/commits?q=author:{USER}+committer-date:>={since}"
                 f"&sort=committer-date&order=desc&per_page=100&page={page}")
        for item in r["items"]:
            d = item["commit"]["committer"]["date"][:10]
            per_day[d] = per_day.get(d, 0) + 1
        if len(r["items"]) < 100:
            break
        page += 1
    commits = sum(per_day.values())
    days = [((today - dt.timedelta(days=i)).isoformat(),) for i in range(364, -1, -1)]
    days = [(d, per_day.get(d, 0)) for (d,) in days]
    return {"commits": commits}, days


def streaks(days):
    counts = [n for _, n in days]
    longest = run = 0
    for n in counts:
        run = run + 1 if n else 0
        longest = max(longest, run)
    # today may still be empty: the streak is alive if it ran through yesterday
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1
    current = 0
    while i >= 0 and counts[i]:
        current += 1
        i -= 1
    return current, longest


def render_telemetry(c, days, stamp):
    h = 300
    current, longest = streaks(days)
    stats = [
        ("COMMITS", f"{c['commits']:,}", "LAST 12 MONTHS"),
        ("CURRENT STREAK", f"{current}", "DAYS IN A ROW"),
        ("LONGEST STREAK", f"{longest}", "DAYS, LAST 12 MONTHS"),
        ("ACTIVE DAYS", f"{sum(1 for _, n in days if n)}", "OF THE LAST 365"),
    ]
    tiles, tw = [], (W - 72) / 4
    for i, (label, value, note) in enumerate(stats):
        x = 36 + i * tw
        if i:
            tiles.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="64" y2="148" stroke="#ffffff" stroke-opacity=".08"/>')
        px = x + (0 if i == 0 else 18)
        tiles.append(t(px, 80, f"{i + 1:02d} // {label}", size=9, fill=SAKURA, extra=' letter-spacing="1.3"'))
        tiles.append(t(px - 2, 128, value, cls="serif", size=46, fill=CHALK))
        tiles.append(t(px, 146, note, size=8.5, extra=' letter-spacing="1.1"'))

    # 60-day activity: one sakura bar per day, rising from a shared baseline
    last = days[-60:]
    peak = max((n for _, n in last), default=0) or 1
    x0, base, ph = 36, 262, 56
    step = (W - 72) / len(last)
    bw = max(step - 3, 2)
    bars = []
    for i, (date, n) in enumerate(last):
        bh = max(ph * n / peak, 2 if n else 1)
        fill = SAKURA if n == peak else (BLUSH if n else HAIR)
        op = "1" if n == peak else (".55" if n else "1")
        delay = i * 0.012
        bars.append(f'<rect class="bar" style="animation-delay:{delay:.3f}s" x="{x0 + i * step:.2f}" y="{base - bh:.2f}" '
                    f'width="{bw:.2f}" height="{bh:.2f}" rx="1.5" fill="{fill}" fill-opacity="{op}"><title>{date}: {n}</title></rect>')
    css = (".bar{transform-box:fill-box;transform-origin:bottom;animation:rise 1.2s cubic-bezier(.2,.8,.2,1) both}"
           "@keyframes rise{from{transform:scaleY(0)}to{transform:scaleY(1)}}")
    active = sum(1 for _, n in last if n)
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{h}" rx="16"/></clipPath></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{h}" fill="{PAPER}"/>
{t(36, 40, "TELEMETRY // LIVE", size=11, fill=SAKURA, extra=' letter-spacing="1.5"')}
{t(W - 36, 40, f"PUBLIC REPOS · UPDATED {stamp} UTC", size=9, anchor="end", extra=' letter-spacing="1.1"')}
{''.join(tiles)}
<line x1="36" x2="{W - 36}" y1="170" y2="170" stroke="#ffffff" stroke-opacity=".08"/>
{t(36, 190, "LAST 60 DAYS", size=9, extra=' letter-spacing="1.2"')}
{t(W - 36, 190, f"COMMITS PER DAY · {active}/60 ACTIVE · PEAK {peak}", size=9, anchor="end", extra=' letter-spacing="1.2"')}
{''.join(bars)}
<line x1="36" x2="{W - 36}" y1="{base + .5}" y2="{base + .5}" stroke="#ffffff" stroke-opacity=".14"/>
{t(36, base + 20, last[0][0][5:].replace("-", "."), size=9)}
{t(W - 36, base + 20, last[-1][0][5:].replace("-", "."), size=9, anchor="end")}
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="#ffffff" stroke-opacity=".1"/>
</g>"""
    label = (f"Telemetry: {stats[0][1]} public commits in the last year, current streak {current} days, "
             f"longest {longest} days, {stats[3][1]} active days; {active} of the last 60 days active.")
    return svg(W, h, label, body, css)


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
    try:
        c, days = fetch_activity(now.date())
    except (urllib.error.URLError, http.client.HTTPException, OSError) as e:  # keep the languages card
        # the output branch is rebuilt from scratch, so carry the last card over
        print(f"::warning::telemetry not refreshed, keeping the last card: {e}")
        url = f"https://raw.githubusercontent.com/{USER}/{USER}/output/telemetry.svg"
        try:
            with urllib.request.urlopen(url, timeout=30) as r, \
                    open(os.path.join(OUT, "telemetry.svg"), "wb") as f:
                f.write(r.read())
        except urllib.error.URLError:
            pass
        return
    with open(os.path.join(OUT, "telemetry.svg"), "w", encoding="utf-8") as f:
        f.write(render_telemetry(c, days, now.strftime("%Y-%m-%d %H:%M")))
    print(f"wrote telemetry.svg ({c['commits']} commits)")


if __name__ == "__main__":
    main()
