# Habit Tracker

A personal habit tracking application built as a test project for World Builder. This project provides real complexity for testing WB's code generation, CI debugging, and PR creation capabilities.

## Project Structure

```
habit-tracker/
├── backend/           # FastAPI + SQLite backend
│   ├── app/
│   │   └── main.py   # API endpoints
│   └── tests/
│       └── test_api.py
├── frontend/          # React + Vite + Tailwind frontend
│   └── src/
│       └── App.tsx
└── .github/
    └── workflows/
        └── ci.yml    # GitHub Actions CI
```

## Features

- Create, update, and delete habits
- Daily check-ins for habits
- Streak tracking (current and longest)
- Statistics per habit (completion rate, total check-ins)
- Archive habits without deleting

## Tech Stack

**Backend:**
- FastAPI
- SQLite database
- Pydantic for validation
- pytest for testing

**Frontend:**
- React 18 with TypeScript
- Vite for bundling
- Tailwind CSS for styling
- shadcn/ui components
- Lucide icons

**CI:**
- GitHub Actions
- Backend: ruff lint, ruff format, pytest
- Frontend: eslint, TypeScript build

## Local Development

### Backend

```bash
cd backend
poetry install
poetry run fastapi dev app/main.py
```

Backend runs at http://localhost:8000

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at http://localhost:5173

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /healthz | Health check |
| GET | /habits | List all habits |
| POST | /habits | Create a habit |
| GET | /habits/{id} | Get a habit |
| PUT | /habits/{id} | Update a habit |
| DELETE | /habits/{id} | Delete a habit |
| GET | /habits/{id}/stats | Get habit statistics |
| GET | /checkins | List all check-ins |
| POST | /checkins | Create/update a check-in |
| DELETE | /checkins/{id} | Delete a check-in |

## Testing

```bash
# Backend tests
cd backend
poetry run pytest tests/ -v

# Frontend build (type check)
cd frontend
npm run build
```

## Feature Gaps for WB Testing

See [FEATURE_GAPS.md](./FEATURE_GAPS.md) for a list of features that can be used to test World Builder's code generation capabilities.
