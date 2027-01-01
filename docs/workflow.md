# Working with Claude on Prep Suzy

For you, not for Claude. Copy a prompt, fill in the brackets and send it.

## Checklist for each feature
- [ ] Start a fresh session
- [ ] Point Claude to `CLAUDE.md` and only the docs that matter
- [ ] Describe the feature and what is out of scope
- [ ] Ask for clarifying questions first
- [ ] Review the plan: edit it, ask Claude to review it, or approve it
- [ ] Claude builds it, then writes and runs tests
- [ ] Try it yourself in the browser
- [ ] Paste any error with what you did, and ask for the root cause
- [ ] Update the docs, skim the diff, commit

## Starting a feature
```
Read CLAUDE.md, then docs/features/index.md, docs/features/practice-setup.md
and docs/backend/database.md.

I want to add [feature]. [Who it is for, what they see, what happens.]

Out of scope: [what not to touch].

Before you write a plan, ask me any clarifying questions you have. Don't
assume answers to anything that would change the design.
```

## Reviewing a plan
Look for these before you say yes:
1. Only the files it should touch. Twenty files for a small feature is a red flag.
2. It follows `CLAUDE.md` and does not invent its own pattern.
3. Tests are in the plan.
4. Doc updates are in the plan.
5. Nothing you don't understand. Ask first.

A useful question: "What could break? What did you miss? Does anything conflict with the docs?"

## Reporting a bug
```
[What goes wrong, in one sentence.]

Here is the error:
[Paste it exactly. Remove passwords and keys first.]

What I did:
1. [Step]
2. [Step]

Don't just patch the line that failed. Investigate, find the root cause and
explain it to me, then fix it. Add a test that reproduces this bug first.
```
Backend errors: `docker compose logs backend --tail 40`.
Resume reading errors: `docker compose logs worker --tail 40`.

If the first fix does not work, paste the new error and say what changed.

## Closing a session
```
Before we wrap up:
1. Did anything we changed affect what the docs describe? Update them.
2. Is there anything new that deserves its own doc? Create it and add it
   to the relevant index.md.
3. Show me a summary of which docs you touched.
```
