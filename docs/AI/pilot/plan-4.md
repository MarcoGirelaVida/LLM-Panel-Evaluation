# Plan of the fourth study: the judges choose the pairs that people vote on

25 Dec 2026, night. Written before the method was used on any real vote, and before the human answers of the fifth study were compared with anything.

## The idea

In the first three studies, chance decided on which pairs people vote. But the judges could decide that too. Where all 32 judges agree, a person nearly always agrees as well, and we learn little. Where they are
split, the vote tells us a lot. So we ask people more often where the judges are unsure. To stay fair, a pair that is chosen half as often counts twice. This gives a committee a second job
that a single yes/no judge can't do: a single "A is better" doesn't say how sure it is.

The method is known as active statistical inference (Zrnic & Candès 2024), also with one LLM judge (Angelopoulos et al. 2025). What we add is the question what it is worth for a committee, and a limit:
**judges worth τ by chance are worth at most τ² with a choice**, for a win rate of 50% ([proof](theory.md), Section 8). For our committee (1.39) this allows up to 1.93.

## Data

1. **Preference Dissection,** as in the first study: 16 chatbots, 32 judges, weights learned on pairs without the graded chatbot. *Not fresh:* these votes have been analysed in all details. Only this question is new.
2. **AI agents,** the data of the fifth study: 1,504 sessions, one yes or no each, and Claude Opus' two numbers after reading the person's messages and the agent's report. *Fresh:* nobody has compared
   these answers with the judge yet. Here the choice means: which people do we ask whether the task was completed?

## The method

- The committee's score is turned into the chance p that a person prefers the chatbot (logistic regression without a constant, on pairs without this chatbot). For the agents: logistic regression on the two numbers, learned
  on the 31 other agents, and all agents are graded together (one number: the share of yes).
- A pair is chosen with the rate 0.9 · √(p(1 − p)) / average + 0.1. So every pair keeps a tenth of its usual chance, also where the judges feel sure.
- τ with a choice = variance of people alone, drawn by chance / variance of our estimate. Without a choice this is the τ of the first study.

## The two main comparisons

τ with a choice divided by τ by chance: **(1)** for the committee on Preference Dissection (geometric mean over the 16 chatbots), **(2)** for the judge of the agents. 97.5% intervals from
2,000 bootstrap samples of whole questions (or whole people), everything learned again each time.

We expect both to be above 1, **but only a little.** A rehearsal with made-up votes (`python scripts/run_choosing.py --rehearsal`), in which people are exactly as unsure as the judges think, gives +2.0% to +2.6% with an interval of about ±0.8% for the
committee. For the agents it gives +1% to +5%, depending on how good the judge is. The reason: the committee is rarely sure and rarely clueless. It is mostly somewhere in between, and then the limit τ² is far away.

*What would prove us wrong:* an interval that contains 1 or lies below it. Then the judges don't know where they are unsure.

## Also reported, but only as a description

- What the judges promise (the τ that would come out if their p were right) against what we get.
- The test with really hidden votes: 100 votes per chatbot (200 for the agents), 2,000 times. Is the error as small as the formula says, and does the 95% interval contain the truth in 95% of the cases?
- The committee with a choice against the best single judge.

## Rules

Nothing above changes after the first run on real votes. Everything is reported.

## Corrections, 25 Dec 2026 (written after the results and a separate check)

*Numbers marked with ° were computed by the separate checker only. That code is not in the repository.*

The plan above stays as it was. The two main comparisons are not touched by this. But three sentences in it are wrong or too strong:

- "Judges worth τ by chance are worth at most τ² with a choice." This is only true if τ belongs to the *best possible* use of the judges' votes, and only for a win rate of 50%. The ridge
  committee is not exactly that. So "this allows up to 1.93" is not a limit. With the real win rates of our chatbots the same formula gives 2.31, and even that is a rough guide only.
- "A single yes/no judge can't do that." It can, a little: with one judge at a time, choosing makes a vote worth 0.7%° more on average (GPT-4 Turbo: about 2%°).
- We knew that the method is known, but we looked for its results on plain averages too late. Gligorić et al. ([2408.15204](https://doi.org/10.48550/arXiv.2408.15204)) had already found small gains
  there: 2% and 8% over a method that doesn't choose. See [literature.md](literature.md).

**What came out:** +2.3% per vote for the committee (97.5% interval: 1.5% to 3.1%), +4.0% for the agents (1.8% to 6.3%, on the repaired readings of study 5). In the test with really hidden votes the
error was 1.05 times smaller, but 2,000 tries are too few for this number: with 20,000 tries it is 1.03°, as the formula says.
