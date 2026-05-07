import anthropic
from datetime import datetime
from pathlib import Path
from src.scraper import Job


OUTPUT_DIR = Path("output/cover_letters")


def generate_cover_letter(job: Job, profile: dict, score_data: dict, api_key: str) -> Path:
    """
    Generate a tailored cover letter for a job and save it to output/cover_letters/.

    Returns the path to the saved file.
    """
    client = anthropic.Anthropic(api_key=api_key)

    prompt = _build_cover_letter_prompt(job, profile, score_data)

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )

    letter_text = message.content[0].text.strip()
    file_path = _save_cover_letter(letter_text, job)

    return file_path


def generate_for_top_matches(
    scored_jobs: list[tuple[Job, dict]],
    profile: dict,
    api_key: str,
    min_score: int = 50,
    max_letters: int = 5,
) -> list[tuple[Job, Path]]:
    """
    Generate cover letters for the top-scoring jobs above the minimum score threshold.

    Only generates letters for jobs worth applying to — saves API calls and your time.
    """
    eligible = [(job, sd) for job, sd in scored_jobs if sd["score"] >= min_score]
    eligible = eligible[:max_letters]

    if not eligible:
        print(f"[generator] No jobs scored above {min_score} — no letters generated.")
        return []

    print(f"\n[generator] Writing cover letters for {len(eligible)} top matches...")
    results = []

    for job, score_data in eligible:
        print(f"[generator] Writing letter for {job.title} @ {job.company}...", end="", flush=True)
        path = generate_cover_letter(job, profile, score_data, api_key)
        print(f" saved → {path.name}")
        results.append((job, path))

    return results


# ── prompt builder ────────────────────────────────────────

def _build_cover_letter_prompt(job: Job, profile: dict, score_data: dict) -> str:
    name = profile.get("name", "")
    summary = profile.get("resume_summary", "")
    skills = ", ".join(profile.get("skills", []))
    strengths = ", ".join(score_data.get("strengths", []))

    return f"""Write a concise, professional cover letter for this job application.

CANDIDATE:
- Name: {name}
- Summary: {summary}
- Key skills: {skills}
- Matching strengths for this role: {strengths}

JOB:
- Title: {job.title}
- Company: {job.company}
- Description excerpt: {job.description[:1000]}

INSTRUCTIONS:
- 3 short paragraphs maximum
- Opening: why this specific role and company
- Middle: 2-3 concrete skills/experiences that match the job requirements
- Closing: confident call to action
- Tone: professional but personable — not stiff or generic
- Do NOT use filler phrases like "I am writing to express my interest"
- Do NOT include a date or address header — just start with "Dear Hiring Manager,"
"""


# ── file saver ────────────────────────────────────────────

def _save_cover_letter(text: str, job: Job) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    company_slug = job.company.lower().replace(" ", "_").replace(".", "")
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"{company_slug}_{date_str}.txt"

    path = OUTPUT_DIR / filename
    path.write_text(text)
    return path
