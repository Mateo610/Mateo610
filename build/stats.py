"""Draws the GitHub stats strip. Runs daily from .github/workflows/stats.yml."""
import json, os, sys, urllib.request
from collections import Counter
from draw import OUT, THEMES, save, text

USER = "Mateo610"
QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
  nodes{languages(first:10){edges{size node{name}}}}}}}"""


def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]})
    data = json.load(urllib.request.urlopen(req))
    if data.get("errors"):
        sys.exit(str(data["errors"]))
    u = data["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    # each repo counts equally, so one large repo can't swamp the rest
    langs = Counter()
    for r in u["repositories"]["nodes"]:
        e = r["languages"]["edges"]
        for x in e:
            langs[x["node"]["name"]] += x["size"] / sum(y["size"] for y in e)
    return dict(total=cal["totalContributions"], active=sum(d > 0 for w in days for d in w),
                repos=u["repositories"]["totalCount"], weeks=[sum(w) for w in days], langs=langs.most_common(4))


def draw(s):
    for theme, c in THEMES.items():
        if s is None:
            save("stats", theme, 840, 60, "Stats load after the first run",
                 text("GitHub stats appear here after the first run", 420, 38, 20, c["mute"], anchor="middle"))
            continue
        b = ""
        for i, (n, label) in enumerate([(f'{s["total"]:,}', "contributions, past year"), (str(s["active"]), "active days"), (str(s["repos"]), "public repos")]):
            x = (6, 236, 366)[i]
            b += text(n, x, 46, 50, c["ink"], "head") + text(label, x, 72, 18, c["mute"])
        top = max(s["weeks"]) or 1
        for i, v in enumerate(s["weeks"]):
            h = max(3, 80 * v / top)
            b += f'<rect x="{6 + i * 9:.0f}" y="{182 - h:.1f}" width="6" height="{h:.1f}" rx="1" fill="{c["hot"] if v else c["line"]}"/>'
        whole = sum(v for _, v in s["langs"]) or 1
        for i, (n, v) in enumerate(s["langs"]):
            y = 22 + i * 45
            b += text(n, 546, y + 6, 19, c["ink"]) + text(f"{100 * v / whole:.0f}%", 834, y + 6, 19, c["mute"], anchor="end")
            b += f'<rect x="546" y="{y + 15}" width="288" height="7" rx="2" fill="{c["line"]}"/><rect x="546" y="{y + 15}" width="{288 * v / whole:.0f}" height="7" rx="2" fill="{c["ink"]}"/>'
        save("stats", theme, 840, 196, f'{s["total"]} contributions in the last year, {s["active"]} active days, {s["repos"]} public repos', b)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    draw(None if "--empty" in sys.argv else fetch())
