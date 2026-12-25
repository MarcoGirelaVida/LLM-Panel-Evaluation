# Pilot log

What was done, what failed, and what the AI got wrong and how it was caught. Newest entry last.
All work by Claude Opus 5.6 (Claude Code, cloud), started by Marco on 24 Dec 2026.

## 24 Dec 2026: before the main analysis

**What was already known.** Before the preregistration, the group had taken an informal look at this dataset
(see `docs/AI/analysis-log.md`, entry of 10 December). It showed how often each judge agrees with people, that
no single judge reaches a saving factor above about 1.35, and that the plain average of all 32 judges is no
better than the best judge. It had not looked at learned weights. `README.md` doesn't mention this look, so the
report must.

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

## 24 Dec 2026, afternoon: the preregistered result (step 4)

| | 100 human votes are worth | 95% interval |
|---|---|---|
| Best single judge (always GPT-4 Turbo) | 127 | 123 to 132 |
| Committee of 32, ridge | 139 | 134 to 144 |
| Committee compared with the judge | +8.9% per vote | +5.9% to +12.0% |

The committee is ahead for 16 of 16 chatbots (they share pairs, so these are not 16 separate confirmations).
The highest value for one chatbot is 154 (PaLM 2). Nothing is near 200. **The hypothesis holds. Twice the data
is not reached.**

- **What the 139 costs.** The weights come from about 4,600 human votes on other chatbots. If only the same 100
  votes are available, the committee is worth about 128 and the best judge 121. Always taking GPT-4 gives 125 in
  the same kind of experiment, so then a committee is hardly worth the effort.
- **Simple voting doesn't work.** The majority of all 32 judges is worth 118, less than GPT-4 alone.
- **Few judges are enough.** The average of the best 3 judges is worth 134, ridge on the best 5 is worth 137.
- **Correlated errors.** Two judges' errors have a mean correlation of 0.54. By this measure, 32 judges are worth
  1.8 independent ones.
- **Hiding labels** (n = 50, 100, 200) gives the same gain: +8.6%, +8.8%, +8.4%.

Files: `results/preregistered/`, and the starred run in the control panel.

## 24 Dec 2026, afternoon: the control panel

Marco asked for a tool to change the setup, run experiments and see the results. See `docs/panel.md`. It uses a
new, faster engine, and tests check that it gives the same numbers as the first code.

## 24 Dec 2026, evening: why does it stop there? (all exploratory)

Everything below was tried after seeing the result. We list all of it, also what led nowhere.

| Question | What we found |
|---|---|
| Do more flexible methods find more in the 32 votes? | No. Boosted trees 139, ridge penalties from 1 to 1,000 all within 1. |
| Would endless judges of the same kinds help? | A curve fitted to 1 to 32 judges ends at 138, and the measured 32 judges already reach 139. The curve doesn't fit well at the end, so we dropped this study. |
| Does answer length help? | As a plain 33rd vote, no. As a measured difference in words, a little. |
| Does more information than a vote help? | Yes. GPT-4's 20 ratings and error list for both answers: 143 with GPT-4's vote alone, 147 with all votes. Adding layout and opponent: 150. |
| Do strong chatbots save less, as the theorem suggests? | No clear relation (rank correlation −0.11). GPT-4 is the lowest with 112. |
| Do people who vote carelessly explain it? | Partly. If 10% of the votes are flipped by chance, 139 falls to 119. How noisy the real votes are can't be seen with one vote per pair. |
| Why is GPT-4 worth up to 193 on MT-Bench? | There, experts vote several times and undecided pairs are dropped. With one vote per pair and nothing dropped, the average falls from 155 to 128. |

**GPT-4 with a checklist against 32 votes:** +2.9% per vote, interval +0.5% to +5.2%. This is one of seven comparisons
in one table, and a fair correction for that makes it unclear (p = 0.11). We call it "about as good as 32 votes".
It also takes several more questions to GPT-4 for each pair.

## 24 Dec 2026, evening: three separate checkers

Three agents worked without seeing our conversation. One recomputed the numbers from the raw data without seeing
the code, one looked for mistakes in code and proofs, and one opened every reference.

**Same numbers.** The recomputation got 1.387 for the committee, 1.274 for the best judge, and a gain of 1.089 with
the interval 1.059 to 1.119. Its values for all 32 judges, the voting rules, the correlated errors, the checklist and
MT-Bench also agree with ours up to rounding or choices that it named.

**No leak that matters.** Some questions appear with several chatbots, so the same question can be in training and test.
Without those pairs the gain is 1.0879 instead of 1.0887.

**Mistakes that the second checker found, all fixed**

1. *Experts as judges.* We computed what a human expert would be worth as the judge and assumed that half of the
   answers win. The paper with the numbers says that one side wins about 80%. The right values are 1.01 to 1.29, not
   1.26 to 1.78.
2. *Three experiments in the panel used the setup of the Lab* although the page said that they don't. The saved runs
   were not affected.
3. *The informal look before the preregistration* was not mentioned in this log.
4. *"The committee saves 9% more votes"* is wrong. A vote is worth 9% more. To replace 100 votes, the committee needs 72
   and the best judge 78.5, so it saves 28 instead of 21.5.
5. *The proof about 82.8%* needs a judge who agrees with people on at least half of the pairs.
6. *A theorem was quoted too broadly.* That no method beats PPI++ is proved for yes/no judges only.
7. *Saved runs* could carry the version of code that was changed after the panel had started.

**What the third checker found.** All 14 references exist and say what we need, with three corrections. The method
(many judges, ridge, PPI) is already published for other tasks (BACON, arXiv 2607.16239). We found no paper that
measures what a committee is worth against its best judge on human preference votes, or compares it with twice the
data. "Not found" is not proof.


## 24 Dec 2026, evening: the draft report

In `report/pilot/`. Every number in it is a LaTeX command that `scripts/write_report_numbers.py` writes from
`results/`. A few numbers are typed by hand because they belong to a proof or to a paper, such as 82.8%.

**One choice changed at a time** (`scripts/run_robustness.py`, `results/robustness.csv`). The committee stays ahead in
all ten versions, by 4.0% to 8.9% per vote. The two that hurt it most: only 50 votes to learn from (4.0%), and a
committee without GPT-4 (4.8%, interval 1.0 to 8.7). The usual bootstrap interval for the main result is 6.1% to 12.0%,
so our choice of interval doesn't decide the answer.

**Saved runs repeated.** `scripts/repeat_saved_runs.py` computes all eight runs saved in the panel again from the raw data.
All numbers are the same.

**The proof about 82.8% now stands alone.** Its last case used a theorem of Dorner et al. A short direct argument
replaces it.

**Not done.** The PDF was built with pdflatex. Nobody has tried `tectonic`, the LaTeX program in this repository's
environment, on it.


## 24 Dec 2026, evening and night: studies 2 and 3

Marco wrote at 18:46: "Continue, I haven't used all the usage, use it however you like". The side result with GPT-4's checklist was the most
interesting loose end, so two studies follow it. Plans, results and corrections: `plan-2.md` and `plan-3.md`. Report: `report/pilot/followup.pdf`.

| | Study 2 | Study 3 |
|---|---|---|
| Data | 599 pairs of MultiPref, 4 human votes each | 1,500 pairs of Preference Dissection, 1 human vote each |
| Judges | Claude Haiku, Sonnet, Opus and GPT-4 Turbo | Claude Opus against the 32 old judges |
| Main result | checklist +4.2% per vote (1.7 to 6.7) | Opus +18.5% per vote (9.8 to 27.8): 160 against 135 |
| Second result | more questions or more judges: not clear (+1.5%, −2.8 to 6.0) | second question on top of vote and word count: +4.8% (1.5 to 8.1) |

**What failed or had to be repeated**

- The first draw for study 2 was thrown away. One of the chat logs was a sexual text about minors. A word filter keeps such texts out, and a second one that it missed was
  removed. Both happened before any comparison.
- Two of the 1,500 answers in study 3 had an unusable quote. One more reader read these two pairs again.
- The usage limit stopped the work in the evening. The checker of study 3 had to start again. It had not reported anything before.

**What the checkers found.** Both got the same numbers with their own code. Their remarks concern the wording and are listed with their dates at the end of each plan. The
most important one: "two questions" is more than needed, the second question alone is as good.

**The largest doubt** is that Opus may know some of the votes from its training. `scripts/explore_modern_judge.py` looks for signs. It finds none that is clear, but it can't rule it out.

**In the panel.** Opus can be switched on in the Lab. A test checks that the Lab gives exactly the numbers of study 3. All eight saved runs still give the same numbers.


## 25 Dec 2026, night: studies 4 to 6, the literature, and a new front page for the panel

Marco wrote at 01:13: "Continue (more hypothesis, experiments, you may use the other dataset, try something completely new... You decide, autonomous research)". Plans, results and
corrections: `plan-4.md` to `plan-6.md`. Report: `report/pilot/ideas.pdf`.

| | Study 4 | Study 5 | Study 6 |
|---|---|---|---|
| Idea | The judges choose the pairs for people | The judge reads the person instead of the AI agent | The judges give each chatbot a head start |
| Data | Preference Dissection, and the agents of study 5 | 1,494 sessions of Agent Arena | Preference Dissection |
| Main result | +2.3% per vote (1.5 to 3.1) | Not clear: +1.6% (−0.7 to 4.0) | Error 1.78 times smaller (1.26 to 2.51), but not clearly better than twice the data |

**The largest mistake.** In study 5 each session was cut at the last message of the task. People often click earlier and write on, so in 609 sessions the judge had read what came after the click.
The first result (+3.6%, 1.0 to 6.3) looked clear because of that. The checking agent found it. New readers read the 609 sessions again, cut at the click, with the same task text. The clear result was gone.
Both versions are in `plan-5.md`.

**Other corrections by the checkers.** The formula for the largest possible gain from choosing pairs was claimed for every way of using the judges. It only holds if their votes are used in the best way
(`theory.md`, Section 8). The intervals of study 6 are too short, because they rest on 16 chatbots.

**Literature too late.** At 01:56 Marco asked for what should have been done first: check that the work is new and that somebody would care. `literature.md` does this for all six studies. Study 6
would not have been run. From now on the search comes before the plan.

**The panel for beginners.** Marco also asked for a panel that somebody with almost no knowledge understands by playing with it. New: the Start page, a picture of the setup in five steps, and a simple view of the
settings. A separate agent without any context then used the panel like a beginner. It understood the idea and listed twelve confusing places. Most are fixed. Left as they are: the
judges' names, a short "–" while a result is being computed, and research words under "All settings".

**A next question, checked and dropped (25 Dec, later that night).** We had recommended to test whether old human votes help with a new, stronger chatbot. The rule is now to check the literature before anything runs, and
this time it worked: Appendix B.5 of Conformal Elo has the same test on the same data, and the answer is yes. No experiment was run. Our earlier claim that nobody had done it was wrong, because the
reading tool had cut the paper after 100,000 characters. From now on, a claim that something is new needs a search of the full text of the closest papers, with their appendices. Corrected in `literature.md`, `summary.md` and `ideas.tex`.


## 25 Dec 2026, late night: study 7, the first question again on newer chatbots

Plan, results and the checker's objections: `plan-7.md`. Data: marks of eight open judges on LMArena duels, published by Kargi & Salinas (CC BY 4.0).

**Order of work.** First the data (only counts, file checks and how far the judges agree with each other), then ten papers in full, then code and a rehearsal on made-up votes, then the plan, committed as a95e448. Only then the human votes.

**Result.** The committee beats the best judge in both years, but each vote is worth only 0.9% (2024) and 1.7% (2025) more, or 2.6% and 1.5% if every judge may use all its marks. In study 1 it was 8.9%.

**What went wrong or was changed**

- We had expected 2 to 6%. Both main results are below that.
- The harder test was first reported with a 95% interval next to 97.5% for the main test. The checker noticed. At 97.5% the lower end for 2024 is 2.0% and no longer clearly above our line.
- Our first explanation for the small gain (8 judges instead of 32) was wrong: in study 1 the best 8 judges already give 7.4%. The second one (judges that give marks need less help than judges that only vote) fits 2024 and hardly 2025.
- The run for the follow-up stopped once: two of the fifteen files have no answer lengths. They are now taken from the other files.
- An arXiv number in our notes was wrong (another paper). Found when the paper was opened.

**Not done.** No equal-cost comparison (the best judge asked eight times), and no judge from the closed models.


## 25 Dec 2026, morning: the next question, checked and dropped

**The question.** One judge that says more, or more judges that say little, for the same money? We had recommended it after study 7.

**What was done.** First the literature: about 30 searches, more than 20 papers opened, the closest one (MAPLE) read in full. Then a look for data that had not suggested the idea. Then one more look at the numbers of study 7, to see where the surprise came from
(`scripts/explore_one_mark.py`). No plan, no new study.

**Why we stopped.** Others have compared both sides, with an answer that depends on the task. Our surprise was mostly "marks against yes or no". Nobody has to choose, because six marks cost one call. And we found no public data for a fair test. Details: `literature.md`, "Checked and dropped".

**What went wrong.** "Committee, only who is better" in study 7 was not what the judges had said. The code took the sign of their average mark. That was found when a new script, written for another reason, gave 117 for a committee that should have been worth 115. With the real verdicts the
lead of the one judge is 2.4% and 1.0%, not 4.1% and 1.8%. The separate check of study 7 was about its main results and did not catch it. Corrected in `plan-7.md`, `summary.md`, the figure and the panel. A test now compares the two saved files.
