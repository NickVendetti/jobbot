import re
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from urllib.parse import quote_plus


@dataclass
class Job:
    title: str
    company: str
    location: str
    url: str
    description: str
    source: str
    date_posted: Optional[datetime] = None
    tags: list = field(default_factory=list)


# Mimics a real browser so job sites don't block us
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def scrape_remotive(query: str, max_jobs: int = 25) -> list[Job]:
    """
    Fetch remote tech jobs from Remotive.io's free public API.

    Unlike scraping, this is a proper REST API — it returns JSON, includes full
    job descriptions, and never blocks us. It's remote-only, so it complements
    LinkedIn (which covers local Atlanta roles).

    API docs: https://remotive.com/api/remote-jobs
    """
    url = "https://remotive.com/api/remote-jobs"
    params = {"category": "software-dev", "search": query, "limit": max_jobs}

    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"[scraper] Remotive request failed: {e}")
        return []

    data = response.json()
    jobs = []

    for item in data.get("jobs", []):
        # Strip HTML from description (Remotive returns HTML-formatted text)
        raw_desc = item.get("description", "")
        description = re.sub(r"<[^>]+>", " ", raw_desc).strip()
        description = re.sub(r"\s+", " ", description)  # collapse whitespace

        date = None
        try:
            date = datetime.fromisoformat(item["publication_date"].replace("Z", "+00:00"))
        except Exception:
            pass

        jobs.append(Job(
            title=item.get("job_type", "Full-time") and item.get("title", ""),
            company=item.get("company_name", "Unknown"),
            location="Remote",
            url=item.get("url", ""),
            description=description,
            source="remotive",
            date_posted=date,
            tags=item.get("tags", []),
        ))

    return jobs


def scrape_linkedin(query: str, location: str = "remote", max_jobs: int = 25) -> list[Job]:
    """
    Fetch jobs from LinkedIn's public job search page (no login required).

    LinkedIn structures their job cards with specific CSS classes we can target.
    Note: If LinkedIn updates their HTML, the class names below may need updating.
    """
    url = (
        "https://www.linkedin.com/jobs/search/"
        f"?keywords={quote_plus(query)}"
        f"&location={quote_plus(location)}"
        "&f_E=2"      # Entry level experience
        "&f_JT=F"     # Full-time
        "&sortBy=DD"  # Newest first
    )

    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"[scraper] LinkedIn request failed: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    job_cards = soup.find_all("div", class_="base-card")[:max_jobs]
    jobs = []

    for card in job_cards:
        title = _text(card, "h3", class_="base-search-card__title")
        company = _text(card, "h4", class_="base-search-card__subtitle")
        job_location = _text(card, "span", class_="job-search-card__location") or location
        link_el = card.find("a", class_="base-card__full-link")
        link = link_el.get("href", "") if link_el else ""

        jobs.append(Job(
            title=title,
            company=company,
            location=job_location,
            url=link,
            description="",  # Full description requires visiting the job page
            source="linkedin",
            date_posted=datetime.now(),
        ))

    return jobs


def enrich_with_descriptions(jobs: list[Job]) -> list[Job]:
    """
    Fetch full descriptions for LinkedIn jobs using a headless browser.

    LinkedIn's search results omit descriptions — we need to visit each job
    page individually to get the full text. Playwright renders the page with
    JavaScript (like a real browser), bypassing the 403 we'd get with requests.
    """
    needs_desc = [job for job in jobs if not job.description.strip() and job.source == "linkedin"]

    if not needs_desc:
        return jobs

    print(f"[scraper] Fetching descriptions for {len(needs_desc)} LinkedIn jobs...")

    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.set_extra_http_headers(HEADERS)

        for job in needs_desc:
            try:
                page.goto(job.url, timeout=12000, wait_until="domcontentloaded")
                # LinkedIn renders the description into one of these containers
                for selector in [".description__text", ".show-more-less-html__markup", ".jobs-description__content"]:
                    el = page.query_selector(selector)
                    if el:
                        job.description = el.inner_text().strip()
                        print(f"  ✓ {job.title[:50]} ({len(job.description)} chars)")
                        break
                else:
                    print(f"  ✗ {job.title[:50]} — description not found")
            except PlaywrightTimeout:
                print(f"  ✗ {job.title[:50]} — timed out")

        browser.close()

    return jobs


def scrape_all(query: str, location: str = "remote", max_jobs: int = 25) -> list[Job]:
    """Run all scrapers and return combined, deduplicated results."""
    print(f"[scraper] Searching: '{query}' in '{location}'...")

    remotive_jobs = scrape_remotive(query, max_jobs)
    print(f"[scraper] Remotive → {len(remotive_jobs)} remote jobs")

    linkedin_jobs = scrape_linkedin(query, location, max_jobs)
    print(f"[scraper] LinkedIn → {len(linkedin_jobs)} jobs")

    all_jobs = remotive_jobs + linkedin_jobs

    # Deduplicate by URL
    seen = set()
    unique = []
    for job in all_jobs:
        if job.url not in seen:
            seen.add(job.url)
            unique.append(job)

    print(f"[scraper] Total unique jobs: {len(unique)}")
    return unique


# ── helpers ──────────────────────────────────────────────

def _text(tag, name: str = None, **kwargs) -> str:
    """Find a child tag and return its stripped text, or '' if not found."""
    if name:
        el = tag.find(name, **kwargs)
    else:
        el = tag
    return el.get_text(strip=True) if el else ""
