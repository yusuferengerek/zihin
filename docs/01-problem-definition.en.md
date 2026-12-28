# Problem definition

Turkish is the source: `01-problem-definition.tr.md`.

## What is observed

Language-model agents solve every task from scratch. They rediscover today a problem they solved a
week ago, and they repeat the mistake they made last time.

The cost of this can be measured directly. Every step is a model call, and every call takes time and
money. The system does not get faster as it runs: the hundredth task is as expensive as the
first.

## The known solution and what it costs

The known solution is a larger model. That means more expensive hardware and a dependency on someone
else. This project accepts neither price, because what we want to measure is a gain that is
independent of the model growing.

## The alternative under test

The alternative is to lower the cost by using accumulated experience, without growing the model.

There are two mechanisms. Compiled skills are verified call sequences mined from past episodes. An
explicit failure index is a record of which action failed in which context.

Neither one changes the agent itself. The model is not touched, and there is no training and no
fine-tuning. The only thing that changes is the information that enters the agent's context.

## What is outside this document's scope

This project does not improve the model, does not improve the benchmark, and does not propose a
general memory architecture. It measures a single question: does accumulated experience lower the
number of model calls.

The full form of the research questions is in `02-research-question.en.md`.
