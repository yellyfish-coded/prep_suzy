# Sign-in and privacy

## What it does
Keeps each student's data private. **Real sign-in is not built:** everyone is the same dev user today.

## Key files
- `backend/app/core/deps.py`: `get_current_user`
- `backend/app/services/redaction.py`: removes contact details before analysis
- `backend/app/services/file_validation.py`: upload checks
- `backend/app/storage/supabase_storage.py`: private files and signed links
- `backend/app/core/logging.py`: JSON logs with a request ID

## How it works
1. Every route gets the user from `get_current_user`. With `AUTH_MODE=dev_stub` that is the user in `DEV_USER_ID`.
2. Every repository query on private data filters by `user_id`.
3. Files have random names in a private bucket. Download links last 120 seconds.
4. `redact()` replaces emails, links and phone numbers before any AI client sees the text.

## Rules and gotchas
- **Home addresses and names are not removed.** The README says addresses are. Fix this before connecting an outside AI model.
- `resumes.extracted_text` is stored in full, before redaction. Never log or return it.
- Row-level security is switched on for every table, but there are no policies. Do not rely on it: the `user_id` filter is what protects data today.
- `SUPABASE_SERVICE_KEY` has full access to storage. It stays in the backend and never goes in a `NEXT_PUBLIC_` setting.
- Users can change only the four profile fields in `UserUpdate`. Role and account status must never be added there.
- Uploads are checked by content, not only by name: PDF or DOCX, 5 MB, 10 pages, no passwords, no macros.
- The plan is Supabase Auth, replacing only the inside of `get_current_user`.

## Tests
- `backend/tests/test_resume_pipeline.py`: upload checks and redaction
- Missing: one student opening another student's data

## Last updated
2027-01-01, when the docs were first written.
