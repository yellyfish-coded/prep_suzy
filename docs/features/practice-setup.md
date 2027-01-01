# Practice setup

## What it does
A student chooses what to practise in three steps: source, topics, session. The setup is saved for next time. **No questions are generated yet.**

## Key files
- `frontend/app/practice/page.tsx`: the three steps and the summary
- `frontend/components/TopicPicker.tsx`: topic areas, search and chips
- `frontend/components/ConceptManager.tsx`: add and delete own concepts
- `backend/app/services/preference_service.py`: checks and saves the setup
- `backend/app/services/concept_service.py`: concept limits and duplicates
- `backend/app/db/topic_data.py`: the topic catalogue

## How it works
1. Step 1 picks the source: `resume`, `custom` or `both`. Skills can be left out.
2. Step 2 picks topics and own concepts, up to 20 of each.
3. Step 3 sets question count (1 to 15), difficulty, answer mode and style.
4. `PUT /preferences` saves one row per user.

## Rules and gotchas
- Only a confirmed resume (`completed`) can be chosen.
- `custom` needs at least one topic or concept. `resume` and `both` need a resume.
- There is no category question. `categoryOf` works it out from the topics picked, and mixed picks give `mixed`.
- Each step has its own address (`/practice?step=2`), so the browser's Back button works. Keep that.
- With source `resume`, own concepts are hidden and not saved.
- Topics and concepts that were deleted are dropped when the setup is loaded.
- Concept names are unique per student, ignoring capitals, up to 50.
- Editing a concept works in the API, but there is no screen for it.
- Topics come from `topic_data.py`. After changing it, run `docker compose exec backend python -m app.db.seed_topics`. Never change a `slug`: it is how a topic is matched, and the dashboard links use some of them. Removing a topic from the file does not remove it from the database.

## Tests
- `backend/tests/test_topics_prefs.py`: catalogue, default setup, bad values, concept names

## Last updated
2027-01-01, when the docs were first written.
