# Overview

## What it does
A Next.js website talks to a FastAPI backend. Slow work runs in a Celery worker. Data is in Supabase Postgres and resume files are in Supabase Storage.

```
Browser -> Next.js (3000) -> FastAPI (8000) -> Supabase Postgres
                                  |        \-> Supabase Storage
                                  v
                                Redis -> Celery worker -> Postgres, Storage
```

## Key files
- `backend/app/main.py`: app setup, CORS, request IDs, routers, health checks
- `backend/app/core/config.py`: every setting and limit
- `backend/app/db/session.py`: database connection
- `backend/app/storage/supabase_storage.py`: upload, download, delete, signed links
- `frontend/lib/api.ts`: the only place the website calls the backend
- `docker-compose.yml`: Redis, backend and worker

## How it works
1. A screen calls a method in `lib/api.ts`.
2. The route in `app/api/v1` checks the input and the user.
3. A service holds any business logic. Simple reads go straight to a repository.
4. The repository runs the query and returns rows, which a schema turns into JSON.

## Running it
From the project root:
```powershell
docker compose up -d --build
cd frontend
npm run dev
```
First time only, from the project root:
```powershell
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.db.seed
docker compose exec backend python -m app.db.seed_topics
```

## Rules and gotchas
- The frontend does not run in Docker. Only Redis, the backend and the worker do.
- The backend reloads when a file changes. The worker does not: run `docker compose restart worker`.
- In Docker the Redis host is `redis`. Running the backend outside Docker needs `localhost` in `REDIS_URL`.
- `/health` says the backend is up. `/health/db` says it can reach the database.
- "Cannot reach the server" on a screen can also mean a backend crash: unhandled errors are sent without CORS headers, so the browser hides them. Check the backend logs.
- The app refuses to start with `APP_ENV=production` and `AUTH_MODE=dev_stub`.

## Tests
- `backend/tests/test_health.py`

## Last updated
2027-01-01, when the docs were first written.
