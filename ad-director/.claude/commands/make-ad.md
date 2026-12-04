---
description: Run a brief through the full ad development pipeline
argument-hint: [brief file, or describe the brief]
---

Load `.claude/skills/make-ad/SKILL.md` and run the full pipeline for: $ARGUMENTS

If no brief file is given, interview the user against `context/brief.schema.json` — but ask
only for the blocking fields first (`business_problem`, `channels`, `market`,
`distinctive_assets`) rather than walking the whole schema. Everything else can be inferred
and confirmed.
