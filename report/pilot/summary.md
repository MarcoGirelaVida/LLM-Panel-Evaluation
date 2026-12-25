# The pilot in one page

*AI-only rehearsal, 24 and 25 December 2026. Not the group's submission.*

**The question.** 100 people vote on a chatbot's answers. A judge (a language model) votes on the same answers and on thousands
more, and we use it to take the luck out of the 100 votes. How many votes are the 100 worth then? And is a committee of 32 judges
better than the best judge alone?

**The answer: yes, a bit. But not twice the data.**

| Who helps the 100 human votes | They are worth | 95% interval |
|---|---|---|
| Nobody | 100 | |
| Best single judge (GPT-4 Turbo) | 127 | 123 to 132 |
| **Committee of 32, with learned weights** | **139** | 134 to 144 |
| Committee of 32, simple majority | 118 | 115 to 121 |
| Twice the data | 200 | nobody gets there |

Each vote is worth 8.9% more with the committee than with the best judge (interval 5.9 to 12.0). By the rule in the README, the
hypothesis holds. The committee is ahead for all 16 chatbots. **But on newer chatbots, with newer judges, the lead shrinks to 1 to 3%** (study 7, below).

**Why not more?**

1. *The judges copy each other's mistakes.* 32 judges are worth about 1.8 independent ones. The best five already bring 137.
2. *Weak judges outvote good ones.* That is why the plain majority is worse than GPT-4 alone.
3. *One human vote is noisy.* People differ in taste and make mistakes, and no judge can predict that. Our data has one vote per pair,
   so we can't say how much of the gap this is.

**What the 139 costs.** The weights come from about 4,600 human votes on *other* chatbots. If you only have 100 votes and nothing else, the
committee gives 128, and simply trusting GPT-4 gives 125.

**The side result that became a follow-up.** GPT-4 also filled in a checklist about each answer. Its vote plus the checklist is worth 143, about as much as the votes of
32 judges. Is it better to ask one good judge *more questions* than to ask *more judges*? Two more studies tested this, each with a plan written first.

## The follow-up in short

**Study 2: new data, 599 pairs with four human votes each.** A checklist of six points makes each vote worth 4.2% more (interval 1.7 to 6.7). Only one
point does the work: *which answer gives more of what the person needs*. One judge with the checklist and four judges with one question come out about the same.

**Study 3: your dataset, 1,500 pairs.** One judge of today, Claude Opus 5.6, against the committee of 32 from 2023:

| Who helps the 100 human votes | They are worth | 95% interval |
|---|---|---|
| GPT-4 Turbo (2023) | 124 | 118 to 131 |
| Committee of 32 (2023) | 135 | 127 to 144 |
| Claude Opus, one vote | 149 | 139 to 161 |
| **Claude Opus, vote and the question above** | **160** | 148 to 173 |
| Opus and the 32 together | 161 | 149 to 174 |

So one good judge of today and one good question beat the 32 old judges, for all 16 chatbots. Twice the data is still far away.

**The big "but".** These human votes have been public since 2023, so Opus may have seen some of them in its training. We found no clear sign of it, but we can't rule it out. If it knew
30% of the votes by heart, its lead would be gone. Only human votes that are newer than the judge can settle this.

## Three more ideas (25 December)

| Idea | Result | Verdict after reading the literature |
|---|---|---|
| **4. Judges choose the pairs** that people vote on | Each vote is worth 2.3% more (1.5 to 3.1): 142 instead of 139. Clear, but small | Known method. New is only why it gives so little: people's taste is too mixed, no pair is safe to skip |
| **5. A judge of AI agents listens to the person** instead of the agent's own report (new data, 1,494 sessions) | Can't tell: +1.6% (−0.7 to 4.0). With everything together, 100 answers are worth 106 | We found nobody who had asked this, but there is no answer yet |
| **6. A head start:** begin at the judges' guess, let votes move it | The error is 1.78 times smaller (1.26 to 2.51). But the interval of GPT-4, the strongest chatbot, contains the truth only 76% of the time | Known, and others do it better. Drop it |

**A mistake that is worth remembering.** In study 5 the first result looked clear (+3.6%). But in 609 sessions the judge had read what the person wrote *after* clicking
"done" or "not done". A checking agent noticed it. Cut at the click, the clear result was gone.

## Your question again, on newer chatbots (25 December, night)

**Study 7: 37,000 duels from 2024 and 2025, 98 chatbots, eight open judges of today.** Does the committee still beat its best judge? This time the literature came first: 14 papers, and none had answered it.

**Yes, but by very little.**

| Duels of | 100 votes with the best judge | with the committee | Each vote is worth more by |
|---|---|---|---|
| 2023 (study 1) | 127 | 139 | 8.9% (5.9 to 12.0) |
| 2024 | 117 | 118 | 0.9% (0.6 to 1.3) |
| 2025 | 108 | 110 | 1.7% (1.0 to 2.5) |

If every judge may use all the marks that it gave, and not only their average, the gain is 2.6% (2.0 to 3.2) in 2024 and 1.5% (0.8 to 2.2) in 2025. For that you pay seven or eight judges instead of one.

**Why less than in study 1?** Not because there are fewer judges: there, the best 8 already gave 7.4%. In study 1 a judge only said *who* is better. A committee of such judges also shows *how clear* the case is, because 30 votes to 2 is not 17 to 15. The new
judges give marks, so one judge alone already shows that. This explains a good part of the difference for 2024 and almost nothing for 2025.

![What 100 votes are worth, by what we use of each judge](figures/new-chatbots.png)

**A small surprise in this picture:** one judge that gives six marks is worth a little more than the whole committee if its members only say who is better (119 against 117, and 111 against 110). But that is mostly because a mark says more than a yes or no: if every
member gives one single mark, for helpfulness, the two are about level (119 against 120, and 111 against 110). *We saw all this afterwards, so it is an idea and not a finding.*

The marks come from Bora Kargi and David Salinas (Conformal Elo, arXiv 2606.13221, CC BY 4.0). Details and the checker's objections: `docs/AI/pilot/plan-7.md`.

## Taking stock

**What is new in all this?** The question of studies 1 and 7, and the question of study 5. The methods are not. For studies 1 to 6 this check came too late, only after the studies. Details:
`docs/AI/pilot/literature.md`.

**The next question that I had recommended: checked and dropped.** *For the same money: one judge that says more, or more judges that say little?* This time the full search came first (about 30 searches, more than 20 papers opened), and it said stop. Others have compared the two, for
student essays, search results and toxic texts. The answer depends on the task, and doing both often helps most. For essays, the best single judge with criteria puts 83.2% of the pairs in the right order, ten judges with one verdict each 82.2%, and both together 83.8% (MAPLE, ACL 2026). Nobody has to choose
either, because six marks come in the same call as one. And I found no public data that could test it fairly. So I ran no new study.

**What I would do instead.** Nothing more on judges with these data. Study 1, with study 7 as its limit, is a complete story for the project.

**What it means for your project.** Study 1 holds for its 32 judges and its chatbots of 2023. "Committees save many human votes" would be too much to claim from it.

*Corrected on the morning of 25 December:* the row "only who is better" of the picture above now uses what the judges really said. Before, it used the sign of their average mark, and the surprise looked almost twice as large (119 against 115, and 111 against 109). The main results of study 7 are
the same as before.

*Corrected earlier on 25 December:* an earlier version of this page recommended another question, whether old human votes help with a new, stronger chatbot, and said that nobody had tested it in order of time. Somebody has, and the answer
is yes (Conformal Elo, arXiv 2606.13221, Appendix B.5).

**How far to trust this**

- For every study, another AI computed the main numbers again with its own code and got the same. A published result was reproduced to three
  decimals.
- The method is not new (BACON, 2026, does something very similar for essays). New is the question: committee against best judge, on human preferences.
- Study 7: the judges are all open models and newer than the votes, so they may have seen some of them in training.
- Studies 1, 3, 4 and 6 use one dataset, in which pairs without a clear winner were removed.
- Claude Opus planned studies 2 to 7, was a judge in three of them, and wrote about them. Read it with that in mind.
- No person has checked it yet. Good places to start: `log.md`, `committees.py`, `evaluate.py`.

**If you redo it.** This dataset has now been fully looked at. Your report has to say that a pilot came first, and which choices you made after seeing
it.
