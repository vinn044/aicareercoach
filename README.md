# AI Career Coach

Senior project idea — an AI-assisted resume analyzer and job matcher.

## Planned Features

- Resume parsing into structured data (skills, experience, education) via a custom parser
- ATS/formatting feedback
- Job matching using semantic similarity search (embeddings), not just keywords
- AI-generated feedback explaining resume improvements and job match reasoning

## Planned Stack

- **Database:** PostgreSQL + `pgvector` (relational + vector search)
- **Job data source:** Job listings API (Indeed / LinkedIn / Adzuna — TBD)
- **Embeddings:** Pretrained embedding model for resume/job similarity matching (maybe sentence-transformers)
- **LLM:** Limited to the feedback/explanation layer, not parsing or matching — to avoid being a thin LLM wrapper

## Current Prototype

- PDF resume extraction and rule-based profile parsing
- Semantic matching with the all-MiniLM-L6-v2 model
- Curated sample job listings for repeatable local matching tests

## Local Setup

Use Python 3.11 through 3.13, create a virtual environment, and install the
project dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Set `DJANGO_DEBUG=1` in your shell or local `.env`, then start the backend:

```bash
python manage.py migrate
python -m uvicorn backend.web:application --reload --port 8000
```

In a second terminal, build or run React with Node 24:

```bash
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open the URL printed by Vite and use **Account** to register or sign in.
Django uses SQLite locally unless a PostgreSQL connection is configured.

For Render, use `bash scripts/render-build.sh` and `bash scripts/render-start.sh`.
Set `DJANGO_SECRET_KEY` and a TLS-enabled PostgreSQL `DATABASE_URL` as
server environment variables. Set `ADZUNA_ENABLED=true`, `ADZUNA_APP_ID`, and
`ADZUNA_APP_KEY` for live job search, and `GEMINI_API_KEY` for AI parsing and
recommendations. When Gemini is unavailable, PDF parsing uses the local parser.
Set `RUN_LIVE_GEMINI_TESTS=1` with a Gemini key to include live calls in the Python tests.

To rank a local PDF resume, keep it in `local_resumes/` (which is ignored by
Git) and run:

```bash
python -m matching.embeddings --resume local_resumes/my_resume.pdf
```

The first matching run downloads the embedding model. Scores are useful for
ranking jobs relative to one another; they are not application-readiness
percentages.
