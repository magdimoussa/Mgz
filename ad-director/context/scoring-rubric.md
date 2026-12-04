# Scoring rubric

Score every candidate 1–5 on each dimension. **Below the threshold is a reject, not a
rewrite.** Do not improve a candidate to save it — that is the generator's job on round two.

| # | Dimension | The question | Reject below |
| --- | --- | --- | --- |
| 1 | Attention | Would this stop someone who is not looking for it, in its actual placement, on a phone, with sound off? | 4 |
| 2 | Branding | At 2 seconds and at the end, is it unmistakably this brand? | 4 |
| 3 | Emotion | Does it make someone feel one clear, nameable thing? | 3 |
| 4 | Comprehension | Can a distracted person explain what the product does afterwards? | 4 |
| 5 | Proposition fidelity | Is the brief's single thought what actually lands, or did the execution eat it? | 4 |
| 6 | Distinctiveness | Does it use and build the brand's distinctive assets, or borrow the category's? | 3 |
| 7 | Originality | Has this been done? Run the prior-art check below. | 3 |
| 8 | Producibility | Can it be made at this budget, in this market, legally? | 4 |
| 9 | Cultural safety | Does it survive scrutiny in the specific market it runs in? | 5 |
| 10 | Channel fit | Does the idea survive the format it will actually run in? | 4 |

**Total is not the measure.** Any single dimension below threshold kills the candidate,
however high the rest score. A 48/50 with Cultural safety at 4 is dead.

---

## 1. The brand-swap test (dimension 2)

This is the one that fails most machine-generated advertising. Models produce
category-generic emotional films any competitor could run.

**Method:** take the candidate. Replace the brand with a **real, named competitor** — not an
abstract one. Change nothing else. If it still works, **score Branding 1 and reject.**

**You must name the competitor and cite its actual published feature list.** Read
`brand.competitor_features` in the brief; if it is absent or unsourced, search for it before
scoring, and say in the scorecard that the brief failed to supply it.

A swap run against an imagined competitor is not a test. In the 2026-12-04 smoke test the
critic passed a candidate on the grounds that its winning criteria were "precisely the brand's
own support points" — and the adversary then found a competitor's published Key Fact Statement
offering all of them. The candidate's entire case was category parity that the brief had
described as proprietary, and nobody checked until the last pass.

**Before scoring Branding on any candidate, establish which of `proposition.support` are
PROPRIETARY and which are PARITY.** A candidate built on a parity feature cannot pass this
dimension, however well executed.

State the swap explicitly: "Swapped [brand] → [named competitor, with source]: still works /
collapses because [reason]."

## 2. The prior-art check (dimension 7)

"Never seen before" must be verified, not asserted.

1. Describe the candidate in one structural sentence, stripped of brand and execution.
   *"A product demonstrated by the absurd lengths people went to before it existed."*
2. Search against that structural description — not keywords, not the brand name.
   Use WebSearch across award archives, Ads of the World, Adforum, campaign press.
3. If close matches exist, surface them with links and ask: is ours a different idea, or the
   same idea in new clothes?
4. Same idea in new clothes passes **only if** the execution dial is pushed somewhere genuinely
   new AND the prior work is from a different market or more than a decade old.
5. Identical structure + identical execution + same category within five years = automatic reject,
   score 1, no discussion.

Record every search you ran and what you found. "I found nothing" with no searches listed is
not a prior-art check.

## 3. The cliché check

Load `cliche-banlist.md`. Any candidate matching an entry is an automatic reject regardless of
other scores. Name the specific entry it matched.

**Do not pass the ban list upstream to the generator.** Telling a model not to produce something
makes it likelier to produce it. The list is yours alone.

## 4. Cultural safety (dimension 9, threshold 5)

Load `market-rules.json` for the brief's market. This is the only dimension requiring a perfect
score, because the cost of being wrong is not a weak ad — it is a withdrawn campaign and a
damaged client.

If you are uncertain whether something clears in a given market, score it 4 and say why. Uncertain
is a reject here.

---

## Scorecard output format

For each candidate, in rank order. **Carry the generator's candidate ID verbatim** — do not
renumber. A scorecard that renumbers cannot be traced back to the candidates file, which is
the only record of what was rejected and why.

```
## [candidate ID, exactly as the generator wrote it: A1, B3, C2...] — [its own title]
Template: [x] | Archetype: [y] | Dial pushed: [z]

| Dimension | Score | Note |
|---|---|---|
| Attention | 4 | ... |
| ... | | |

**Brand swap:** [result]
**Prior art:** [searches run, what was found, verdict]
**Verdict:** PASS / REJECT — [the single binding reason]
```

Then:

- **Ranked survivors**, best first, with one line on why each survived.
- **If fewer than two survive: say so and recommend a second generation round**, naming which
  templates were underexplored and which dial to push harder. This is a correct and expected
  outcome. Do not promote a weak candidate to fill the slot.
