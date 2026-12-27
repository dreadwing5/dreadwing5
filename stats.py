"""Draws stats.svg: public GitHub totals and the most used languages as a pixel skyline, one lit window for each percent."""
import json
import os
import random
import urllib.request
from collections import Counter
from html import escape

USER = "dreadwing5"
SHOWN = 6
LEFT_OUT = {"HTML", "CSS", "SCSS", "EJS", "Pug", "Jupyter Notebook"}

WIDTH, HEIGHT = 804, 330
GROUND = 286
COLUMNS = 5
WINDOW, GAP = 9, 6
WALL = 10
SKY, HILL, TOWER, ROOF = "#0f1530", "#18214a", "#2b3d86", "#5a74c9"
LIT, DARK, INK, SOFT = "#ffd37a", "#1b2759", "#f3f1e7", "#a9b4dc"

# NOTE: only public repositories are asked for, so a token that can see more draws the same languages.
QUERY = """query($user: String!, $after: String) {
  user(login: $user) {
    contributionsCollection { contributionCalendar { totalContributions } }
    pullRequests { totalCount }
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes { stargazerCount languages(first: 20) { edges { size node { name } } } }
    }
  }
}"""


def ask(after):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"user": USER, "after": after}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        raise SystemExit(answer["errors"])
    return answer["data"]["user"]


def load():
    sizes, stars, after = Counter(), 0, None
    while True:
        user = ask(after)
        for repository in user["repositories"]["nodes"]:
            stars += repository["stargazerCount"]
            for edge in repository["languages"]["edges"]:
                if edge["node"]["name"] not in LEFT_OUT:
                    sizes[edge["node"]["name"]] += edge["size"]
        page = user["repositories"]["pageInfo"]
        if not page["hasNextPage"]:
            break
        after = page["endCursor"]
    totals = {
        "contributions in the last year": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "pull requests": user["pullRequests"]["totalCount"],
        "stars": stars,
    }
    whole = sum(sizes.values())
    return totals, [(name, 100 * size / whole) for name, size in sizes.most_common(SHOWN)]


def rect(x, y, width, height, fill):
    return f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" fill="{fill}"/>'


def text(x, y, words, size, fill, weight=400, anchor="middle"):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(words)}</text>'


def building(centre, name, percent):
    lit = max(1, round(percent))
    rows = max(2, -(-lit // COLUMNS))
    width = 2 * WALL + COLUMNS * WINDOW + (COLUMNS - 1) * GAP
    height = 2 * WALL + rows * WINDOW + (rows - 1) * GAP
    x, y = centre - width / 2, GROUND - height
    spots = [(row, column) for row in range(rows) for column in range(COLUMNS)]
    # NOTE: seeded by name, so the windows only change when the percentage does.
    bright = set(random.Random(name).sample(spots, min(lit, len(spots))))
    parts = [rect(x, y, width, height, TOWER), rect(x - 4, y - 6, width + 8, 6, ROOF)]
    for row, column in spots:
        fill = LIT if (row, column) in bright else DARK
        parts.append(rect(x + WALL + column * (WINDOW + GAP), y + WALL + row * (WINDOW + GAP), WINDOW, WINDOW, fill))
    parts.append(text(centre, y - 16, f"{percent:.0f}%", 15, INK, 600))
    parts.append(text(centre, GROUND + 28, name, 15, SOFT))
    return "".join(parts)


def draw(totals, languages):
    said = ", ".join(f"{name} {percent:.0f}%" for name, percent in languages)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" '
        'font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif">',
        f"<title>{escape(said)}</title>",
        '<g shape-rendering="crispEdges">',
        rect(0, 0, WIDTH, HEIGHT, SKY),
    ]
    stars = random.Random(USER)
    parts += [rect(stars.randrange(0, WIDTH, 3), stars.randrange(57, 99, 3), 3, 3, SOFT) for _ in range(18)]
    parts += [rect(x, GROUND - height, 67, height, HILL) for x, height in zip(range(0, WIDTH, 67), (48, 72, 60, 90, 54, 78, 66, 96, 60, 84, 48, 72))]
    parts.append(rect(0, GROUND, WIDTH, 4, ROOF))
    step = WIDTH / len(languages)
    parts += [building(step * (index + 0.5), name, percent) for index, (name, percent) in enumerate(languages)]
    parts.append("</g>")
    step = WIDTH / len(totals)
    for index, (label, count) in enumerate(totals.items()):
        parts.append(
            f'<text x="{step * (index + 0.5):g}" y="38" font-size="15" fill="{SOFT}" text-anchor="middle">'
            f'<tspan font-size="20" font-weight="600" fill="{INK}">{count:,}</tspan> {label}</text>'
        )
    parts.append("</svg>\n")
    return "".join(parts)


if __name__ == "__main__":
    totals, languages = load()
    print(totals, languages)
    with open("stats.svg", "w", encoding="utf-8", newline="\n") as file:
        file.write(draw(totals, languages))
