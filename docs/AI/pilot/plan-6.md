# Plan of the sixth study: a head start from the judges

25 Dec 2026, night. Written after the fourth and the fifth study, and before the judges' guess was compared with any chatbot's win rate in this way.

## Where the idea comes from

In the fifth study, the judge was weak: 100 yes/no answers of people are worth only 107 with its help. But after the result we saw something that we had not planned: if we sort the 32 AI agents, the judge that read
47 sessions per agent agrees better with *other* people (correlation 0.70) than the 47 people do who had these sessions (0.33). So a judge can be bad at a single case and still good at the average. (This is well known
in the evaluation of machine translation: scores that fail on single sentences can still sort whole systems.)

**An example.** A new restaurant opens. You could ask 10 guests. Or you could ask a critic who has been wrong by about half a star on all other restaurants. You would not throw away the critic's guess. You would start with it, and let the guests
correct it. After 10 guests the critic still counts a lot, after 1,000 guests hardly at all.

The first study never did this. There, every estimate was corrected completely with human votes, and the judges only made each vote count more: 100 votes are worth 139. That is why the limit "twice the data" exists: it holds for methods that never trust the
judges. If we do trust them as much as they deserve, they give a **head start**: 100 votes are worth 139 plus a fixed number. Is this number large enough to pass 200?

## Data

Preference Dissection, 16 chatbots with at least 400 pairs, 32 judges. *Not fresh:* these votes have been analysed in all details. We know the committee's τ for each chatbot. We have not looked at how wrong its guess is about a whole
chatbot. It is another dataset than the one that gave us the idea.

## The method

For each chatbot, with everything learned on the pairs without it:

1. The committee gives every pair a chance p that people prefer the chatbot (as in the fourth study). The average is the **judges' guess**.
2. The usual mistake A: how far is this guess from the people for the 15 other chatbots? (Squared, averaged, without the noise of the single votes, and never below one point.) Here we leave out the graded chatbot *and* the other one when the
   committee learns.
3. **Head start** = judges' guess + trust · (average of vote − p on the pairs with a vote), with trust = A / (A + noise of this average).

This is an old idea (empirical Bayes, Fay & Herriot 1979) and close to a published method for many averages (Li & Ignatiadis 2025). New for us is only the question what it is worth in human votes, and whether it breaks the limit of the project.

## The test

For each chatbot, 2,000 times: put 200 pairs aside as the truth. The judges read the others (220 to 728). People vote on 100 of these. The error of an estimate is its squared distance to the 200 votes, minus the noise of these 200 votes, averaged over
the 16 chatbots. Worth = variance of one vote / error. For 100 votes alone this must give about 100.

## The two main comparisons

With 100 votes per chatbot, 97.5% intervals (estimate ± z · spread on the log scale, from drawing the 16 chatbots again 10,000 times):

1. **Does the head start help?** Error of the committee without a head start / error with it. We expect it to be above 1.
2. **Does it break "twice the data"?** Worth of the 100 votes with a head start / 200. We hope for a value above 1, but we don't know.

*What would prove us wrong:* an interval that contains 1 or lies below it.

A rehearsal with made-up votes (`--rehearsal`) shows that everything depends on the usual mistake. If it is 2 points, 100 votes are worth about 375. If it is 5 points, about 170. If it is 7 points, about 150. With 16 chatbots the intervals are wide (for the second comparison about a third up and down), so "not clear" is likely.

## Also reported, but only as a description

Worth with 0, 25, 50 and 200 votes; the judges alone; how often the 95% intervals contain the truth, on average and for the worst chatbot.

## The price, before we start

PPI is right for every chatbot, however bad the judges are. A head start is right only on average. If the next chatbot is special (for example, if judges love its style), the estimate is pulled in the wrong direction and nobody sees it. So even a clear result
would not say that the theorem behind "twice the data" is wrong. It would say what one gets for one more assumption.

## Rules

Nothing above changes after the first run on real votes. Everything is reported.

## Corrections, 25 Dec 2026 (written after the results and a separate check)

*Numbers marked with ° were computed by the separate checker only. That code is not in the repository.*

The numbers were confirmed, but they carry less weight than we thought:

- **Comparison 1** is clear: the error is 1.78 times smaller with a head start (97.5% interval: 1.26 to 2.51). **Comparison 2** is not: 100 votes are worth 1.10 times 200 (0.76 to 1.58).
- With 16 chatbots the intervals are too short, above all if one chatbot is as special as GPT-4. With a more careful method comparison 1 stays clear.
- For GPT-4 the head start *hurts*: its 100 votes are then worth only about half as much° as without any judge, and the 95% interval contains the truth in only 76% of the polls.
- "Without GPT-4 it is 253" was looked up afterwards and is no evidence: one may not leave out the chatbot that doesn't fit.
- "Judges alone" sounds free, but this guess learned from 4,300 to 4,800° human votes on the other chatbots.
- A head start works without any AI, too. If it starts from the average of the other chatbots, 100 votes are worth 102°, and with the strength of the opponents and the length of the answers 117°. So most of the gain
  does come from the judges.
- **Not new.** PAS ([2502.14166](https://doi.org/10.48550/arXiv.2502.14166)), Conformal Elo ([2606.13221](https://doi.org/10.48550/arXiv.2606.13221)) and ANCHOR ([2609.19599](https://doi.org/10.48550/arXiv.2609.19599)) do this,
  and do it better. We should have looked before we started. See [literature.md](literature.md).
