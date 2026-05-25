const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);
const formatNumber = new Intl.NumberFormat();

let portfolioData = null;
let currentWorkView = "showcase";

function setText(sel, val) {
  const el = $(sel);
  if (el) el.textContent = val;
}

function escapeHtml(value = "") {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatEventType(type = "") {
  const map = {
    PushEvent: "git push",
    PullRequestEvent: "pull request",
    IssuesEvent: "issue",
    CreateEvent: "create",
    DeleteEvent: "delete",
    ForkEvent: "fork",
    WatchEvent: "starred",
    ReleaseEvent: "release",
    IssueCommentEvent: "comment",
    PullRequestReviewEvent: "review",
  };
  return map[type] || type.replace("Event", "").toLowerCase();
}

function getLangColor(lang) {
  const colors = {
    JavaScript: "#f1e05a",
    TypeScript: "#3178c6",
    Python: "#3572A5",
    Go: "#00ADD8",
    Rust: "#dea584",
    Java: "#b07219",
    C: "#555555",
    "C++": "#f34b7d",
    Ruby: "#701516",
    PHP: "#4F5D95",
    Shell: "#89e051",
    HTML: "#e34c26",
    CSS: "#563d7c",
    Kotlin: "#A97BFF",
    Swift: "#F05138",
    Dart: "#00B4AB",
    Scala: "#c22d40",
    R: "#198ce7",
  };
  return colors[lang] || "#8b949e";
}

function animateIn(selector) {
  $$(selector).forEach((el, index) => {
    el.classList.add("fade-in");
    el.style.animationDelay = `${index * 70}ms`;
  });
}

function readSeedData() {
  const el = $("#portfolio-seed");
  if (!el) return null;

  try {
    return JSON.parse(el.textContent);
  } catch (error) {
    console.error("Failed to parse seed data", error);
    return null;
  }
}

function withProtocol(url = "") {
  if (!url) return "";
  return url.startsWith("http") ? url : `https://${url}`;
}

function populateHero(profile, content) {
  const displayName = profile.name || profile.username || "Portfolio";
  setText("#hero-name", displayName);
  setText("#hero-role", content.headline);
  setText("#hero-summary", content.summary);
  setText("#nav-name", profile.username || displayName);
  setText("#footer-name", profile.username || displayName);
  setText("#footer-username", profile.username || displayName);

  const avatar = $("#hero-avatar");
  const avatarFallback = $("#avatar-fallback");
  if (avatar && avatarFallback) {
    if (profile.avatar_url) {
      avatar.src = profile.avatar_url;
      avatar.alt = `${displayName} avatar`;
      avatar.style.display = "block";
      avatarFallback.style.display = "none";
    } else {
      avatar.style.display = "none";
      avatarFallback.style.display = "grid";
      avatarFallback.textContent = displayName.trim().charAt(0).toUpperCase() || "A";
    }
  }

  const githubLink = $("#github-link");
  if (githubLink && profile.github_url) {
    githubLink.href = profile.github_url;
  }

  const meta = [];
  if (profile.location) meta.push(`📍 ${escapeHtml(profile.location)}`);
  if (profile.blog) meta.push(`🌐 ${escapeHtml(profile.blog)}`);
  if (content.availability) meta.push(`✦ ${escapeHtml(content.availability)}`);

  const metaContainer = $("#hero-meta");
  if (metaContainer) {
    metaContainer.innerHTML = meta.map((item) => `<span>${item}</span>`).join("");
  }

  const facts = $("#hero-facts");
  if (facts) {
    facts.innerHTML = (content.quick_facts || []).map((fact) => `
      <div class="fact-row">
        <span class="fact-label">${escapeHtml(fact.label)}</span>
        <span class="fact-value">${escapeHtml(fact.value)}</span>
      </div>
    `).join("");
  }
}

function populateAbout(content) {
  setText("#about-summary", content.summary);
  setText("#about-availability", content.availability);

  const focusList = $("#focus-list");
  if (focusList) {
    focusList.innerHTML = (content.focus || []).map((item, index) => `
      <div class="focus-item">
        <span class="mini-label">&gt; focus ${index + 1}</span>
        <p>${escapeHtml(item)}</p>
      </div>
    `).join("");
  }

  const strengthGrid = $("#strength-grid");
  if (strengthGrid) {
    strengthGrid.innerHTML = (content.strengths || []).map((item) => `
      <article class="strength-card fade-in">
        <h3 class="strength-title">${escapeHtml(item.title)}</h3>
        <p class="strength-body">${escapeHtml(item.body)}</p>
      </article>
    `).join("");
  }
}

function populateSkills(content) {
  const skillsGroups = $("#skills-groups");
  if (skillsGroups) {
    skillsGroups.innerHTML = (content.skills || []).map((group) => `
      <article class="skill-card fade-in">
        <h3 class="skill-group-title">${escapeHtml(group.group)}</h3>
        <div class="chip-list">
          ${(group.items || []).map((item) => `
            <span class="skill-chip">${escapeHtml(item)}</span>
          `).join("")}
        </div>
      </article>
    `).join("");
  }

  const journey = $("#journey-timeline");
  if (journey) {
    journey.innerHTML = (content.journey || []).map((item) => `
      <div class="journey-item">
        <span class="journey-period">${escapeHtml(item.period)}</span>
        <h4 class="journey-title">${escapeHtml(item.title)}</h4>
        <p>${escapeHtml(item.body)}</p>
      </div>
    `).join("");
  }
}

function renderShowcaseCards(items) {
  if (!items.length) {
    return `<div class="project-empty">More build areas can be added in <code>app.py</code> whenever you want.</div>`;
  }

  return items.map((item) => `
    <article class="project-card fade-in">
      <div class="project-kicker">build area</div>
      <div class="project-name">${escapeHtml(item.title)}</div>
      <p class="project-desc">${escapeHtml(item.summary)}</p>
      <div class="project-topics">
        ${(item.tags || []).map((tag) => `<span class="topic-pill">${escapeHtml(tag)}</span>`).join("")}
      </div>
      <a class="project-link" href="${escapeHtml(item.link || "#")}">
        ${escapeHtml(item.link_label || "Learn more")} <span>→</span>
      </a>
    </article>
  `).join("");
}

function renderRepoCards(items) {
  if (!items.length) {
    return `<div class="project-empty">GitHub repositories are not available right now, but the rest of the portfolio is still live.</div>`;
  }

  return items.map((item) => {
    const langColor = getLangColor(item.language);
    return `
      <a class="project-card fade-in" href="${escapeHtml(item.url || "#")}" target="_blank" rel="noopener">
        <div class="project-kicker">github repo</div>
        <div class="project-name">${escapeHtml(item.name)}</div>
        <p class="project-desc">${escapeHtml(item.description || "No description provided.")}</p>
        <div class="project-topics">
          ${(item.topics || []).map((tag) => `<span class="topic-pill">${escapeHtml(tag)}</span>`).join("")}
        </div>
        <div class="project-meta">
          ${item.language && item.language !== "—" ? `
            <div class="project-lang">
              <span class="lang-circle" style="background:${langColor}"></span>
              <span>${escapeHtml(item.language)}</span>
            </div>
          ` : ""}
          <div class="project-stat">⭐ ${formatNumber.format(item.stars || 0)}</div>
          <div class="project-stat">🔀 ${formatNumber.format(item.forks || 0)}</div>
          <div class="project-stat" style="margin-left:auto">updated ${escapeHtml(item.updated_at || "—")}</div>
        </div>
      </a>
    `;
  }).join("");
}

function renderWorkView() {
  if (!portfolioData) return;

  const grid = $("#build-grid");
  const note = $("#build-note");
  const content = portfolioData.content || {};

  if (!grid || !note) return;

  if (currentWorkView === "repos") {
    grid.innerHTML = renderRepoCards(portfolioData.projects || []);
    note.textContent = portfolioData.github_ok
      ? "These cards are pulled from GitHub automatically."
      : "GitHub is currently unavailable, so this view is in fallback mode.";
  } else {
    grid.innerHTML = renderShowcaseCards(content.build_areas || []);
    note.textContent = "This section explains the kinds of work you want to be known for beyond repository stats.";
  }

  animateIn("#build-grid .fade-in");
}

function initWorkSwitch() {
  $$("#work-switch .view-tab").forEach((button) => {
    button.addEventListener("click", () => {
      currentWorkView = button.dataset.view || "showcase";
      $$("#work-switch .view-tab").forEach((tab) => tab.classList.remove("is-active"));
      button.classList.add("is-active");
      renderWorkView();
    });
  });
}

function populateStats(stats) {
  setText("#s-stars", formatNumber.format(stats.total_stars || 0));
  setText("#s-forks", formatNumber.format(stats.total_forks || 0));
  setText("#s-commits", formatNumber.format(stats.commits_last_30_days || 0));
  setText("#s-prs", formatNumber.format(stats.prs_opened || 0));
  setText("#s-issues", formatNumber.format(stats.issues_opened || 0));
  setText("#s-orgs", formatNumber.format((stats.organizations || []).length));
  animateIn(".stat-card");
}

function populateLanguages(languages, githubOk) {
  const bar = $("#lang-bar");
  const legend = $("#lang-legend");
  if (!bar || !legend) return;

  if (!languages.length) {
    bar.innerHTML = "";
    legend.innerHTML = `<p class="project-empty">${githubOk ? "No language data returned." : "Language data will appear here when GitHub is reachable."}</p>`;
    return;
  }

  bar.innerHTML = languages.map((item) => `
    <div
      class="lang-segment"
      style="width:${item.pct}%; background:${getLangColor(item.name)}"
      title="${escapeHtml(item.name)} ${item.pct}%"
    ></div>
  `).join("");

  legend.innerHTML = languages.map((item) => `
    <div class="lang-item">
      <span class="lang-dot" style="background:${getLangColor(item.name)}"></span>
      <span>${escapeHtml(item.name)}</span>
      <span class="lang-pct">${item.pct}%</span>
    </div>
  `).join("");
}

function populateActivity(activity, githubOk) {
  const feed = $("#activity-feed");
  if (!feed) return;

  if (!activity.length) {
    feed.innerHTML = `<div class="project-empty">${githubOk ? "No recent public activity found." : "Recent GitHub activity will appear here when the API is available."}</div>`;
    return;
  }

  feed.innerHTML = activity.map((item, index) => `
    <div class="activity-row fade-in" style="animation-delay:${index * 45}ms">
      <span class="act-date">${escapeHtml((item.date || "—").slice(0, 10))}</span>
      <span class="act-type">${escapeHtml(formatEventType(item.type))}</span>
      <span class="act-repo">${escapeHtml(item.repo || "—")}</span>
    </div>
  `).join("");
}

function populateGithubSection(data) {
  const notice = $("#github-notice");
  if (notice) {
    if (data.github_loading) {
      notice.className = "github-notice";
      notice.textContent = "Loading live GitHub data...";
    } else if (data.github_ok) {
      notice.className = "github-notice";
      notice.textContent = "Live GitHub data is connected.";
    } else {
      notice.className = "github-notice warn";
      notice.textContent = "GitHub data is unavailable right now. The personal sections still load normally.";
    }
  }

  populateStats(data.stats || {});
  populateLanguages(data.languages || [], data.github_ok);
  populateActivity(data.activity || [], data.github_ok);
}

function populateContact(profile, content) {
  setText("#contact-intro", content.contact_intro || "Open to collaborations, freelance work, and interesting problems.");

  const pills = $("#service-pills");
  if (pills) {
    pills.innerHTML = (content.build_areas || []).map((item) => `
      <span class="service-pill">${escapeHtml(item.title)}</span>
    `).join("");
  }

  const links = [];
  if (profile.github_url) {
    links.push({ label: "github", href: profile.github_url, icon: "⌥" });
  }
  if (profile.blog) {
    links.push({ label: "website", href: withProtocol(profile.blog), icon: "🌐" });
  }
  if (profile.twitter) {
    links.push({ label: "twitter", href: `https://twitter.com/${profile.twitter}`, icon: "𝕏" });
  }

  const container = $("#contact-links");
  if (!container) return;

  if (!links.length) {
    container.innerHTML = `<div class="project-empty">Add a website, Twitter account, or more contact links later if you want this section to feel fuller.</div>`;
    return;
  }

  container.innerHTML = links.map((link) => `
    <a class="contact-link-item" href="${escapeHtml(link.href)}" target="_blank" rel="noopener">
      <span>${link.icon}</span>
      <span>${escapeHtml(link.href.replace(/^https?:\/\//, ""))}</span>
      <span class="contact-link-label">${escapeHtml(link.label)}</span>
    </a>
  `).join("");
}

function initContactForm() {
  const form = $("#contact-form");
  const note = $("#form-note");
  if (!form || !note) return;

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const name = $("#name").value.trim();
    const email = $("#email").value.trim();
    const message = $("#message").value.trim();

    if (!name || !email || !message) {
      note.textContent = "// please fill all fields";
      note.style.color = "var(--red)";
      return;
    }

    note.textContent = `// message queued - thanks ${name}!`;
    note.style.color = "var(--green)";
    form.reset();
  });
}

function setStatus(state, label) {
  const dot = $("#status-dot");
  const text = $("#status-text");
  if (dot) dot.className = `status-dot ${state}`.trim();
  if (text) text.textContent = label;
}

function initFooter() {
  setText("#footer-year", new Date().getFullYear());
}

function renderBasePortfolio(data) {
  portfolioData = data;
  populateHero(data.profile || {}, data.content || {});
  populateAbout(data.content || {});
  populateSkills(data.content || {});
  populateGithubSection(data);
  populateContact(data.profile || {}, data.content || {});
  renderWorkView();
  animateIn("#strength-grid .fade-in");
  animateIn("#skills-groups .fade-in");
}

function initNavSpy() {
  const links = $$("[data-nav]");
  const sections = ["about", "build", "skills", "github", "contact"]
    .map((id) => document.getElementById(id))
    .filter(Boolean);

  if (!links.length || !sections.length || !("IntersectionObserver" in window)) return;

  const byId = new Map([...links].map((link) => [link.getAttribute("href"), link]));

  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      links.forEach((link) => link.classList.remove("is-active"));
      const active = byId.get(`#${entry.target.id}`);
      if (active) active.classList.add("is-active");
    });
  }, { rootMargin: "-35% 0px -45% 0px", threshold: 0.1 });

  sections.forEach((section) => observer.observe(section));
}

async function init() {
  initFooter();
  initContactForm();
  initWorkSwitch();
  initNavSpy();
  setStatus("", "loading...");

  const seedData = readSeedData();
  if (seedData) {
    renderBasePortfolio(seedData);
    setStatus("partial", "portfolio live · github loading");
  }

  try {
    const response = await fetch("/api/github");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();

    renderBasePortfolio(data);

    if (data.github_ok) {
      setStatus("loaded", `${data.profile.username} · live`);
    } else {
      setStatus("partial", "portfolio live · github offline");
    }
  } catch (error) {
    console.error(error);
    if (seedData) {
      portfolioData = {
        ...seedData,
        github_loading: false,
        github_ok: false,
      };
      populateGithubSection(portfolioData);
      setStatus("partial", "portfolio live · github offline");
    } else {
      setStatus("error", "failed to load");
      const grid = $("#build-grid");
      const note = $("#build-note");
      if (grid) {
        grid.innerHTML = `<div class="project-empty">// ${escapeHtml(error.message)}</div>`;
      }
      if (note) {
        note.textContent = "The API route did not load, so the page could not finish populating.";
      }
    }
  }
}

document.addEventListener("DOMContentLoaded", init);
