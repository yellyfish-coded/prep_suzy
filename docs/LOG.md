# Prep Suzy log
What is done, what is left, and what changed when. Dates and history come from git.

**Last updated:** 2027-01-01
**Current stage:** a student can upload a resume, review it and save a practice setup. Question generation is next.

## Done

### Resume
- [x] Upload PDF and DOCX files, with type, size (5 MB), page (10) and count (5 per user) limits
- [x] Private storage in Supabase, with short-lived download links
- [x] Background processing with Celery and Redis, with a visible status
- [x] Text extraction, with a warning when very little text is found
- [x] Emails, links and phone numbers removed before analysis
- [x] Rule-based reading of skills, projects, experience and education, including two-column resumes, tables and Word lists
- [x] Fixed skill categories, with "Others" to type your own
- [x] Date box for experience; grade and date boxes for education
- [x] Review, edit, confirm, reprocess and delete a resume

### Practice setup
- [x] Topic catalogue (HR, technical, project)
- [x] Custom concepts: add and delete on screen (editing works in the API only)
- [x] Three-step setup: source, topics, then question count, difficulty, style and answer mode
- [x] Setup is saved and can be reused

### Screens
- [x] Dashboard, resume list, resume review, practice setup and profile
- [x] Redesigned look, with shared styles and components

### Foundation
- [x] FastAPI backend with standard error messages and request IDs
- [x] Database migrations 0001 to 0005
- [x] Docker Compose for Redis, the API and the worker
- [x] GitHub Actions running lint, backend tests and the frontend build
- [x] 115 backend tests
- [x] Project docs in `docs/`, one folder per area, starting at `docs/index.md`

## To do
Phase numbers are the ones already used in the code.

### Next: question generation (Phase 4)
- [ ] Choose and connect a real AI model for writing questions and reading resumes, with the current rules as a backup for reading
- [ ] Add tables for question sets, questions and MCQ options
- [ ] Generate questions from the saved setup in a background job
- [ ] Check AI output before saving, and avoid duplicate questions
- [ ] Show which resume item or topic each question came from
- [ ] Add a "generate questions" action after practice setup

### Then: practice and feedback
- [ ] Practice sessions that save progress
- [ ] MCQ answering, with the correct answer hidden until submit or reveal
- [ ] Typed answers
- [ ] Skip, hint, reveal and retry
- [ ] AI scoring with feedback and a model answer, using separate technical and HR rubrics

### Later
- [ ] History screen and topic performance (Phase 7; placeholder now)
- [ ] Recorded voice answers with transcript review (Phase 8)
- [ ] Settings screen (Phases 10 and 11; placeholder now)
- [ ] Bookmarks, weak-topic recommendations and adaptive difficulty

### Must be done before real students use it
- [ ] Real sign-in with Supabase Auth (Phase 11); everyone is the same dev user today
- [ ] Email verification, account deletion and data export
- [ ] Row-level security policies per user; it is switched on, but no policies exist yet
- [ ] Rate limits and AI spending limits
- [ ] Tests that one student cannot open another student's data
- [ ] Admin role, gated access to private data, and an audit log
- [ ] Privacy notice and data-retention rules

### Fixes and cleanup
- [ ] Resumes stay on "Reading resume..." forever if the worker stops partway; show them as failed so they can be read again. Do this before deploying
- [ ] Backend crashes show as "Cannot reach the server", because the error is sent without CORS headers
- [ ] Skills are only found if they are on the built-in list; read everything under the Skills heading
- [ ] Set up a separate test database, then add integration tests. `backend/.env` points at the real one
- [ ] `backend/Dockerfile` gets Python from a third-party mirror (`dockerhub.timeweb.cloud`); use the official image unless this was deliberate
- [ ] README is out of date: it lists Next.js 15 and Lucide Icons, and shows practice as a placeholder
- [ ] README says home addresses are removed before AI analysis, but the code does not do that; fix this before connecting a real model
- [ ] Remove the unused `backend/alembic` folder
- [ ] Add a `.env.example`
- [ ] Add frontend tests

## History
Newest first. Add one line per finished task.

- 2027-01-01: Added project docs for each area, and updated `CLAUDE.md` to point to them
- 2027-01-01: Education is read as one entry per school, with grade and date
- 2027-01-01: Skill categories are a fixed list, with "Others" to type your own
- 2027-01-01: Jobs are read as one entry each, with company, role and date
- 2027-01-01: Projects are read as one entry each and stop at the next section
- 2027-01-01: Added `CLAUDE.md` and this log
- 2026-12-25: Redesigned the frontend screens
- 2026-12-24: Kept keys and local files out of the Docker image
- 2026-12-24: Added practice setup: topics, custom concepts and preferences
- 2026-12-24: Removed an accidental inner copy of the project
- 2026-11-25: Updated the README, navigation, profile and resume review screens
- 2026-11-25: Built the resume pipeline, backend API and first frontend
