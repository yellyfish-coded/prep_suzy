# Database

## What it does
Supabase Postgres, reached through SQLAlchemy 2.0 (sync). Alembic manages changes.

## Key files
- `backend/app/db/models.py`: every table
- `backend/app/db/migrations/versions/`: migrations `0001` to `0005`
- `backend/app/repositories/`: every query
- `backend/app/db/seed.py`: the dev user
- `backend/app/db/seed_topics.py`, `backend/app/db/topic_data.py`: the topic catalogue

## Tables

| Table | Holds | Notes |
|---|---|---|
| `users` | Profile and account status | Email is unique |
| `resumes` | File details, status, extracted text | Up to 5 per user, enforced in the service |
| `resume_skills`, `resume_projects`, `resume_experiences`, `resume_education` | What was read from a resume | `position` keeps the order |
| `topics` | Shared catalogue | No `user_id`. A group has no `parent_id`; a topic points at its group |
| `custom_concepts` | A student's own concepts | Up to 50 per user, enforced in the service |
| `interview_preferences` | The last saved practice setup | One row per user |

## Adding a column
1. Change `models.py`.
2. Add a migration with the next number. Set `down_revision` to the one before.
3. Give a new required column a `server_default`, so existing rows stay valid.
4. Update the schema in `app/schemas` and the type in `frontend/lib/api.ts`.
5. Run `docker compose exec backend alembic upgrade head`.

`0005_education_grade_dates.py` is a good example.

## Rules and gotchas
- `backend/alembic/` is an unused leftover. Never add migrations there.
- Never edit a migration that has been applied. Add a new one.
- Code that uses a new column fails until the migration has run, so run it straight after the change.
- Deleting a user or resume deletes its child rows (`ON DELETE CASCADE`).
- Saving a resume's details deletes and re-adds its rows, so their IDs change. Do not point at them from another table.
- `topic_ids` and `concept_ids` in preferences are JSON lists, not foreign keys. Deleted ones are dropped when the setup is loaded.
- A new table needs `ENABLE ROW LEVEL SECURITY` in its migration, like the others.

## Tests
- No test uses a real database. See `docs/testing/conventions.md`.

## Last updated
2027-01-01, after adding dates to experience and grade and dates to education.
