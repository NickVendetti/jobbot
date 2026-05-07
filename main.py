import argparse
import subprocess
from pathlib import Path
import yaml

from src.scraper import scrape_all, enrich_with_descriptions
from src.filter import passes_hard_filters, score_job
from src.scorer import score_jobs_batch
from src.generator import generate_for_top_matches, OUTPUT_DIR
from src.applicator import apply_to_job
from src.tracker import init_db, log_job, mark_applied, print_dashboard


def load_settings() -> dict:
    with open(Path("config/settings.yaml")) as f:
        return yaml.safe_load(f)


def load_profile() -> dict:
    with open(Path("config/profile.yaml")) as f:
        return yaml.safe_load(f)


def main(skip_ai: bool = False):
    init_db()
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

    # Step 5: Log all scored jobs to the database
    for job, score_data in scored:
        log_job(job, score_data, status="discovered")

    # Step 6: Display results
    _print_results(scored)

    # Step 7: Generate cover letters for top matches
    if api_key and not skip_ai:
        generate_for_top_matches(scored, profile, api_key, min_score=50)

    # Step 8: macOS notification
    _notify(len(filtered))

    # Step 9: Offer to apply interactively
    if not skip_ai:
        _prompt_apply(scored, profile)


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


def _prompt_apply(scored: list, profile: dict):
    """After displaying results, ask if the user wants to apply to any of them."""
    print("\nEnter a job number to open and auto-fill the application,")
    print("or press Enter to skip: ", end="")

    choice = input().strip()
    if not choice.isdigit():
        return

    idx = int(choice) - 1
    if not (0 <= idx < len(scored)):
        print("Invalid number.")
        return

    job, _ = scored[idx]

    # Find the cover letter we generated for this job, if any
    company_slug = job.company.lower().replace(" ", "_").replace(".", "")
    from datetime import datetime
    date_str = datetime.now().strftime("%Y-%m-%d")
    cover_letter_path = OUTPUT_DIR / f"{company_slug}_{date_str}.txt"
    if not cover_letter_path.exists():
        cover_letter_path = None

    apply_to_job(job, profile, cover_letter_path)
    mark_applied(job.url)
    print(f"[tracker] Logged '{job.title} @ {job.company}' as applied.")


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
    parser.add_argument("--fast",    action="store_true", help="Skip AI scoring (keyword score only)")
    parser.add_argument("--history", action="store_true", help="Show application dashboard and exit")
    args = parser.parse_args()

    if args.history:
        init_db()
        print_dashboard()
    else:
        main(skip_ai=args.fast)
