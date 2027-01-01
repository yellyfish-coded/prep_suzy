# Resume upload and review

## What it does
A student uploads a PDF or DOCX, checks what was read from it, corrects it and confirms it. Only confirmed resumes can be used for practice.

## Key files
- `frontend/app/resume/page.tsx`: upload and list
- `frontend/app/resume/[id]/page.tsx`: review screen and `SKILL_CATEGORIES`
- `frontend/components/FieldList.tsx`: the editable cards, including dropdowns with "Others"
- `backend/app/api/v1/resumes.py`: endpoints
- `backend/app/services/resume_service.py`: upload, queue, delete
- `backend/app/schemas/resume.py`: field names and length limits

## How it works
1. The file is checked, stored, then queued. See `docs/architecture/background-jobs.md`.
2. Status moves from `uploaded` to `processing` to `needs_review`, or `failed`.
3. The review screen has four tabs: Skills, Projects, Experience, Education.
4. Saving replaces all the details and sets `needs_review` again.
5. Confirming sets `completed`.

## Rules and gotchas
- Editing a confirmed resume means it must be confirmed again.
- "Read file again" replaces the student's edits. It is refused while the resume is `uploaded` or `processing`.
- Details can only be read or saved in `needs_review` or `completed`.
- Skill category is a fixed list plus "Others". A typed category is stored as plain text, so any value not in the list counts as "Others".
- The category names are in two places that must match: `SKILL_CATEGORIES` in `[id]/page.tsx` and `SKILL_CATALOG` in `backend/app/ai/heuristic.py`. "Soft skills" is only in the first, because the reader never assigns it.
- Old names such as `language` are converted in `SkillItem`. Keep that until no saved resume uses them.
- Limits: 60 skills, 15 projects, 15 jobs, 10 education entries.
- A new field on a card needs a column, schema, type in `lib/api.ts` and an entry in `fields`.

## Tests
- `backend/tests/test_resume_pipeline.py`: file checks and category names
- No tests for the endpoints or the screens

## Last updated
2027-01-01, after adding skill categories, job dates, and education grade and dates.
