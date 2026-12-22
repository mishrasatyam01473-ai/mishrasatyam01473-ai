import json
import os
import re
import urllib.request

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "mishrasatyam01473-ai")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = os.environ.get("README_PATH", "README.md")


def fetch_json(url: str):
    headers = {"User-Agent": "GitHub-Profile-Auto-Updater", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def replace_block(content: str, marker: str, replacement: str) -> str:
    start = f"<!-- {marker}:START -->"
    end = f"<!-- {marker}:END -->"
    pattern = re.compile(rf"{re.escape(start)}.*?{re.escape(end)}", re.DOTALL)
    new_block = f"{start}\n{replacement}\n{end}"
    if pattern.search(content):
        return pattern.sub(new_block, content, count=1)
    return content


def main():
    user = fetch_json(f"https://api.github.com/users/{USERNAME}")
    repos = fetch_json(f"https://api.github.com/users/{USERNAME}/repos?sort=pushed&per_page=100&type=owner")

    # Filter out the profile repo itself and forks
    own_repos = [r for r in repos if r.get("name", "").lower() != USERNAME.lower() and not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)
    languages = sorted({r["language"] for r in own_repos if r.get("language")})

    # Top 6 recently pushed repositories
    top_repos = own_repos[:6]
    rows = [
        "| Repository | Description | Language | Updated | Links |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in top_repos:
        name = r["name"]
        desc = (r.get("description") or "Project repository").replace("|", "-").strip()
        if len(desc) > 85:
            desc = desc[:82].rstrip() + "..."
        lang = r.get("language") or "Docs"
        pushed = (r.get("pushed_at") or "")[:10]
        repo_url = r["html_url"]
        homepage = (r.get("homepage") or "").strip()
        links = f"[GitHub Repo]({repo_url})"
        if homepage and homepage.startswith("http"):
            links += f" • [Live Demo]({homepage})"
        rows.append(f"| **{name}** | {desc} | `{lang}` | {pushed} | {links} |")

    repos_md = "\n".join(rows)
    stats_md = (
        f"> **Auto-Synced GitHub Snapshot:** `{user.get('public_repos', len(own_repos))}` Public Repositories · "
        f"`{total_stars}` Total Stars · Active Languages: `{'`, `'.join(languages) if languages else 'JavaScript, Java, Python'}`"
    )

    with open(README_PATH, "r", encoding="utf-8") as f:
        readme = f.read()

    updated = replace_block(readme, "AUTO-REPOS", repos_md)
    updated = replace_block(updated, "AUTO-STATS", stats_md)

    if updated != readme:
        with open(README_PATH, "w", encoding="utf-8") as f:
            f.write(updated)
        print("README.md updated successfully.")
    else:
        print("No changes detected in README.md.")


if __name__ == "__main__":
    main()
