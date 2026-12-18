"""Builds the activity cards from live account data, private repositories included.

Needs GH_TOKEN: a classic personal token with the `repo` and `read:user` scopes.
Without the private scopes the cards still render, with public data only.
Run with `--mock data.json` to render from a saved snapshot.
"""
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from theme import (BLUE, BORDER, CYAN, GREEN, LEVELS, MONO, MUTED, PANEL, RUST, SANS, SKY, TEAL, TEXT, fade_in,
                   panel, svg, text)

OUT = Path(__file__).parent
USER = os.environ.get("GH_USER", "marciopaiva")

# languages that are mostly build glue and only add noise
IGNORED_LANGS = {"Makefile", "Batchfile", "PowerShell", "Procfile", "TeX", "Jinja", "M4", "Roff", "Nix",
                 "HTML", "CSS", "SCSS", "Handlebars", "Blade"}  # theme markup, not code
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# ------------------------------------------------------------------ data
def gql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r)
    if "errors" in res:
        raise RuntimeError(res["errors"])
    return res["data"]


Q_YEAR = """query($login:String!,$from:DateTime!,$to:DateTime!){
  user(login:$login){ createdAt
    contributionsCollection(from:$from,to:$to){
      totalCommitContributions totalPullRequestContributions
      contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
    } } }"""

Q_REPOS = """query($login:String!,$cursor:String){
  user(login:$login){
    repositories(first:100, after:$cursor, ownerAffiliations:[OWNER]){
      pageInfo{ hasNextPage endCursor }
      nodes{ name isFork stargazerCount
        languages(first:15, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } } } } }"""


def collect(token):
    now = datetime.now(timezone.utc)
    first = gql(Q_YEAR, {"login": USER, "from": (now - timedelta(days=365)).isoformat(),
                         "to": now.isoformat()}, token)["user"]
    created = datetime.fromisoformat(first["createdAt"].replace("Z", "+00:00"))
    last_year = first["contributionsCollection"]
    calendar = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]]
                for w in last_year["contributionCalendar"]["weeks"]]

    total = commits = prs = 0
    for year in range(created.year, now.year + 1):
        c = gql(Q_YEAR, {"login": USER, "from": f"{year}-01-01T00:00:00Z",
                         "to": f"{year}-12-31T23:59:59Z"}, token)["user"]["contributionsCollection"]
        total += c["contributionCalendar"]["totalContributions"]
        commits += c["totalCommitContributions"]
        prs += c["totalPullRequestContributions"]

    # each repository weighs the same, so one huge codebase does not hide the rest
    shares, colors, repos, stars, cursor = {}, {}, 0, 0, None
    while True:
        r = gql(Q_REPOS, {"login": USER, "cursor": cursor}, token)["user"]["repositories"]
        for n in r["nodes"]:
            if n["isFork"]:
                continue
            repos += 1
            stars += n["stargazerCount"]
            edges = [e for e in n["languages"]["edges"] if e["node"]["name"] not in IGNORED_LANGS]
            size = sum(e["size"] for e in edges)
            for e in edges:
                name = e["node"]["name"]
                shares[name] = shares.get(name, 0) + e["size"] / size
                colors[name] = e["node"]["color"] or "#8b949e"
        if not r["pageInfo"]["hasNextPage"]:
            break
        cursor = r["pageInfo"]["endCursor"]
    tot = sum(shares.values()) or 1
    langs = sorted(([k, colors[k], v * 100 / tot] for k, v in shares.items()), key=lambda x: -x[2])
    return {"total": total, "since": created.year, "commits": commits, "prs": prs, "repos": repos,
            "stars": stars, "last_year": last_year["contributionCalendar"]["totalContributions"],
            "langs": langs, "calendar": calendar}


# ------------------------------------------------------------------ helpers
def fmt(n):
    return f"{n:,}"


def streaks(cal):
    days = [c for w in cal for _, c in w]
    best = cur = 0
    for c in days:
        cur = cur + 1 if c else 0
        best = max(best, cur)
    current = 0
    for c in reversed(days):
        if not c:
            break
        current += 1
    return sum(1 for c in days if c), best, current


def level(c, mx):
    if c == 0:
        return 0
    r = (c / mx) ** 0.5
    return 1 if r <= .25 else 2 if r <= .45 else 3 if r <= .7 else 4


def shade(hex_color, f):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c * f))) for c in (r, g, b))


def card_head(W, title, right=None):
    out = [text(26, 38, title, 11.5, CYAN, MONO, 700, "start", 'letter-spacing="2"')]
    if right:
        out.append(f'<text x="{W - 26}" y="38" text-anchor="end" font-family="{MONO}" font-size="12.5">'
                   f'<tspan fill="{TEXT}" font-weight="700">{right[0]}</tspan><tspan fill="{MUTED}"> {right[1]}</tspan></text>')
    return "".join(out)


# ------------------------------------------------------------------ cards
def stats_card(d):
    W, H = 880, 150
    tiles = [(fmt(d["total"]), "contributions", f"since {d['since']}", CYAN),
             (fmt(d["commits"]), "commits", "private included", SKY),
             (fmt(d["stars"]), "stars earned", "on my repositories", RUST),
             (fmt(d["repos"]), "repositories", "public and private", TEAL)]
    tw, gap = 205, 20
    out = []
    for i, (num, lab, sub, c) in enumerate(tiles):
        x = i * (tw + gap)
        body = (f'<rect x="{x + .5}" y=".5" width="{tw - 1}" height="{H - 1}" rx="14" fill="{PANEL}" stroke="{BORDER}"/>'
                f'<path d="M{x + tw - 46} 1 H{x + tw - 14} a13 13 0 0 1 13 13 V46" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"/>'
                + text(x + 22, 70, num, 42, TEXT, SANS, 800, "start", 'letter-spacing="-1"')
                + text(x + 22, 102, lab.upper(), 11.5, c, MONO, 700, "start", 'letter-spacing="1.5"')
                + text(x + 22, 124, sub, 12, MUTED, MONO))
        out.append(fade_in(body, 0.1 + i * 0.15))
    return svg(W, H, "\n".join(out), "Stats: " + ", ".join(f"{t[0]} {t[1]}" for t in tiles))


def langs_card(d, limit=8):
    langs = d["langs"][:limit]
    rows = (len(langs) + 1) // 2
    W, H = 880, 70 + rows * 36
    mx = max(l[2] for l in langs) if langs else 1
    out = [panel(W, H), card_head(W, "MOST USED LANGUAGES", ("avg", "share per repository · private included"))]
    colw = (W - 52 - 40) / 2
    for i, (name, color, pct) in enumerate(langs):
        x = 26 + (i // rows) * (colw + 40)
        y = 74 + (i % rows) * 36
        bw = (colw - 190) * pct / mx
        out.append(f'<circle cx="{x + 5}" cy="{y - 4.5}" r="5" fill="{color}"/>'
                   + text(x + 18, y, name, 14, TEXT, SANS, 600)
                   + f'<rect x="{x + 130}" y="{y - 9}" width="{colw - 190:.1f}" height="8" rx="4" fill="#111c30"/>'
                   + f'<rect x="{x + 130}" y="{y - 9}" width="0" height="8" rx="4" fill="{color}">'
                     f'<animate attributeName="width" from="0" to="{max(bw, 4):.1f}" dur=".8s" begin="{.2 + i * .08:.2f}s" fill="freeze"/></rect>'
                   + text(x + colw, y, f"{pct:.1f}%", 12.5, MUTED, MONO, 400, "end"))
    return svg(W, H, "\n".join(out), "Languages: " + ", ".join(f"{l[0]} {l[2]:.1f}%" for l in langs))


def heatmap(d):
    W, H = 880, 214
    cal = d["calendar"][-53:]
    mx = max([c for w in cal for _, c in w] + [1])
    cell, gap, x0, y0 = 12, 3, 58, 72
    active, best, current = streaks(cal)
    out = [panel(W, H), card_head(W, "CONTRIBUTIONS · LAST 12 MONTHS", (fmt(d["last_year"]), "contributions"))]
    last_m = None
    for wi, week in enumerate(cal):
        x = x0 + wi * (cell + gap)
        m = int(week[0][0][5:7])
        if m != last_m and wi < len(cal) - 2:
            out.append(text(x, y0 - 10, MONTHS[m - 1], 11, MUTED, MONO))
            last_m = m
        cells = []
        for day, cnt in week:
            wd = (date.fromisoformat(day).weekday() + 1) % 7
            cells.append(f'<rect x="{x}" y="{y0 + wd * (cell + gap)}" width="{cell}" height="{cell}" rx="2.5" '
                         f'fill="{LEVELS[level(cnt, mx)]}"><title>{day}: {cnt}</title></rect>')
        out.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".3s" '
                   f'begin="{.1 + wi * .02:.2f}s" fill="freeze"/>{"".join(cells)}</g>')
    for i, lab in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        out.append(text(x0 - 10, y0 + i * (cell + gap) + 10, lab, 10.5, MUTED, MONO, 400, "end"))
    info = f"{active} active days  ·  longest streak {best}d  ·  current streak {current}d"
    out.append(text(26, H - 16, info, 11, MUTED, MONO))
    lx = W - 26 - 5 * 15 - 34
    out.append(text(lx - 8, H - 16, "less", 10.5, MUTED, MONO, 400, "end"))
    for i, c in enumerate(LEVELS):
        out.append(f'<rect x="{lx + i * 15}" y="{H - 26}" width="11" height="11" rx="2.5" fill="{c}"/>')
    out.append(text(lx + 5 * 15 + 4, H - 16, "more", 10.5, MUTED, MONO))
    return svg(W, H, "\n".join(out), f"{d['last_year']} contributions in the last 12 months")


def skyline(d):
    """Same calendar seen as an isometric city: each day is a tower whose height
    follows the square root of its contributions, so one busy day does not flatten the rest."""
    W, H = 880, 360
    cal = d["calendar"][-53:]
    mx = max([c for w in cal for _, c in w] + [1])
    WX, WY, DX, DY = 13.4, -1.8, 7.6, 6.4
    ZMAX, S, ox, oy = 92, 0.74, 70, 250

    def P(w, dd, z=0.0):
        return ox + w * WX + dd * DX, oy + w * WY + dd * DY - z

    def pts(*ps):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)

    def faces(w, dd, h):
        top = pts(P(w, dd, h), P(w + S, dd, h), P(w + S, dd + S, h), P(w, dd + S, h))
        front = pts(P(w, dd + S), P(w + S, dd + S), P(w + S, dd + S, h), P(w, dd + S, h))
        side = pts(P(w + S, dd), P(w + S, dd + S), P(w + S, dd + S, h), P(w + S, dd, h))
        return top, front, side

    n = len(cal)
    out = [panel(W, H), card_head(W, "CONTRIBUTIONS · SKYLINE"),
           f'<polygon points="{pts(P(-.4, -.4), P(n + .2, -.4), P(n + .2, 7.2), P(-.4, 7.2))}" '
           f'fill="#09101d" stroke="{BORDER}"/>']
    cells = []
    for wi, week in enumerate(cal):
        for day, cnt in week:
            wd = (date.fromisoformat(day).weekday() + 1) % 7
            cells.append((wd, -wi, wi, wd, day, cnt))
    cells.sort()  # painter's order: back rows first, right to left inside a row
    for *_, wi, wd, day, cnt in cells:
        c = LEVELS[level(cnt, mx)]
        h = 1.5 if cnt == 0 else 4 + ZMAX * (cnt / mx) ** 0.5
        top, front, side = faces(wi, wd, h)
        polys = [(top, c), (front, shade(c, .6)), (side, shade(c, .8))]
        if cnt == 0:
            out.append("<g>" + "".join(f'<polygon points="{p}" fill="{f}"/>' for p, f in polys) + "</g>")
            continue
        flat = faces(wi, wd, 1.5)
        dl = .2 + wi * .03
        anim = "".join(f'<polygon points="{p}" fill="{f}"><animate attributeName="points" from="{p0}" to="{p}" '
                       f'dur=".7s" begin="{dl:.2f}s" fill="freeze" calcMode="spline" keySplines=".2 .8 .3 1" keyTimes="0;1"/></polygon>'
                       for (p, f), p0 in zip(polys, flat))
        out.append(f'<g>{anim}<title>{day}: {cnt} contribution{"" if cnt == 1 else "s"}</title></g>')
    last_m = None
    for wi, week in enumerate(cal):
        m = int(week[0][0][5:7])
        if m != last_m and wi < n - 2:
            x, y = P(wi, 8.2)
            out.append(text(round(x, 1), round(y + 4, 1), MONTHS[m - 1], 11, MUTED, MONO))
            last_m = m
    active, best, _ = streaks(cal)
    out.append(text(26, H - 18, f"{fmt(d['last_year'])} contributions · {active} active days · longest streak {best}d · height = contributions per day",
                    11, MUTED, MONO))
    return svg(W, H, "\n".join(out), f"{d['last_year']} contributions in the last 12 months, as an isometric skyline")


def render(d):
    (OUT / "stats.svg").write_text(stats_card(d), encoding="utf-8")
    (OUT / "langs.svg").write_text(langs_card(d), encoding="utf-8")
    (OUT / "heatmap.svg").write_text(heatmap(d), encoding="utf-8")
    (OUT / "skyline.svg").write_text(skyline(d), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--mock":
        data = json.loads(Path(sys.argv[2]).read_text())
    else:
        token = os.environ.get("GH_TOKEN")
        if not token:
            sys.exit("GH_TOKEN is not set; nothing was changed.")
        data = collect(token)
        print(json.dumps({k: v for k, v in data.items() if k != "calendar"}))
    render(data)
