# Testing conventions

## Running the checks
Backend, in `/backend` with the virtual environment active:
```powershell
ruff check .
python -m pytest
```
Frontend, in `/frontend`:
```powershell
npx tsc --noEmit
npm run lint
npm run build
```
GitHub Actions (`.github/workflows/ci.yml`) runs the same checks, except that `npm run build` does the type check.

## Key files

| File | Covers |
|---|---|
| `backend/tests/test_health.py` | Health check, unknown routes |
| `backend/tests/test_resume_pipeline.py` | File checks, redaction, projects, jobs, skills, page layouts |
| `backend/tests/test_education.py` | Education layouts |
| `backend/tests/test_topics_prefs.py` | Topic catalogue, practice setup, concepts |

## Writing tests
- Name a test after the behavior: `test_two_column_pdf_is_read_one_column_at_a_time`.
- Use `pytest.mark.parametrize` for many examples of one rule.
- Build PDFs and Word files inside the test with `pymupdf` and `python-docx`. Never commit a real resume.
- Fixing a bug: write the test that fails first, then fix the code.
- If a test fails, never delete or weaken it to make it pass. Fix the code, or explain why the test is wrong.

## Known gaps
- **No integration tests:** nothing saves to a real database, calls an endpoint with data or runs the Celery job. New major features need both unit and integration tests, and the first one will need a test database set up.
- No test that one student cannot open another student's data.
- No frontend tests, and no test tool installed for them. Ask before adding one.

## Rules and gotchas
- `DATABASE_URL` must be set for tests to start, even though none of them connect. `backend/.env` does this locally.
- **`backend/.env` points at the real Supabase database.** An integration test must use its own database and never this one.

## Last updated
2027-01-01, after adding the resume reading tests.
