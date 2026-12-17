# AGENTS.md

Instructions for any AI coding agent working in this repository (Claude Code, Codex, Cursor and others read this file). Read this file fully at the start of every session. Keep it short and current. When something here changes, update it in the same pull request.

## 1. What this project is

This is the course project of group 32 in **Data Literacy** (University of Tübingen, winter term 2026/27). The team has four students. Working title: **"Can a committee of weak LLM judges beat twice the data?"**

In plain words: chatbots are compared by asking people which of two answers is better. People are slow and expensive, so cheap LLM "judges" are used instead, but judges are biased. Prediction-powered inference (PPI) uses a few human votes to correct the judge's bias. The result is still unbiased, but more precise than the humans alone would give. Dorner, Nastl & Hardt (ICLR 2025) proved that **one** judge that is no more accurate than the models it grades can at most halve the number of human votes you need ("twice the data"). We test whether a **committee** of many weak judges (32 in our main dataset) saves more human votes than the best single judge, and whether it gets near or past that factor of two. We also measure how much two things hold it back: judges making the same mistakes, and a single noisy human vote used as the truth.

Read these next, in this order:
1. `docs/AI/project-brief.md`: motivation, the maths in plain words, data, planned design, open decisions, dates.
2. `docs/AI/literature-review.md`: what is already published, how novel this is, what results to expect.
3. `README.md`: **the preregistration (committed 18 Dec 2026). It fixes the hypothesis and the analysis plan.**
4. `docs/AI/analysis-log.md`: what has been tried so far.

## 2. Current status (keep this section up to date)

- **10 Dec 2026:** the pitch is done. Nothing has been analysed in this repository yet. An informal look at the main dataset was done earlier, outside the repo (see the brief, section 6). The preregistration must disclose it.
- **Next deadline: Fri 18 Dec 2026.** By then this repository must be public and hold a `README.md` with the question, dataset, scope and repository URL, agreed with the TA and also submitted on ILIAS. The topic is locked from then on.
- **17–18 Dec 2026:** `README.md` written; it is the preregistration. Once it is committed, its hypothesis, planned analysis and "what would prove us wrong" are fixed. Any change needs a log entry and must be explained in the report.

## 3. This is an AI-first project

Most code in this repository is written by AI agents (you), directed and reviewed by the students. That makes you responsible for engineering quality. Set up, without waiting to be asked, whatever keeps the code correct, reproducible and easy to review, and keep it working. Use light tooling suited to a four-person, two-month course project. Don't build platform engineering.

**Set up in the first session (one PR), then maintain.** As of 10 Dec 2026 none of this exists yet: only an empty `pixi.toml` (conda-forge, `linux-64`) and a `.gitattributes` rule for `pixi.lock`. The commands below are the targets to create, not commands that work today.
- **Environment:** managed with **pixi** (team decision, 10 Dec 2026; not uv). `pixi.toml` pins Python 3.11+ and all dependencies (conda-forge first, `[pypi-dependencies]` for anything only on PyPI, plus the local `judgecommittee` package as an editable install). Commit `pixi.lock`. `pixi install` gets a working environment.
- **Task runner:** pixi tasks in `pixi.toml`: `pixi run lint`, `pixi run typecheck`, `pixi run test`, `pixi run data` (downloads data, needs `HF_TOKEN`), and `pixi run reproduce` (regenerates every number and figure in `results/` and the report from raw data).
- **Lint and format:** `ruff` (lint + format), configured in `pyproject.toml`. `pyproject.toml` holds only package metadata for `src/judgecommittee` and tool config (ruff, type checker, pytest), not the environment.
- **Types:** type hints on everything in `src/`, checked by `mypy` or `pyright` in strict-ish mode for `src/` only. Notebooks and scripts are exempt.
- **Tests:** `pytest` with coverage reporting.
  - Every estimator in `src/` gets tests before it is used for results.
  - Statistical code needs **statistical tests**, not just "does it run" tests. On simulated data with a known truth, check:
    - unbiasedness (the mean over many runs is within Monte Carlo error of the truth);
    - variance matching theory, e.g. single-judge PPI++ variance ≈ (1 − ρ²) · Var(Y) / n when the unlabelled pool is large;
    - confidence-interval coverage close to the nominal level.
  - Fix the seeds so tests are deterministic. Mark slow simulations `@pytest.mark.slow` and keep the default test run under about 1 minute.
  - Property-based tests (`hypothesis`) are welcome for data-processing functions.
- **Pre-commit:** `pre-commit` hooks for ruff, basic file checks, and `nbstripout`, so notebook outputs never get committed.
- **CI:** a GitHub Actions workflow (using `prefix-dev/setup-pixi`) running lint, typecheck and tests on every push and pull request. CI cannot download the gated dataset, so tests use small **synthetic fixtures** generated in code. Never commit real rows (licence, section 5).
- **Data validation:** loaders check the schema and basic invariants and fail loudly. Examples: 5,240 rows; every label is `response_1` or `response_2`; 32 judges plus `human`; no missing labels.
- **Reproducibility:** every number and figure the report uses is produced by a script from raw data, with a fixed seed, and written to `results/`. Never paste numbers by hand into the report.

**How changes are made:**
- One topic per branch and pull request, kept small enough for a student to review in about 15 minutes. CI must be green before merging.
- **A student reviews and merges every PR. You never merge your own.** In the defence, each student is examined individually on any part of the code, so every student must be able to explain every line. Write code for that reader:
  - simple and explicit beats clever;
  - each module opens with a short docstring saying what it does and why;
  - non-obvious statistics gets a comment in plain words plus the formula or paper section it implements.
- Each PR description says: what changed, why, how it was tested, and anything you are unsure about.
- Add an entry to `docs/AI/analysis-log.md` in the same PR (section 4).
- Keep commits attributed to the AI tool that wrote them (e.g. a `Co-Authored-By` line), so the team can write the AI statement later.
- Review your own diff before asking for review: run `pixi run lint`, `pixi run typecheck` and `pixi run test`, and reread it for statistical mistakes (section 6).

## 4. Course rules (non-negotiable)

- **Preregistration first.** No confirmatory analysis before the preregistration (`README.md`) is committed. Exploratory work is allowed, but label it exploratory in code, the log and the report. If the analysis departs from the preregistration, log where and why. The report must say so too.
- **Analysis log** (`docs/AI/analysis-log.md`, newest entry first): what was tried, what failed, and **what an AI tool got wrong and how it was caught**. Be honest about your own mistakes; this log is shared with the TA.
- **AI statement:** the report must list every AI tool, model and version, how it was accessed, who used it, for what, and how its output was checked. Record in the log which model you are when you contribute.
- **Start simple:** try a linear model or plain baseline before anything fancier. More methods do not mean a better grade.
- **Originality:** code is checked for originality. Copy no notebooks from Kaggle or elsewhere. Cite any borrowed snippet in a comment.
- **Report:** course LaTeX template, main text at most 4 pages (Abstract, Introduction, Methods, Results, Discussion/Limitations). The AI statement, contributions, references and appendix go on extra pages. The file is named `group32_report.pdf`. The graded version is the last commit before the report deadline, tagged `submission`.
- **Data:** use only data we are allowed to use, under its licence (section 5).

## 5. Data and secrets

- **Preference Dissection** (main data), Hugging Face `GAIR/preference-dissection`: **gated, licence CC-BY-NC-4.0.**
  - Each person logs in on huggingface.co, accepts the dataset terms, and creates a **read-only** token.
  - Code reads it from the environment variable `HF_TOKEN`. Never print, log or commit it.
  - Use the official repository. An unofficial ungated mirror exists, but don't build on it.
  - The repo is public: **commit download scripts and derived summary statistics only, never raw rows.**
- **MT-Bench human judgments** (verification data), `lmsys/mt_bench_human_judgments`: open, CC-BY-4.0.
- `data/` is git-ignored. Raw downloads go to `data/raw/`, processed tables to `data/processed/`.
- Column names, label values and quirks of both datasets are in `docs/AI/project-brief.md`, section 6.

## 6. Statistical rules for this project (easy to get wrong)

- **Count every human label.** A label used anywhere (picking the best judge, fitting committee weights, tuning λ) counts towards the budget n.
- **Never fit and evaluate on the same labels.** Fit committee weights, the choice of best judge, and λ with K-fold cross-fitting, or on pairs of other models. With 32 judges and n = 100 labels, learned weights fitted in-sample inflate the variance by about 1.5× (factor (n − 2)/(n − d − 2)).
- **Baseline:** compare against the best single judge **picked with the same n labels** (realistic). Report the hindsight-best judge only as a reference.
- **Fixed estimand:** fix the estimand in the preregistration (e.g. each contestant model's win rate against the human votes) and don't change it after seeing results.
- **Simulations:** at least 1,000 repetitions, fixed seeds, and report the Monte Carlo error.
- **Coverage:** always report interval coverage next to interval width. PPI++ can be fragile with few labels.
- **Strength split:** keep battles where judges clearly outclass the contestants (e.g. those involving GPT-4) separate. The 2× bound does not cover them.

## 7. Working with the team

- The students make research decisions: question, hypotheses, thresholds, which committee rules. Offer options with a recommendation and don't decide silently. Implementation choices are yours: say what you chose and why in the PR.
- Explain in plain words, with a concrete example first and the formula after.
- **Never invent numbers, papers or citations.** Check every citation against its source. The arXiv IDs in `docs/AI/literature-review.md` were checked on 10 Dec 2026. Most 2026 papers there are unreviewed preprints.
- Mark anything you haven't verified as unverified.

## 8. Repository layout (proposed; update when it changes)

```
README.md             course README and preregistration
AGENTS.md             this file (agent instructions; Claude Code, Codex and others read it)
pixi.toml, pixi.lock  environment and tasks
pyproject.toml        package metadata + ruff/type-checker/pytest config
.pre-commit-config.yaml, .github/workflows/ci.yml
docs/AI/              project-brief.md, literature-review.md, analysis-log.md
docs/notes.md         informal meeting notes
data/                 git-ignored: raw/, processed/
src/judgecommittee/   data.py (load + validate), estimators.py (classical, PPI, PPI++, committee),
                      committees.py (majority, vote share, top-k, cross-fitted ridge), simulate.py
scripts/              download_data.py, one run_*.py per result
notebooks/            exploratory only, numbered, outputs stripped
results/              small CSVs and figures used by the report
report/               LaTeX: Report_Template.tex (course template, NeurIPS 2026 style; becomes the report),
                      neurips_2026.tex/.sty (style + its usage guide); build output in report/build/ (git-ignored)
tests/                unit and statistical tests with synthetic fixtures
```
