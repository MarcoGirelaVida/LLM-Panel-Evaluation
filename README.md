# Can a Committee of Weak LLM Judges Beat Twice the Data?

Data Literacy project, University of Tübingen, winter term 2026/27, group 32.
Repository: https://github.com/MarcoGirelaVida/LLM-Panel-Evaluation

## Question

Chatbot answers to open-ended questions are evaluated with human votes, which are slow and expensive, or with an LLM acting as a judge, which is cheap but biased. **Prediction-powered inference** (PPI) combines the two: the judge labels every answer pair, and a few human labels correct its bias. We measure what the judge is worth with the **saving factor τ**: τ = 2 means each human label counts double.

Dorner, Nastl & Hardt (ICLR 2025) proved that a single judge that is no more accurate than the model it grades gives τ ≤ 2.

**Main Question: can a committee of weak LLM judges save more human labels than the best single judge, and even beat 2×?**

## Hypothesis

A committee of LLM judges saves more human labels than the best single judge: **τ_committee > τ_best** (null hypothesis H0: τ_committee ≤ τ_best).

We also report whether any committee reaches τ ≥ 2, and whether correlated errors between judges limit committees.

## Data

- **Preference Dissection** (Li et al., ACL 2024; Hugging Face `GAIR/preference-dissection`, CC-BY-NC-4.0). This is our main dataset.
  - 5,240 Chatbot Arena answer pairs.
  - Each pair has one human vote and the verdicts of 32 LLM judges.
- **MT-Bench human judgments** (Zheng et al., 2023; `lmsys/mt_bench_human_judgments`, CC-BY-4.0). We use it to verify our pipeline.
  - 3,355 expert votes and 2,400 GPT-4 verdicts.
  - We reproduce Dorner et al.'s single-judge result on it.

Raw data is not committed, because of the licence.

## Planned analysis

1. **Ground truth.** A model's win rate computed from all human votes.
2. **Saving factor.**
   - Hide all but n human labels (n = 50, 100, 200).
   - Estimate the win rate with PPI++, using one judge or a committee.
   - Repeat 1,000 times. τ = variance of the human-only estimate / variance of the PPI++ estimate.
   - We also compute τ = 1/(1 − R²), from how well the judges predict held-out human votes.
3. **Verification.** Reproduce GPT-4's τ on MT-Bench first.
4. **Single judges (baseline).** Compute τ for each of the 32 judges.
5. **Committees.**
   - Voting: majority vote, average vote, and learned weights (ridge regression; our primary committee).
   - Members: the top k judges (k = 3, 5, 16, 32), one judge per model family, or random judges as a reference.
6. **No cheating.** Committee members, weights and the "best single judge" are chosen only on pairs from other models, so no human label is used twice.
7. **Correlated errors.** Correlations between the judges' errors, and how R² grows as judges are added.

## What would prove us wrong

The hypothesis is wrong if the primary committee does not save more labels than the best single judge. That means the 95% bootstrap confidence interval of τ_committee / τ_best includes 1 or lies below it.

A null result is a valid outcome, and we will report it as one.

## Scope

- **We use** the 32 existing judges' verdicts. We make no new LLM calls.
- **We estimate** per-model win rates.
- **Out of scope:** model rankings (Elo), and choosing which pairs to label.
