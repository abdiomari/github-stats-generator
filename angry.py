import requests
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import os

username = "abdiomari"
githubAPIToken = os.environ.get("GITHUB_TOKEN")
headers = {"Authorization": f"token {githubAPIToken}"}


def get(url, params=None):
    return requests.get(url, headers=headers, params=params)


# ── 1. Profile ──────────────────────────────────────────────────────────────
profile = get(f"https://api.github.com/users/{username}").json()

# ── 2. Repos (all pages) ────────────────────────────────────────────────────
all_repos = []
url = f"https://api.github.com/users/{username}/repos?per_page=100"
while url:
    resp = get(url)
    all_repos.extend(resp.json())
    url = resp.links.get("next", {}).get("url")

# ── 3. Languages ─────────────────────────────────────────────────────────────
language_bytes = defaultdict(int)
for repo in all_repos:
    if repo.get("fork"):
        continue
    langs = get(repo["languages_url"]).json()
    for lang, count in langs.items():
        language_bytes[lang] += count

top_languages = sorted(language_bytes.items(), key=lambda x: x[1], reverse=True)[:5]

# ── 4. Recent activity (events — for display only, not commit counting) ──────
events = get(f"https://api.github.com/users/{username}/events").json()

recent_activity = []
pull_requests_opened = 0
issues_opened = 0

for event in events[:30]:
    event_type = event["type"]
    payload = event.get("payload", {})
    repo_name = event["repo"]["name"]
    created_at = event["created_at"]

    if event_type == "PullRequestEvent" and payload.get("action") == "opened":
        pull_requests_opened += 1
    elif event_type == "IssuesEvent" and payload.get("action") == "opened":
        issues_opened += 1

    recent_activity.append(
        {
            "type": event_type,
            "repo": repo_name,
            "date": created_at,
        }
    )

# ── 5. Commits in last 30 days (reliable — per repo) ────────────────────────
since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
total_commits = 0

for repo in all_repos:
    resp = get(
        f"https://api.github.com/repos/{repo['full_name']}/commits",
        params={"author": username, "since": since, "per_page": 100},
    )
    if resp.status_code == 200:
        batch = resp.json()
        if isinstance(batch, list):
            total_commits += len(batch)
            while "next" in resp.links:
                resp = get(resp.links["next"]["url"])
                total_commits += len(resp.json())

# ── 6. Orgs ──────────────────────────────────────────────────────────────────
orgs = [o["login"] for o in get(f"https://api.github.com/users/{username}/orgs").json()]

# ── 7. Assemble stats object ─────────────────────────────────────────────────
stats = {
    "name": profile.get("name"),
    "username": username,
    "avatar_url": profile.get("avatar_url"),
    "bio": profile.get("bio"),
    "account_created": profile.get("created_at"),
    "public_repos": profile.get("public_repos"),
    "private_repos": profile.get("total_private_repos", 0),
    "followers": profile.get("followers"),
    "following": profile.get("following"),
    "total_stars": sum(r["stargazers_count"] for r in all_repos),
    "total_forks": sum(r["forks_count"] for r in all_repos),
    "organizations": orgs,
    "top_languages": [{"name": l, "kb": b // 1024} for l, b in top_languages],
    "activity": {
        "commits_last_30_days": total_commits,  # ← reliable number
        "prs_opened": pull_requests_opened,
        "issues_opened": issues_opened,
        "recent_events": recent_activity[:10],
    },
}

# ── 8. Print summary ──────────────────────────────────────────────────────────
print(f"Name           : {stats['name']}")
print(f"Public repos   : {stats['public_repos']}")
print(f"Stars          : {stats['total_stars']}")
print(f"Followers      : {stats['followers']}")
print(f"Commits (30d)  : {stats['activity']['commits_last_30_days']}")
print(f"PRs opened     : {stats['activity']['prs_opened']}")
print(f"Top languages  :")
for lang in stats["top_languages"]:
    print(f"  {lang['name']}: {lang['kb']} KB")
print(f"Recent events  :")
for e in stats["activity"]["recent_events"]:
    print(f"  {e['date'][:10]}  {e['type']:<25} {e['repo']}")
