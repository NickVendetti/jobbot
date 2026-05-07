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


def scrape_indeed(query: str, location: str = "remote", max_jobs: int = 25) -> list[Job]:
    """
    Fetch jobs from Indeed's RSS feed.

    Indeed's RSS is public and requires no login — it's our most reliable source.
    URL format: https://www.indeed.com/rss?q=<query>&l=<location>
    """
    url = f"https://www.indeed.com/rss?q={quote_plus(query)}&l={quote_plus(location)}"

    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"[scraper] Indeed request failed: {e}")
        return []

    soup = BeautifulSoup(response.content, "xml")
    jobs = []

    for item in soup.find_all("item")[:max_jobs]:
        title = _text(item, "title")
        link = _text(item, "link")
        company = _text(item, "source") or "Unknown"

        # Strip HTML tags left in the description field
        raw_desc = _text(item, "description")
        description = re.sub(r"<[^>]+>", " ", raw_desc).strip()

        date = None
        pub_date = item.find("pubDate")
        if pub_date:
            try:
                from email.utils import parsedate_to_datetime
                date = parsedate_to_datetime(pub_date.get_text(strip=True))
            except Exception:
                pass

        jobs.append(Job(
            title=title,
            company=company,
            location=location,
            url=link,
            description=description,
            source="indeed",
            date_posted=date,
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


def scrape_all(query: str, location: str = "remote", max_jobs: int = 25) -> list[Job]:
    """Run all scrapers and return combined, deduplicated results."""
    print(f"[scraper] Searching: '{query}' in '{location}'...")

    indeed_jobs = scrape_indeed(query, location, max_jobs)
    print(f"[scraper] Indeed   → {len(indeed_jobs)} jobs")

    linkedin_jobs = scrape_linkedin(query, location, max_jobs)
    print(f"[scraper] LinkedIn → {len(linkedin_jobs)} jobs")

    all_jobs = indeed_jobs + linkedin_jobs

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
