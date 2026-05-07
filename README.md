# JobBot

An AI-powered job application assistant that automates the tedious parts of job hunting — so you can spend more time preparing for interviews and less time copy-pasting your resume.

## What it does

| Step | What happens |
|------|-------------|
| **Discover** | Scrapes LinkedIn and Indeed for roles matching your stack and experience level |
| **Score** | Uses Claude AI to rate how well each job matches your resume (0–100) |
| **Write** | Generates tailored cover letters for your top matches |
| **Apply** | Fills out Greenhouse and Lever application forms automatically, pauses for your review before submitting |
| **Track** | Logs all applications to a local database so you always know your status |

## Tech stack

- **Python 3** — core logic
- **requests + BeautifulSoup4** — job scraping
- **Playwright** — browser automation for application forms
- **Anthropic Claude API** — AI job scoring and cover letter generation
- **SQLite** — local application tracking
- **PyYAML** — configuration

## Project structure

```
JobBot/
├── config/
│   ├── profile.yaml      # Your resume, skills, personal info
│   └── settings.yaml     # Search preferences and API keys
├── src/
│   ├── scraper.py        # Job discovery from LinkedIn + Indeed
│   ├── filter.py         # Your hard filter rules and scoring logic
│   ├── scorer.py         # Claude AI job-fit scoring  (Session 2)
│   ├── generator.py      # Cover letter generation     (Session 2)
│   ├── applicator.py     # Playwright form automation  (Session 3)
│   └── tracker.py        # SQLite application log      (Session 4)
├── output/
│   └── cover_letters/    # Generated cover letters land here
└── main.py               # Entry point
```

## Setup

```bash
pip install requests beautifulsoup4 playwright anthropic pyyaml
playwright install chromium
```

Add your [Anthropic API key](https://console.anthropic.com) to `config/settings.yaml`.

## Usage

```bash
# Discover and score matching jobs
python main.py

# Apply to a specific job (Session 3+)
python main.py --apply "https://company.com/jobs/123"
```

## Why I built this

I built JobBot to automate my own job search while learning Python, AI APIs, and browser automation. The project is organized into four sessions — each adding a new layer of capability — and doubles as a portfolio piece showing real-world tool integration.
