#!/usr/bin/env python3
"""Generate stats.svg, top-langs.svg and activity.svg for a GitHub profile README.

Usage:
  GH_TOKEN=... GH_USER=name python3 tools/generate_stats.py          # real data (used by the workflow)
  python3 tools/generate_stats.py --demo                              # sample data, for previewing the design
  python3 tools/generate_stats.py --placeholder                       # "waiting for first run" cards
"""
import json, os, sys, urllib.request
from datetime import datetime
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
OR, RD, BL, GR, TX, MU = "#f89820", "#e76f00", "#5382a1", "#6db33f", "#f0f3f6", "#8b949e"
CYCLE = [OR, RD, BL, GR, "#a371f7", MU]

QUERY = """
query($login:String!){user(login:$login){
  followers{totalCount}
  repositories(ownerAffiliations:OWNER,isFork:false,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){
    totalCount
    nodes{name stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}
  }
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}
  }
}}"""


def fetch(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload or not payload.get("data", {}).get("user"):
        raise SystemExit(f"GitHub API error: {payload.get('errors') or payload}")
    u = payload["data"]["user"]
    repos = u["repositories"]["nodes"]
    langs = {}
    for repo in repos:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cc = u["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return {
        "followers": u["followers"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
        "days": [(d["date"], d["contributionCount"]) for d in days],
    }


def demo():
    import math
    days = [(f"2026-11-{i+1:02d}" if i < 30 else "2026-12-01", max(0, int(4 + 4 * math.sin(i / 2.2) + (i % 5)))) for i in range(31)]
    return {"followers": 12, "repos": 9, "stars": 7, "commits": 214, "prs": 18, "issues": 5,
            "langs": [("Java", 620000), ("HTML", 150000), ("CSS", 90000), ("JavaScript", 40000), ("Shell", 12000)], "days": days}


def frame(w, h, body, rx=16):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><defs>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{OR}"/><stop offset=".5" stop-color="{RD}"/><stop offset="1" stop-color="{BL}"/></linearGradient>
<clipPath id="clip"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0a0e17"/><stop offset="1" stop-color="#1b1208"/></linearGradient>
<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#fff" stroke-opacity=".05"/></pattern>
<filter id="blur" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="40"/></filter>
<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{OR}" stop-opacity=".45"/><stop offset="1" stop-color="{OR}" stop-opacity="0"/></linearGradient>
<radialGradient id="vig" cx=".5" cy=".5" r=".8"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".5"/></radialGradient>
</defs><g clip-path="url(#clip)"><rect width="{w}" height="{h}" fill="url(#bg)"/><rect width="{w}" height="{h}" fill="url(#grid)"/>
<circle cx="{w*.12}" cy="{h*.15}" r="{h*.5}" fill="{OR}" opacity=".28" filter="url(#blur)"><animate attributeName="cx" values="{w*.12};{w*.24};{w*.12}" dur="13s" repeatCount="indefinite"/></circle>
<circle cx="{w*.88}" cy="{h*.9}" r="{h*.55}" fill="{BL}" opacity=".34" filter="url(#blur)"><animate attributeName="cx" values="{w*.88};{w*.74};{w*.88}" dur="15s" repeatCount="indefinite"/></circle>
{body}<rect width="{w}" height="{h}" fill="url(#vig)"/></g>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{rx-1}" fill="none" stroke="url(#g)" stroke-opacity=".55" stroke-width="2"/></svg>'''


def title(text, tag):
    return (f'<text x="28" y="30" font-family="{MONO}" font-size="12" fill="{OR}" letter-spacing="3">// {tag}</text>'
            f'<text x="28" y="56" font-family="{SANS}" font-size="22" font-weight="800" fill="{TX}">{text}</text>')


def waiting(w, h, name):
    body = title(name, "WAITING FOR FIRST RUN") + (
        f'<text x="{w/2}" y="{h/2+30}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{MU}">'
        f'Actions &#8594; Update Profile Stats &#8594; Run workflow</text>')
    return frame(w, h, body)


def stats_svg(d):
    if not d:
        return waiting(490, 200, "GitHub Stats")
    items = [("STARS", d["stars"]), ("COMMITS (1Y)", d["commits"]), ("PULL REQUESTS", d["prs"]),
             ("ISSUES", d["issues"]), ("REPOSITORIES", d["repos"]), ("FOLLOWERS", d["followers"])]
    t = ""
    for i, (label, val) in enumerate(items):
        x, y, c = 24 + (i % 3) * 152, 74 + (i // 3) * 62, CYCLE[i % 4]
        t += (f'<g transform="translate({x},{y})"><rect width="142" height="54" rx="10" fill="#0d1117" fill-opacity=".65" stroke="{c}" stroke-opacity=".7"/>'
              f'<text x="12" y="19" font-family="{MONO}" font-size="10" fill="{MU}" letter-spacing="1">{label}</text>'
              f'<text x="12" y="44" font-family="{SANS}" font-size="24" font-weight="800" fill="{c}">{val:,}</text></g>')
    return frame(490, 200, title("GitHub Stats", "OVERVIEW") + t)


def langs_svg(d):
    if not d:
        return waiting(490, 200, "Most Used Languages")
    top = d["langs"][:5]
    total = sum(s for _, s in top) or 1
    t = ""
    for i, (name, size) in enumerate(top):
        pct, y, c = size / total * 100, 80 + i * 22, CYCLE[i % len(CYCLE)]
        t += (f'<text x="28" y="{y+9}" font-family="{SANS}" font-size="13" font-weight="600" fill="{TX}">{escape(name)}</text>'
              f'<rect x="150" y="{y}" width="260" height="10" rx="5" fill="#fff" fill-opacity=".08"/>'
              f'<rect x="150" y="{y}" width="0" height="10" rx="5" fill="{c}"><animate attributeName="width" from="0" to="{max(pct*2.6, 6):.1f}" dur="1.2s" begin="{i*0.15:.2f}s" fill="freeze"/></rect>'
              f'<text x="462" y="{y+9}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{MU}">{pct:.1f}%</text>')
    return frame(490, 200, title("Most Used Languages", "LANGUAGES") + t)


def activity_svg(d):
    if not d:
        return waiting(1000, 270, "Contribution Activity")
    days = d["days"][-30:]
    n = len(days)
    mx = max((c for _, c in days), default=0) or 1
    x0, x1, y0, y1 = 56, 960, 92, 222
    pts = [(x0 + i * (x1 - x0) / max(n - 1, 1), y1 - c / mx * (y1 - y0)) for i, (_, c) in enumerate(days)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{x0},{y1} {line} {x1},{y1}"
    grid = ""
    for k in range(4):
        gy = y1 - k * (y1 - y0) / 3
        grid += (f'<line x1="{x0}" y1="{gy:.1f}" x2="{x1}" y2="{gy:.1f}" stroke="#fff" stroke-opacity=".08"/>'
                 f'<text x="{x0-10}" y="{gy+4:.1f}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{MU}">{round(mx*k/3)}</text>')
    labels = ""
    for i in range(0, n, 5):
        labels += (f'<text x="{pts[i][0]:.1f}" y="{y1+22}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{MU}">'
                   f'{datetime.strptime(days[i][0], "%Y-%m-%d").strftime("%b %d")}</text>')
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{TX}" stroke="{OR}" stroke-width="1.5"><title>{days[i][0]}: {days[i][1]}</title></circle>' for i, (x, y) in enumerate(pts))
    total = sum(c for _, c in days)
    body = (title("Contribution Activity", "LAST 30 DAYS")
            + f'<text x="972" y="48" text-anchor="end" font-family="{SANS}" font-size="16" fill="{MU}"><tspan fill="{OR}" font-weight="800" font-size="24">{total:,}</tspan> contributions</text>'
            + grid + f'<polygon points="{area}" fill="url(#area)"/>'
            + f'<polyline points="{line}" fill="none" stroke="{OR}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"><animate attributeName="stroke-dashoffset" from="1" to="0" dur="2s" fill="freeze"/></polyline>'
            + dots + labels)
    return frame(1000, 270, body, rx=18)


def main():
    if "--placeholder" in sys.argv:
        data = None
    elif "--demo" in sys.argv:
        data = demo()
    else:
        user, token = os.environ.get("GH_USER"), os.environ.get("GH_TOKEN")
        if not user or not token:
            raise SystemExit("Set GH_USER and GH_TOKEN, or use --demo / --placeholder")
        data = fetch(user, token)
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("stats.svg", stats_svg), ("top-langs.svg", langs_svg), ("activity.svg", activity_svg)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(fn(data))
        print("wrote", name)


if __name__ == "__main__":
    main()
