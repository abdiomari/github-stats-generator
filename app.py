import os
from collections import defaultdict
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from flask import Flask, jsonify, render_template
from helpers import read_cache_file, write_cache_file
from threading import Thread

refreshing_github_cache = set()


BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
CACHE_PATH = BASE_DIR / "github-cache.json"
CACHE_TTL_SECONDS = int(os.environ.get("GITHUB_CACHE_TTL", "21600"))
STALE_CACHE_TTL_SECONDS = int(os.environ.get("GITHUB_STALE_CACHE_TTL", "86400"))
ERROR_CACHE_TTL_SECONDS = 60


def load_env_file(env_path):
    if not env_path.exists():
        return

    for raw_line in env_path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        os.environ.setdefault(key, value)


load_env_file(ENV_PATH)

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "portfolio" / "templates"),
    static_folder=str(BASE_DIR / "portfolio" / "static"),
    static_url_path="/static",
)

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("githubAPIToken", "")
USERNAME = os.environ.get("GITHUB_USERNAME") or os.environ.get(
    "githubUsername", "abdiomari"
)

headers = {"Authorization": f"token {GITHUB_TOKEN}"} if GITHUB_TOKEN else {}
github_snapshot_cache = {}

PORTFOLIO_CONTENT = {
    "headline": "Full-Stack Engineer & Data Systems Builder.",
    "summary": (
        "Full-stack engineer and data systems builder helping SMEs and startups digitize operations through scalable web platforms, payment automation, and business intelligence pipelines."
        "Helping businesses digitize operations through scalable platforms and automation. I enjoy turning ideas into polished interfaces, practical tools, and "
        "systems people can actually use."
    ),
    "availability": "Open to freelance work, collaborations, and growth-focused projects.",
    "focus": [
        "Building lightweight Flask apps that are easy to navigate and easy to maintain.",
        "Improving frontend polish so projects feel intentional, fast, and memorable.",
        "Growing stronger with APIs, automation, and full-stack Python workflows.",
    ],
    "quick_facts": [
        {"label": "working style", "value": "clear, practical, iterative"},
        {"label": "current focus", "value": "data engineering + django"},
        {"label": "open to", "value": "projects + collaboration"},
    ],
    "strengths": [
        {
            "title": "Digital Commerce Systems",
            "body": "Helping Kenyan businesses move from manual selling to reliable digital revenue systems. eCommerce platforms - Payment integrations (M-Pesa / Paystack / PesaPal) - Admin dashboards - Order automation - Cloud media hosting",
        },
        {
            "title": "Data Automation & Useful tooling",
            "body": "I like building small tools, dashboards, and automations that solve a real everyday problem. ETL pipelines - reporting automation - operational dashboards - analytics - self-hosted analysis systems",
        },
        {
            "title": "Technical Enablement & Digital Capacity Building",
            "body": "I am actively sharpening both backend structure and frontend craft with each project I ship. technical workshops - curriculum design - AI productivity training - implementation guidance",
        },
    ],
    "skills": [
        {"group": "backend", "items": ["Python", "Flask", "REST APIs", "Requests"]},
        {"group": "frontend", "items": ["HTML", "CSS", "JavaScript", "Responsive UI"]},
        {"group": "tools", "items": ["Git", "GitHub", "Virtualenv", "JSON APIs"]},
        {
            "group": "currently learning",
            "items": ["Project structure", "Deployment basics", "Better UX writing"],
        },
    ],
    "build_areas": [
        {
            "title": "Bonita websites",
            "summary": "Engineered and deployed a cloud-hosted eCommerce platform for a Nairobi retail brand, integrating real-time M-Pesa payment workflows and AWS-backed media storage to automate checkout reconciliation and establish a scalable digital sales channel.",
            "tags": ["responsive", "branding", "frontend"],
            "link": "#contact",
            "link_label": "Discuss a project",
        },
        {
            "title": "RMNSpace",
            "summary": "Designed and launched a conversion-focused marketing landing page for a Minnesota-based platform, translating stakeholder requirements into a performant frontend experience that increased engagement and signups by 25% within three months",
            "tags": ["apis", "python", "data display"],
            "link": "#github",
            "link_label": "See live data section",
        },
        {
            "title": "M-Pesa Analyzer",
            "summary": "Built a containerized Python ETL system for automated financial statement parsing and categorization, transforming raw M-Pesa transaction exports into structured operational insights for periodic personal financial analysis.",
            "tags": ["automation", "scripting", "workflow"],
            "link": "#skills",
            "link_label": "View my stack",
        },
    ],
    "journey": [
        {
            "period": "now",
            "title": "Growing into full-stack Python work",
            "body": "I am focused on shipping cleaner Flask projects and making the frontend feel just as thoughtful as the backend.",
        },
        {
            "period": "recently",
            "title": "Turning GitHub activity into a portfolio",
            "body": "This site started as a GitHub stats viewer and is evolving into a fuller picture of how I think, build, and improve.",
        },
        {
            "period": "next",
            "title": "Building stronger case-study projects",
            "body": "The goal is to add more polished work that shows process, decisions, and outcomes instead of code alone.",
        },
    ],
    "contact_intro": (
        "I am interested in thoughtful web work, small product builds, and collaborative projects where I can keep improving."
    ),
}


def gh_get(url, params=None):
    return requests.get(url, headers=headers, params=params, timeout=6)


def build_fallback_profile(username):
    return {
        "name": username,
        "username": username,
        "avatar_url": "",
        "bio": PORTFOLIO_CONTENT["headline"],
        "location": "",
        "blog": "",
        "twitter": "",
        "github_url": f"https://github.com/{username}",
        "account_created": "",
        "public_repos": 0,
        "followers": 0,
        "following": 0,
    }


def build_seed_payload(username):
    return {
        "ok": True,
        "github_ok": False,
        "github_loading": True,
        "github_error": "",
        "profile": build_fallback_profile(username),
        "stats": {
            "total_stars": 0,
            "total_forks": 0,
            "commits_last_30_days": 0,
            "prs_opened": 0,
            "issues_opened": 0,
            "organizations": [],
        },
        "languages": [],
        "projects": [],
        "activity": [],
        "content": deepcopy(PORTFOLIO_CONTENT),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def fetch_github_stats(username):
    try:
        profile_resp = gh_get(f"https://api.github.com/users/{username}")
        profile = profile_resp.json()

        if profile_resp.status_code != 200:
            message = profile.get("message", "GitHub profile lookup failed.")
            return {"ok": False, "error": message}

        all_repos = []
        url = f"https://api.github.com/users/{username}/repos?per_page=100"
        while url:
            resp = gh_get(url)
            data = resp.json()
            if isinstance(data, list):
                all_repos.extend(data)
            url = resp.links.get("next", {}).get("url")

        language_bytes = defaultdict(int)
        for repo in all_repos:
            if repo.get("fork"):
                continue
            langs_resp = gh_get(repo["languages_url"])
            if langs_resp.status_code == 200:
                for lang, count in langs_resp.json().items():
                    language_bytes[lang] += count

        top_languages = sorted(
            language_bytes.items(), key=lambda item: item[1], reverse=True
        )[:8]
        total_bytes = sum(size for _, size in top_languages) or 1
        languages_with_pct = [
            {
                "name": language,
                "kb": size // 1024,
                "pct": round(size / total_bytes * 100, 1),
            }
            for language, size in top_languages
        ]

        events_resp = gh_get(f"https://api.github.com/users/{username}/events")
        events = events_resp.json()
        recent_activity = []
        pull_requests_opened = 0
        issues_opened = 0

        if isinstance(events, list):
            for event in events[:30]:
                event_type = event.get("type", "")
                payload = event.get("payload", {})
                repo_name = event.get("repo", {}).get("name", "")
                created_at = event.get("created_at", "")

                if (
                    event_type == "PullRequestEvent"
                    and payload.get("action") == "opened"
                ):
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

        since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        total_commits = 0
        for repo in all_repos:
            resp = gh_get(
                f"https://api.github.com/repos/{repo['full_name']}/commits",
                params={"author": username, "since": since, "per_page": 100},
            )
            if resp.status_code == 200:
                batch = resp.json()
                if isinstance(batch, list):
                    total_commits += len(batch)
                    while "next" in resp.links:
                        resp = gh_get(resp.links["next"]["url"])
                        if resp.status_code == 200:
                            next_batch = resp.json()
                            if isinstance(next_batch, list):
                                total_commits += len(next_batch)

        orgs_resp = gh_get(f"https://api.github.com/users/{username}/orgs")
        orgs = []
        if orgs_resp.status_code == 200:
            orgs_data = orgs_resp.json()
            if isinstance(orgs_data, list):
                orgs = [org["login"] for org in orgs_data]

        non_forks = [repo for repo in all_repos if not repo.get("fork")]
        top_projects = sorted(
            non_forks,
            key=lambda repo: (
                repo.get("stargazers_count", 0),
                repo.get("updated_at", ""),
            ),
            reverse=True,
        )[:6]

        projects = []
        for repo in top_projects:
            projects.append(
                {
                    "name": repo.get("name"),
                    "description": repo.get("description")
                    or "No description provided.",
                    "language": repo.get("language") or "—",
                    "stars": repo.get("stargazers_count", 0),
                    "forks": repo.get("forks_count", 0),
                    "url": repo.get("html_url"),
                    "updated_at": repo.get("updated_at", "")[:10],
                    "topics": repo.get("topics", [])[:3],
                }
            )

        return {
            "ok": True,
            "github_ok": True,
            "github_loading": False,
            "github_error": "",
            "profile": {
                "name": profile.get("name") or username,
                "username": username,
                "avatar_url": profile.get("avatar_url"),
                "bio": profile.get("bio") or "",
                "location": profile.get("location") or "",
                "blog": profile.get("blog") or "",
                "twitter": profile.get("twitter_username") or "",
                "github_url": profile.get("html_url"),
                "account_created": (profile.get("created_at") or "")[:10],
                "public_repos": profile.get("public_repos", 0),
                "followers": profile.get("followers", 0),
                "following": profile.get("following", 0),
            },
            "stats": {
                "total_stars": sum(
                    repo.get("stargazers_count", 0) for repo in all_repos
                ),
                "total_forks": sum(repo.get("forks_count", 0) for repo in all_repos),
                "commits_last_30_days": total_commits,
                "prs_opened": pull_requests_opened,
                "issues_opened": issues_opened,
                "organizations": orgs,
            },
            "languages": languages_with_pct,
            "projects": projects,
            "activity": recent_activity[:15],
        }

    except Exception as exc:
        return {
            "ok": False,
            "github_ok": False,
            "github_loading": False,
            "error": str(exc),
        }


def get_cached_github_snapshot(username):
    now = datetime.now(timezone.utc)

    memory_entry = github_snapshot_cache.get(username)
    if memory_entry and memory_entry["expires_at"] > now:
        return deepcopy(memory_entry["data"])

    file_entry = read_cache_file(username)

    if file_entry and file_entry["age_seconds"] <= CACHE_TTL_SECONDS:
        data = file_entry["data"]
        github_snapshot_cache[username] = {
            "expires_at": now + timedelta(seconds=CACHE_TTL_SECONDS),
            "data": deepcopy(data),
        }
        return deepcopy(data)

    if file_entry and file_entry["age_seconds"] <= STALE_CACHE_TTL_SECONDS:
        refresh_cache_async(username)
        stale_data = deepcopy(file_entry["data"])
        stale_data["github_stale"] = True
        return stale_data

    github_data = fetch_github_stats(username)

    if github_data.get("ok"):
        write_cache_file(username, github_data)

    ttl = CACHE_TTL_SECONDS if github_data.get("ok") else ERROR_CACHE_TTL_SECONDS
    github_snapshot_cache[username] = {
        "expires_at": now + timedelta(seconds=ttl),
        "data": deepcopy(github_data),
    }

    return github_data


def refresh_cache_async(username):
    if username in refreshing_github_cache:
        return

    refreshing_github_cache.add(username)

    def refresh():
        try:
            data = fetch_github_stats(username)
            if data.get("ok"):
                write_cache_file(username, data)
                github_snapshot_cache[username] = {
                    "expires_at": datetime.now(timezone.utc)
                    + timedelta(seconds=CACHE_TTL_SECONDS),
                    "data": deepcopy(data),
                }
        finally:
            refreshing_github_cache.discard(username)

    Thread(target=refresh, daemon=True).start()


def build_portfolio_payload(username):
    payload = build_seed_payload(username)
    github_data = get_cached_github_snapshot(username)

    if github_data.get("ok"):
        payload.update(github_data)
    else:
        payload["github_loading"] = False
        payload["github_error"] = github_data.get(
            "error", "GitHub data is unavailable right now."
        )

    return payload


@app.route("/")
def index():
    return render_template(
        "index.html",
        username=USERNAME,
        seed_data=build_seed_payload(USERNAME),
    )


@app.route("/api/portfolio")
@app.route("/api/github")
def github_api():
    return jsonify(build_portfolio_payload(USERNAME))

if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "").lower() in {"1", "true", "yes", "on"}
    port = int(os.environ.get("PORT", "5000"))
    app.run(
        host="0.0.0.0",
        debug=debug_mode,
        port=port,
        use_reloader=False,
        load_dotenv=False,
    )