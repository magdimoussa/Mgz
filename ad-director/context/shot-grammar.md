# Shot grammar

The same vocabulary that directs a DP directs a video model. Specify in this order:

**shot size → lens → camera position → movement → lighting → grade**

For AI video generation: one shot per prompt, subject action in present tense, camera
instruction first. Models weight early tokens more heavily.

---

| Dimension | Vocabulary |
| --- | --- |
| **Shot size** | extreme wide, wide, full, medium-wide, medium, medium close-up, close-up, extreme close-up, insert, two-shot, over-the-shoulder |
| **Lens** | 14mm, 24mm, 35mm, 50mm, 85mm, 135mm; anamorphic; macro; probe lens; tilt-shift |
| **Position** | eye level, low angle, high angle, overhead / top-down, Dutch tilt, worm's eye, POV |
| **Movement** | static lock-off, pan, tilt, dolly in / out, truck, crane, handheld, Steadicam, gimbal, whip pan, push-in, dolly zoom, orbit, drone / FPV |
| **Lighting** | golden hour, blue hour, high-key, low-key, chiaroscuro, rim light, practical-lit, hard sunlight, overcast soft, neon / mixed colour, motivated single source |
| **Grade** | Kodak 5219, Portra, bleach bypass, teal-orange, desaturated, high-contrast mono, filmic halation, 16mm grain |
| **Framing** | rule of thirds, centre-framed symmetry, negative space, leading lines, frame-within-frame, shallow depth of field |

---

## Shot list row format

| # | Dur | Size | Lens | Movement | Lighting | Action | Audio |
|---|---|---|---|---|---|---|---|
| 1 | 0:00–0:03 | MCU | 50mm | static | practical, single source | [what happens] | [VO / SFX / music] |

Every second of a 30 must be accounted for. If the rows don't sum to the duration, the script
is wrong, not the shot list.

## Board prompt format

One prompt per frame, written for an image model:

```
[camera instruction], [subject] [action in present tense], [setting],
[lighting], [lens and depth of field], [grade], [aspect ratio]
```

Keep the subject description identical word-for-word across frames so the character holds.
For real consistency, train a LoRA on the cast rather than relying on prompt repetition.

## Safe zones

Build the 9:16 safe zone into boards from the first frame. Retrofitting a vertical cut for
platform UI overlay is where most social campaign rework comes from. Check `market-rules.json`
has no conflicting mandatory placement before locking framing.
