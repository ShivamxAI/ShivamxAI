"""Generate repository-hosted SVG assets from GitHub's official APIs."""
import json
import os
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
API = "https://api.github.com"
PALETTE = ["#60a5fa", "#22d3ee", "#c084fc", "#34d399", "#fbbf24", "#f472b6"]


def github(path, token, payload=None):
    req = Request(
        API + path,
        data=json.dumps(payload).encode() if payload else None,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "User-Agent": "profile-assets-generator",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urlopen(req, timeout=30) as response:
        result = json.load(response)
    if isinstance(result, dict) and result.get("errors"):
        raise RuntimeError("GitHub GraphQL errors: " + str(result["errors"]))
    return result


def collect(username, token):
    login = quote(username, safe="")
    profile = github("/users/" + login, token)
    repos = []
    page = 1
    while True:
        batch = github("/users/" + login + "/repos?" + urlencode(
            {"type": "owner", "per_page": 100, "page": page}), token)
        repos.extend(r for r in batch if not r["fork"] and not r["private"])
        if len(batch) < 100:
            break
        page += 1
    languages = Counter()
    for repo in repos:
        name = "/".join(quote(part, safe="") for part in repo["full_name"].split("/"))
        languages.update(github("/repos/" + name + "/languages", token))
    query = """query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date weekday contributionCount } }
          }
        }
      }
    }"""
    data = github("/graphql", token, {"query": query, "variables": {"login": username}})
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return {
        "repos": len(repos),
        "stars": sum(r["stargazers_count"] for r in repos),
        "forks": sum(r["forks_count"] for r in repos),
        "followers": profile["followers"],
        "languages": languages,
        "calendar": calendar,
    }


def streaks(weeks):
    days = {date.fromisoformat(d["date"]): d["contributionCount"]
            for week in weeks for d in week["contributionDays"]}
    if not days:
        return 0, 0
    longest = run = 0
    day = min(days)
    while day <= max(days):
        run = run + 1 if days.get(day, 0) else 0
        longest = max(longest, run)
        day += timedelta(days=1)
    current = 0
    day = max(days)
    # A zero-count latest day does not end the streak until that day passes.
    if not days.get(day):
        day -= timedelta(days=1)
    while days.get(day, 0):
        current += 1
        day -= timedelta(days=1)
    return current, longest


def svg_open(w, h, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title, quote=True)}">'
            f'<title>{escape(title)}</title>'
            f'<rect width="{w}" height="{h}" rx="16" fill="#111c2e"/>'
            '<g font-family="system-ui,Segoe UI,Arial,sans-serif">')


def text(x, y, value, size=16, color="#e2e8f0", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}">{escape(str(value))}</text>')


def stats_svg(data, stamp):
    current, longest = streaks(data["calendar"]["weeks"])
    out = [svg_open(960, 320, "GitHub activity snapshot"),
           text(24, 36, "GitHub activity snapshot", 22, "#f8fafc", 700),
           text(24, 57, "Owned public repositories · Visible contribution calendar", 12, "#94a3b8")]
    metrics = [
        ("Public repositories", data["repos"]), ("Stars received", data["stars"]),
        ("Repository forks", data["forks"]), ("Followers", data["followers"]),
        ("Contributions · past year", data["calendar"]["totalContributions"]),
        ("Current streak", f"{current} days"), ("Longest streak · past year", f"{longest} days"),
    ]
    for i, (label, val) in enumerate(metrics):
        x, y = 24 + (i % 2) * 240, 89 + (i // 2) * 55
        out += [text(x, y, label, 12, "#94a3b8"), text(x, y+25, f"{val:,}" if isinstance(val,int) else val, 22, "#67e8f9", 700)]
    out += ['<path d="M494 74V281" stroke="#334155"/>',
            text(520, 90, "Languages by code bytes", 16, "#f8fafc", 700)]
    langs = Counter(data["languages"])
    total = sum(langs.values())
    if total:
        top = langs.most_common(5)
        other = total - sum(v for _,v in top)
        if other:
            top.append(("Other", other))
        bar_x = 520
        for i,(name,count) in enumerate(top):
            w = 416 * count / total
            out.append(f'<rect x="{bar_x:.2f}" y="109" width="{w:.2f}" height="9" fill="{PALETTE[i]}"/>')
            bar_x += w
            y = 146 + i*24
            out += [f'<circle cx="526" cy="{y-4}" r="4" fill="{PALETTE[i]}"/>',
                    text(539, y, name[:28], 13),
                    f'<text x="936" y="{y}" text-anchor="end" font-size="13" fill="#cbd5e1">{count/total:.1%}</text>']
    else:
        out.append(text(520, 126, "No language data available.", 14, "#94a3b8"))
    out += [text(24, 306, "Updated " + stamp + " UTC", 11, "#94a3b8"), "</g></svg>"]
    return "\n".join(out) + "\n"


def snake_svg(calendar, stamp):
    weeks = calendar["weeks"]
    if not weeks:
        return placeholder("Contribution snake", "No visible contribution calendar was returned.", 220)
    count_max = max((d["contributionCount"] for week in weeks for d in week["contributionDays"]), default=0)
    gap = min(16, 848 / max(len(weeks), 1))
    x0 = 48
    y0 = 71
    side = gap - 3
    # Visit all real calendar days in a serpentine path through week columns.
    cells = []
    for i, week in enumerate(weeks):
        ordered = sorted(week["contributionDays"], key=lambda d: d["weekday"], reverse=bool(i % 2))
        for d in ordered:
            cells.append((x0 + i*gap, y0 + d["weekday"]*gap, d))
    if not cells:
        return placeholder("Contribution snake", "No visible contribution calendar was returned.", 220)
    duration = max(12, len(cells)*.095)
    out = [svg_open(960, 220, "Animated GitHub contribution snake"),
           text(24, 36, "Contribution snake", 22, "#f8fafc", 700),
           text(24, 55, "A journey through your visible contribution calendar", 12, "#94a3b8")]
    colors = ["#253449", "#154f69", "#167e98", "#13a6b8", "#67e8f9"]
    points = []
    for i,(x,y,d) in enumerate(cells):
        n=d["contributionCount"]
        color=colors[0 if not n else min(4, 1 + int(3*n/max(count_max,1)))]
        points.append((x+side/2, y+side/2))
        out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{side:.2f}" height="{side:.2f}" rx="2.5" fill="{color}"><title>{d["date"]}: {n} contributions</title>')
        if n and i > 0:
            frac=i/len(cells)
            out.append(f'<animate attributeName="fill" values="{color};#253449;#253449" keyTimes="0;{frac:.6f};1" calcMode="discrete" dur="{duration:.3f}s" repeatCount="indefinite"/>')
        out.append("</rect>")
    # Discrete x/y animations follow exact calendar-cell order. Negative offsets
    # make the smaller tail segments follow the head, and loop automatically.
    if len(points)>1:
        for j in reversed(range(6)):
            radius=max(2,side*.48-j*.32)
            fill=("#f8fafc" if j==0 else "#38bdf8")
            # Shift the index sequence, so every segment remains on actual grid cells.
            shifted=[points[max(0, i-j)] for i in range(len(points))]
            sx=";".join(f"{x:.2f}" for x,y in shifted)
            sy=";".join(f"{y:.2f}" for x,y in shifted)
            out += [f'<circle cx="{shifted[0][0]:.2f}" cy="{shifted[0][1]:.2f}" r="{radius:.2f}" fill="{fill}">',
                    f'<animate attributeName="cx" values="{sx}" calcMode="discrete" dur="{duration:.3f}s" repeatCount="indefinite"/>',
                    f'<animate attributeName="cy" values="{sy}" calcMode="discrete" dur="{duration:.3f}s" repeatCount="indefinite"/>', "</circle>"]
    out += [text(24, 205, str(calendar["totalContributions"]) + " visible contributions · Updated " + stamp + " UTC", 12, "#94a3b8"), "</g></svg>"]
    return "\n".join(out) + "\n"


def placeholder(title, note, height=160):
    return "\n".join([svg_open(960,height,title), text(28,44,title,22,"#f8fafc",700),
                       text(28,78,note,15,"#94a3b8"),
                       text(28,108,"Run the Refresh profile assets workflow to generate live data.",13,"#67e8f9"), "</g></svg>"])+"\n"


def main():
    data = collect(os.environ["PROFILE_USERNAME"], os.environ["GITHUB_TOKEN"])
    stamp = datetime.now(timezone.utc).date().isoformat()
    # Generate both successfully before touching either file.
    assets = {"github-stats.svg": stats_svg(data, stamp),
              "contribution-snake.svg": snake_svg(data["calendar"], stamp)}
    for name, svg in assets.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")
    print("Generated both profile SVGs.")


if __name__ == "__main__":
    main()
