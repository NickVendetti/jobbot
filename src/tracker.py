import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, urlunparse
from src.scraper import Job


DB_PATH = Path("data/jobs.db")

STATUS_ORDER = [
    "discovered",
    "applied",
    "phone_screen",
    "technical",
    "take_home",
    "final_round",
    "offer",
    "negotiating",
    "accepted",
    "rejected",
    "withdrawn",
    "ghosted",
]


# ── schema ────────────────────────────────────────────────────

def init_db():
    """Create the database and table if they don't exist yet."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                company     TEXT NOT NULL,
                location    TEXT,
                url         TEXT UNIQUE,
                source      TEXT,
                ai_score    INTEGER,
                reasoning   TEXT,
                strengths   TEXT,
                gaps        TEXT,
                status      TEXT DEFAULT 'discovered',
                applied_at  TEXT,
                notes       TEXT,
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)


# ── write ─────────────────────────────────────────────────────

def log_job(job: Job, score_data: dict, status: str = "discovered"):
    """
    Insert or update a job in the database.
    Uses the job URL as a unique key — running twice won't create duplicates.
    """
    applied_at = datetime.now().isoformat() if status == "applied" else None
    clean_url = _normalize_url(job.url)

    with _connect() as conn:
        conn.execute("""
            INSERT INTO applications
                (title, company, location, url, source, ai_score, reasoning,
                 strengths, gaps, status, applied_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                ai_score   = excluded.ai_score,
                reasoning  = excluded.reasoning,
                strengths  = excluded.strengths,
                gaps       = excluded.gaps,
                status     = CASE
                                WHEN applications.status = 'applied' THEN 'applied'
                                ELSE excluded.status
                             END,
                applied_at = COALESCE(applications.applied_at, excluded.applied_at)
        """, (
            job.title,
            job.company,
            job.location,
            clean_url,
            job.source,
            score_data.get("score", 0),
            score_data.get("reasoning", ""),
            ", ".join(score_data.get("strengths", [])),
            ", ".join(score_data.get("gaps", [])),
            status,
            applied_at,
        ))


def mark_applied(url: str):
    """Update a job's status to 'applied' and record the timestamp."""
    with _connect() as conn:
        conn.execute(
            "UPDATE applications SET status = 'applied', applied_at = ? WHERE url = ?",
            (datetime.now().isoformat(), _normalize_url(url))
        )


def update_status(url: str, status: str, notes: str = ""):
    """Update the status of a job (e.g., 'phone_screen', 'offer', 'rejected')."""
    if status not in STATUS_ORDER:
        raise ValueError(f"Invalid status '{status}'. Must be one of: {STATUS_ORDER}")
    with _connect() as conn:
        conn.execute(
            "UPDATE applications SET status = ?, notes = ? WHERE url = ?",
            (status, notes, _normalize_url(url))
        )


# ── read ──────────────────────────────────────────────────────

def get_all(status: str = None) -> list[dict]:
    """Return all logged jobs, optionally filtered by status."""
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        if status:
            rows = conn.execute(
                "SELECT * FROM applications WHERE status = ? ORDER BY ai_score DESC",
                (status,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM applications ORDER BY created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]


def get_stats() -> dict:
    """Return a summary of application counts grouped by status."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT status, COUNT(*) as count FROM applications GROUP BY status"
        ).fetchall()
        return {row[0]: row[1] for row in rows}


# ── display ───────────────────────────────────────────────────

def print_dashboard():
    """Print a summary of everything logged so far."""
    stats = get_stats()
    total = sum(stats.values())

    print("\n" + "=" * 62)
    print("  JOBBOT DASHBOARD")
    print("=" * 62)
    print(f"\n  Total tracked : {total}")

    for status in STATUS_ORDER:
        count = stats.get(status, 0)
        if count:
            print(f"  {status.replace('_', ' ').capitalize():<16}: {count}")

    # Show recent applications
    applied = get_all(status="applied")
    if applied:
        print(f"\n  Recent applications:")
        for row in applied[-5:]:
            date = row["applied_at"][:10] if row["applied_at"] else "?"
            print(f"    {date}  {row['title']} @ {row['company']}  [{row['ai_score']}/100]")

    # Show active interviews
    for interview_status in ["phone_screen", "technical", "take_home", "final_round"]:
        rows = get_all(status=interview_status)
        if rows:
            label = interview_status.replace("_", " ").capitalize()
            print(f"\n  {label}:")
            for row in rows:
                print(f"    {row['title']} @ {row['company']}  [{row['ai_score']}/100]")

    # Show offers
    for offer_status in ["offer", "negotiating"]:
        rows = get_all(status=offer_status)
        if rows:
            label = offer_status.capitalize()
            print(f"\n  {label}:")
            for row in rows:
                print(f"    {row['title']} @ {row['company']}  [{row['ai_score']}/100]")

    print()


# ── helpers ───────────────────────────────────────────────────

def _connect() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def _normalize_url(url: str) -> str:
    """Strip query params and fragments so the same job never creates two rows."""
    parsed = urlparse(url)
    return urlunparse(parsed._replace(query="", fragment=""))