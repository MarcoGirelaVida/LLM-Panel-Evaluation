# The pilot in one page

*AI-only rehearsal, 24 December 2026. Not the group's submission.*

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

**The most interesting side result (not preregistered).** GPT-4 also filled in a checklist about each answer. Its vote plus the checklist is worth 143,
about as much as the votes of 32 judges. So asking one good judge *more questions* may be a better idea than asking *more judges*. We
found no paper that tests this against human votes. This could be your new direction, but it needs new data for a clean test.

**How far to trust this**

- A second AI computed the main numbers again with its own code and got the same. A published result was reproduced to three
  decimals.
- The method is not new (BACON, 2026, does something very similar for essays). New is the question: committee against best judge, on human preferences.
- One dataset, judges from 2023, and pairs without a clear winner were removed.
- No person has checked it yet. Good places to start: `log.md`, `committees.py`, `evaluate.py`.

**If you redo it.** This dataset has now been fully looked at. Your report has to say that a pilot came first, and which choices you made after seeing
it.
