# ==============================================================
#  filter.py — THIS IS YOUR FILE TO FILL IN
# ==============================================================
#
#  Define what a good job looks like FOR YOU.
#  Fill in the lists below, then implement the two functions.
#
#  Your input here directly shapes what JobBot shows you —
#  get it right and you'll only see relevant jobs.
# ==============================================================

from src.scraper import Job


# --------------------------------------------------------------
# YOUR TECH STACK
# List every language, framework, and tool you know.
# Jobs that mention these will score higher.
# --------------------------------------------------------------
MY_TECH_STACK = [
    # TODO: Add your skills, for example:
    # "Python",
    # "C#",
    # ".NET",
    # "SQL",
    # "Git",
    # "JavaScript",
]


# --------------------------------------------------------------
# REQUIRED keywords — at least one must appear in the job.
# Leave empty [] if you don't want any hard requirements.
# --------------------------------------------------------------
REQUIRED_KEYWORDS = [
    # TODO: e.g. "entry level", "junior", "associate", "new grad"
]


# --------------------------------------------------------------
# DEAL-BREAKER keywords — any job mentioning these is skipped.
# --------------------------------------------------------------
EXCLUDED_KEYWORDS = [
    # TODO: e.g. "senior", "lead", "principal", "10+ years",
    #            "security clearance", "on-site only"
]


# --------------------------------------------------------------
# LOCATION preference
# Set to "remote", "hybrid", "on-site", or "" to accept all.
# --------------------------------------------------------------
LOCATION_PREFERENCE = ""  # TODO: set your preference


# ==============================================================
#  FUNCTION 1: passes_hard_filters
#  Return True to KEEP the job, False to SKIP it entirely.
#  Think of this as your dealbreakers — anything that would
#  make you stop reading the posting immediately.
# ==============================================================
def passes_hard_filters(job: Job) -> bool:
    text = (job.title + " " + job.description).lower()

    # TODO: Implement your hard filter logic here (~5-8 lines).
    #
    # Hints:
    #   1. Loop through EXCLUDED_KEYWORDS. If any appear in `text`, return False.
    #   2. If REQUIRED_KEYWORDS is not empty, check that at least one appears in `text`.
    #   3. If LOCATION_PREFERENCE is set, check if it appears in job.location.lower().
    #   4. If everything passes, return True at the end.
    #
    # Example of checking a list:
    #   for keyword in EXCLUDED_KEYWORDS:
    #       if keyword.lower() in text:
    #           return False

    return True  # ← replace this with your logic


# ==============================================================
#  FUNCTION 2: score_job
#  Return a number 0-100 representing how well this job fits you.
#  Higher = better match. Used to rank results before display.
# ==============================================================
def score_job(job: Job) -> int:
    score = 0
    title = job.title.lower()
    description = job.description.lower()

    # TODO: Implement your scoring logic here (~8-10 lines).
    #
    # Hints:
    #   1. Loop through MY_TECH_STACK. For each skill found in description, add points.
    #   2. If the skill appears in the job TITLE too, add bonus points (title = more relevant).
    #   3. Check REQUIRED_KEYWORDS — finding them in the title is a good bonus.
    #   4. Cap your score at 100 using: score = min(score, 100)
    #
    # Suggested point values to start:
    #   - Skill found in description: +8 points
    #   - Skill found in title:       +15 points
    #   - Required keyword in title:  +10 points

    return score  # ← replace this with your logic
