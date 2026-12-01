"""Builds the profile stats card (assets/stats-dark.svg + assets/stats-light.svg).

Runs daily from .github/workflows/update-stats.yml. Shows what GitHub's own
contribution graph does not: streaks, active days and top languages.
"""

import datetime
import json
import os
import urllib.request
from html import escape

USERNAME = "VIK-DD"
API = "https://api.github.com/graphql"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      nodes {
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""

# Markup and config don't say much about what someone writes.
IGNORED_LANGUAGES = {"HTML", "CSS", "SCSS", "Less", "Dockerfile", "Makefile",
                     "Procfile", "Shell", "Batchfile", "PowerShell", "Jupyter Notebook"}
TOP_N = 5

THEMES = {
    "dark": {"bg": "#0d1117", "border": "#30363d", "text": "#e6edf3",
             "muted": "#8b949e", "track": "#21262d", "accent": "#58a6ff"},
    "light": {"bg": "#ffffff", "border": "#d0d7de", "text": "#1f2328",
              "muted": "#656d76", "track": "#eaeef2", "accent": "#0969da"},
}
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def fetch(token):
    req = urllib.request.Request(
        API,
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        payload = json.load(resp)
    if "errors" in payload:
        raise SystemExit(f"GraphQL errors: {payload['errors']}")
    return payload["data"]["user"]


def streaks(days, today):
    """days: list of (date, count) sorted by date. Returns (current, longest, active)."""
    longest = run = 0
    for _, count in days:
        run = run + 1 if count > 0 else 0
        longest = max(longest, run)
    active = sum(1 for _, c in days if c > 0)

    # A streak is still alive if the only gap is today (the day isn't over yet).
    current = 0
    for d, count in reversed(days):
        if d > today:
            continue
        if count > 0:
            current += 1
        elif d == today and current == 0:
            continue
        else:
            break
    return current, longest, active


def top_languages(repos):
    totals, colors = {}, {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in IGNORED_LANGUAGES:
                continue
            totals[name] = totals.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#8b949e"
    grand = sum(totals.values())
    if not grand:
        return []
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    top = [(n, s / grand, colors[n]) for n, s in ranked[:TOP_N]]
    rest = 1 - sum(p for _, p, _ in top)
    if rest > 0.005:
        top.append(("Other", rest, "#8b949e"))
    return top


def build_svg(theme, total, current, longest, active, langs):
    t = THEMES[theme]
    width, height = 800, 210
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="GitHub stats for {USERNAME}">',
        f"<title>GitHub stats for {USERNAME}</title>",
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="14" '
        f'fill="{t["bg"]}" stroke="{t["border"]}"/>',
    ]

    def day_word(n):
        return "day" if n == 1 else "days"

    metrics = [
        ("Contributions", f"{total:,}", "in the last year"),
        ("Current streak", f"{current}", day_word(current)),
        ("Longest streak", f"{longest}", day_word(longest)),
        ("Active days", f"{active}", "in the last year"),
    ]
    col = (width - 64) / len(metrics)
    for i, (label, value, unit) in enumerate(metrics):
        x = 32 + i * col
        color = t["accent"] if label == "Current streak" else t["text"]
        p.append(f'<text x="{x:.0f}" y="44" font-family="{FONT}" font-size="12" '
                 f'fill="{t["muted"]}">{label}</text>')
        p.append(f'<text x="{x:.0f}" y="78" font-family="{FONT}" font-size="28" '
                 f'font-weight="700" fill="{color}">{value}</text>')
        p.append(f'<text x="{x:.0f}" y="96" font-family="{FONT}" font-size="11" '
                 f'fill="{t["muted"]}">{unit}</text>')

    # Language bar
    bar_x, bar_y, bar_w, bar_h = 32, 148, width - 64, 10
    p.append(f'<text x="{bar_x}" y="{bar_y - 10}" font-family="{FONT}" font-size="12" '
             f'fill="{t["muted"]}">Top languages</text>')
    p.append(f'<clipPath id="bar"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" '
             f'height="{bar_h}" rx="5"/></clipPath>')
    p.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" '
             f'fill="{t["track"]}"/>')
    p.append('<g clip-path="url(#bar)">')
    x = bar_x
    for name, share, color in langs:
        w = share * bar_w
        p.append(f'<rect x="{x:.2f}" y="{bar_y}" width="{w + 0.5:.2f}" height="{bar_h}" '
                 f'fill="{color}"><title>{escape(name)} {share:.0%}</title></rect>')
        x += w
    p.append("</g>")

    # Legend
    lx, ly = bar_x, bar_y + 36
    for name, share, color in langs:
        label = f"{escape(name)} {share * 100:.1f}%"
        p.append(f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{color}"/>')
        p.append(f'<text x="{lx + 16}" y="{ly}" font-family="{FONT}" font-size="12" '
                 f'fill="{t["text"]}">{label}</text>')
        lx += 16 + len(label) * 7.2 + 22

    p.append("</svg>")
    return "\n".join(p) + "\n"


def main():
    user = fetch(os.environ["GH_TOKEN"])
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = sorted(
        (datetime.date.fromisoformat(d["date"]), d["contributionCount"])
        for w in cal["weeks"] for d in w["contributionDays"]
    )
    current, longest, active = streaks(days, datetime.date.today())
    langs = top_languages(user["repositories"]["nodes"])
    os.makedirs("assets", exist_ok=True)
    for theme in THEMES:
        with open(f"assets/stats-{theme}.svg", "w") as f:
            f.write(build_svg(theme, cal["totalContributions"], current, longest, active, langs))


if __name__ == "__main__":
    main()
