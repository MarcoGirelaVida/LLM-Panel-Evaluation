# Plan of the second study: ask one judge more questions, or ask more judges?

24 Dec 2026, evening. Written before any new judge has voted, and before any judge was compared with the people of this
dataset. Marco's message at 18:46: "Continue, I haven't used all the usage, use it however you like".

## Why

In the first study, GPT-4's vote together with a checklist that it had filled in was worth 143 votes per 100, about as much
as the votes of all 32 judges (139). That was found while looking around, in data that we had already used. So it needs a
test with new data and a plan written first.

**Example.** Two answers explain how to boil an egg. We can ask three judges "which one is better?". Or we can ask one judge
seven things: which one does what was asked, which one is correct, which one is complete, which one is clear, which one has
the right length, which one has the better manner, and which one is better overall. Which of the two helps us more to predict
what a person will say?

## Data

MultiPref (Miranda et al., arXiv 2410.19133, licence ODC-BY): 10,461 pairs of answers from 6 chatbots, and for each pair the
votes of 4 people (2 crowd workers, 2 with knowledge of the topic). Nobody in this project has used it before.

We draw 600 pairs by chance: 40 for each of the 15 matches between two different chatbots. Left out: pairs with more than
4,000 characters (reading costs), one source that consists mostly of harmful requests, pairs with sexual words, and second
pairs with the same question. That leaves 3,903 pairs to draw from.

**One change before the start.** In a first trial with 43 readings, one reader reported a sexual text about minors in the chat logs.
We threw the trial and the draw away, added the word filter (in `scripts/make_judge_tasks.py`), and drew again. No answer of a
judge had been compared with a human vote. During the real run, a reader reported one more such pair that the filter had missed. It
is left out too, again before any comparison, so 599 pairs remain.

**What we already looked at,** to choose the number of pairs: how much people agree with each other, how often they vote for
the second answer, and how long the texts are. We have not compared any judge with the people, and that includes the votes of
GPT-4 Turbo that come with the dataset.

- One person's vote explains only about 23% of another person's vote. So no judge can be worth more than about
  130 votes per 100 here. All values of τ will be small. We also report which part of the reachable 23% a judge gets.
- The second answer wins more often, because the stronger chatbot often stands second. So each judge sees the two answers
  in a random order.

## What others have done

- LLM-Rubric (Hashemi et al., ACL 2024, arXiv 2501.00274) asks one model nine questions about a dialogue and learns to predict the
  overall rating of people from the answers. So the idea of a learned checklist is not new.
- Another paper learns to combine several judges with different instructions (arXiv 2510.25884, only the abstract was read).
- We found no paper that measures a checklist in human votes (τ), or compares it with more judges at the same reading cost. We looked
  only briefly, so this needs a proper search before anybody claims it.

## The judges

| Judge | One question | Checklist |
|---|---|---|
| Claude Haiku 5.5 | yes, and a second time by new readers with A and B swapped | yes |
| Claude Sonnet 5.6 | yes | yes |
| Claude Opus 5.6 | yes | yes |
| GPT-4 Turbo (comes with the dataset) | yes, only "A" or "B" | no |

- Every vote has five possible answers: A clearly, A slightly, equal, B slightly, B clearly.
- The checklist has six points, and then the same overall vote. The exact texts are in `scripts/make_judge_tasks.py`.
- One question and checklist are asked by different readers, who don't know of each other.
- The judges don't see which chatbots wrote the answers, nor any human vote.
- A reader gets many pairs in one go, not one pair per call. That is cheaper, but not the usual way. It is a limit of
  this study.
- A pair that a judge skips or answers in the wrong format counts as "equal" on every point.

## What we compute

- People's votes: +1 if the second answer is better (slightly or clearly), 0 for a tie, −1 otherwise. The win rate of a chatbot counts a tie
  as half a win.
- A judge's answers become a prediction by ridge regression on the average of the four human votes, without intercept, with
  penalty 20 (made-up data give the same gain for 5, 20 and 60). The weights for a pair are always learned from the other nine
  tenths of the pairs.
- τ = 1 / (1 − ρ²), where ρ is the correlation of the prediction with **one** human vote. It is computed for each chatbot
  on its own 200 pairs. The number that we report is the geometric mean over the six chatbots, as in the first study.
- Interval: estimate ± z · spread of 2,000 bootstrap samples of whole pairs, on the log scale, with everything learned again
  in each sample. As there are two main comparisons, each gets a 97.5% interval.

## The two main comparisons

**1. Does a checklist help?** τ with the checklist divided by τ with one question, for each of the three Claude judges, then
the geometric mean of the three ratios.
We expect it to be above 1. *What would prove us wrong:* the interval contains 1 or lies below it.

**2. More questions or more judges?** The best judge with its checklist, against the ridge committee of all four judges with one question
each. "Best" is the judge whose single vote predicts people best on the other nine tenths of the pairs.
We have no strong expectation. *Interval above 1:* more questions are better. *Below 1:* more judges are better. *Contains 1:*
no clear difference, and the interval says how large it could be.

## Also reported, but only as a description

- Haiku asked the same question twice (the second time with A and B swapped), against Haiku with the checklist. If asking twice helps as much, then the checklist only averages out
  noise.
- Everything together: all judges with all their answers.
- Which points get the largest weights.
- People as judges: does a person's own checklist (MultiPref has their opinion on helpful, truthful and harmless) help to
  predict the *next* person better than their vote alone? This uses all pairs between different chatbots and needs no AI judge.
- τ of every single setup, and the part of the reachable 23% that it gets.

## Does the method work?

Checked in made-up worlds before the start (`scripts/check_more_questions.py`, `results/more_questions/method_check.json`).

| Made-up world | True gain of the checklist | Called better | Called worse |
|---|---|---|---|
| The checklist tells more than the vote | +2.0% | 89 of 100 datasets | 0 |
| The checklist only repeats the vote | +0.2% | 2 of 100 | 0 |

The 97.5% intervals contained the average gain in 99 to 100 of 100 datasets, so they are a little too wide rather than too
narrow. For the second comparison, a true difference of 1.6% was found in only 17 of 100 datasets. So 600 pairs show a
difference between more questions and more judges only if it is about 3% or larger.

## Rules

- Nothing above changes after the first comparison with human votes. Later ideas are labelled as such.
- Everything is reported, whatever comes out.
- The judges' answers are saved in `results/more_questions/`, so that everybody can compute the result again. The judges
  themselves can't be repeated exactly.

## Corrections, written after the result

24 Dec 2026, late evening. A separate checker read this plan and the code after the comparison. The plan above is unchanged, and none of
these points changes a number or a decision. They change how to say it.

- **"One person's vote explains only about 23% of another person's vote" is wrong.** 0.23 is the correlation between the votes of two people.
  So one person's vote explains about 5% of another's (0.23²). What is right: 23% is what a *perfect* judge could explain, one that
  knows the average opinion of all people.
- **"About 130 votes per 100" is for all 7,542 pairs between different chatbots.** For the 599 drawn pairs the limit is 136 (129 to 144).
- **"At the same reading cost" is loose.** The second comparison is one reading by one judge against four readings by four judges. A
  checklist needs a longer answer but reads the texts only once.
- **"True gain" in the table of made-up worlds** is the average of our own estimate over many made-up datasets.
- **The interval of comparison 2 is a little lopsided.** The bootstrap samples average +0.7%, the estimate is +1.5%, because the "best judge" can change from sample
  to sample. So don't lean on the +1.5%, only on "no clear difference".
