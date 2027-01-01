# Resume reading

## What it does
Turns a resume file into skills, projects, jobs and education. It uses rules, not an AI model. Scanned resumes have no text, so they are not read.

## Key files
- `backend/app/services/extraction.py`: file to text
- `backend/app/services/layout.py`: reading order, using position on the page
- `backend/app/services/analysis.py`: redacts, calls the reader, checks the result
- `backend/app/ai/heuristic.py`: section headings, skills, projects, jobs
- `backend/app/ai/education.py`: education
- `backend/app/ai/text_parts.py`: dates, bullets and places, shared by both readers
- `backend/app/ai/base.py`: `LLMClient`, which a real AI model must follow

## How it works
1. `layout.py` produces lines in reading order: columns one at a time, pieces on the same row joined with ` | `, wrapped bullets joined into one line.
2. `_split_sections` finds headings. A line is a heading when every word is in `HEADING_WORDS` and one names a section.
3. Each section is grouped into entries, then each entry is split into fields.
4. `analyze` validates the result and removes duplicate skills.

## Where to fix what

| Problem | Look at |
|---|---|
| Text in the wrong order, columns mixed | `layout.py` |
| A section runs into the next one | `SECTION_WORDS`, `HEADING_WORDS` |
| Skill not found | `SKILL_CATALOG`, `ALIASES` |
| Two projects merged, or one split | `_projects`, `_starts_a_name`, `_is_wrapped` |
| Company and role swapped | `_job_entry`, `ROLE_WORDS`, `COMPANY_WORDS` |
| A city kept as part of a name | `PLACE_WORDS` in `text_parts.py` |
| Wrong school, degree, grade or date | `education.py` |

## Rules and gotchas
- Indentation matters. Wrapped bullets are indented and project names are not; plain text loses that, so it is handled in `layout.py`.
- Two entries side by side look a lot like names with dates lined up on the right. `reads_as_two_entries` tells them apart. Test both when changing it.
- Education can come degree first, school first, in a table or side by side.
- A missing school name becomes "Add the institution name", because an empty one would be dropped.
- Jobs without a company show the role in the company box for the same reason.
- Only skills in `SKILL_CATALOG` are found. Leaflet.js and Uvicorn are not in it, for example.
- A date on a project's name line goes into its description. Projects have no date field.
- Resumes will always turn up that the rules misread. The review step is what catches that, so never skip it.
- To connect a real model, add a class that follows `LLMClient` and return it from `get_llm_client()`. Keep `redact()` and the validation in `analysis.py`.

## Tests
- `backend/tests/test_resume_pipeline.py`: projects, jobs, skills, PDF and Word layouts
- `backend/tests/test_education.py`: education layouts

Add the layout that failed as a test before changing a rule.

## Last updated
2027-01-01, after reworking projects, jobs, skill categories and education.
