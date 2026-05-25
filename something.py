import requests

from collections import defaultdict
from datetime import datetime, timedelta
import os

username = "abdiomari"
githubAPIToken = os.environ.get("GITHUB_TOKEN")

headers = {"Authorization": f"token {githubAPIToken}"}
url = f"https://api.github.com/users/{username}"

stat = requests.get(url, headers=headers)
print(stat.status_code)
stat_res = stat.json()

print(f"Name: {stat_res.get('name')}")
print(f"Public repos: {stat_res['public_repos']}")
print(f"Followers: {stat_res['followers']}")
print(f"Following: {stat_res['following']}")

print(f"Account created: {stat_res.get("created_at")}")
print(f"private repo: { stat_res.get("total_private_repos", 0)}")
print(f"Collaborators: { stat_res.get("collaborators", 0)}")

repos_url = f"https://api.github.com/users/{username}/repos?per_page=100&page=1"
all_repos = []
while repos_url:
    repos = requests.get(repos_url, headers=headers)
    repos_list = repos.json()

    if isinstance(repos_list, list):
        all_repos.extend(repos_list)
    repos_url = repos.links.get("next", {}).get("url")
total_stars = sum(repo["stargazers_count"] for repo in all_repos)
print(f"Total Stars : {total_stars}")


orgs_url = url + "/orgs"
print(orgs_url)
orgs_response = requests.get(orgs_url, headers=headers)
orgs_data = orgs_response.json()

organizations = [org["login"] for org in orgs_data]
print(f"Organizations: {', '.join(organizations)}")


language_bytes = defaultdict(int)

for repo in all_repos:

    if repo.get("fork"):
        continue

    languages_url = repo["languages_url"]
    lang_response = requests.get(languages_url, headers=headers)
    langs = lang_response.json()

    for lang, bytes_count in langs.items():
        language_bytes[lang] += bytes_count

top_languages = sorted(language_bytes.items(), key=lambda x: x[1], reverse=True)[:5]

for lang, bytes_count in top_languages:
    print(f"{lang}: {bytes_count // 1024} KB")


# events_url = f"https://api.github.com/user/events"
# events_response = requests.get(events_url, headers=headers)
# events = events_response.json()
# print(events_response.status_code)

# recent_events = events[:5]

# for event in recent_events:
#     created_at = datetime.fromisoformat(event["created_at"].replace("Z", "+00:00"))
#     event_type = event["type"]
#     repo_name = event["repo"]["name"]

#     print(f"{created_at}: {event_type} on {repo_name}")

events_url = f"https://api.github.com/users/{username}/events"
events_response = requests.get(events_url, headers=headers)
if events_response.status_code == 200:
    events = events_response.json()
    if isinstance(events, list):
        for event in events[:5]:
            print(event["type"], event["repo"]["name"])
    else:
        print("Unexpected response format")
else:
    print(f"Error {events_response.status_code}: {events_response.text}")

commits = 0
pull_requests = 0
issues = 0

for event in events:
    event_type = event["type"]
    payload = event.get("payload", {})

    if event_type == "PushEvent":
        commits += payload.get("size", 0)
    elif event_type == "PullRequestEvent":
        if payload.get("action") == "opened":
            pull_requests += 1
    elif event_type == "IssuesEvent":
        if payload.get("action") == "opened":
            issues += 1

print(f"Recent commits: {commits}")
print(f"Recent PRs opened: {pull_requests}")
print(f"Recent issues opened: {issues}")


weekly_data = {}

for repo in all_repos[:10]:
    repo_full_name = repo["full_name"]
    stats_url = f"https://api.github.com/repos/{repo_full_name}/stats/code_frequency"

    stats_response = requests.get(stats_url, headers=headers)
    if stats_response.status_code == 200:
        weekly_stats = stats_response.json()

        for week in weekly_stats:
            week_start = datetime.fromtimestamp(week[0]).strftime("%Y-%m-%d")
            if week_start not in weekly_data:
                weekly_data[week_start] = {"additions": 0, "deletions": 0, "commits": 0}

            weekly_data[week_start]["additions"] += week[1]
            weekly_data[week_start]["deletions"] += week[2]

last_4_weeks = sorted(weekly_data.keys())[-4:]
for week in last_4_weeks:
    data = weekly_data[week]
    print(f"Week {week}: +{data['additions']} -{data['deletions']}")


from datetime import datetime, timedelta, timezone

since_date = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
total_commits = 0

# Assuming you already have all_repos from earlier
for repo in all_repos[:20]:  # Limit to avoid rate limits
    commits_url = f"https://api.github.com/repos/{repo['full_name']}/commits"
    params = {"since": since_date, "per_page": 100}
    resp = requests.get(commits_url, headers=headers, params=params)

    if resp.status_code == 200:
        commits = resp.json()
        total_commits += len(commits)

        # Handle pagination if needed
        while "next" in resp.links and len(commits) == 100:
            resp = requests.get(resp.links["next"]["url"], headers=headers)
            commits = resp.json()
            total_commits += len(commits)

print(f"Commits in last 30 days: {total_commits}")
