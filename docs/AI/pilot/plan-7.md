# Plan of the seventh study: the first study again, with newer chatbots and newer judges

25 Dec 2026. Written before any judge was compared with a human vote in these data. Until now we have only counted duels, checked the files, and looked at how
often the judges agree with *each other*.

## The question

In the first study, 100 human votes were worth 139 with a committee of 32 judges and 127 with the best single judge. Each vote was worth 8.9% more with the committee. But the chatbots were from 2023 and most of the judges
were weak. **Does the committee still win when chatbots and judges are newer?**

**An example.** Eight friends have all seen the same films. One of them has the best taste. If you want to guess what other people will like, do you ask only that friend, or all eight, and listen more to some than to others? With eight friends who all read the same
magazine, the other seven add nothing. We ask how much they add when the friends are AI judges.

## Why it is worth asking

We read the ten closest papers in full, with their appendices, and searched four more for this comparison ([literature.md](literature.md)). None answers it, and they point in different directions:

- [Conformal Elo](https://doi.org/10.48550/arXiv.2606.13221) made these data. Its committee is a plain average, and it is compared with the *average* judge. The authors say that this "does not establish superiority over every individual judge".
- [SkillAggregation](https://doi.org/10.48550/arXiv.2410.10215) finds no real gain over the best judge on older Arena votes (70.7% against 70.8% right), and
  [Swapping the Judge](https://doi.org/10.48550/arXiv.2611.04090) finds that a majority of five loses to the best judge. Neither learns weights from human votes.
- [JudgeMoE](https://doi.org/10.48550/arXiv.2610.07109) and [JudgeFolio](https://doi.org/10.48550/arXiv.2612.10937) do learn weights, and win on some tests and not on others. They don't measure human votes saved, and they don't leave out whole chatbots.

Either answer is useful. A committee of eight costs about eight times as much as one judge. If it adds nothing, people should pay for the best judge only.

## Data

The scores that Bora Kargi and David Salinas published with their paper ([kbora/SoftElo](https://huggingface.co/datasets/kbora/SoftElo), CC BY 4.0), on duels from LMArena with the vote of the person who asked.

| | 2024 (`lmarena100k`) | 2025 (`lmarena140k`) |
|---|---|---|
| Duels that all judges scored | 18,158 | 18,927 |
| Chatbots with at least 400 duels | 50 | 48 |
| Judges | 8 | 7 (without Qwen3-32B) |

The two sets share one chatbot and no duel. Each judge gave both answers six marks from 1 to 10, once in each order. Judges: DeepSeek-V3.2, GPT-OSS-120B, GPT-OSS-20B, Gemma4-26B-A4B, Gemma4-E4B, Llama-3.3-70B, Qwen3-32B, Qwen3.5-27B.

**What we already know.** The paper reports how often each judge agrees with people and how well it sorts the chatbots, so we know roughly which judges are good. It does not report what we test.

## Method

As in the first study, what 100 votes are worth is 100 · τ, with τ = 1 / (1 − ρ²). ρ is the correlation between the score and the human votes in the duels of one chatbot. Two things are different:

- **Ties.** People could call a tie. A vote is +1, 0 or −1, so a tie counts as half a win.
- **Marks.** A judge's number is the average gap between its marks, bent so that a gap of 6 counts not much more than a gap of 4: tanh(b · gap / 2). The slope b comes from logistic regression.

For each chatbot, everything is learned on the duels in which it does *not* take part: the slopes, the weights and the choice of the best judge.

- **Best judge:** the one that explains most of the other votes. It is chosen without the graded chatbot, as one would have to do in real life.
- **Committee:** ridge regression on all judges, with the penalty of the first study (100). On made-up votes, penalties from 1 to 1,000 gave the same result within 0.1% (0.2% in the harder test below).

## The two main comparisons

One for 2024 and one for 2025: **how much more is each human vote worth with the committee than with the best judge?** This is the average over the chatbots of log(τ committee / τ best judge). 97.5% intervals because there are two: estimate ± 2.24 · spread, from drawing
the duels again 2,000 times. The weights and the best judge are learned again each time. The slopes are kept, because they rest on more than 14,000 duels.

How we will read each of them:

- **The committee wins** if the whole interval is above 1.
- **It wins, but too little to matter** if the whole interval is also below 1.02.
- *What would prove us wrong:* an interval that contains 1 or lies below it.

We expect a gain of 2 to 6%: less than in the first study, because there are 8 judges and not 32, and they agree more with each other.

**The harder test.** A sceptic can say that the best judge was held back, because it had to put all it knows into one number. So we do the same once more and let every judge, alone or in the committee, use all six marks and its verdict, with learned weights. If this version disagrees with
the main one, we say so in the same sentence as the main result.

## Rehearsal

We kept the real marks of the judges and invented the people (`--rehearsal`, 200 made-up worlds for each row and each set, 200 bootstrap draws). First number 2024, second 2025:

| Made-up people follow … | Best judge | Committee | True gain | Called better |
|---|---|---|---|---|
| one judge, so a committee can't help | 125, 124 | 125, 124 | 0.0%, 0.0% | 0%, 1% |
| mostly one judge, a little a second one | 123, 122 | 123, 122 | 0.1%, 0.1% | 32%, 42% |
| all judges alike | 114, 114 | 118, 118 | 3.7%, 3.6% | 100%, 100% |

So there are no false alarms, and the intervals contain the average gain in 95 to 99% of the worlds (they should in 97.5%). With so many duels the test even sees gains of a tenth of a percent, which nobody would care about. That is why the size
counts, and why we fixed the line of 1.02 above.

## Also reported, but only as a description

- A plain average of the judges (each first turned into its own forecast of the vote), against the best judge and against the committee.
- Each judge alone, and committees of the best 1, 2, 3 … judges.
- Slopes, weights and best judge learned on 2024 and used on 2025, with the 7 judges that are in both sets.
- What happens when nothing can be learned from other chatbots, only from the same 100 votes.
- Checks: chatbots drawn again instead of duels; without ties; without Qwen3.5-27B, which gave no usable marks on a fifth of the duels and so decides which duels are in our set.

## Limits that we know before we start

- The judges are all open models. Nothing here says how a committee compares with the best closed model.
- Llama-3.3-70B is a judge and also one of the chatbots in 2025.
- The judges are newer than the votes. They could have seen some of them in training.
- Some duels may come from the same person or the same question. The files don't say, so our intervals may be a bit too short.
- Duels where any judge failed are left out, and those are probably not typical duels.

## Rules

Nothing above changes after the first run on real votes. Everything is reported.

## Results, 25 Dec 2026 (written after the run and a separate check)

*Numbers marked with ° were computed by the separate checker only. That code is not in the repository.*

| | Best judge | Committee | Each vote is worth more by | Harder test (all marks) |
|---|---|---|---|---|
| 2024 | 117 | 118 | **0.9%** (97.5% interval: 0.6 to 1.3) | 119 against 122, **2.6%** (2.0 to 3.2) |
| 2025 | 108 | 110 | **1.7%** (1.0 to 2.5) | 111 against 113, **1.5%** (0.8 to 2.2) |

- **2024:** the committee wins, but by our own line of 2% too little to matter. The harder test disagrees with the second half of this sentence: there the gain is about 2.6%, and its interval starts right at our line.
- **2025:** the committee wins, and both intervals contain 2%, so we can't say if it matters.
- Our guess of 2 to 6% was too high for both main comparisons. The 8.9% of the first study do not come back.

**The descriptions**

- The best judge is Qwen3.5-27B for every chatbot in both years (in the harder test of 2025 it is Gemma4-26B°).
- A plain average *loses* against the best judge in 2024 (−1.0%, 95% interval −1.5 to −0.4) and wins in 2025 (+1.5%, 0.8 to 2.2). Learned weights beat the plain average by 1.9% and 0.3%.
- With weights from 2024, the committee still beats the best judge on 2025 (+1.1%, 0.9 to 1.2), but it is then no better than the plain average (109.1 against 109.4).
- With only the same 100 votes to learn from: committee 113 and 106, best judge 112 and 105, plain average 113 and 107. These have no intervals.
- Without ties the gains are 1.9% and 2.4%. Without Qwen3.5-27B they are 1.8% and 2.0%. Both checks also change which duels and chatbots are graded.

**What the checker added.** It got the same numbers to four decimals with its own code, before it saw ours, and found no leak. Its objections, most important first:

1. *One number holds the best judge back.* One judge with all its marks beats the main committee, by 1.0% and 1.2%. That is why the harder test belongs in the same sentence.
2. *A free number does part of the work.* If the best judge also knows which answer is longer, the committee's lead shrinks to 0.6% (0.2 to 0.9) and 0.8% (0.4 to 1.2).
3. *Failures.* Qwen3.5-27B gave no marks on about a fifth of the duels, and our set leaves them out. If they count as "no opinion", the committee gains 2.6% and 2.4%°. A spare judge for these duels would do most of that°.
4. *Costs.* A committee costs seven or eight times as much. We did not test what the best judge is worth if one asks it eight times.
5. If the chatbots, including the opponents, are drawn again, the main interval for 2024 just touches zero (−0.0 to 1.9%°).

One thing was changed after the run: the harder test was first reported with a 95% interval and now has 97.5%, like the main test.

## Why is the gain so much smaller? (not planned, looked up afterwards)

Our first thought was the number of judges: 8 instead of 32. That is not it. In the first study, the best 8 judges already gave 7.4%.

A better explanation: **in the first study, a judge only said who is better.** Many plain votes together say more than one, because they also show how clear the case is: 30 to 2 is not 17 to 15. Here every judge gives marks, so one judge already shows how clear
the case is. If we throw the marks away and keep only the judge's own verdict, the gain grows again in 2024, but not in 2025:

| What we use of each judge | 2024: best judge, committee | Gain | 2025: best judge, committee | Gain |
|---|---|---|---|---|
| only who is better | 113, 117 | 3.6% (2.9 to 4.4) | 108, 110 | 1.6% (1.2 to 2.0) |
| the average of its marks | 117, 118 | 0.9% | 108, 110 | 1.7% |
| all six marks and who is better | 119, 122 | 2.6% | 111, 113 | 1.5% |

(95% intervals.) Without ties, as in the first study, plain verdicts give 5.7% (3.9 to 7.4) in 2024 and 2.1% (1.5 to 2.6) in 2025. So this explains a good part of the difference for 2024 and almost nothing for 2025.

What holds in both years: **one judge that gives six marks is worth more than the whole committee if its members only say who is better**, by 2.4% (1.6 to 3.1) and 1.0% (0.4 to 1.6). This was found after looking at the data.

**But that comparison is unfair: marks on one side, yes or no on the other.** So we looked again (`scripts/explore_one_mark.py`, also not planned). Now every member of the committee gives one single mark, for helpfulness. The one judge with its six marks is then level with
the committee in 2024 (−0.4%, −0.9 to 0.1) and barely ahead in 2025 (0.8%, 0.1 to 1.4). With one of the other five questions the committee is weaker, except for completeness in 2025. A mark says more than a yes or no, and that is most of the surprise.

We first wanted to give this question a study of its own. The full literature search came first and said no: see "Checked and dropped" in `literature.md`.

**Corrected on the morning of 25 Dec.** Until then, the row "only who is better" did not use what the judges had said, but the sign of their average mark. That is level in only 7 to 8% of the cases, while the judges' own verdict is level in 30 to 34%
(a tie, or another winner when the two answers were swapped). The old row was 110, 115, 4.6% for 2024 and 107, 109, 2.1% for 2025, and the lead of the one judge was 4.1% and 1.8%. The two main comparisons and the harder test never used this row.
