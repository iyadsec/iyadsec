"""Build the README stats cards as static SVGs from public GitHub data.

Standard library only. Needs GITHUB_TOKEN and GITHUB_REPOSITORY_OWNER.
"""
import json
import os
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

OUT = Path("assets/stats")
GOLD, TEXT, MUTED, BG = "#E0BC69", "#F4ECD8", "#B9C6D3", "#0D1B2B"
SHADES = ["#E0BC69", "#5B9BD5", "#7FC8A9", "#D98E73", "#A99BD8", "#8796A5"]
QUERY = """query($login:String!){user(login:$login){
 pullRequests{totalCount} issues{totalCount} followers{totalCount}
 repositories(first:100,privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false){nodes{
  name stargazerCount
  defaultBranchRef{target{... on Commit{history{totalCount}}}}
  languages(first:20){edges{size node{name}}}}}
 contributionsCollection{contributionCalendar{totalContributions
  weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "User-Agent": "readme-stats-cards"})
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors") or not body["data"]["user"]:
        raise SystemExit(f"GitHub API error: {body.get('errors')}")
    return body["data"]["user"]


def text(x, y, s, size=16, fill=TEXT, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')


def card(name, w, h, title, body):
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" font-family="-apple-system,\'Segoe UI\',Helvetica,Arial,sans-serif">'
        f'<title>{escape(title)}</title><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="10" '
        f'fill="{BG}" stroke="#C9A04C" stroke-width="1.5"/>{body}</svg>\n')


def day(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%b %Y}"


def longest_streak(days):
    best, run = [], []
    for d in days:
        run = run + [d["date"]] if d["contributionCount"] else []
        if len(run) > len(best):
            best = run
    return best


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    u = fetch(os.environ["GITHUB_REPOSITORY_OWNER"])
    repos = u["repositories"]["nodes"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]

    commits = sum(r["defaultBranchRef"]["target"]["history"]["totalCount"]
                  for r in repos if r["defaultBranchRef"])
    rows = [("Public repositories", len(repos)),
            ("Commits in public repositories", commits),
            ("Pull requests", u["pullRequests"]["totalCount"]),
            ("Stars earned", sum(r["stargazerCount"] for r in repos)),
            ("Followers", u["followers"]["totalCount"]),
            ("Issues opened", u["issues"]["totalCount"])]
    rows = [r for r in rows if r[1]][:5]  # counts still at zero are left out

    sizes = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:6]
    height = 164 if len(rows) <= 3 and len(top) <= 4 else 210

    body = text(26, 40, "GitHub activity", 20, GOLD, 700)
    for i, (label, n) in enumerate(rows):
        y = 74 + i * 27
        body += text(26, y, label) + text(454, y, f"{n:,}", 16, TEXT, 700, "end")
    card("stats.svg", 480, height, "GitHub activity", body)

    body = text(26, 40, "Most used languages", 20, GOLD, 700)
    body += '<clipPath id="b"><rect x="26" y="60" width="428" height="12" rx="6"/></clipPath><g clip-path="url(#b)">'
    x = 26.0
    for (name, size), color in zip(top, SHADES):
        w = 428 * size / total
        body += f'<rect x="{x:.2f}" y="60" width="{w:.2f}" height="12" fill="{color}"/>'
        x += w
    body += "</g>"
    for i, ((name, size), color) in enumerate(zip(top, SHADES)):
        cx, y = 26 + (i % 2) * 220, 108 + (i // 2) * 32
        pct = 100 * size / total
        label = "<0.1%" if pct < 0.1 else f"{pct:.1f}%"
        body += f'<circle cx="{cx+6}" cy="{y-5}" r="6" fill="{color}"/>' + text(cx + 20, y, f"{name} {label}")
    card("languages.svg", 480, height, "Most used languages", body)

    streak = longest_streak(days)
    active = sum(1 for d in days if d["contributionCount"])
    span = f"{day(days[0]['date'])} to {day(days[-1]['date'])}"
    run = f"{day(streak[0])} to {day(streak[-1])}" if streak else ""
    plural = "day" if len(streak) == 1 else "days"
    cols = [(f"{cal['totalContributions']:,}", "Contributions, past year", span),
            (active, "Active days, past year", span),
            (f"{len(streak)} {plural}", "Longest streak, past year", run)]
    body = ""
    for i, (n, label, note) in enumerate(cols):
        cx = 163 + i * 327
        body += (text(cx, 66, n, 38, TEXT, 700, "middle") + text(cx, 100, label, 17, GOLD, 600, "middle")
                 + text(cx, 127, note, 14, MUTED, 400, "middle"))
        if i:
            body += f'<path d="M{i*327} 34v92" stroke="#C9A04C" stroke-opacity=".4"/>'
    card("activity.svg", 980, 156, "Contribution activity", body)


if __name__ == "__main__":
    main()
