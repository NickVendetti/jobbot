import argparse
import subprocess
from pathlib import Path
import yaml

from src.scraper import scrape_all, enrich_with_descriptions
from src.filter import passes_hard_filters, score_job
from src.scorer import score_jobs_batch
from src.generator import generate_for_top_matches


def load_settings() -> dict:
    with open(Path("config/settings.yaml")) as f:
        return yaml.safe_load(f)


def load_profile() -> dict:
    with open(Path("config/profile.yaml")) as f:
        return yaml.safe_load(f)


def main(skip_ai: bool = False):
    settings = load_settings()
    profile = load_profile()

    query = settings.get("search_query", "software engineer entry level")
    location = settings.get("location", "remote")
    max_jobs = settings.get("max_jobs_per_source", 25)
    api_key = settings.get("anthropic_api_key", "")

    # Step 1: Discover jobs
    all_jobs = scrape_all(query, location, max_jobs)

    # Step 2: Hard filter
    filtered = [job for job in all_jobs if passes_hard_filters(job)]
    print(f"\n[filter] {len(all_jobs)} found → {len(filtered)} passed your filters")

    if not filtered:
        print("\n  No jobs matched. Try loosening filters in src/filter.py.")
        return

    # Step 3: Fetch full descriptions for any LinkedIn jobs that need them
    if api_key and not skip_ai:
        filtered = enrich_with_descriptions(filtered)

    # Step 4: AI scoring (skipped if no API key or --fast flag used)
    if api_key and not skip_ai:
        scored = score_jobs_batch(filtered, profile, api_key)
    else:
        # Fall back to keyword score from filter.py
        scored = sorted(
            [(job, {"score": score_job(job), "reasoning": "Keyword score only", "strengths": [], "gaps": []})
             for job in filtered],
            key=lambda x: x[1]["score"],
            reverse=True,
        )

    # Step 5: Display results
    _print_results(scored)

    # Step 5: Generate cover letters for top matches
    if api_key and not skip_ai:
        generate_for_top_matches(scored, profile, api_key, min_score=50)

    # Step 6: macOS notification
    _notify(len(filtered))


def _print_results(scored: list):
    print(f"\n{'=' * 62}")
    print("  YOUR TOP MATCHES")
    print(f"{'=' * 62}")

    for i, (job, score_data) in enumerate(scored[:10], 1):
        date_str = job.date_posted.strftime("%b %d") if job.date_posted else "?"
        print(f"\n{i:>2}. {job.title}")
        print(f"    {job.company}  |  {job.location}  |  {job.source}  |  {date_str}")
        print(f"    Fit: {score_data['score']}/100 — {score_data['reasoning']}")
        if score_data["strengths"]:
            print(f"    Strengths : {', '.join(score_data['strengths'])}")
        if score_data["gaps"]:
            print(f"    Gaps      : {', '.join(score_data['gaps'])}")
        print(f"    {job.url[:72]}")


def _notify(match_count: int):
    """Send a native macOS notification when new matches are found."""
    try:
        subprocess.run([
            "osascript", "-e",
            f'display notification "{match_count} new job matches found — check JobBot" '
            f'with title "JobBot" sound name "Glass"'
        ], check=False)
    except FileNotFoundError:
        pass  # Not on macOS


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="JobBot — automated job discovery")
    parser.add_argument("--fast", action="store_true", help="Skip AI scoring (keyword score only)")
    args = parser.parse_args()

    main(skip_ai=args.fast)
