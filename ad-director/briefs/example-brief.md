# Example brief — raw client input

*This is deliberately messy: it is what actually arrives. Pass 1 turns it into brief.json
and identifies what is missing.*

---

From: Marketing Director
Subject: Ramadan campaign

Hi — we need a Ramadan campaign for our savings product. Target is young Egyptians,
25-40, urban, smartphone-first. We want to raise awareness and show that we're a modern,
trustworthy brand that understands families.

Budget is mid-range. We need a 30-second film for TV and social, plus cutdowns. Should feel
warm and premium. Our brand colour is green and we have a logo animation.

Can you come back with three ideas by next week?

---

## What pass 1 should flag

- `business_problem` **missing** — "raise awareness" is an objective, not a problem.
  BLOCKING. Ask: what is going wrong commercially? Low deposit volume? Losing young
  customers to a competitor? Awareness fine but conversion poor?
- `distinctive_assets` thin — "green and a logo animation" is not enough to pass the
  brand-swap test. Ask what else is ownable.
- "Warm and premium" is two tones and neither is a proposition.
- "Three ideas" — the pipeline generates 12+ and presents the survivors. Reset that
  expectation; it is the whole value.
- Air date not given. Run `scripts/calendar.py` against Ramadan for the relevant year and
  check the lead time before agreeing to anything.
- Ramadan + savings + family + warm = the exact centre of the cliché ban list. Flag to the
  critic that this brief's gravitational pull is toward the overhead-table shot.
