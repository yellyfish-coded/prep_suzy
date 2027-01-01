# API conventions

## What it does
JSON endpoints under `/api/v1`, all with the same error shape.

## Key files
- `backend/app/main.py`: registers every router
- `backend/app/api/v1/`: `users.py`, `resumes.py`, `topics.py`, `custom_concepts.py`, `preferences.py`
- `backend/app/core/errors.py`: `AppError`, `not_found`, the error handlers
- `frontend/lib/api.ts`: types, `ApiError`, one method per endpoint

## How it works
Every error looks like this:
```json
{ "error": { "code": "RESOURCE_NOT_FOUND", "message": "Resume not found" } }
```
Validation errors use code `VALIDATION_ERROR`, status 422, and add `details` with a `field` and `message` for each problem.

`custom_concepts.py` is the best example to copy: route, service, repository and schemas are all small.

## Rules and gotchas
- Raise `AppError(status, "CODE", "message")` for expected errors. Write the message for a student, not a developer.
- Use `not_found()` both when something is missing and when it belongs to someone else.
- New input schemas use `extra="forbid"`. The resume analysis schemas use `extra="ignore"` because AI output goes through them too.
- `UserOut` and `UserUpdate` are in `users.py`, not `app/schemas`. Put new schemas in `app/schemas`.
- Every `/api/` response is sent with `Cache-Control: no-store`.
- Every response has an `X-Request-ID`, which also appears in the logs.
- CORS allows one exact origin, `FRONTEND_ORIGIN`, and the methods GET, POST, PATCH, PUT and DELETE.
- `GET /resumes/{id}/file-url` exists, but `lib/api.ts` has no method for it yet.

## Tests
- `backend/tests/test_health.py`: health check and unknown routes

## Last updated
2027-01-01, when the docs were first written.
