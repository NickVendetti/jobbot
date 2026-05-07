from pathlib import Path
from playwright.sync_api import sync_playwright, Page, TimeoutError as PlaywrightTimeout

from src.scraper import Job


# ==============================================================
#  YOUR SECTION — fill these two things in
# ==============================================================

# Full path to your resume PDF.
# Example: "/Users/nvendetti/Documents/Nick_Vendetti_Resume.pdf"
RESUME_PATH = "/Users/nvendetti/Downloads/Resumes/VendettiSoftware.docx.pdf"  # TODO: paste your resume PDF path here


# Answers to common yes/no screening questions.
# Keys are lowercase fragments of the question text.
# The bot matches each key against whatever question it finds on the form.
CUSTOM_ANSWERS = {
    # Work authorization
    "legally authorized to work":       "Yes",
    "require visa sponsorship":         "No",
    "require sponsorship":              "No",
    "us citizen":                       "Yes",

    # Company history
    "worked for this company":          "No",
    "previously employed":              "No",
    "applied to this company":          "No",

    # How you found the job
    "how did you hear":                 "LinkedIn",
    "referred by":                      "No",

    # Location / relocation
    "willing to relocate":              "Yes",
    "authorized to work in the us":     "Yes",
    "based in the united states":       "Yes",

    # Experience level
    "years of experience":              "1",
    "years of professional experience": "1",

    # Remote / on-site
    "comfortable working remotely":     "Yes",
    "have a dedicated workspace":       "Yes",

    # Education
    "have a degree":                    "Yes",
    "highest level of education":       "Certificate",
    "bootcamp":                         "Yes",

    # Background / legal
    "felony":                           "No",
    "background check":                 "Yes",
    "drug test":                        "Yes",

    # Salary
    # "salary":                         "65000",  # Uncomment and set when ready

    # Diversity (optional — only fill if comfortable)
    # "veteran":                        "No",
    # "disability":                     "No",
}


# ==============================================================
#  BUILT FOR YOU — no need to edit below this line
# ==============================================================

def detect_ats(url: str) -> str:
    """Identify which ATS system a URL belongs to."""
    if "greenhouse.io" in url:
        return "greenhouse"
    elif "lever.co" in url:
        return "lever"
    elif "linkedin.com/jobs" in url:
        return "linkedin"
    elif "workday.com" in url or "myworkdayjobs.com" in url:
        return "workday"
    else:
        return "unknown"


def apply_to_job(job: Job, profile: dict, cover_letter_path: Path = None) -> None:
    """
    Open the application form, fill all standard fields, then pause.

    The browser stays visible the whole time so you can review every field
    before clicking Submit yourself. Nothing is submitted automatically.
    """
    print(f"\n[applicator] Opening application: {job.title} @ {job.company}")

    resume = Path(RESUME_PATH) if RESUME_PATH else None
    if resume and not resume.exists():
        print(f"[applicator] Warning: resume not found at {RESUME_PATH}")
        resume = None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=150)
        context = browser.new_context()
        page = context.new_page()

        final_url = _navigate_to_application(page, job.url)
        ats = detect_ats(final_url)
        print(f"[applicator] ATS detected: {ats}")

        if ats == "greenhouse":
            _fill_greenhouse(page, profile, resume, cover_letter_path)
        elif ats == "lever":
            _fill_lever(page, profile, resume, cover_letter_path)
        elif ats == "linkedin":
            _fill_linkedin_easy_apply(page, profile, resume)
        else:
            print("[applicator] Unrecognized ATS — form is open. Fill manually.")

        _answer_common_questions(page)

        print("\n" + "=" * 58)
        print("  Form filled. Browser is open for your review.")
        print("  Make any changes, then click Submit in the browser.")
        print("  Press Enter here when you're done.")
        print("=" * 58)
        input()
        browser.close()


# ── navigation ────────────────────────────────────────────────

def _navigate_to_application(page: Page, url: str) -> str:
    """
    Navigate to the job URL. If it's a LinkedIn listing, click through
    to the actual application page and return the final URL.
    """
    page.goto(url, timeout=15000, wait_until="domcontentloaded")

    # If we're on a LinkedIn job page, find and click the Apply button
    if "linkedin.com" in page.url:
        try:
            apply_btn = page.locator("button:has-text('Apply'), a:has-text('Apply')").first
            apply_btn.click(timeout=5000)
            page.wait_for_load_state("domcontentloaded", timeout=8000)
            # LinkedIn may open a new tab for external applications
            if len(page.context.pages) > 1:
                page = page.context.pages[-1]
                page.wait_for_load_state("domcontentloaded", timeout=8000)
        except PlaywrightTimeout:
            pass  # Stay on current page

    return page.url


# ── Greenhouse ─────────────────────────────────────────────────

def _fill_greenhouse(page: Page, profile: dict, resume: Path, cover_letter_path: Path):
    """Fill a standard Greenhouse application form."""
    name_parts = profile.get("name", " ").split(" ", 1)
    first = name_parts[0]
    last = name_parts[1] if len(name_parts) > 1 else ""

    _fill_field(page, "#first_name",    first)
    _fill_field(page, "#last_name",     last)
    _fill_field(page, "#email",         profile.get("email", ""))
    _fill_field(page, "#phone",         profile.get("phone", ""))

    # Resume upload
    if resume:
        _upload_file(page, "input[type='file'][name*='resume']", resume)

    # Cover letter — try file upload first, fall back to text area
    if cover_letter_path and cover_letter_path.exists():
        uploaded = _upload_file(page, "input[type='file'][name*='cover_letter']", cover_letter_path)
        if not uploaded:
            _fill_field(page, "#cover_letter_text", cover_letter_path.read_text())

    # LinkedIn + GitHub URLs (Greenhouse uses numbered website fields)
    _fill_field(page, "#job_application_website_name_1_url",  profile.get("linkedin_url", ""))
    _fill_field(page, "#job_application_website_name_2_url",  profile.get("github_url", ""))


# ── Lever ──────────────────────────────────────────────────────

def _fill_lever(page: Page, profile: dict, resume: Path, cover_letter_path: Path):
    """Fill a standard Lever application form."""
    _fill_field(page, "input[name='name']",           profile.get("name", ""))
    _fill_field(page, "input[name='email']",          profile.get("email", ""))
    _fill_field(page, "input[name='phone']",          profile.get("phone", ""))
    _fill_field(page, "input[name='urls[LinkedIn]']", profile.get("linkedin_url", ""))
    _fill_field(page, "input[name='urls[GitHub]']",   profile.get("github_url", ""))
    _fill_field(page, "input[name='urls[Portfolio]']",profile.get("github_url", ""))

    if resume:
        _upload_file(page, "input[type='file']", resume)

    if cover_letter_path and cover_letter_path.exists():
        _fill_field(page, "textarea[name='comments']", cover_letter_path.read_text())


# ── LinkedIn Easy Apply ────────────────────────────────────────

def _fill_linkedin_easy_apply(page: Page, profile: dict, resume: Path):
    """Fill LinkedIn's Easy Apply multi-step form."""
    _fill_field(page, "input[id*='phoneNumber']", profile.get("phone", ""))

    if resume:
        _upload_file(page, "input[type='file']", resume)


# ── common questions ───────────────────────────────────────────

def _answer_common_questions(page: Page):
    """
    Scan the page for yes/no and dropdown questions and answer them
    using CUSTOM_ANSWERS. Matches by looking for question text near each input.
    """
    for question_fragment, answer in CUSTOM_ANSWERS.items():
        try:
            # Find a label or legend containing the question text
            label = page.locator(
                f"label:has-text('{question_fragment}'), "
                f"legend:has-text('{question_fragment}')"
            ).first

            if not label.is_visible(timeout=1000):
                continue

            # Try select dropdown first, then radio buttons
            parent = label.locator("xpath=..").first
            select = parent.locator("select").first
            if select.is_visible(timeout=500):
                select.select_option(label=answer)
                continue

            radio = parent.locator(f"input[type='radio'][value='{answer}']").first
            if radio.is_visible(timeout=500):
                radio.check()

        except Exception:
            pass  # Skip questions we can't match — don't crash the whole flow


# ── helpers ────────────────────────────────────────────────────

def _fill_field(page: Page, selector: str, value: str):
    """Fill a text input or textarea if it exists on the page."""
    if not value:
        return
    try:
        el = page.locator(selector).first
        if el.is_visible(timeout=1000):
            el.fill(value)
    except Exception:
        pass


def _upload_file(page: Page, selector: str, file_path: Path) -> bool:
    """Attach a file to a file input. Returns True if successful."""
    try:
        el = page.locator(selector).first
        if el.is_visible(timeout=1000):
            el.set_input_files(str(file_path))
            return True
    except Exception:
        pass
    return False
