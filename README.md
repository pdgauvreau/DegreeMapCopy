<p align="center">
  <img src=".github/logo.jpg" alt="DegreeMap" width="420">
</p>

<p align="center">
  A semester-by-semester degree planner for University of Utah students.<br>
  Capstone project, School of Computing.
</p>

---

DegreeMap lets students lay out every semester between now and graduation, then checks the plan as they build it: prerequisites, degree requirements, course availability, and how heavy each semester will be. Advisors can open a shared, read-only copy of a plan and leave notes on it.

> This repository is a showcase copy of the team's capstone repo, which is hosted on the University of Utah's GitLab.

## Features

**Planning**
- Drag courses into semester columns, with an Unscheduled tray for courses that don't have a semester yet
- Start from a premade plan for your major, or start blank
- Summer, part-time, study abroad, and gap semesters
- Transfer credit
- Duplicate a plan to try out a different path

**Checking**
- Prerequisite warnings when a course comes before what it requires
- Warnings when a course isn't usually offered in the chosen term
- Progress toward major, general education, Honors, and experiential learning requirements, counted toward 122 credits
- A readiness label and a Plan check panel that lists every conflict in one place
- A workload score for each semester, with a warning for heavy loads

**Generating and sharing**
- **Generate plan** fills the remaining semesters automatically from the requirements still left
- Read-only share links, with advisor annotations
- PDF export, and export to the U's Schedule Builder
- Rate My Professors ratings for each course's recent instructors

## Tech stack

| Layer | Tools |
| --- | --- |
| Frontend | React 19, Vite, Tailwind CSS 4 |
| Backend | Python 3.12, FastAPI, SQLModel |
| Database and auth | PostgreSQL on Supabase, Supabase Auth (JWT). Sign-up is limited to `@utah.edu` addresses |
| Data | U of U course catalog (parsed into `output/`), class schedule, Rate My Professors |
| Tooling | uv, pytest, Ruff, ESLint |

## Project layout

```
Backend/
  app/            FastAPI app: routers -> services -> repositories, SQLModel models
  sql/            dated migrations for changes after the first schema
  data/           programs, gen-ed codes, special requirements, premade plans
  tests/          pytest suites (database, router, service, parser, generator)
  parse_catalog.py, seed_*.py   catalog parser and database seed scripts
Frontend/
  src/pages/      login, dashboard, plan editor, read-only plan, PDF
  src/components/ semester columns, course cards, modals, panels
output/           parsed catalog: courses, prerequisites, requisite notes
```

## Running it locally

You need Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 20+, and a Supabase project.

**1. Backend**

```bash
cd Backend
cp .env.example .env        # fill in DATABASE_URL, SUPABASE_URL, SHARE_TOKEN_SECRET
uv sync
uv run uvicorn app.main:app --reload
```

The API starts on `http://localhost:8000` and creates its tables on first start. Interactive API docs are at `/docs`.

**2. Load the data** (once, from `Backend/`)

```bash
uv run python parse_catalog.py         # rebuilds output/ from the catalog
uv run python seed_db.py               # courses and prerequisites
uv run python seed_gen_ed.py           # general education codes
uv run python seed_premade_plans.py    # premade plans for each major
uv run python seed_instructors.py      # recent instructors, for ratings
```

If you're upgrading an existing database, apply the files in `Backend/sql/` in date order.

**3. Frontend**

```bash
cd Frontend
cp .env.example .env        # fill in VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY
npm install
npm run dev
```

**Tests**

```bash
cd Backend
uv run pytest
```

## Team

- Alyssa Grasso
- David Gauvreau
- Hudson Collier
- Tanya Yu
