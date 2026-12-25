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
hypothesis holds. The committee is ahead for all 16 chatbots.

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

**What is new in all this?** The question of study 1, and the question of study 5. The methods are not. This check came too late, only after the studies. Details:
`docs/AI/pilot/literature.md`.

**What I would ask next.** *Does the committee still beat its best judge on newer chatbots and with newer judges?* This is your own question on fresh data. One paper compared a committee of eight
only with the *average* judge, and says that this does not show that it beats every single one. Its judges' scores are public, with 55 chatbots and the human votes.

*Corrected on 25 December:* an earlier version of this page recommended another question, whether old human votes help with a new, stronger chatbot, and said that nobody had tested it in order of time. Somebody has, and the answer
is yes (Conformal Elo, arXiv 2606.13221, Appendix B.5).

**How far to trust this**

- For every study, another AI computed the main numbers again with its own code and got the same. A published result was reproduced to three
  decimals.
- The method is not new (BACON, 2026, does something very similar for essays). New is the question: committee against best judge, on human preferences.
- Studies 1, 3, 4 and 6 use one dataset, in which pairs without a clear winner were removed.
- Claude Opus planned studies 2 to 6, was a judge in three of them, and wrote about them. Read it with that in mind.
- No person has checked it yet. Good places to start: `log.md`, `committees.py`, `evaluate.py`.

**If you redo it.** This dataset has now been fully looked at. Your report has to say that a pilot came first, and which choices you made after seeing
it.
