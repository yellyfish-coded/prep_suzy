# Background jobs

## What it does
Reads an uploaded resume outside the request, so the upload returns quickly. There is one job today: `process_resume`.

## Key files
- `backend/app/workers/celery_app.py`: Celery settings
- `backend/app/workers/tasks.py`: the `process_resume` task
- `backend/app/services/resume_service.py`: `queue_processing` sends the job

## How it works
1. Upload or "Read file again" sets the status to `uploaded` and queues the job with the resume ID.
2. The worker sets `processing`, downloads the file, extracts the text and analyses it.
3. Success sets `needs_review`. Any error sets `failed` with a message the student can read.
4. The resume page asks for the status every 2 seconds while it is `uploaded` or `processing`.

## Rules and gotchas
- **Known problem:** if the worker is stopped or hits the 120 second limit partway, the resume stays on `processing` forever. "Read file again" is refused in that state, so the student can only delete it. Do not restart the worker while a resume is being read.
- Send IDs to a job, never resume text. Arguments are stored in Redis.
- The worker finds the owner from the resume row (`get_for_worker`). This is the only query allowed without a `user_id`.
- Code changes need `docker compose restart worker`.
- The worker runs 2 jobs at a time. `task_acks_late` is on, so a job can run twice: keep jobs safe to repeat.

## Tests
- None for the job itself. The reading steps it calls are tested in `backend/tests/test_resume_pipeline.py`.

## Last updated
2027-01-01, when the docs were first written.
