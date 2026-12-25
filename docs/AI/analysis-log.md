# Analysis log

Course rule: record what was tried, what failed, and what AI tools got wrong and how it was caught. This log is shared with the TA. Newest entry first. Label each entry **exploratory** or **confirmatory** (confirmatory only after `docs/preregistration.md` is committed).

## Template

### YYYY-MM-DD: short title
- **Who:** student name(s); AI tool and model (e.g. "Claude Code, <model name and version>"), if any
- **Type:** exploratory / confirmatory
- **Goal:**
- **What was done:** (link the PR)
- **Result:** (link files in `results/`)
- **Dead ends / what failed:**
- **AI mistakes caught:** what the tool got wrong, and how it was noticed
- **Deviation from the preregistration:** none / what and why
- **Next:**

---

### 2026-12-25, morning: a next question, checked and dropped (pilot, branch `ai-pilot`)
- **Who:** Claude Code (cloud), model Claude Opus 5.6
- **Type:** exploratory
- **Goal:** find out if "one judge that says more, or more judges that say little, at the same price" is worth a study
- **What was done:** a full literature search before any plan (`docs/AI/pilot/literature.md`, "Checked and dropped"), and one more look at the data of study 7 (`scripts/explore_one_mark.py`)
- **Result:** dropped. Others have compared both sides (closest: MAPLE, Findings of ACL 2026). If every member of the committee gives one mark for helpfulness instead of a yes or no, the lead of the single judge is gone in 2024 (−0.4%, 95% interval −0.9 to 0.1) and small in 2025 (0.8%, 0.1 to 1.4). File: `results/new_chatbots/one_mark.json`
- **Dead ends / what failed:** no public data found for a fair test
- **AI mistakes caught:** in the unplanned part of study 7, "only who is better" was the sign of the average mark and not the judge's own verdict. The lead of the single judge is 2.4% and 1.0%, not 4.1% and 1.8%. Noticed because a second script gave another number. The main results of study 7 don't change
- **Deviation from the preregistration:** not part of it
- **Next:** no further study with these judges. Study 1, limited by study 7, is the story

### 2026-12-25: the preregistered question on newer chatbots (pilot, branch `ai-pilot`)
- **Who:** Claude Code (cloud), model Claude Opus 5.6; one separate agent of the same model as checker
- **Type:** two main comparisons fixed in a plan before any judge was compared with a human vote in these data; the rest is exploratory
- **Goal:** does the committee still beat its best judge with chatbots of 2024 and 2025 and newer judges?
- **What was done:** `docs/AI/pilot/plan-7.md`, `src/judgecommittee/new_chatbots.py`, `scripts/run_new_chatbots.py`, `scripts/explore_new_chatbots.py`. Data: judges' marks by Kargi & Salinas (`kbora/SoftElo`, CC BY 4.0)
- **Result:** yes, but by little: +0.9% per vote in 2024 (97.5% interval 0.6 to 1.3), +1.7% in 2025 (1.0 to 2.5). With all marks of every judge +2.6% (2.0 to 3.2) and +1.5% (0.8 to 2.2). Files in `results/new_chatbots/`
- **Dead ends / what failed:** "fewer judges" does not explain the small gain
- **AI mistakes caught:** expected 2 to 6%; one interval at the wrong level (caught by the checker)
- **Deviation from the preregistration:** not part of it (other data)
- **Next:** one judge that says more against more judges that say little, at the same price. Needs a full literature search first (done, and dropped: see the entry above)

### 2026-12-25: three more studies of the pilot, checked against the literature (branch `ai-pilot`)
- **Who:** Claude Code (cloud), model Claude Opus 5.6. Reader agents of the same model were the judge in study 5, three separate agents the checkers, one more played a beginner in the panel
- **Type:** three new questions, each with a plan and its main comparisons fixed first; the rest is exploratory
- **Goal:** get more out of the judges without adding more of them
- **What was done:** `docs/AI/pilot/plan-4.md` to `plan-6.md`, `docs/AI/pilot/literature.md`, `report/pilot/ideas.pdf`, a Start page and a simple view in the panel
- **Result:** judges choose the pairs: +2.3% per vote (97.5% interval 1.5 to 3.1). A judge of AI agents reads the person instead of the agent: not clear, +1.6% (−0.7 to 4.0). A head start from the judges: error 1.78 times smaller (1.26 to 2.51), but the strongest chatbot is hurt.
- **Dead ends / what failed:** study 6 repeats a known idea. None of the three is a contribution of its own
- **AI mistakes caught:** in study 5 the judge had read text that was written after the person's click, in 609 sessions. A checking agent found it, and the "clear" result (+3.6%) was gone after the repair. A limit in the theory was claimed too broadly. The literature was searched after the studies, not before; the student who started the pilot pointed this out
- **Deviation from the preregistration:** not part of it
- **Wrong claim, corrected the same night:** the AI recommended "do old votes still help when a stronger chatbot arrives?" as untested. It is tested in an appendix (Conformal Elo, B.5) of a paper that the AI had read only in part. Found by a second literature check before any experiment was run
- **Next:** the question of study 1 on newer chatbots, with the public judge scores of Conformal Elo (`literature.md`)

### 2026-12-24: AI-only pilot of the whole project (branch `ai-pilot`)
- **Who:** started by one team member; Claude Code (cloud), model Claude Opus 5.6, did all the work, with three separate agents as checkers
- **Type:** the preregistered analysis (confirmatory) and extras (exploratory), as a rehearsal. The group has not reviewed it.
- **Goal:** see how far an AI gets alone, and find the problems early
- **What was done:** `docs/AI/pilot/` (plan, log, maths, references), `src/judgecommittee/`, a control panel (`docs/panel.md`), and a draft report with a one-page summary (`report/pilot/`)
- **Result:** the ridge committee makes 100 human votes worth 139 (134 to 144), the best single judge 127. Gain +8.9% (5.9% to 12.0%). Twice the data is not reached. Files in `results/preregistered/` and `results/runs/`.
- **Dead ends / what failed:** majority of all 32 judges (worse than the best judge), answer length as a judge, a fitted curve for endless judges. All in the pilot log.
- **AI mistakes caught:** used the votes of MT-Bench's authors (caught by comparing with the published figure); wrong comparison with human experts, wrong setup in three panel experiments, "saves 9% more votes" (caught by a separate checker). Full list in the pilot log.
- **Deviation from the preregistration:** none in the main test. Details that the README leaves open (at least 400 pairs, penalty 100, geometric mean, type of interval) were fixed in the pilot log before the main analysis. The README doesn't mention the informal look of 10 December.
- **Next:** the group decides what to redo. All 5,240 pairs have now been seen, so a new idea has no untouched votes left.

### 2026-12-24, evening: two follow-up studies of the pilot (branch `ai-pilot`)
- **Who:** Claude Code (cloud), model Claude Opus 5.6. Reader agents (Claude Haiku 5.5, Sonnet 5.6, Opus 5.6) were the judges, two separate agents the checkers
- **Type:** two new questions, each with a plan and its two main comparisons fixed before the judges were compared with people; the rest is exploratory
- **Goal:** is it better to ask one judge more questions, or to ask more judges? And does one judge of today replace the 32 of 2023?
- **What was done:** `docs/AI/pilot/plan-2.md` and `plan-3.md`, `report/pilot/followup.pdf`
- **Result:** study 2 (599 pairs of MultiPref): a checklist makes each vote worth 4.2% more (97.5% interval 1.7 to 6.7); more questions against more judges is not clear (+1.5%, -2.8 to 6.0). Study 3 (1,500 pairs of Preference Dissection): Opus with two questions makes 100 votes worth 160, the committee 135 on the same pairs (+18.5% per vote, 9.8 to 27.8).
- **Dead ends / what failed:** five of the six checklist points add nothing. A first draw of pairs was thrown away because the texts included a sexual one about minors
- **AI mistakes caught:** by the checkers: a correlation called "explained variance", a rehearsal that was too optimistic, an unwritten filter, "two questions" where one is enough. Dated corrections are in both plans
- **Deviation from the preregistration:** not part of it. The new judge may have seen the public votes of Chatbot Arena in its training
- **Next:** a clean test needs human votes that are newer than the judge

### 2026-12-10: Repository set up; context from before the repository
- **Who:** <team member>; Claude (Anthropic) via claude.ai, model Claude Opus 5.5, for the literature review and this project brief
- **Type:** exploratory (before the preregistration)
- **What was done before the repository existed:**
  - A literature review on novelty (`docs/literature-review.md`) and the project brief, produced with AI-assisted research. The research process checked citations against arXiv. Most cited 2026 papers are unreviewed preprints. Re-check any citation before it goes in the report.
  - An informal look at Preference Dissection: per-judge agreement with the human vote (78.8% for the best judge down to 56.7%), and a rough per-judge saving factor (maximum about 1.35×, with the plain average of all 32 judges no better than the best judge). Not reproducible from this repository yet. **Disclose it in the preregistration** and redo it properly.
- **AI mistakes caught:** none recorded yet
- **Next:** set up tooling (see `CLAUDE.md`, section 3), the data download and validation, and the README for 18 Dec
