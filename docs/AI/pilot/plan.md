# Plan: an AI-only pilot of the committee project

24 Dec 2026. Marco gave the go at 14:20 and chose to use all pairs.

**What this is.** Claude does the whole project alone, from the preregistration to a draft report. It is a rehearsal: it shows how far an AI gets and where the problems are. It is not the group's submission.

## Done means

1. One command rebuilds every number and figure from the raw data.
2. All tests pass, including tests on made-up data where the right answer is known.
3. GPT-4's published result on MT-Bench is reproduced, or the gap is explained.
4. The preregistered question has an answer with a confidence interval.
5. A second agent, which hasn't seen the code, gets the same main numbers with its own code.
6. There is a 4-page draft report, a one-page summary, and a log of everything tried, including what failed.

## Fixed rules

- **All 5,240 pairs are used.** The first draft kept half of them sealed for a later test by the group. Marco chose all pairs, for more precise results.
- **Preregistered analysis first**, as written in the README. Extras come later and are labelled exploratory.
- **The main comparison doesn't change:** the ridge committee against the best single judge, both chosen on other models' pairs.
- **No number is typed by hand.** The report reads each one from a results file.
- **Every reference is opened**, and the sentence that supports the claim is noted.
- **Changes made after seeing results are logged**, with the numbers before and after.
- No new LLM judges, no paid services, no raw data in git. Everything goes to the branch `ai-pilot`, never to `main`.

## Steps

| Step | Work | Must hold before going on |
|---|---|---|
| 1. Method on made-up data | PPI++ with one judge and with committees | No bias. τ matches 1/(1 − ρ²). 95% intervals contain the truth about 95% of the time. A committee that is no better gets called better at most 5% of the time. |
| 2. Data | Download and check | 5,240 pairs, 32 judges, 20 models |
| 3. Known answer | GPT-4 on MT-Bench | Agrees with Dorner et al. (2025) |
| 4. Preregistered analysis | Exactly as in the README | Results saved with date and code version |
| 5. Why | Correlated errors, noise in the human vote | Each explanation has its own measurement |
| 6. Extras | The list below, until the time is used up | Labelled exploratory |
| 7. Attack | Separate agents recompute the main numbers, look for leaks and mistakes, and check the references | Every finding is fixed or reported |
| 8. Write | Report, figures, summary | Every number traced to a file |

## Extras, most useful first

1. What it would take to reach 2×: better judges, more independent judges, or more human votes per pair.
2. Answer length as a judge: does counting words do as well as an LLM?
3. How many judges are worth adding, and whether mixing model families helps.
4. What the weights cost when they are learned from the same 50 to 200 labels.
5. Where committees help: by type of question, and by how strong the compared models are.

## When it stops

- The same check fails three times: stop that part, write down why, go on with the rest.
- A choice belongs to the group (new data, money): ask Marco.
- Usage runs out: everything is saved after each step, and the work resumes later.

## What the group needs to do

- Record the pilot in the analysis log and in the AI statement of the report.
- If the question changes afterwards, say in the report that a pilot came first. No untouched votes are left in this dataset, so a new idea needs new data for a clean test.
