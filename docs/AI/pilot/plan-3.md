# Plan of the third study: one judge of 2026 against the committee of 2023

24 Dec 2026, evening. Written after the second study and before the new judge has read any pair of this dataset.

## Why

The first study says: 100 human votes are worth 139 with a committee of 32 judges and 127 with the best single judge. All these judges are
from 2023 and gave one bare vote. The second study, on other data, says that one more question helps a judge: *which answer gives more
of what the person needs?* Two things are open.

1. Would one judge of today, with two questions, replace the whole committee?
2. Is the second question worth asking, or is it enough to count the words, which is free? In the second study this looked like +2.0%
   on top of the words, but we found it by looking at the result, so it needs a test on other data.

## Data

Preference Dissection, the dataset of the first study: 5,240 pairs from Chatbot Arena, one human vote each, 32 judges. We draw 1,500 pairs by
chance, never the same question twice. Left out: pairs above 4,000 characters and pairs with sexual words (the filter of the second study).
If a reader reports a pair that nobody should have to read, we leave it out before the comparison and say so.

**What is not fresh.** The human votes and the 32 old judges have been analysed in every detail in the first study. New are only the answers of
the new judge. No one has compared them with anything.

## The judge

Claude Opus 5.6, the best judge of the second study. For each pair it says, on the five steps of the second study, first which answer is
better overall (`vote`), and then which gives more of what the person needs (`full`). Same reader for both. The order of the two answers is
random. A skipped or unusable answer counts as "equal".

## What we compute

The rules of the first study: τ for each of the 16 chatbots with at least 400 pairs, all weights learned only on pairs in which this chatbot does not
appear, geometric mean over the chatbots. Everything is graded on the drawn pairs only.

- The committee learns its 32 weights from **all** pairs without the graded chatbot (about 4,600), exactly as in the first study.
- The new judge learns its two or three weights only from the drawn pairs (about 1,300). So the committee has a head start.
- Intervals: estimate ± z · spread of 2,000 bootstrap samples of whole questions, on the log scale. Two main comparisons, so each gets
  a 97.5% interval.

## The two main comparisons

**1. One new judge against 32 old ones:** τ of Opus with two questions, divided by τ of the ridge committee.
*Above 1:* today one good judge replaces the committee. *Below 1:* the committee is still better. *Contains 1:* no clear difference, and the interval says
how large it could be.

**2. Is the second question more than counting words?** τ of `vote`, `full` and the word count, divided by τ of `vote` and the word count.
We expect it to be above 1. *What would prove us wrong:* the interval contains 1 or lies below it.

The word count is the logarithm of the ratio of the two lengths in words.

## Also reported, but only as a description

Opus with one vote; with the word count; GPT-4 Turbo of 2023 on the same pairs; the committee and Opus together; everything against twice the data.

## Can we see anything with 1,500 pairs?

A rehearsal with GPT-4's old answers (its rating "information richness" in the place of `full`) gives a spread of 2.1% for comparison 1 and 0.7% for
comparison 2. So comparison 1 shows a difference of about 6% or more in most cases, and comparison 2 one of about 2%. Smaller differences will look
like "not clear".

## Limits that we know already

- Chatbot Arena has been public since 2023. Opus may have seen some of these pairs, with the human vote, in its training. We can't check this. It would make
  Opus look better than it is.
- One reader gets many pairs in one go, and it knows a little about this project from its memory. It is told to judge only by the text.
- People who voted "tie" are not in this dataset.

## Rules

Nothing above changes after the first comparison with human votes. Everything is reported. The judge's answers are uploaded before the
comparison.

## What happened during the reading (written before the comparison)

- 13 readers read the 1,500 pairs. All have a usable answer. Two answers had a quote that was not in the text or too short, so one more reader
  read these two pairs again.
- No pair was left out. One reader mentioned two pairs with doubtful requests (how to make a chemical, a script that blocks a program of
  the computer) and judged them like the others. That is not the kind of text we meant above, so they stay in.
- Opus chose the first shown answer in 49.8% of the pairs, the second in 48.2%, and "equal" in 2.0%. Its two answers are very
  similar (correlation 0.95). In the second study, where the vote and the checklist came from different readers, they could differ more. So
  comparison 2 may find less here.
- The script (`scripts/run_modern_judge.py`) was tested with mixed-up human votes: every τ is about 1.00, and both main comparisons contain 1.

## Corrections, written after the result

24 Dec 2026, night. A separate checker computed everything again without seeing our numbers, and got the same ones. Then it read this plan and the code. The plan above
is unchanged, and no number changed.

- **The rehearsal was too optimistic.** The real spread is 3.3% and 1.4%, not 2.1% and 0.7%. So comparison 1 could only show differences of about 10% for sure.
- **"One judge replaces the committee" needs three additions.** (1) Opus answers in five steps, the old judges only said yes or no. If we keep only the side of its
  first vote, the gain over the committee is 4.5% and not clear (−2.2 to +11.7). The second question alone still wins without the steps (+11.8%, 4.4 to 19.7). (2) 135 for the committee holds
  for these 1,500 pairs. On all pairs it is 139. (3) The gain is larger for short texts (+27%) than for long ones (+11%).
- **"Two questions" is more than needed.** The second question alone is as good as both. But it was always answered after the first.
- **"We can't check this" (whether Opus knows the votes)** should be "we can check it only roughly". What we found is in `results/modern_judge/exploratory.json`. Where nearly all old
  judges vote against the person, Opus sides with the person in 49% of the pairs, GPT-4 Turbo in 28%. That can be a leak or better reading. When Opus leaves a united
  panel, the person is with it in only 60%, and remembered votes would be right nearly always. If Opus knew 5, 10 or 20% of the votes by heart, the gain without them would be about 15,
  12 or 5%.
- **Another filter** was not written down: pairs with an answer of two characters or fewer were left out too (36 pairs).
- **The step from the readers' words to the numbers** was not in the repository. It is now: `answers.csv`, `first_minus_second` and a test.
