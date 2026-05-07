from pathlib import Path
import yaml

from src.scraper import scrape_all
from src.filter import passes_hard_filters, score_job


def load_settings() -> dict:
    with open(Path("config/settings.yaml")) as f:
        return yaml.safe_load(f)


def main():
    settings = load_settings()

    query = settings.get("search_query", "software engineer entry level")
    location = settings.get("location", "remote")
    max_jobs = settings.get("max_jobs_per_source", 25)

    # Step 1: Discover jobs from all sources
    all_jobs = scrape_all(query, location, max_jobs)

    # Step 2: Apply your hard filters
    filtered = [job for job in all_jobs if passes_hard_filters(job)]
    print(f"\n[filter] {len(all_jobs)} found → {len(filtered)} passed your filters\n")

    # Step 3: Score and sort — best matches first
    ranked = sorted(filtered, key=score_job, reverse=True)

    # Step 4: Print top 10
    print("=" * 62)
    print("  YOUR TOP MATCHES")
    print("=" * 62)

    for i, job in enumerate(ranked[:10], 1):
        fit = score_job(job)
        date_str = job.date_posted.strftime("%b %d") if job.date_posted else "unknown"
        print(f"\n{i:>2}. {job.title}")
        print(f"    {job.company}  |  {job.location}")
        print(f"    Fit score: {fit}/100  |  Source: {job.source}  |  Posted: {date_str}")
        print(f"    {job.url[:72]}")

    if not ranked:
        print("\n  No jobs matched your filters. Try loosening REQUIRED_KEYWORDS or EXCLUDED_KEYWORDS in src/filter.py.")


if __name__ == "__main__":
    main()
