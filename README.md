# Job Application Hub

A dark-mode, Excel-style job application tracker and career-page scourer built with **TypeScript (React + Vite)**, **Python (Django REST Framework)**, and **PostgreSQL**.

Tailored for a **Computer Science major / Math minor graduating Spring 2027**, prioritizing **racing/motorsport companies** alongside software engineering, data science, cybersecurity, and IT roles.

## Features

- **Excel-like 3-Mode Sheet (`Apply` | `In Progress` | `Done`)**: Pure black background (`#000000`) with white gridlines (`#ffffff`), three columns (`Company`, `Role`, `Apply Link`), double-click inline cell editing, and one-click status transitions.
- **Career Page Scourer**: Automatically discovers `/careers` pages, detects Greenhouse / Lever / Ashby / SmartRecruiters ATS boards or parses HTML/JSON-LD job listings, and extracts direct apply links.
- **Racing Priority**: Pre-seeded with motorsport/racing organizations (Andretti Global, Team Penske, Hendrick Motorsports, Joe Gibbs Racing, Trackhouse, McLaren, Haas F1, Red Bull Racing, Mercedes-AMG F1, Williams, iRacing, Pratt Miller, Cosworth, NASCAR, Formula 1) plus public-ATS tech companies.

## Quick Start

### Option A: All-in-One with Docker Compose
```bash
docker compose up --build
```
Then open `http://localhost:5173` (Django API runs at `http://localhost:8000`, PostgreSQL at `localhost:5432`).

### Option B: Local Dev Servers + Docker PostgreSQL
1. Start PostgreSQL:
```bash
docker compose up -d db
```

### 2. Backend (Django REST)
```bash
cd backend
cp .env.example .env
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_and_scan --racing-only
.venv/bin/python manage.py runserver
```

### 3. Frontend (React + TypeScript)
```bash
cd frontend
npm run dev
```

Open `http://localhost:5173`.
