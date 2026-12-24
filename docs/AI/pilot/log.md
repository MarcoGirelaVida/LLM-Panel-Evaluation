# Pilot log

What was done, what failed, and what the AI got wrong and how it was caught. Newest entry last.
All work by Claude Opus 5.6 (Claude Code, cloud), started by Marco on 24 Dec 2026.

## 24 Dec 2026: before any vote was analysed

**Decisions fixed now, so they can't be bent to fit the results later**

| Decision | Choice | Why |
|---|---|---|
| What we estimate | For each chatbot, the share of its pairs that the human prefers | README, "Ground truth" |
| Which chatbots | The ones with at least 400 pairs in the full dataset (16 of 20) | A win rate from fewer pairs is too noisy to be a truth |
| Main number | Gain = geometric mean over chatbots of τ_ridge / τ_best single | Factors multiply; every chatbot counts the same |
| τ | 1 / (1 − ρ²) on the chatbot's own pairs; everything is learned on the other chatbots' pairs | README, "No cheating" |
| Best single judge | The judge that agrees most often with the human on the training pairs | Realistic: nobody knows the best judge in advance |
| Ridge penalty | 100, fixed | On made-up votes, every value from 1 to 1,000 gave the same gain up to 0.003 |
| Interval | Estimate ± 1.96 · bootstrap spread, on the log scale; 2,000 draws of whole questions | See "Problem 2" below |
| Decision | "Better" only if the whole interval lies above 1 | README, "What would prove us wrong" |
| n = 50, 100, 200 | Used for a chatbot only if n is at most half of its pairs | With more, hardly any vote is hidden |

**Known answer for step 3.** Dorner et al. show GPT-4's τ on MT-Bench only as a figure. The bars are
stored in the PDF as exact coordinates, so they can be read off: GPT-4 1.10, Claude-v1 1.86,
GPT-3.5 1.53, Vicuna-13b 1.80, Alpaca-13b 1.93, Llama-13b 1.30. We accept a difference of at most
0.05 per chatbot. This was written down before the MT-Bench votes were opened.

**Problem 1: PPI++ is not exactly unbiased.** With made-up votes, a win rate of 70% and a judge that is
right 90% of the time, PPI++ was off by 0.5 percentage points at n = 50, 0.3 at n = 100 and 0.1 at
n = 200. The reason is that λ is tuned on the same few votes that the estimate uses. The error is about
a tenth of the standard error, so it doesn't matter for our result, but "unbiased" is only true for
large n. The report must say so.

**Problem 2: the obvious bootstrap interval is wrong here.** "95% bootstrap interval" usually means
the middle 95% of the bootstrap results. In made-up worlds where the committee is about as good as the
best judge, that interval missed the truth in 20 to 40% of the datasets instead of 5%. A bootstrap
sample contains fewer different pairs, so the committee learns worse weights in it and every bootstrap
gain comes out too low. Centring the interval on the estimate, and using only the spread of the
bootstrap gains, fixes it: it contained the truth in 94 to 100% of the datasets in all 16 made-up
settings. "Truth" here means the average gain of a committee trained on that many pairs.

**A useless committee is not called better.** With a true gain of 0% on half the pairs, the method said
"better" in 2 of 300 datasets. When the committee was truly worse, it never did.

**How small a gain can we see?** The gain that is called better in 80% of the datasets:

| Made-up world | Half the pairs | All pairs |
|---|---|---|
| One judge is clearly the best (easy) | about 3% | about 2% |
| Several judges are nearly as good as the best (looks like the published figures) | about 5% | about 3% |

The literature review expected a gain of 5 to 15%.

**Marco's choice, 14:20.** All pairs, not half of them. No votes are left for a clean test of a new idea.

**Rehearsal.** The whole preregistered analysis ran on a made-up dataset in the real file format in 17
seconds, and the fast and the slow version of the main comparison gave the same interval.

**Mistakes of the AI so far**

- Installed a package called `pixi` from PyPI. It is an unrelated tool with the same name as the
  environment manager. Caught from the version number (1.0.1), removed, and replaced by the official
  binary, whose checksum was verified.
- First wrote the interval check so that it did the bootstrap twice. Caught by the running time.
- Expected PPI++ with a yes/no judge to be exactly unbiased. The simulation said otherwise. The formula
  uses the judge's variance over all pairs instead of the labelled ones, and that causes the bias.

## 24 Dec 2026, afternoon: the known answer (step 3)

**First try: 4 of 6 chatbots differed by more than the 0.05 allowed.** The worst was GPT-3.5, with 1.76
instead of 1.53. Nothing on the main dataset was run until this was explained.

**How the cause was found.** We first tried about 60 other ways to treat ties, turns and the order of the
two answers. None fitted. Then we used the error bars of the published figure. They are 90% intervals, and
their width depends only on τ and on the number of pairs. So the figure tells how many pairs the authors
used: 192, 156, 173, 144, 177 and 200. We had 207, 170, 209, 158, 196 and 220, so the authors had left
something out. The human votes come from 58 experts and from 7 authors of MT-Bench. Without the authors'
votes, all six pair counts are exactly the published ones, and all six values of τ agree to 0.001.

**Lesson for the group.** The paper says "expert judgments", and we had read that as "all human votes".
Counting pairs is a sharper test than comparing results.

**Where the work lives.** From now on in the branch `ai-pilot` of the group's repository, as Marco asked.
`main` is not touched. The dataset is the open copy on Hugging Face (Marco's choice). Its checksum is the
one published for the official file.

- **AI mistake caught:** used the votes of the benchmark's authors. Caught by comparing with the published
  figure, before the main analysis.
