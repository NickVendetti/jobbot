import anthropic
from src.scraper import Job


def score_job_with_ai(job: Job, profile: dict, api_key: str) -> dict:
    """
    Use Claude to score a job's fit against the candidate's profile.

    Returns a dict with:
      - score (int 0-100)
      - reasoning (str — one sentence explaining the score)
      - strengths (list[str] — skills that matched)
      - gaps (list[str] — requirements the candidate is missing)
    """
    client = anthropic.Anthropic(api_key=api_key)

    prompt = _build_scoring_prompt(job, profile)

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",  # fast + cheap for scoring
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}],
    )

    return _parse_score_response(message.content[0].text)


def score_jobs_batch(jobs: list[Job], profile: dict, api_key: str) -> list[tuple[Job, dict]]:
    """Score a list of jobs and return them paired with their AI scores, sorted best-first."""
    print(f"\n[scorer] AI-scoring {len(jobs)} jobs...")
    results = []

    for i, job in enumerate(jobs, 1):
        print(f"[scorer] {i}/{len(jobs)} — {job.title} @ {job.company}", end="", flush=True)

        # Skip scoring if there's no description to analyze
        if not job.description.strip():
            score_data = {"score": 0, "reasoning": "No description available for AI scoring.", "strengths": [], "gaps": []}
            print(f"  → skipped (no description)")
        else:
            score_data = score_job_with_ai(job, profile, api_key)
            print(f"  → {score_data['score']}/100")

        results.append((job, score_data))

    results.sort(key=lambda x: x[1]["score"], reverse=True)
    return results


# ── prompt builder ────────────────────────────────────────

def _build_scoring_prompt(job: Job, profile: dict) -> str:
    skills = ", ".join(profile.get("skills", []))
    summary = profile.get("resume_summary", "")
    years = profile.get("years_experience", 0)
    education = profile.get("education", "")

    return f"""You are a technical recruiter scoring a job match.

CANDIDATE PROFILE:
- Summary: {summary}
- Skills: {skills}
- Years of experience: {years}
- Education: {education}

JOB POSTING:
Title: {job.title}
Company: {job.company}
Description:
{job.description[:2000]}

Score this job's fit for the candidate on a scale of 0-100.
Reply in this exact format (no extra text):
SCORE: <number>
REASON: <one sentence>
STRENGTHS: <comma-separated list of matching skills, or "none">
GAPS: <comma-separated list of missing requirements, or "none">"""


# ── response parser ───────────────────────────────────────

def _parse_score_response(text: str) -> dict:
    result = {"score": 0, "reasoning": "", "strengths": [], "gaps": []}

    for line in text.strip().splitlines():
        if line.startswith("SCORE:"):
            try:
                result["score"] = int(line.split(":", 1)[1].strip())
            except ValueError:
                pass
        elif line.startswith("REASON:"):
            result["reasoning"] = line.split(":", 1)[1].strip()
        elif line.startswith("STRENGTHS:"):
            raw = line.split(":", 1)[1].strip()
            result["strengths"] = [] if raw.lower() == "none" else [s.strip() for s in raw.split(",")]
        elif line.startswith("GAPS:"):
            raw = line.split(":", 1)[1].strip()
            result["gaps"] = [] if raw.lower() == "none" else [s.strip() for s in raw.split(",")]

    return result
