# AI-only pilot: can a committee of weak LLM judges save more votes than the best one?

This is a rehearsal of group 32's Data Literacy project, done by an AI alone. It is **not** the
group's submission. The question, the hypothesis and the planned analysis come from the
preregistration (`README.md` of this repository). The rules of this pilot are in `plan.md`, and
everything that was tried, including what failed, is in `log.md`, both next to this file.

**Start here:** `report/pilot/summary.md` (one page), then `report/pilot/report.pdf` (the 4-page draft) and
`report/pilot/followup.pdf` (two more studies, 3 pages), or open the control panel with `pixi run panel` (manual: `docs/panel.md`).

| Study | Question | Plan |
|---|---|---|
| 1 | The preregistered one: 32 judges or the best one? | `plan.md` |
| 2 | More questions for one judge, or more judges? (new data) | `plan-2.md` |
| 3 | One judge of today against the 32 judges of 2023 | `plan-3.md` |

## Run it

```
pixi install
pixi run data            # downloads the raw data and checks it
pixi run test            # quick tests, all on made-up votes
pixi run panel           # the control panel, in the browser
pixi run panel-demo      # the same with made-up votes, needs no data

pixi run check-method    # step 1: does the method find the right answer in made-up worlds?
pixi run known-answer    # step 3: GPT-4 on MT-Bench, compared with Dorner et al. (2025)
pixi run preregistered   # step 4: the preregistered analysis
pixi run robustness      # the main comparison with one choice changed at a time
pixi run repeat-runs     # computes the runs saved in the panel again and compares them
pixi run more-questions  # study 2, from the saved answers of the judges
pixi run modern-judge    # study 3, from the saved answers of Claude Opus
pixi run report-files    # the numbers, tables and figures of the two draft reports
```

The data files go into `data/raw/` and are never committed:

| File | Source |
|---|---|
| `preference_dissection.parquet` | `GAIR/preference-dissection` on Hugging Face (accept the terms first) |
| `mtbench_human.parquet`, `mtbench_gpt4_pair.parquet` | `lmsys/mt_bench_human_judgments` on Hugging Face |

To build the PDFs, run a LaTeX program on `report/pilot/report.tex` and `followup.tex` from inside that folder. We used `pdflatex` and `bibtex`.

## What to read

| File | What it is |
|---|---|
| `plan.md`, `plan-2.md`, `plan-3.md` | The rules of the three studies, each written before its comparison, with dated corrections |
| `log.md` | Everything that was tried, what failed, and what the AI got wrong |
| `theory.md` | Short proofs, for example why a yes/no judge needs 82.8% agreement |
| `references.md` | What each cited paper says, and how close others came to our question |
| `ci.yml` | Automatic checks for GitHub. A person has to move it to `.github/workflows/` |

## Where the code is

| File in `src/judgecommittee/` | What it does |
|---|---|
| `estimators.py` | Human average, PPI++, saving factor τ |
| `votes.py`, `data.py` | The table of votes; loading and checking the data |
| `committees.py`, `evaluate.py`, `analysis.py` | The preregistered analysis, written to be read |
| `setup.py`, `rules.py`, `engine.py` | One experiment as a list of settings; the voting rules; a fast engine for the panel. Tests check that it gives the same numbers |
| `same_votes.py` | What if the committee must learn from the same few votes? |
| `extras.py` | Checklist, layout and opponent as extra information |
| `more_questions.py`, `modern_judge.py` | Studies 2 and 3 |
| `experiments.py`, `studies.py` | The experiments of the panel |
| `theory.py` | The formulas of `theory.md` |
| `simulate.py` | Made-up votes with a known structure |
| `panel/` | The control panel: a small server and the web page |

To add a voting rule, a setting or an experiment, see "Add your own ideas" in `docs/panel.md`.
