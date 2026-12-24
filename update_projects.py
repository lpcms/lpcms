"""Rebuilds the "Featured projects" table in README.md, newest repositories first."""
import html
import json
import os
import re
import urllib.request
from pathlib import Path

SOURCES = ["users/lpcms", "orgs/mindmixsite"]
HIDDEN = {"lpcms", ".github"}  # add repository names here to keep them out of the table
OVERRIDES = Path(".github/projects.json")
README = Path("README.md")
START, END = "<!-- projects:start -->", "<!-- projects:end -->"


def fetch(source):
    repos, page = [], 1
    while True:
        request = urllib.request.Request(
            f"https://api.github.com/{source}/repos?per_page=100&page={page}",
            headers={"Accept": "application/vnd.github+json"},
        )
        if token := os.environ.get("GITHUB_TOKEN"):
            request.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(request, timeout=30) as response:
            batch = json.load(response)
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def row(repo, override):
    name = html.escape(repo["name"]).replace("-", "&#8209;")
    description = override.get("description") or repo["description"] or "—"
    stack = override.get("stack") or repo["language"] or "—"
    text = html.escape(description)
    homepage = (repo.get("homepage") or "").strip()
    if homepage.startswith(("https://", "http://")):
        text += f' · <a href="{html.escape(homepage)}">live demo</a>'
    return (
        "  <tr>\n"
        f'    <td><a href="{repo["html_url"]}"><b>{name}</b></a></td>\n'
        f"    <td>{text}</td>\n"
        f"    <td>{html.escape(stack)}</td>\n"
        "  </tr>\n"
    )


def main():
    overrides = json.loads(OVERRIDES.read_text(encoding="utf-8"))
    repos = [
        repo
        for source in SOURCES
        for repo in fetch(source)
        if not (repo["private"] or repo["fork"] or repo["archived"])
        and repo["name"] not in HIDDEN
    ]
    if not repos:
        raise SystemExit("No repositories returned, README left unchanged")
    repos.sort(key=lambda repo: repo["created_at"], reverse=True)

    table = (
        "<table>\n  <tr>\n"
        '    <th width="28%" align="left">Project</th>\n'
        '    <th align="left">What it is</th>\n'
        '    <th align="left">Stack</th>\n'
        "  </tr>\n"
        + "".join(row(repo, overrides.get(repo["name"], {})) for repo in repos)
        + "</table>"
    )
    readme = README.read_text(encoding="utf-8")
    updated, count = re.subn(
        f"{START}.*?{END}", lambda _: f"{START}\n{table}\n{END}", readme, flags=re.S
    )
    if count != 1:
        raise SystemExit("README.md must contain exactly one pair of projects markers")
    README.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
