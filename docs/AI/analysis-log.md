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

### 2026-12-10: Repository set up; context from before the repository
- **Who:** <team member>; Claude (Anthropic) via claude.ai, model Claude Opus 5.5, for the literature review and this project brief
- **Type:** exploratory (before the preregistration)
- **What was done before the repository existed:**
  - A literature review on novelty (`docs/literature-review.md`) and the project brief, produced with AI-assisted research. The research process checked citations against arXiv. Most cited 2026 papers are unreviewed preprints. Re-check any citation before it goes in the report.
  - An informal look at Preference Dissection: per-judge agreement with the human vote (78.8% for the best judge down to 56.7%), and a rough per-judge saving factor (maximum about 1.35×, with the plain average of all 32 judges no better than the best judge). Not reproducible from this repository yet. **Disclose it in the preregistration** and redo it properly.
- **AI mistakes caught:** none recorded yet
- **Next:** set up tooling (see `CLAUDE.md`, section 3), the data download and validation, and the README for 18 Dec
