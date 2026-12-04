# Start here

## Setup — 3 minutes

```bash
cd ad-director
pip install -r requirements.txt
python3 scripts/doctor.py          # must print "Ready"
```

Then open this folder in Claude Code. `CLAUDE.md` loads on its own.

## Before your first real brief — 20 minutes, do not skip

**Fill one brand-memory file.** Copy `brand-memory/_template.md` to
`brand-memory/<client>.md` and complete it for a client you know well.

Two sections decide whether the output is worth anything:

- **Distinctive assets.** What is recognisably theirs beyond a logo and a colour — a character,
  a sound, a phrase, a format, a recurring device. If this is thin, every idea will fail the
  brand-swap test and the agent will keep telling you so. That is the agent working, not
  failing.
- **Competitor features, with sources.** What rivals publish — their fees, minimums,
  onboarding, guarantees. The smoke test killed its only surviving idea because the brief
  claimed four support points as proprietary and a competitor's published Key Fact Statement
  offered all four. The agent now blocks on this field. Fill it with links.

## Run it

```
/make-ad briefs/your-brief.md
```

Or paste a brief and say "run this brief."

Expect **30–45 minutes** and seven subagents. Watch the task list, not the chat.

## What good looks like

Not three polished films. A real run ends in one of three places, and all three are correct:

1. **An idea plus script, shot list and boards** — it got through parse, insight, generation,
   critic and adversary.
2. **"Nothing cleared the bar, here is round two"** — the critic rejected everything. Normal.
   In the smoke test the critic rejected 28 of 29 and the adversary killed the survivor.
3. **"Your brief is the problem"** — missing business problem, thin distinctive assets,
   support points that are category parity. The agent stops rather than papering over it.

If it never returns option 2 or 3, something is wrong with the critic. That is the first
thing to check.

## The test that actually matters

The smoke test proved the machine runs. It did not prove the ideas are good. Only this does:

1. Pick **three briefs Skew has already answered** and knows the outcome of.
2. Run each through the agent.
3. Put the agent's surviving ideas beside what the studio actually made, **unlabelled**, and
   have two or three of your creatives rank them.
4. Write down which lever was binding when the agent lost: the worked examples, the critic's
   nerve, or the Arabic judgement.

That tells you what to fix. Nothing else does.

## Where it is weakest, today

| Weakness | Consequence | Fix |
| --- | --- | --- |
| `template-examples.md` has 92 entries and almost no MENA work | Generators pattern-match on Western structures | A creative adds regional examples. Highest-leverage task in the project. |
| No failure examples anywhere | The critic only knows what succeeded | Add structurally identical ads that flopped |
| Pass 6 (script/boards) never ran end-to-end | Untested stage | Will exercise on the first brief that survives |
| `brand-memory` has no history yet | No rejection log to check against | Accumulates from run one |

## Files

| Path | What |
| --- | --- |
| `CLAUDE.md` | Rules governing every pass. Read this one. |
| `.claude/skills/make-ad/SKILL.md` | The pipeline |
| `.claude/agents/` | Five subagents |
| `context/` | The ten assets. This is the product. |
| `brand-memory/` | Per client. The rejection log compounds. |
| `output/smoketest-2026-12-04/00-findings.md` | What the first full run found |
| `scripts/doctor.py` | Readiness check |
| `scripts/calendar.py` | Hijri-aware seasonal and lead-time check |
