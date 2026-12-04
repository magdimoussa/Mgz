---
name: make-ad
description: Run a client brief through the full ad development pipeline - parse, insight, generate, critique, adversary, develop. Use when the user says "make an ad for X", "run this brief", "I need a campaign for X", or invokes /make-ad.
---

# make-ad

Six passes. Do not merge them. Do not skip the critic because the candidates look good —
they always look good to the thing that made them.

---

## Pass 0 — Set up

```bash
mkdir -p output/<client>-$(date +%Y-%m-%d)
python3 scripts/calendar.py <air-date> <MARKET>   # eg: 2027-02-15 EG
```

Note the seasonal context and the lead-time verdict. If the verdict is `TIGHT` or
`NOT FEASIBLE`, **tell the user before generating anything.** A Ramadan brief arriving nine
weeks out is a different, smaller brief and they need to hear that from you first.

## Pass 1 — PARSE (main thread, inline)

Read `context/brief.schema.json`. Turn whatever the client sent into `01-brief.json`.

**Two blocking fields:** `business.business_problem` and `insight.tension`.

- If `business_problem` is missing or is really an objective ("raise awareness"), **stop and
  ask.** What is going wrong commercially, and what happens if it isn't fixed?
- If `insight.tension` is missing, that is fine — pass 2 generates it. If the client supplied
  one, keep it as a candidate and still run pass 2.
- `channels` must be decided now, not after. An idea generated channel-agnostically and cut
  down loses what made it good.
- Missing non-blocking fields: fill what you can, list the rest as open questions in your
  reply. Do not invent a `distinctive_assets` list — ask.

Load `context/market-rules.json` for the market and note hard constraints now.

## Pass 2 — INSIGHT (subagent)

Spawn `insight-engine` with the brief path and output folder. It returns 3–5 sourced tensions
in `02-insights.md`.

Pick one. Show the user the chosen tension and the runners-up in two lines. If they have a
view, take it — this is the one decision most worth their thirty seconds.

## Pass 3 — GENERATE (three subagents in parallel)

**Split the twelve templates across three `idea-generator` agents, run in parallel.** One
agent running all twelve homogenises — the later candidates regress toward the earlier ones.
Three cold starts produce genuinely different work.

- **Agent A** → prefix `A`: pictorial analogy, extreme consequence, extreme situation, absurd alternative
- **Agent B** → prefix `B`: competition, interactive experiment, inversion, dimensionality alteration
- **Agent C** → prefix `C`: subtraction, task unification, multiplication, attribute dependency

**Tell each agent its letter.** Candidates are `A1…A4`, `B1…B4`, `C1…C4`. Three agents writing
into one file with unprefixed numbers produce three `C1`s and an untraceable scorecard.

**Have each agent write its own file** (`03-candidates-A.md` etc.) and concatenate them
yourself. Parallel appends to a single file interleave and corrupt.

Give each: brief path, selected tension, assigned templates, output path, and the channel
constraints. Give none of them the cliché ban list.

Concatenate the three into `03-candidates.md`. Expect 12–20.

## Pass 4 — CRITIQUE (subagent, separate invocation)

Spawn `critic` with the brief and `03-candidates.md`. It does **not** receive the generators'
reasoning or your summary of it.

It returns `04-scorecard.md`.

- **Fewer than two survivors → go back to pass 3** with its guidance on which templates to
  revisit and which dial to push. This is normal. Tell the user it happened and why; do not
  hide a second round.

  **Before regenerating, re-validate the selected tension.** If the critic ruled out a
  territory, check whether the tension depends on it. If it does, you must either re-point the
  tension at a different vehicle or go back to pass 2 and pick another — carry that decision
  into the round-two prompt explicitly.

  In the smoke test the critic banned the gameya while the selected tension ran straight
  through it. Nothing in the pipeline propagated that backwards; it was only caught because a
  generator noticed on its own and re-pointed the insight unprompted. Do not rely on that.
- Two or more survivors → write `05-idea.md` for the top-ranked one: the idea in one page,
  with template, archetype, dial, the line, and why this brand.

## Pass 5 — ADVERSARY (subagent)

Spawn `adversary` against `05-idea.md`.

- `SURVIVES` → continue.
- `KILLED` → back to pass 3. Do not argue with it, and do not develop a killed idea because
  the deadline is close. Tell the user.

## Pass 6 — DEVELOP (subagent)

Spawn `script-developer`. It produces `06-script.md`, `07-shotlist.md`, `08-boards.md` and a
production note.

## Pass 7 — Close out

Update `brand-memory/<client>.md`: the tension used, the idea chosen, what was rejected and
why. **The rejection log is the valuable part** — it stops the agent re-pitching killed work
and it is the only thing here that compounds across jobs.

Report to the user: the idea in two sentences, the files, and the open items the
script-developer flagged. Do not recap the pipeline.

---

## Failure modes to watch for

| Symptom | Cause | Fix |
| --- | --- | --- |
| Every candidate is an emotional film | Generators ignored their assigned templates | Re-spawn, name the template in the prompt |
| Critic passes everything | It saw the generator's reasoning | Re-spawn clean; pass only brief + candidates |
| Ideas work for any competitor | `distinctive_assets` was empty in the brief | Go back to the client; this is unfixable downstream |
| Everything feels like a Ramadan ad | Seasonal context over-weighted in generation | Seasonal context belongs to the critic, not the generator |
| Output is bland but scores well | Rubric rewards safety | Run the `levers.md` pass: "which lever makes this braver?" |
