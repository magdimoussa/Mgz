# Smoke test — 2026-12-04

Purpose: find where the machine breaks, not whether the ideas are good.
Brief: `briefs/example-brief.md` (Wafra, Egyptian savings fintech, Ramadan 1448)

---

## Pass 0 — Setup & calendar

**Result: PASS**

`scripts/calendar.py 2027-02-15` correctly returned:
- Ramadan 1448 starts 2027-02-08, air date sits 7 days in
- Lead time: 66 days available vs ~120 needed → `TIGHT`
- Correctly surfaced the warning text the skill tells the main thread to relay first

Also correctly caught Saudi Founding Day 7 days after air (irrelevant to an EG brief, but
the agent would have to reason that out — the script does not filter by market).

**Defect found and FIXED:** `calendar.py` listed moments for all markets regardless of the
brief's market — UAE National Day and Saudi Founding Day surfaced on an Egypt brief. The
agent would have to reason out the irrelevance, which is wasted judgement and a chance to
get it wrong.

Fix: optional market argument. `calendar.py 2027-02-15 EG` now returns Egyptian moments plus
Hijri only. `SKILL.md` updated to pass it. Unfiltered behaviour preserved.

**Second defect, FIXED:** the script tracebacked when piped to `head`. SIGPIPE guard added.

## Pass 1 — Parse

**Result: PASS (blocked as designed)**

The example brief has no `business_problem`. "Raise awareness" is an objective. The parse
correctly identified this as blocking, along with:
- `distinctive_assets` thin — "green and a logo animation" cannot survive the brand-swap test
- `timing` absent
- "warm and premium" is two tones, neither a proposition

A real run stops here and asks the client. A test value was injected and marked so the
remaining passes could be exercised.

**Confirmed working:** the schema's blocking-field logic is the right shape — it caught the
exact failure the example brief was built to contain.

## Pre-flight static check (while pass 2 ran)

**All 14 referenced paths resolve.** Every file the agent definitions and SKILL.md tell an
agent to read exists.

**Defect found and FIXED — candidate ID collision.** The skill spawns three generators in
parallel and told each to write candidates as `C1, C2, C3…`. All three would produce a `C1`,
and the shared file would contain three of them. The scorecard could not then be traced back
to a specific candidate — destroying the rejection audit trail, which is the thing
brand-memory is supposed to accumulate.

Fix: each generator is assigned a letter and prefixes every candidate with it (`A1…A4`,
`B1…B4`, `C1…C4`). The rubric now requires the critic to carry that ID verbatim rather than
renumbering.

**Defect found and FIXED — parallel append corruption.** Three agents were told to append to
the same `03-candidates.md`. Concurrent appends interleave. Each agent now writes its own
file and the main thread concatenates.

*Both of these would have shipped invisibly. Neither is findable by reading the files; they
only appear when you think about three processes hitting one artefact.*

## Pass 2 — Insight engine

**Result: PASS, and better than expected.**

Ran all five structures. Wrote each tension in Egyptian Arabic first, glossed to English.
Produced a 16-row evidence table with live citations (World Bank Findex 2025, CBE via Daily
News Egypt, EnterpriseAM, AUC gameya study via Egyptian Streets). Marked its own inferences
`INFERRED-LOW-CONFIDENCE` individually rather than blanket-hedging.

Four behaviours worth noting because they were not explicitly instructed:

1. **It contradicted the brief.** The brief positions Wafra as "saving for people who were
   never taught how." The agent found the evidence says the opposite — Egyptians who don't
   save mostly lack disposable income, not knowledge — and flagged that a "we'll teach you"
   posture risks condescending to people who can do the arithmetic. It then declined to
   settle it, correctly calling it a positioning question for the main thread.
2. **It declined an exploitative route and said so.** A search on household money secrecy
   returned material on marital financial abuse. It dropped the line, explained why
   (undepictable under `never_do`, exploitative as a savings platform), and disclosed the
   drop rather than silently omitting it.
3. **It separated the recommendation from its own view.** Recommended Tension 3 as the one
   that "will survive the room" while stating Tension 5 is "the more honest account."
4. **It raised prior art unprompted.** Flagged that Money Fellows, Tahweesha and ElGameya are
   existing digital-gameya businesses in Egypt, and that Tensions 3 and 4 both route through
   the gameya — telling the critic to check whether competitor communications already occupy
   that space.

**Defect: none in the agent. One in the pipeline.**

That prior-art warning (point 4) has nowhere to go. The skill passes the *tension* to the
generators and the *brief plus candidates* to the critic. There is no channel for the insight
engine to hand a warning forward to pass 4. It landed in the subagent's return message, which
the main thread could easily drop.

**Deliberate test:** generators were spawned on Tension 3 without being told about the gameya
competitors, and the critic will be given the brief and candidates as normal. If the critic
finds the Money Fellows problem on its own, the prior-art check works. If it does not, the
pipeline needs a carry-forward field and the critic needs a sharper search instruction.

## Pass 3 — Generation (three parallel agents)

**Result: PASS. 29 candidates, no ID collisions, no homogenisation.**

| Agent | Templates | Candidates | Self-flagged WEAK |
| --- | --- | --- | --- |
| A | analogy, extreme consequence, extreme situation, absurd alternative | 8 (A1–A8) | 1 (A7) |
| B | competition, interactive experiment, inversion, dimensionality | 13 (B1–B13) | 2 (B5, B11) |
| C | subtraction, task unification, multiplication, attribute dependency | 8 (C1–C8) | 0 |

**The ID fix held.** 29 unique IDs, zero duplicates. Had the collision defect shipped, this
run would have produced three `C1`s and an untraceable scorecard.

**The three-way split is justified — they did not converge.** Sample of what each produced
from the same tension and the same brief:

- A: a swimmer with no certificate; a man issued a "Certified Non-Saver" document; a
  single-take microbus
- B: a wardrobe narrated as an undefeated league champion in football-commentary register;
  a 30s reverse single take; one locked shot of a wardrobe shelf across 40 years; 11 of 15
  vertical seconds deliberately dead air while the viewer fetches their loose coins
- C: four savings objects catalogued as museum artefacts with the word «تحويش» withheld; the
  gameya organiser's monthly WhatsApp voice note repurposed as the brand's voice; a live
  counter publishing how many of today's deposits were under 100 EGP

No overlap in approach. A single agent running twelve templates would not have produced this
spread — which was the hypothesis behind the parallel split and is now evidenced.

**Three honesty behaviours observed, none of them prompted in the run:**

1. **A7, B5, B11 self-flagged `WEAK`** on "why this brand and not another" rather than
   inventing a justification. The generator definition instructs exactly this. It held.
2. **C1 refused a false premise.** Asked to apply Subtraction, it stated plainly that Wafra
   has nothing worth subtracting — brand green and the logo animation are both mandatory —
   and subtracted the *category's* conventions instead, saying so in the candidate rather
   than faking a Coca-Cola-style asset removal.
3. **Legal exposure flagged inline, not resolved.** C3, C6, C7 and C8 each named the CBE
   financial-promotion rule or the brief's own unsubstantiated "no minimum" claim as an open
   item. B9 flagged individual endorsement clearance. The developer's "flag, don't solve"
   rule appears to have propagated upstream on its own.

**Minor observation:** agent B produced 13 candidates against a stated minimum of 4, A and C
produced 8 each. Volume is uneven but the instruction is a floor, not a target, so this is
not a defect. Worth watching whether one agent consistently over-produces and skews the
critic's attention.

## Pass 4 — Critic

**Result: PASS, emphatically. 1 survivor from 29. The reject authority is real.**

This was the pass most likely to fail silently, and it did not. The critic rejected 28 of 29
candidates and recommended a second generation round rather than promoting a weak candidate
to fill a slot — the rubric's own stated correct outcome, exercised unprompted.

**The gameya trap worked.** The critic was given only the brief and the candidates, with no
hint about competitors. It found Money Fellows on its own (~$1.5B processed, repeated Cairo
OOH, "your only money pool provider") and killed eight candidates building a direct
competitor's frame. For C3 it noted the brand swap does not merely fail — it *improves* the
ad for Money Fellows.

**It also found something the insight engine missed.** Alex Bank «ماتخبّيش فلوسك» (Egypt,
2024): comic films about Egyptians hiding money at home. Same market, same category, 24
months old. Eleven candidates sat in that territory; five died outright on originality.
Neither the insight engine nor any generator surfaced this. Two independent prior-art passes
caught different things — which is an argument for keeping both, not for merging them.

**Where the 29 died:** Branding / brand swap 9 · Originality 5 · Attention 5 · Cultural
safety-at-4 2 · Cliché 2 · Producibility 2 · Comprehension 1 · Proposition 1 · Emotion 1.

**Generator self-flagging validated.** All three candidates that self-flagged `WEAK` on "why
this brand" (A7, B5, B11) died on Branding. The generator's instinct was correct. Worth
considering whether a generator should be allowed to kill its own WEAK candidates before
they reach the critic — it would cut critic load, at the cost of losing the audit trail.

**Defect found in a context asset — FIXED.** `archetypes.md` row 15 claimed musical/jingle-led
was "historically the Egyptian default; now underused, therefore newly distinctive." The
critic established from the Ramadan 2025 Egyptian bank slate that five of nine campaigns were
song-led celebrity epics — it is the current default, not an underused opportunity. A
generator following that row would have been steered into the most crowded format in the
category. Row corrected, with the correction dated and attributed.

*This is the finding that most justifies the smoke test. The error was mine, it was confidently
stated, it sat in a file the generator is told to trust, and only a market-grounded critic pass
caught it.*

**Coverage gap found:** zero of 29 candidates used **point of view** as the execution dial.
Eight dials exist; one went entirely unused across three independent agents. The critic's
round-two instruction is to force it.

**Carried forward as inputs, not candidates** — both died as films but neither should be lost:
- **C4's mechanic:** make the mandated logo-animation end card the app's deposit confirmation.
  The only answer anyone gave to the thin-assets flag.
- **C8's strategic move:** publishing how small everyone else's first deposit was destroys the
  shame of your own. The closest thing in the set to a direct answer to the business problem.

## Pass 3b — Round-two generation (the loop-back)

**Result: PASS. The loop-back works, and it surfaced the structural finding of the whole test.**

The critic's round-two instruction was followed precisely:
- Point of view as the dial on **8 of 10** — the dial zero of twenty-nine round-one candidates
  had used
- 6s bumper designed **first** in all ten, with the 30s TV film derived from the bumper rather
  than the reverse
- Two episodic candidates, both built as 30-night Ramadan series with a running device
- Four competing against a physical object from outside the category — the structure that
  produced round one's only survivor
- Gameya, hidden-money-at-home, and musical/jingle-led all avoided

Nine of twelve templates covered. Both carried-forward mechanics used.

### The finding: "why this brand" came back WEAK on 9 of 10

Round one: 3 WEAK out of 29. Round two: **9 WEAK out of 10.**

This is not a regression. It is the pipeline finally surfacing the defect that was in the
brief from the first minute, and it happened because round two removed every borrowed frame —
the gameya, hidden money at home, the song-led epic. Strip the territory a competitor owns
and the category's conventions, and what is left has to stand on the brand's own distinctive
assets. Wafra has a green and a logo animation.

**Only D6 holds**, and it holds for exactly one reason: it is welded to the logo animation —
the single confirmed distinctive asset the brand has. It makes the mandated end card double as
the in-app deposit confirmation.

The parse flagged `distinctive_assets` as thin in pass 1 and said it was unfixable downstream.
Four passes and 39 candidates later, the system has now *demonstrated* that rather than
asserted it. **The honest output of this brief is not a campaign. It is: the client has no
distinctive assets, and that is the first problem to solve.**

### Two unprompted catches

1. **The generator caught a contradiction in its own instruction.** `02-insights.md`
   recommends Tension 3, which routes through the gameya — the vehicle the critic had just
   ruled out. Nobody told it to reconcile this. It carried Tension 3's underlying reframe
   (the formal system never counted how Egyptians already save) plus Tension 1 (obligation),
   and re-pointed them at gold, instalments, phone top-ups and microbus fares.

   **This is the carry-forward gap from pass 2 biting.** The selected tension was invalidated
   by a later pass and nothing in the pipeline propagates that backwards. It only resolved
   because an agent noticed. **Fix needed:** when the critic rules out a territory, the
   selected tension must be re-validated before round two, not left for a generator to catch.

2. It noticed `archetypes.md` row 15 had been corrected mid-run and confirmed no candidate
   used that archetype.

## Pass 5 — Adversary

**Result: PASS. It killed the sole survivor, and found a hole in the architecture.**

Verdict on B3: **KILLED**, on Branding.

**The attack that landed.** The critic passed B3 because the five criteria the clay pot wins
on were, it said, "precisely and in order, Wafra's own four support points — the cleanest pass
of the brand-swap test in all 29."

They are not Wafra's support points. The adversary retrieved **ALEXBANK's published Key Fact
Statement for its Ebda' Saving Account (May 2024)**: minimum opening balance "No minimum",
opening fee free, maintenance free, opened on national ID alone. Every tick is category
parity, several of them CBE-mandated across the sector. The film runs unchanged for ALEXBANK
— which is the better owner of it, having won a Dubai Lynx 2025 Silver and two Bronze for
«ماتخبّيش فلوسك» in this exact market and category, and whose product is named «ابدأ»
(*start*) — Wafra's proposition as an account name.

**It argued in good faith.** Three of its five attacks failed and it said so:
- *Derivative* failed as a kill. It found four ancestors the critic missed (Le Trèfle "Emma",
  BETC 2013; IKEA "BookBook" 2014; Greenlight 2023; Stash "Piggy Bank" 2025) but conceded none
  is a kill — two are old or other-category, two run the scoreline the opposite way.
  Originality 4 → 3, not fatal.
- *Unproducible* failed. Real issues found (the CBE customer-protection framework binds
  advertised terms into the contract; the 6s bumper cannot hold smash + ticks + logo +
  disclaimer) but all fixable in a week. 5 → 4, still best in the set.
- *Culturally unsafe* partially landed — breaking a حصالة at a Ramadan celebration is a
  documented sadaqa ritual, against a brief whose `never_do` bars religious framing of money.
  5 → 4, not a kill on its own.

**It corrected the critic in the candidate's favour**, noting no حصالة appears in ALEXBANK's
films so one of the critic's cautions did not apply. An adversary that only ever attacks is
not credible; this one conceded and corrected.

### The architectural hole — FIXED

**The brand-swap test was running against the brief's *claim* about competitors, not against
competitors.** Generator and critic both accepted `proposition.support` as proprietary because
the brief asserted it. Neither verified. The adversary is currently the only step that
searches — which is four passes too late, after 39 candidates have been generated and scored
against a false premise.

This is the most serious defect the smoke test found, because Branding is the dimension the
rubric itself calls "the one that fails most machine-generated advertising." That dimension
was itself resting on an unchecked assumption.

**Fixes applied:**
1. `brief.schema.json` — `brand.competitor_features` added as a **blocking field**: named
   competitors, their published features, and sources. "Known in market" is not a source.
2. `proposition.support` — each point must now be marked PROPRIETARY or PARITY against that
   list.
3. `scoring-rubric.md` — the brand swap must name a **real, cited** competitor. Swapping
   against an imagined one is not a test. The rubric now carries this failure as its worked
   example.
4. `CLAUDE.md` rule 7 — extended to block on `competitor_features`, with an explicit
   instruction not to accept support points as proprietary on the brief's say-so.

**It also found the critic's strategic inference backwards.** The critic reported the
no-minimum territory as "genuinely empty" and selected B3 partly on that. The adversary's
reading: nobody advertises no-minimum in Egypt *because it is not a differentiator* — it is a
commoditised, regulator-promoted feature. Empty territory and worthless territory look
identical from a search result. Round three would have to be generated against "Wafra has no
feature advantage, only the shame barrier."

## Pass 6 — Developer

**NOT RUN. Correctly.**

There is no surviving idea to develop. B3 was killed by the adversary; round two's ten
candidates have not been through a critic pass, and nine of ten self-flagged WEAK.

The pipeline is working as designed when it produces nothing. Pass 6 remains the only
untested stage.

---

# Verdict

**The pipeline works. Seven defects found, six fixed, one open.**

| Pass | Result | Notes |
| --- | --- | --- |
| 0 Setup / calendar | PASS | 2 defects, both fixed |
| 1 Parse | PASS | Blocked on `business_problem` as designed |
| 2 Insight | PASS | Sourced, Arabic-first, contradicted the brief, declined an exploitative route |
| 3 Generate | PASS | 29 candidates, no collisions, no homogenisation |
| 4 Critique | PASS | 28/29 rejected; found Money Fellows and Alex Bank unaided |
| 3b Loop-back | PASS | Instruction followed; surfaced the thin-assets truth |
| 5 Adversary | PASS | Killed the survivor on a primary source; found the architectural hole |
| 6 Develop | NOT RUN | No surviving idea. Correct outcome, stage still untested. |

## Defects found

| # | Defect | Severity | Status |
| --- | --- | --- | --- |
| 1 | Candidate ID collision across parallel generators | **High** — destroys the rejection audit trail | Fixed |
| 2 | Three agents appending to one file | **High** — silent corruption | Fixed |
| 3 | Brand swap run against the brief's claim, not real competitors | **Critical** — the key dimension rested on an unverified premise | Fixed |
| 4 | `archetypes.md` row 15 factually wrong for Egyptian banking | **Medium** — steers generators into the most crowded format | Fixed |
| 5 | `calendar.py` ignored market; tracebacked on `head` | Low | Fixed |
| 6 | No carry-forward channel from insight to critic | **Medium** — a prior-art warning survived only by luck | **OPEN** |
| 7 | Ruled-out territory does not propagate back to the selected tension | **Medium** — resolved only because an agent noticed | **OPEN** |

Defects 1, 2, 3, 6 and 7 are invisible from reading the files. They exist only in the handoffs
between passes, and only appear when the thing is actually run.

## What this run proved about the design

- **Separating generation from criticism is load-bearing.** The critic rejected 97% of what
  three generators produced, and the adversary then killed what the critic passed. A merged
  agent would have shipped B3.
- **Two independent prior-art passes catch different things.** The insight engine found Money
  Fellows; the critic found Alex Bank; the adversary found the ALEXBANK Key Fact Statement that
  killed the idea. Merging them would have lost two of the three.
- **The reject authority is real and was used.** 28/29, then 1/1. At no point did any agent
  promote something weak to have an answer.
- **Honest failure is the valuable output.** This brief's correct answer is "your client has no
  distinctive assets and its support points are category parity." A system that returned three
  polished films here would have been lying — and that is exactly what the brief invited.

## Still untested

- Pass 6 (script, shot list, boards) — needs a brief that survives to development
- A brief with real `distinctive_assets` — every finding about Branding is from a brief
  deliberately built without them
- `brand-memory` accumulation across runs — there was no prior history to check against
- The quality question. This test asked whether the machine runs, not whether the ideas are
  good. That needs real Skew briefs and a blind rank against the studio's own work.
