#!/usr/bin/env python3
"""Generate dependency-free, GitHub-hosted SVG profile cards from public API data."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "muhammadsaadjalil")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
DEST = Path(os.environ.get("PROFILE_CARD_DIR", "dist"))
DEST.mkdir(parents=True, exist_ok=True)
BASE = "https://api.github.com"
HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats-generator"}
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"

def api(path, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(BASE + path, data=body, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.load(response)

def rect(x, y, w, h, fill, radius=12):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}"/>'

def txt(x, y, value, size=20, color="#E2E8F0", weight=400):
    return f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(value))}</text>'

def frame(title, subtitle):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 250" width="900" height="250" role="img" aria-label="{escape(title)}">',
            rect(0, 0, 900, 250, "#0B1B3A", 20),
            rect(26, 29, 6, 34, "#06B6D4", 3),
            txt(46, 55, title, 27, "#FFFFFF", 700),
            txt(46, 84, subtitle, 15, "#8CCEE8")]

def save(name, elements):
    (DEST / name).write_text("".join(elements) + "</svg>\n", encoding="utf-8")

def main():
    user = api("/users/" + urllib.parse.quote(USER))
    repos = []
    for page in range(1, 30):
        batch = api(f"/users/{urllib.parse.quote(USER)}/repos?per_page=100&page={page}&type=owner")
        repos.extend(repo for repo in batch if not repo.get("private") and not repo.get("fork"))
        if len(batch) < 100:
            break
    stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    forks = sum(repo.get("forks_count", 0) for repo in repos)
    contributions = None
    if TOKEN:
        try:
            query = ("query($login:String!){user(login:$login){contributionsCollection"
                     "{contributionCalendar{totalContributions}}}}")
            result = api("/graphql", {"query": query, "variables": {"login": USER}})
            contributions = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        except (KeyError, TypeError, urllib.error.HTTPError, urllib.error.URLError):
            pass

    stats = frame("GitHub overview", "Public repository metrics · updated automatically")
    tiles = [("Public repositories", len(repos)), ("Stars received", stars),
             ("Forks received", forks), ("Followers", user.get("followers", 0))]
    for index, (label, value) in enumerate(tiles):
        x = 46 + index * 215
        stats.extend([rect(x, 112, 195, 93, "#153A59"),
                      txt(x + 16, 154, value, 31, "#7CE7FA", 700),
                      txt(x + 16, 183, label, 15, "#E2E8F0")])
    if contributions is not None:
        stats.append(txt(48, 233, f"Contributions in the past year: {contributions}", 14, "#94D3EA"))
    else:
        stats.append(txt(48, 233, "Source: GitHub public API", 14, "#94D3EA"))
    save("github-overview.svg", stats)

    colors = ["#06B6D4", "#3B82F6", "#8B5CF6", "#14B8A6", "#F59E0B"]
    langs = Counter(repo["language"] for repo in repos if repo.get("language"))
    top = langs.most_common(5)
    languages = frame("Repository languages", "Share of public, non-fork repositories by primary language")
    total = sum(langs.values())
    if total:
        y = 110
        for index, (lang, count) in enumerate(top):
            percent = round(100 * count / total)
            languages.extend([txt(46, y + 15, lang, 16, "#FFFFFF", 600),
                              rect(240, y, 550, 15, "#244664", 7),
                              rect(240, y, max(3, 550 * count / total), 15, colors[index], 7),
                              txt(808, y + 14, f"{percent}%", 15, "#B4E7F4")])
            y += 27
    else:
        languages.append(txt(46, 145, "No public repository language data yet.", 19))
    languages.append(txt(46, 238, "Counts repositories, not lines of code.", 13, "#94D3EA"))
    save("github-languages.svg", languages)

if __name__ == "__main__":
    main()
