# Project brief: Can a committee of weak LLM judges beat twice the data?

Data Literacy, University of Tübingen, winter term 2026/27, group 32. Status: 10 Dec 2026, before the preregistration. This brief is for a new teammate or an AI agent with no earlier context. Where it says *(inference)*, the point is reasoning, not a published or measured fact.

---

## 1. The question in plain words

**An exam analogy.** A professor wants the class average on an essay exam with 500 essays. Grading all of them carefully takes too long. A fast teaching assistant (TA) grades all 500, but the TA is biased: say, it likes long essays. So the professor also grades a random 100 carefully, and then:

1. Compares the TA with the professor on those 100 and measures how far off the TA is on average.
2. Takes the TA's average over all 500 and corrects it by that gap.

The result is **unbiased**, because the professor's grades fix the TA's bias. If the TA is good, it is also **more precise** than the professor's 100 essays alone. "How much more precise" can be stated as "how many extra professor-graded essays the TA is worth". If the TA is worth 100 extra essays, it **doubles** the professor's data.

**The mapping:**

| Exam | This project |
|---|---|
| Professor's careful grade | Human vote: which of two chatbot answers is better |
| Fast, biased TA | LLM judge's verdict on the same pair |
| Essays | Answer pairs (one user question, two chatbot answers) |
| Class average | A chatbot's **win rate**: the share of its pairs that humans prefer |
| "Worth X extra essays" | **Saving factor τ**: τ = 2 means the judge doubles the human data |

**The question.** A theorem says one TA who isn't better than the students it grades is worth **at most double** the professor's data. What about **32 TAs combined**? Can a committee beat the best single TA, and can it break "twice the data"? If not, is the reason that the TAs make the *same* mistakes, or that the professor's own grade is noisy?

## 2. Why it matters

- **Open-ended answers can't be scored automatically.** Essays, advice and code explanations have no single right answer. Leaderboards rely on human preference votes (e.g. Chatbot Arena) and increasingly on LLM-as-a-judge (MT-Bench, AlpacaEval). Judges are cheap, but they have known biases, e.g. for length or answer position.
- **PPI makes judges usable without bias**, with a few human labels as anchor. But Dorner, Nastl & Hardt (ICLR 2025) showed that at the frontier, where the judge is no better than the models it grades, a judge cannot save more than half the human labels. That is a hard limit on "scalable evaluation".
- **The obvious escape is a committee of judges.** Panels of judges are popular (Verga et al. 2024, "PoLL"). If a committee is worth more than any member, the limit may matter less in practice.
- **Two things could stop a committee:**
  - **Correlated errors.** Judges trained on similar data make the same mistakes, so 32 judges act like a few. Recent papers find panels of 9–32 judges are worth about 2–4 independent votes.
  - **A noisy truth.** In our main data the "truth" is a single crowd vote per pair. If two random people would often disagree, no judge can predict that vote well.
- **Either answer is useful.**
  - "Yes, a committee reaches 2×" would show where the theorem's scope ends in practice.
  - "No, and here is how much is lost to correlated judges versus to the noisy vote" is a clean test of a well-known result, in a setting its authors did not examine.
  - A null result is a valid outcome in this course.

## 3. The key paper: Dorner, Nastl & Hardt (ICLR 2025, oral)

"Limits to scalable evaluation at the frontier: LLM as Judge won't beat twice the data", arXiv [2410.13341](https://arxiv.org/abs/2410.13341).

**In one picture:** 100 human votes plus a judge's verdicts on all other pairs are never worth more than 200 human votes, if the judge is not more accurate than the model being evaluated.

**With symbols** (check theorem numbers against the arXiv version before citing):
- **Saving factor.** τ = Var(human-only estimate from n labels) / Var(best PPI estimate from the same n labels plus judge verdicts on a very large unlabelled pool).
- **Single judge.** τ = 1 / (1 − ρ²), where ρ is the correlation between the judge's verdict and the human label, pair by pair.
- **The bound.** If the judge agrees with the truth no more often than the evaluated model is right, then ρ² ≤ ½, so τ ≤ 2.
  - For a balanced yes/no verdict, ρ = 2a − 1, where a is the agreement rate. ρ² > ½ needs a > about 85%. *(our arithmetic)*
  - This is why agreement rates mislead: 78% agreement sounds good, but even with perfectly balanced, symmetric errors it gives only τ ≈ 1.46.
- **Optimality.** PPI with the optimally tuned weight λ is the best unbiased estimator in this setting, given the judge's score. So no cleverer *unbiased* way of using the same judge score beats it.
- **Scope.**
  - The 2× theorem covers **one binary verdict**. A majority-vote committee is one binary verdict, so it is covered.
  - For graded scores, such as a committee's vote share or learned weights, the paper proves only a weaker, PPI-specific bound.
  - The bound does not apply when the judge is *stronger* than the evaluated model, or when checking an answer is easier than producing it.
  - Stratified or non-random labelling can help, but the bound still holds within each stratum.
- **Their evidence.** On MT-Bench with GPT-4 as the judge, τ "gets close to two in some cases, but consistently stays below that value".

## 4. The estimator: PPI and PPI++

**Setup.** n pairs have a human vote Y ∈ {0, 1} and a judge verdict f. N further pairs have only f. The target θ is the mean of Y, e.g. a win rate.

- **Humans only:** θ̂ = mean of Y over the n labelled pairs. Variance = Var(Y) / n.
- **PPI:** θ̂ = mean_n(Y) + [ mean_N(f) − mean_n(f) ]. In words: the human average, plus a correction for how the judge's average on the labelled pairs differs from its average on all the pairs.
- **PPI++:** θ̂ = mean_n(Y) + λ · [ mean_N(f) − mean_n(f) ], with λ tuned to minimise variance.
  - When N ≫ n, the best λ ≈ Cov(Y, f) / Var(f), the slope of regressing Y on f. This is the classic **control-variate** estimator from simulation.
  - Its variance ≈ (1 − ρ²) · Var(Y) / n, which gives τ = 1 / (1 − ρ²).
- **Committee version.** Make f a vector of 32 verdicts. The best linear combination is the regression of Y on the 32 verdicts, and its variance ≈ (1 − R²) · Var(Y) / n, so τ_committee ≤ 1 / (1 − R²). R² is the share of vote variance the best combination explains.
  - This is the textbook multiple control-variate result. Among LLM-evaluation papers, LACE (arXiv 2608.16210) states it explicitly. MultiPPI (arXiv 2603.27414) implements it.
- **The cost of learning weights.** Weights estimated from the same n labels inflate the variance by about (n − 2) / (n − d − 2) for d judges. That is ≈ 1.48 at n = 100 and ≈ 3.0 at n = 50 with d = 32. Hence cross-fitting, regularisation (ridge), or committees with few parameters (majority vote, vote share, top-k).
- **The noise ceiling** *(our derivation, from the literature review)*. With one human vote per pair, R² ≤ 2A − 1, where A is the probability that two independent voters agree on a pair.
  - Reaching 2× needs R² > ½, so A > 75%.
  - MT-Bench experts agree about 81% of the time once ties are excluded, which gives a ceiling near 2.6×.
  - Anonymous crowd voters are likely noisier.
- **Correlated errors.** The effective number of independent judges is n_eff = k / (1 + (k − 1) r), with r the average error correlation.
  - Example: 5 *independent* judges that are each right 70% of the time give a majority that is right about 84% of the time (Condorcet).
  - With r = 0.5, 32 judges act like fewer than 2.
- **References.** Angelopoulos et al., "Prediction-powered inference", *Science* 2023, arXiv [2301.09633](https://arxiv.org/abs/2301.09633); PPI++: Angelopoulos, Duchi & Zrnic, arXiv [2311.01453](https://arxiv.org/abs/2311.01453).

## 5. Research questions

| | Question | Status in the literature | What we add |
|---|---|---|---|
| **RQ1** | How many human labels does each single judge save (τ per judge)? | Answered for GPT-4 and reward models on MT-Bench and Arena: savings of roughly 5–25%, τ ≈ 1.1–1.3 on average. On MT-Bench, τ stays just below 2 at best. | A baseline over 32 judges of many sizes, many of them base models. Not the contribution itself. |
| **RQ2** | Can a committee beat the best single judge, and reach 2×? | **Open.** Panel papers compare committees on *accuracy*, not on labels saved. Chen et al. (ICML 2026) name it as future work. | The first committee τ on real human votes, compared with the best judge and with 2×. |
| **RQ3** | Do correlated errors (and the noisy vote) limit it? | Answered in direction: panels are worth about 2–4 independent judges. But this is stated as accuracy or effective votes, not labels saved. | The same question in the bound's own unit (R², τ), split into "correlated judges" and "noisy vote". |

The pitch's null hypothesis was H0: τ_committee ≤ τ_best. A draft hypothesis in the course's form, with placeholder thresholds, is in `docs/literature-review.md`, section "Seven changes to lock in".

## 6. Data

### 6.1 Preference Dissection (main dataset)

- **Source.** Li et al. 2024, "Dissecting Human and LLM Preferences", ACL 2024, arXiv [2402.11296](https://arxiv.org/abs/2402.11296).
  - Hugging Face: [`GAIR/preference-dissection`](https://huggingface.co/datasets/GAIR/preference-dissection). **Gated** (log in and accept the terms). **CC-BY-NC-4.0.**
- **Rows.** 5,240 single-turn conversations from Chatbot Arena (2023), each a user query with two answers. "Tie" and "both bad" votes were removed.
- **Columns** (checked 10 Dec 2026 on an open mirror with the same schema; re-check on the official files):
  - `query`
  - `scenario_auto-j`, `scenario_group`
  - `response_1`, `response_2`, each a dict with `content`, `model` and `num_words`
  - `gpt-4-turbo_reference`, a reference answer
  - `preference_labels`, a dict with key `human` plus 32 judge keys. Each value is the string `"response_1"` or `"response_2"`.
  - About 29 properties per response, annotated by GPT-4-Turbo: `basic_response_*`, `errors_response_*`, `query-specific_response_*`, plus query flags such as `clear intent`.
- **The 32 judges.**
  - Two proprietary: `gpt-4-1106-preview` and `gpt-3.5-turbo-1106`.
  - Thirty open, many as both base and chat versions:
    - Llama-2 7/13/70B
    - Mistral-7B (base, instruct v0.1, v0.2)
    - Mixtral-8x7B (named `mistral-8x7b`, base and instruct)
    - Qwen 7/14/72B
    - Yi 6/34B
    - Tulu-2-DPO 7/13/70B
    - Vicuna 7/13B v1.5
    - WizardLM 13B and 70B
    - Zephyr 7B alpha and beta
  - Each label came from comparing the log-probability of "A" against "B", averaged over both answer orders. **Only the binary label is released.**
- **The 20 contestant models (2023 Arena).** Each appears in between 134 and 928 pairs:
  - vicuna-13b 928, koala-13b 881, oasst-pythia-12b 775, gpt-3.5-turbo 775, gpt-4 772, alpaca-13b 695, claude-v1 656
  - RWKV-4-Raven-14B 560, chatglm-6b 544, fastchat-t5-3b 475, palm-2 468, mpt-7b-chat 441, stablelm-tuned-alpha-7b 434, dolly-v2-12b 429
  - vicuna-7b 429, claude-instant-v1 420, llama-13b 335, guanaco-33b 169, gpt4all-13b-snoozy 160, wizardlm-13b 134
  - So per-model win rates can be estimated for most models.
- **Scenario mix.** The data is balanced by design, not representative of Arena traffic: 820 pairs each for "Knowledge-aware" and "Others", and 400 each for Code, Advice, Daily Tasks, NLP Tasks, Creative Writing, Functional Writing, Communication, Exam Questions and Unsafe Queries.
- **Quick facts** (computed 10 Dec 2026 from the open mirror; recompute from the official files):
  - Humans pick `response_1` in 49.8% of pairs.
  - Judge agreement with the human vote ranges from **78.8%** (`gpt-4-1106-preview`) down to **56.7%** (`llama-2-7b`, base).
  - The top five are GPT-4-Turbo, Qwen-72B, Qwen-72B-chat, WizardLM-70B and Tulu-2-DPO-70B, all at 76–79%.
  - Judges of similar size share preferences: similarity is 0.83–0.88 within a size group and 0.74 across groups (from the paper).
- **Earlier informal look (must be disclosed in the preregistration).** Before this repository existed, a rough exploratory check found:
  - no single judge with τ above about 1.35;
  - a plain average of all 32 verdicts no better than the best judge.
  - It was informal and is unverified. Redo it properly.
- **Caveats:**
  - **One anonymous crowd vote** per pair is the truth, and it is noisy.
  - Removing ties selects on the outcome.
  - The scenarios are balanced, so a win rate refers to *this* mix.
  - Some judges (GPT-4-Turbo, the 70B models) are stronger than many 2023 contestants. That is the exempt case of the bound, so split by strength.
  - The property annotations come from an LLM.

### 6.2 MT-Bench human judgments (verification dataset)

- **Source.** Zheng et al. 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", NeurIPS 2023 Datasets & Benchmarks, arXiv [2306.05685](https://arxiv.org/abs/2306.05685).
  - Hugging Face: [`lmsys/mt_bench_human_judgments`](https://huggingface.co/datasets/lmsys/mt_bench_human_judgments). Open, CC-BY-4.0.
- **Splits.** `human` has 3,355 rows of expert votes. `gpt4_pair` has 2,400 rows of GPT-4 verdicts.
  - Columns: `question_id`, `model_a`, `model_b`, `winner`, `judge`, `conversation_a`, `conversation_b`, `turn` (1 or 2).
- **Values** (checked 10 Dec 2026):
  - `winner` in `human` is `model_a`, `model_b` or `tie`: 1,293 / 1,282 / 780.
  - In `gpt4_pair` it also takes `tie (inconsistent)`, meaning GPT-4 changed its verdict when the answer order was swapped: `model_a` 190, `model_b` 1,610, `tie` 220, `tie (inconsistent)` 380.
  - `judge` identifies about 65 experts and authors (e.g. `expert_24`, `author_4`), so you can find items where several experts voted.
- **Content.** 80 questions × 6 models: gpt-4, gpt-3.5-turbo, claude-v1, vicuna-13b-v1.2, alpaca-13b, llama-13b. Two turns each.
- **Use:**
  1. **Pipeline check.** Reproduce GPT-4's single-judge τ. Dorner et al. report it close to but below 2. Zhou et al. report about 12% savings averaged over model pairs. Report both views.
  2. **Noise ceiling.** Estimate the agreement A between two experts on the same item, and from it the R² ceiling (section 4).
- **Limit.** There is only one judge (GPT-4), so MT-Bench is not a committee test unless new judges are run (not planned).

## 7. Ground truth and how τ is measured

- **Estimand** (to be fixed in the preregistration). For example: for each contestant model, its win rate is the share of its pairs where the human vote prefers its answer, computed over all its pairs in the dataset.
- **"Truth"** is that number computed from **all** human votes in the dataset.
- **The experiment:**
  1. Hide all human votes except a random n (e.g. 50 / 100 / 200 / 500).
  2. Estimate the target three ways:
     - (a) humans only;
     - (b) PPI++ with each single judge;
     - (c) each committee rule.
  3. Repeat at least 1,000 times.
  4. Compute τ = Var(a) / Var(b or c), plus bias and interval coverage.
- **Why random subsets, repeated?** One draw is one lucky or unlucky exam. τ is about the *spread* of the estimate over many draws, and you can only see that spread by repeating. Using all labels at once leaves nothing to compare with.
- **Finite pool.**
  - If you label a share π of the pool, the saving cannot exceed 1/π. For example, labelling 200 of 1,000 pairs turns a "2×" committee into 1.67×.
  - So compare with 2 using the **unlimited-pool τ = 1/(1 − R²)**, with R² estimated by cross-validation, as the primary number.
  - Report the resampled τ as secondary.

## 8. Planned analysis (draft, to be fixed in the preregistration)

0. **Data.** Download, validate and tidy. Write estimators with statistical unit tests on simulated data (see `CLAUDE.md`, section 3).
1. **Pipeline check** on MT-Bench with GPT-4.
2. **RQ1.** ρ², and τ both by formula and resampled, for each of the 32 judges. Relate τ to judge size and type (base or chat, open or proprietary).
3. **RQ2.** Pre-specified committee rules:
   - majority vote;
   - vote share (the fraction of the 32 judges preferring `response_1`);
   - top-k judges by agreement on the labelled pairs;
   - one judge per size group;
   - cross-fitted ridge or logistic weights. **Linear first.**

   Compare each against the best single judge picked on the same labels, with the hindsight-best judge as a reference, over the n grid.
4. **RQ3:**
   - cross-validated R² as judges are added, in greedy and in random order;
   - correlations between judges' errors given the human vote;
   - n_eff;
   - the noise ceiling from MT-Bench's A;
   - a split by strength: battles involving GPT-4, Claude or GPT-3.5 versus battles among small open models.
5. **Robustness:** coverage, scenario groups, and the sensitivity of the conclusions to n.

## 9. What the literature predicts (inference)

- The best single judge reaches about 1.1–1.4×.
- Majority vote and vote share are no better than the best judge.
- A cross-fitted committee gains maybe 5–15% at n ≥ 200, and nothing at n ≤ 100.
- No committee reaches 2×, except perhaps in battles where the judges outclass the contestants.

The most useful contribution is **splitting the shortfall**:
- the part caused by correlated judges, which more diverse judges could fix;
- the part caused by single noisy votes, which only better gold labels can fix.

The main way to get a *false* "yes" is to leave labels uncounted, fit weights on the labels that score them, or include battles where the judges outclass the contestants.

## 10. Open decisions for the team (before 18 Dec)

- The exact estimand: which models, whether win rates are pooled or per model, and the scenario mix.
- The list of committee rules, and the threshold for "beats the best judge" (e.g. 15%).
- The n grid, the number of repetitions, and the interval method (bootstrap or normal).
- The primary τ definition: unlimited-pool or resampled.
- The definition of the strength split.
- How to treat MT-Bench ties.
- The wording of the disclosure line about the earlier informal look.
- Who does what among the four students.
- Check the appendices of three possibly overlapping papers: DIAL ([2609.31215](https://arxiv.org/abs/2609.31215)), ANCHOR ([2609.19599](https://arxiv.org/abs/2609.19599)) and APTE ([2612.10590](https://arxiv.org/abs/2612.10590)).

## 11. Dates and deliverables

- **Fri 18 Dec 2026.** `README.md` (question, dataset, scope, GitHub URL) agreed with the TA, submitted on ILIAS and in this public repository. The topic is locked.
- **Before any confirmatory analysis.** A one-page `docs/preregistration.md`: question, hypothesis, data source, planned analysis, and **what result would prove us wrong**.
- **11 Jan – 5 Feb 2027.** Weekly TA meetings: about 3 minutes of progress and 1 minute of outlook, using the course template.
- **Report deadline 8 Feb 2027** (from the course setup; confirm on ILIAS). The last commit before the deadline is graded, tagged `submission`.
- **Slides PDF.** `group32_presentation.pdf`, at most 10 slides, due about a week after the report. The course states this date inconsistently, so confirm it on ILIAS.
- **Defence, 15–17 Feb 2027.** A 10-minute talk in which everyone speaks, then 10 minutes of questions on any part, including the code. Grades are individual.

## 12. Reading list (priority order)

1. Dorner, Nastl & Hardt 2025: the bound. [2410.13341](https://arxiv.org/abs/2410.13341). Read in full.
2. PPI ([2301.09633](https://arxiv.org/abs/2301.09633)) and PPI++ ([2311.01453](https://arxiv.org/abs/2311.01453)): the estimator.
3. Li et al. 2024, Preference Dissection: the data. [2402.11296](https://arxiv.org/abs/2402.11296)
4. Zheng et al. 2023, MT-Bench: the second dataset. [2306.05685](https://arxiv.org/abs/2306.05685)
5. Chen et al. 2026 (ICML): PPI++ on single-vote Arena win rates, the closest template. It names multi-judge weighting as future work. [2601.05420](https://arxiv.org/abs/2601.05420)
6. Zhou, Song & Zanette 2025 (ICML): control variates and savings on Arena and MT-Bench. [2502.10563](https://arxiv.org/abs/2502.10563)
7. Cowen-Breen et al. 2026, MultiPPI (ICLR): PPI over several sources with learned weights. [2603.27414](https://arxiv.org/abs/2603.27414)
8. Kohli 2026 ([2605.29800](https://arxiv.org/abs/2605.29800)) and Li, Yu & Li 2026 ([2609.21277](https://arxiv.org/abs/2609.21277)): correlated judge errors (RQ3).
9. Han & Kim 2026: five judges on single-vote Arena battles. [2611.04090](https://arxiv.org/abs/2611.04090)
10. Verga et al. 2024, PoLL: panels of judges. [2404.18796](https://arxiv.org/abs/2404.18796)
11. Eyre & Madras: PPI++ can be fragile with few labels. [2411.12665](https://arxiv.org/abs/2411.12665)
12. For context: StratPPI ([2406.04291](https://arxiv.org/abs/2406.04291)), AutoEval Done Right ([2403.07008](https://arxiv.org/abs/2403.07008)), LACE ([2608.16210](https://arxiv.org/abs/2608.16210)), "When Majority Vote Hurts" ([2612.11523](https://arxiv.org/abs/2612.11523)), "Calibrate, Don't Curate" ([2605.09702](https://arxiv.org/abs/2605.09702); some of its numbers look doubtful, see the review).

## 13. Glossary

- **Judge / verdict.** An LLM asked which of two answers is better, and its answer.
- **Human vote, or gold label.** A person's choice for the same pair. Here it is the "truth", although it is noisy.
- **Win rate.** The share of a model's pairs in which its answer is preferred.
- **PPI / PPI++.** Combine many judge verdicts with a few human labels to get an unbiased, more precise estimate. PPI++ tunes the weight λ.
- **Control variate.** A cheap quantity, correlated with the expensive one, whose known average is used to reduce variance. PPI++ is one.
- **Saving factor τ.** How many times more human labels you would need without the judge for the same precision.
- **ρ, R².** The correlation between one judge and the human vote; the share of vote variance explained by the best combination of judges.
- **Cross-fitting.** Fit on some folds and evaluate on the others, then rotate. This stops a model from grading its own homework.
- **n_eff.** How many independent judges a correlated panel is worth.
- **Coverage.** How often a "95%" interval really contains the truth.
- **Estimand.** The exact quantity being estimated, fixed in advance.
- **Base vs chat model.** A model before vs after fine-tuning to follow instructions.
