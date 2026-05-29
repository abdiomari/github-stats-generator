# GitHub Stats Portfolio

This originally started as an exploration of the github api and how the readme stats cards are generated, Now it is a lightweight Flask portfolio site that combines personal portfolio content with a live GitHub snapshot. The app fetches GitHub profile, repository, and activity data, caches results, and renders a polished developer landing page.

## Features

- Fetches GitHub profile, repositories, languages, and recent activity
- Caches API responses in `github-cache.json` with TTL support
- Uses a simple Flask backend and custom frontend templates
- Supports optional GitHub token authentication
- Clean portfolio sections: about, work, skills, GitHub snapshot, and contact

View the page here:  
[abdiomari.com](https://github-stats-generator-production.up.railway.app/)

![Dark background, displaying content fetcged from abdiomari github profile alongside their github avatar](./Portfolio.png)


#### If you love this and would want to make it your own:

### Requirements

- Python 3.11+ (recommended)
- `pip` for installing dependencies

### Install

```bash
pip install -r requirements.txt
```

### Configuration

Create a `.env` file in the project root if you want to set environment variables locally:

```env
GITHUB_USERNAME=your-github-username
GITHUB_TOKEN=your-github-token
FLASK_DEBUG=1
PORT=5000
```

### Run Locally

```bash
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Project Structure

- `app.py` - main Flask application and GitHub data logic
- `helpers.py` - cache read/write utilities
- `portfolio/templates/index.html` - site template
- `portfolio/static/` - CSS and JavaScript assets
- `github-cache.json` - optional JSON cache file for GitHub responses

## Notes

- GitHub API requests are rate-limited. Providing `GITHUB_TOKEN` improves reliability.
- Cached snapshots reduce calls and improve page response time.
- The site is designed as a portfolio landing page with GitHub-backed social proof.

## Have fun

## License

MIT License

