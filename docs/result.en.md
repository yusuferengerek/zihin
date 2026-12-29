# Result

*[Retrospective](retrospective.en.md) · [Türkçe](result.tr.md)*

The experiment asks whether skill cards and failure cards compiled from past episodes lower the
number of model calls an agent makes to solve a new task.

This experiment did not show that they do. The hypothesis is not supported.

## Design

1. One model, `qwen2.5-coder:32b-instruct-q4_K_M`, ran on the 104 tasks of AppWorld's `test_normal`
   split that require changing the world and were not used during setup.
2. There were three conditions: a baseline without cards, an arm with skill and failure cards, and a
   control with the same number of unrelated cards.
3. Every task ran under every condition with three seeds, 930 episodes in total. For one task no
   card was found, and only the baseline ran on it.
4. The measure is model calls per task. An unsolved episode counts as its step ceiling, the three
   seeds are averaged, and conditions are compared within a task.
5. The questions and the tasks were written before the run, and the analysis ran once. Everything
   written or changed later is in the list at the end.

## Numbers

| Comparison | Tasks | Difference, model calls | 95% interval | Verdict |
|---|---|---|---|---|
| `Y-1`: carded arm – baseline | 103 | +1.59 | −1.21 to 4.26 | hypothesis not supported |
| `Y-6.2`: carded arm – unrelated cards | 101 | +2.28 | −0.76 to 5.26 | content not told apart from volume |

A positive difference means the carded arm used more calls. The baseline's mean is 46.82.

The share of episodes passed, descriptive, was 33.0% for the baseline, 28.8% for the carded arm and
34.0% for unrelated cards (309 episodes per condition).

Source: [results/phase-one-analysis.json](../results/phase-one-analysis.json).

## What it shows

- There is no evidence that the cards lower model calls. The interval is not compatible with a
  reduction larger than 1.21 calls.
- There is no evidence that relevant cards are better than unrelated ones.
- Neither reading changes when the two tasks split across graphics cards are left out, or when the
  ceiling is raised to 1.5 and 2 times.

## What it does not show

- That the cards have no effect. The interval holds a reduction of 1.21 calls as well as an increase of 4.26.
- Whether there is a gain on solved tasks alone. On the tasks both arms solved, the difference is
  −0.27 calls against the baseline (45 tasks) and −1.18 against unrelated cards (39 tasks). Those
  tasks are selected by the outcome, and this measure carries no verdict.
- What skill cards and failure cards do on their own. Those conditions were not run.
- What would happen with another model or on other tasks.

## Deviations from the preregistration

Their texts are in the addenda of the [preregistration](../experiments/preregistration.md), in
Turkish. The first eight were written before the analysis, the last three after the result was read.

1. The last 34 episodes of slice 2 ran on a G4 instead of the declared A100: A.2, addendum of 1 December 2026.
2. The card for the rest of phase 1 was declared again, first G4, then A100 or G4: A.2, addenda of 4
   and 12 December 2026.
3. The recording code changed in the middle of phase 1, so that a parameter holding bytes is
   written: A.9, first addendum of 30 November 2026.
4. The same code changed a second time, and other values JSON cannot write are written by their
   type: A.9, second addendum of 30 November 2026.
5. Slice 1's totals of passed episodes and endings were seen despite the ban, not by condition: A.7,
   addendum of 24 November 2026.
6. More totals than allowed were seen while slice 2 was taken in, not by condition: A.7, deviation
   addendum of 4 December 2026.
7. The prerequisite gate's threshold, 0.25, was declared after the gate's data had been seen: A.6,
   addendum of 28 December 2026.
8. The averaging of seeds, the Wilcoxon subset and the interval's level were written after the runs:
   A.3, addendum of 28 December 2026.
9. The trigger for enlarging the sample fired and was not followed: A.7, addendum of 28 December 2026.
10. Phase 2 was not run: A.7, addendum of 28 December 2026.
11. The preregistration's wording was edited for style on 28 December 2026, after the result was read, with no change of content. The original text is at commit `86a65a279f37` of the archive: `K-244`, `S-103`.
