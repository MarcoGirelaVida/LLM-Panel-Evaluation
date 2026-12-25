# References of the two draft reports

Checked on 24 Dec 2026 by a separate agent that opened each paper. BibTeX: `report/pilot/refs.bib`.
None of them is marked as retracted.

| Paper | What we use it for | What it says |
|---|---|---|
| Dorner, Nastl & Hardt, ICLR 2025 | The bound of 2 | Theorem 6: ρ² ≤ 0.5 if 0.5 ≤ agreement ≤ win rate. Theorem 10 extends it to scores under a condition |
| Angelopoulos et al., Science 2023 | PPI | Read as arXiv version |
| Angelopoulos, Duchi & Zrnic, Annals of Applied Statistics 2026 | PPI++ | Never worse than people alone, if there are enough votes |
| Zheng et al., NeurIPS 2023 | MT-Bench | Expert votes and GPT-4 verdicts |
| Chiang et al., ICML 2024 | Chatbot Arena | Where the pairs come from |
| Li et al., ACL 2024 | Preference Dissection | 32 LLMs. Ties were removed. The total of 5,240 is not printed in the paper, it is the size of the released file |
| Verga et al., arXiv 2404.18796 | Panels are popular | A panel of small models beats one large judge, but not always its own best member |
| Chen et al., ICML 2026 | Open direction | Names multi-judge ensembles as future work |
| Miao et al., arXiv 2311.14220 | Known method | One learned weight per predictor |
| Cowen-Breen et al., ICLR 2026 | Known method | Learned weights for several predictors. On human votes with two raters only |
| Shi et al. (BACON), arXiv 2607.16239 | Known method | Several AI judges, ridge regression, cross-fitting, PPI. No preference votes, no comparison with the best judge |
| Kohli, arXiv 2605.29800 | Judges are alike | Nine judges are worth about two independent votes |
| Hoerl & Kennard, Technometrics 1970 | Ridge regression | Only the publisher's record was checked, the paper is behind a paywall |

**Added for the follow-up** (`followup.tex`), checked by the main agent, not by a separate one:

| Paper | What we use it for | How it was read |
|---|---|---|
| Miranda et al., arXiv 2410.19133 | MultiPref, the data of study 2 | Abstract and the dataset's page |
| Hashemi et al. (LLM-Rubric), ACL 2024 | A learned checklist is a known idea | Abstract |
| Sahoo et al., arXiv 2506.02945 | Learned corrections of a judge's scores are a known idea | Full text |
| Cao et al. (JudgeProfile), arXiv 2609.36705 | Reweighting single points brings judges closer to a reference | Full text |
| Kumar, Insights workshop 2026 | Much of the agreement between judges and people is explained by length and layout | Full text. The DOI was not registered on 24 Dec, so we give the link |

**Added for the third report** (`ideas.tex`). The authors come from arXiv, the content from automatic summaries of the full texts. More papers and what they mean for each
study are in `literature.md`.

| Paper | What we use it for | What it says |
|---|---|---|
| Zrnic & Candès, arXiv 2403.03208 | The method of study 4 | Ask people where the model is unsure, and weight these answers down |
| Gligorić et al., arXiv 2408.15204 | How much choosing brings elsewhere | 30% and more against people alone. Beyond what the judge gives anyway: 2% and 8% for two plain averages |
| Arena Team, arXiv 2612.27331 | The data of study 5 | Agents compared at random in real sessions. An automatic replacement for people's judgement is named as open |
| Chen et al. (PULSE), arXiv 2510.09801 | Closest to study 5 | Predicts satisfaction with coding agents. Does not say where the sessions are cut |
| Li & Ignatiadis (PAS), arXiv 2502.14166 | Study 6 is not new | A head start with better theory |
| Zhou et al. (ANCHOR), arXiv 2609.19599 | Study 6 is not new | Ranks a new chatbot without any vote for it |
| Kargi & Salinas, arXiv 2606.13221 | Study 6 is not new, and our next question was not either | Honest intervals on 55 chatbots, a test in order of time (Appendix B.5), a committee against the average judge (E.2). These parts were read as text |
| Li et al. (JudgeFolio), arXiv 2612.10937 | Close to study 1 | Learned weights for 30 judges beat the best single judge in right labels. Not measured in human votes |

**Added for the seventh study** (`plan-7.md`). Read in full by the main agent on 25 Dec 2026, if nothing else is said.

| Paper | What we use it for | What it says |
|---|---|---|
| Kargi & Salinas, arXiv 2606.13221 | The data of study 7: `kbora/SoftElo` on Hugging Face, CC BY 4.0 | Marks of eight open judges on LMArena duels. Its committee is an average and is compared with the average judge |
| Tang, Chiang & Angelopoulos 2025 (Arena Explorer) | Where the 100K and 140K duels come from | Only cited, as the data card asks |
| JudgeMoE, arXiv 2610.07109 | Close to study 7 | Learned weights for six small judges: +0.039 rank correlation over the best one, 12 of 16 test sets |
| SkillAggregation, arXiv 2410.10215 | Close to study 7 | Weights without labels. No gain over the best judge on Arena. Searched for this comparison only |
| Swapping the Judge, arXiv 2611.04090 | Close to study 7 | A majority of five loses to the best judge on 4,000 duels of LMArena 140K |
| When Majority Vote Hurts, arXiv 2612.11523 | Close to study 7 | A majority trails the best judge on records of AI agents |
| Berti-Equille, arXiv 2611.04805 | Few labels: pick one, don't combine | 13 small models on exam questions, 20 labels |
| Kim, arXiv 2605.16354 | Sample sizes with one judge | Formulas, no committee |
| Hidden Measurement Error, arXiv 2604.11581 | Averaging judges and prompts helps against a single one | Searched for this comparison only |
| Wang, Zhang & Choi, arXiv 2503.03064 | Marks beat verdicts for one judge | Full text searched, passages read |

**Added for the question that was dropped** (one judge that says more, or more judges that say little; `literature.md`). MAPLE was read in full on 25 Dec 2026. In the others the full text was searched and the passages that matter were read.

| Paper | What we use it for | What it says |
|---|---|---|
| Jinji, Atarashi, Takeuchi & Kashima, MAPLE, Findings of ACL 2026, doi 10.18653/v1/2026.findings-acl.1351 | Closest to the question | Essays: best judge with criteria 0.832, ten judges with one verdict 0.822 (our average of Table 3), both 0.838 |
| Vaugrante & Hagendorff, arXiv 2610.05094 | Appendix D.5, Table 14 | Several models and a detailed prompt repair different errors |
| Rahmani et al., JudgeBlender, arXiv 2412.13268 | Three prompts of one model against three models | About level, a little better with three models |
| Subasic et al., Prompt Lottery, arXiv 2610.38076 | Section 5.1 | Reworded prompts of one model give more reliable verdicts than several models |
| Farzi & Dietz, arXiv 2507.09488 | One small model with four criteria | Comes close to groups of models |
| Hashemi et al., LLM-Rubric, arXiv 2501.00274 | One model, nine questions | Better than its single question. No committee |
| Cao et al., JudgeProfile, arXiv 2609.36705 | Judges' marks for single qualities | Judges agree on them 88% of the time. No committee, and we found no open data |

**Close, but not the same.** DIAL (arXiv 2609.31215), ANCHOR (2609.19599) and APTE (2612.10590) combine several judges with human
votes for rankings. None reports what a committee is worth against its best judge, or compares it with twice the data. The
supplements of ANCHOR and APTE are not public, so they were not read.

**Good to know for the group's own version**

- Zhou, Song & Zanette (ICML 2025): GPT-4 saves 12.2% of the votes on Chatbot Arena, which is a τ of about 1.14. They grade pairs of
  chatbots, we grade one chatbot against all others.
- De Bartolomeis et al. (NeurIPS 2025): seven LLMs instead of one improve the variance from about 6% to 16% with 50 samples in surveys.
- Bang et al. (arXiv 2611.38214): 16 simulated survey takers together are worth 24.8 people, the best single one 23.2.
- LACE (arXiv 2608.16210) and TC-PPI (2609.34156) use more than a vote as information, but no checklist against human votes. We found
  no paper that does.

"We found none" means: searched on arXiv and OpenAlex on 24 Dec 2026, most hits judged by title.
