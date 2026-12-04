# Hosting — decided 2026-12-04

**The pipeline runs in Claude Code. Nothing is hosted yet. This is deliberate.**

## Why not on the domain

One brief through the full pipeline, measured on the 2026-12-04 smoke test:

| | |
| --- | --- |
| Wall clock | ~40 minutes |
| Tokens | ~1.04M across 7 subagents |
| Completed? | No — died at the adversary, correctly |

Hostinger shared hosting (CloudLinux, account `u763902867`) caps execution well under that.
A 40-minute job cannot run in a PHP request. Hosting the agent there is not a configuration
problem, it is the wrong shape of machine.

## Reserved

`skewpeople.com` — alongside the existing `pitch.` and `proposals.` subdomains. Nothing
created yet; no DNS touched.

## When output quality is proven, the build is

1. **Intake** — static form on `brief.skewpeople.com`, validates against
   `context/brief.schema.json`, blocks on `business_problem`, `distinctive_assets` and
   `competitor_features`. Deployable to existing shared hosting. No API cost.
2. **Queue + worker** — a VPS or a cloud function with a long timeout, holding the Anthropic
   API key and running the pipeline as a background job. **Not shared hosting.**
3. **Results** — output written back, viewable per brief, auth-gated.
4. **Auth before anything is public.** At ~1M tokens a run, an open endpoint is an open
   invoice.

Step 1 is worth building before steps 2 and 3 even if the pipeline stays in Claude Code
indefinitely — it fixes the most common real-world failure, which is a brief arriving as a
paragraph in an email with no business problem in it.

## Existing sites on the account, for reference

`peopleof.ai` and subdomains (studios, award — Node.js, proposals, skewstudios) ·
`skewpeople.com` (+ pitch, proposals) · `skewmold.com` · `immrsvstudios.com` ·
`egyptianwbf.org` (+ iwbf) · `bb-firm.com` · `immrsvdev.com`
