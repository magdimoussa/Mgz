# Ad Director

An agent that takes a client brief and returns original, producible, effective advertising:
idea, script, storyboard direction, shot plan.

## Setup

**→ Read `START-HERE.md` first.**

```bash
pip install -r requirements.txt
python3 scripts/doctor.py
```

Open this folder in Claude Code. `CLAUDE.md` loads automatically.

## Use

```
/make-ad briefs/example-brief.md
```

or just: *"make an ad for X"*, *"run this brief"*.

## How it works

Six passes, in separate subagent invocations:

```
PARSE → INSIGHT → GENERATE (×3 parallel) → CRITIQUE → ADVERSARY → DEVELOP
```

The architectural point: **generation and criticism never happen in the same call.** A model
that scores its own fresh output rates it highly. The critic has the authority to reject
everything and send it back, and does.

## Layout

```
CLAUDE.md                  Rules that govern every pass
.claude/
  skills/make-ad/          The pipeline
  commands/make-ad.md      /make-ad
  agents/                  Five subagents
context/                   The product. Ten assets the agents load.
brand-memory/              Per client. The rejection log compounds.
briefs/                    Input
output/<client>-<date>/    Eight numbered files per run
scripts/calendar.py        Hijri-aware seasonal and lead-time check
```

## Three things determine whether this is good

Not the model. The model is the commodity.

1. **Worked examples in `context/creativity-templates.md`.** Twelve templates described
   abstractly produce abstract ideas. Twelve templates with ten real analysed ads each
   produce specific ones. ~120 ads, structurally described. A week of a good creative's
   time, and it is the whole ballgame.
2. **The critic's willingness to reject.** Every instinct will push toward an agent that
   always returns something impressive. Build the opposite.
3. **The Arabic creative judgement in `context/`.** Everything else here is available to any
   competitor. Why a line lands in Egyptian and dies in Saudi, which clichés the region is
   exhausted by, what Ramadan clutter actually demands — that exists in a few hundred heads
   and in no file anywhere. Writing it down is the moat.

## Status

Runnable, and run. A full end-to-end smoke test on 2026-12-04 exercised passes 0–5 plus the
loop-back: 39 candidates, 7 defects found, 5 fixed on the spot and 2 since. The critic
rejected 28 of 29 and the adversary killed the survivor using a competitor's published Key
Fact Statement. Pass 6 is the one stage still untested — nothing survived to develop, which
was the correct outcome.

Full log: `output/smoketest-2026-12-04/00-findings.md`.

Not yet proven: whether the ideas are any good. See the test protocol in `START-HERE.md`.

## Web app

**Run it locally (Mac / Linux):**

```bash
./run-local.sh
```

First run creates `.venv` and installs everything, then opens http://localhost:8000. Live runs
use `ANTHROPIC_API_KEY` if it is set, otherwise your Claude Code login. It listens on
localhost only.

A brief-intake screen and live run viewer in `app/`. It runs the same `/make-ad` pipeline
through the Claude Agent SDK — same `CLAUDE.md`, skill and subagents — unattended.

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # live runs; demo mode works without it
export APP_PASSWORD=...             # HTTP Basic auth (user: skew). Required anywhere public.
uvicorn app.server:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000. **Check brief** runs the blocking-field rules and the Hijri
calendar for free. **Demo run** replays the smoke test at no cost. **Run pipeline** spends
real tokens, capped by the spend cap (default $40, `AD_DIRECTOR_BUDGET_USD`).

Unattended rules (no one to answer questions) are in `app/runner.py` → `HEADLESS_RULES`:
blocking problems end the run with `00-blocked.md` — questions for the client — and
everything else the skill would "tell the user" goes in `00-notes.md`. Every run ends
with `99-summary.json`, which drives the result card.

Runs live in `runs/<id>/` (meta + event log) and `output/<id>/`. Both are gitignored.
Needs a long-running host (VPS / container), not shared hosting — see `DEPLOY.md`.
