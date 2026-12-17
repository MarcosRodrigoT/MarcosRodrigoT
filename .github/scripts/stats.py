"""Generate the profile stats card (images/stats.svg).

Runs in GitHub Actions with the workflow's own GITHUB_TOKEN: no personal token,
nothing to renew, no external service. If a run fails, the last SVGs stay in place.
Standard library only.
"""
import json
import os
import sys
import urllib.request
from html import escape

USER = os.environ.get("STATS_USER", "MarcosRodrigoT")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = os.environ.get("STATS_OUT", "images")

BG0, BG1 = "#0E082F", "#1A0B3A"
CYAN, MAGENTA, TEXT, MUTED = "#22C5F7", "#E524B5", "#E6EDF3", "#9AA4B2"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
      }
    }
  }
}
"""


def gql():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]


def frame(w, h, title, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{MAGENTA}"/></linearGradient>
</defs>
<style>
  .t {{ font: 600 17px 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; fill: {CYAN}; }}
  .l {{ font: 400 13px 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; fill: {TEXT}; }}
  .v {{ font: 700 13px 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; fill: {TEXT}; }}
  .m {{ font: 400 11px 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; fill: {MUTED}; }}
</style>
<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="url(#bg)" stroke="url(#edge)" stroke-opacity="0.8"/>
<text x="24" y="34" class="t">{escape(title)}</text>
{body}
</svg>
"""


def stats_card(u):
    repos = u["repositories"]
    stars = sum(n["stargazerCount"] for n in repos["nodes"])
    rows = [
        ("★", "Stars on my repositories", stars),
        ("◆", "Contributions in the last year", u["contributionsCollection"]["contributionCalendar"]["totalContributions"]),
        ("⇄", "Pull requests", u["pullRequests"]["totalCount"]),
        ("▣", "Public repositories", repos["totalCount"]),
        ("●", "Followers", u["followers"]["totalCount"]),
    ]
    body = []
    for i, (icon, label, value) in enumerate(rows):
        y = 66 + i * 25
        body.append(f'<text x="26" y="{y}" class="v" style="fill:{MAGENTA}">{icon}</text>'
                    f'<text x="48" y="{y}" class="l">{escape(label)}</text>'
                    f'<text x="{340-24}" y="{y}" class="v" text-anchor="end">{value:,}</text>')
    return frame(340, 195, "GitHub stats", "\n".join(body))


def main():
    u = gql()
    os.makedirs(OUT, exist_ok=True)
    for name, svg in (("stats.svg", stats_card(u)),):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(svg)
    print("ok")


if __name__ == "__main__":
    main()
