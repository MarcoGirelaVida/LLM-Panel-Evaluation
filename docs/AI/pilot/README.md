# AI-only pilot: can a committee of weak LLM judges save more votes than the best one?

This is a rehearsal of group 32's Data Literacy project, done by an AI alone. It is **not** the
group's submission. The question, the hypothesis and the planned analysis come from the
preregistration (`README.md` of this repository). The rules of this pilot are in `plan.md`, and
everything that was tried, including what failed, is in `log.md`, both next to this file.

## Run it

```
pixi install
pixi run data            # downloads the raw data and checks it
pixi run test            # quick tests, all on made-up votes
pixi run check-method    # step 1: does the method find the right answer in made-up worlds?
pixi run known-answer    # step 3: GPT-4 on MT-Bench, compared with Dorner et al. (2025)
pixi run preregistered   # step 4: the preregistered analysis
pixi run rehearsal       # the same as step 4 on a made-up dataset
```

The data files go into `data/raw/` and are never committed:

| File | Source |
|---|---|
| `preference_dissection.parquet` | `GAIR/preference-dissection` on Hugging Face (accept the terms first) |
| `mtbench_human.parquet`, `mtbench_gpt4_pair.parquet` | `lmsys/mt_bench_human_judgments` on Hugging Face |

## Where things are

| File | What it does |
|---|---|
| `src/judgecommittee/estimators.py` | Human average, PPI++, saving factor τ |
| `src/judgecommittee/votes.py` | The table of votes, and turning pairs around |
| `src/judgecommittee/committees.py` | Best single judge, majority, average, ridge |
| `src/judgecommittee/evaluate.py` | "No cheating" evaluation, gain, bootstrap interval |
| `src/judgecommittee/analysis.py` | The preregistered steps, one function each |
| `src/judgecommittee/simulate.py` | Made-up votes with a known structure |
| `src/judgecommittee/data.py` | Loading and checking the data |
