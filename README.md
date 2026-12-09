# CareerMatch AI

A full-stack career discovery MVP with a Flask API, a React dashboard, explainable TF-IDF job matching, resume parsing, skill-gap suggestions, application tracking, and a profile-grounded career assistant.

## What works today

- Private accounts with password hashing and cookie-based sessions.
- PDF and DOCX resume parsing for skills, experience, education, certifications, and project references. Resume files are processed in memory and not retained.
- Explainable job fit scores, matching/missing skills, and targeted learning suggestions.
- Company recommendations, application tracking, and a chat assistant grounded in the signed-in candidate profile and role catalog.
- PostgreSQL in production, SQLite for local development, and a responsive React/Vite interface.

The included jobs and companies are **illustrative sample data**, not live vacancies or verified employer listings. Confirm any opening on the employer's careers site. The assistant uses local TF-IDF retrieval and grounded response templates; it does not send candidate data to an external LLM provider.

## Local development

Requirements: Python 3.11+ and Node.js 20+.

```powershell
cd career-match-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
npm install
npm run build
python -c "from app import app; app.run(debug=True)"
```

Open `http://127.0.0.1:5000`, create an account, and add profile skills or upload a text-based PDF/DOCX resume. For UI work, run Flask on port 5000 in one terminal and `npm run dev` in another; Vite proxies `/api` requests to Flask.

## Tests

```powershell
python -m pytest -q
npm run build
```

## Public deployment on Render

The root `render.yaml` defines a free web service and PostgreSQL database. In Render, create a **Blueprint** from this repository and approve the generated web service and database. Render provisions a secret `SECRET_KEY` and injects the database URL. Free Render services may sleep when idle; free PostgreSQL database availability/retention is subject to Render's current plan limits.

Required production settings: `SECRET_KEY` and `DATABASE_URL`. Do not commit credentials, resumes, or local database files.
