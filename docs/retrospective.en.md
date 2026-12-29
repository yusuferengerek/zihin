# Retrospective

*[Result](result.en.md) · [Türkçe](retrospective.tr.md)*

This page is the project's self-criticism. The results page says what was measured. This page says how
the work went, where I made mistakes and how I will do it next time.

## The result, in one paragraph

Phase 1 ran: 104 tasks, 930 episodes, one model, one environment. The skill and failure cards did not
lower the number of model calls (+1.59 calls, 95% interval −1.21 to 4.26), and they did no better than
the control that carried the same number of unrelated cards. Phase 2 was not run. The experiment
worked, and the answer is no.

## What went well

- The control arm with matched volume. It was the only thing that separated a card's content from the
  volume of text added to the context.
- The record was only ever added to, and the confirmatory analysis ran once.
- Every change was verified independently in the repository. The publishing bug that deleted
  measurement files was found this way.

## What went badly

1. For three and a half months I did not look at the mechanism at all. The shield, the compiler, the
   index, the retriever, the record and the preregistration were built. In that time not a single
   episode with cards ran on the experiment's model. I first saw whether the cards did anything on the
   day of the analysis. A ten-task trial on separate tasks would have given the same signal months
   earlier.

2. I chose the measure at a point where the baseline left no room for improvement. The baseline could
   not solve two thirds of the tasks. Because an unsolved episode counts as its ceiling, the measure in
   effect did not measure efficiency, it measured whether the episode passed. I knew this: the
   preregistration's addendum of 28 August put the required pass rate between 0.75 and 0.85, and the
   measured one at 0.280. I recorded this as a limitation and ran the experiment anyway. That was the
   project's most expensive decision.

3. I wrote the analysis code after the data was collected. The prerequisite gate's number, the way the
   seeds are combined and the Wilcoxon subset were not in the preregistration. The gaps came out while
   the analysis was being written, and they were filled after the runs. Had I run the analysis on fake
   data at the start, I would have seen them in the first week.

4. The process outgrew the work. For a run of 29.7 hours, 102 pull requests, 247 decisions, 101
   limitations and 312 thousand words of documentation were produced. Every finding produced its own
   follow-up work.

5. I did not write down in advance what I would do with a null result. The trigger for enlarging the
   sample was a rule that would have taken several times the runs of phase 1 to follow. When it fired,
   I did not follow it.

6. On the last day I let go of the thing the process protected. I edited the preregistration's wording
   after the result, and I deleted the public repository where the preregistration was first published
   and set up a new one. The content did not change, and the original text is in the private archive.
   But the record that showed from the outside that the preregistration was written before the data no
   longer exists. For this reason I do not present the work as preregistered. The correct statement is
   this: the primary measure and the analysis were set in advance, and all of the deviations are listed
   on the results page.

7. I carried out the runs more slowly than necessary. Even after the pipeline had settled, I stopped
   every ten tasks and took the record in.

## Next time

1. In the first week, before the harness, the smallest end-to-end trial.
2. The measure is chosen at a point where the baseline leaves room for improvement. If there is no
   room, the model or the tasks change, and the experiment does not run.
3. The analysis code runs on fake data, before the data is collected.
4. The rules fit on one page: primary measure, sample, analysis, stopping rule, what to do with a null
   result.
5. A known weakness is not written down as a limitation and passed over. Either it is fixed or the work
   stops.
6. Once the pipeline is frozen, the runs are done in bulk.
