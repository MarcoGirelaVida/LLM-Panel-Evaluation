# Is it worth it? The six studies against the literature

Written on 25 Dec 2026, after studies 4 to 6 were finished. That order was wrong: this check should have come first, and from now on
it does. **Corrected later that night, after a wrong claim of ours: see "What is left to do".** For each study: who has done it, who has answered something close, and would anybody care about the answer?

**Added on the morning of 25 Dec:** the next question that we had recommended is checked and dropped, and one number of study 7 is corrected. See "Checked and dropped" near the end.

**In one line:** studies 1, 5 and 7 ask something that we found nowhere else, study 4 explains why a popular trick gives so little here,
study 6 repeats a known idea, and studies 2 and 3 are small steps with one open doubt.

| Study | Is it new? | Would the field care? | Verdict |
|---|---|---|---|
| 1. A committee of 32 judges against the best one, in real human votes | The question yes, the method no | Yes. Panels are popular, and their price in human votes is rarely measured | **Keep. This is the core** |
| 2. A checklist instead of one question | The unit (human votes) seems new, checklists are not | A little. The gain is 4% | Keep as a side result |
| 3. A newer judge with two questions | No | Only if the judge can't know the votes. Ours may | Repeat with fresh votes, or drop |
| 4. Let the judges choose the pairs for people | The method no. Why it gives so little: not found elsewhere, but it is close to textbook | Yes, as a warning | Keep the explanation, drop the hope |
| 5. Whom should a judge listen to, the person or the AI agent? | Not found elsewhere | Yes, but our answer is "can't tell" | Keep, with its by-product below |
| 6. A head start from the judges | No. Two papers do it better | Yes, that is why it exists already | Drop as a contribution |
| 7. Study 1 again, on newer chatbots and judges | The comparison yes, as far as we found. The data and the method no | Yes. Seven more judges add only 1 to 3% | **Keep. It limits what study 1 may claim** |

## What others have found

**Committees (study 1).** The review of 10 December still holds: nobody reports what a committee is worth against its own best judge in
real votes. Three newer papers come close. [PP-Rank](https://doi.org/10.48550/arXiv.2611.13186) averages ten judges and cuts the error
by 36%, but its "humans" are simulated by a reward model. An
[anonymous preprint written by AI agents](https://doi.org/10.5281/zenodo.25462488) shows that a panel can look 9 or 24 times better on
paper and give only 1.2 to 1.3 times at 64 labels, because its weights have to be learned from the same few votes. We saw the same:
with only the same 100 votes, 32 judges reach 128 and GPT-4 alone 125.
[Frozen Judges](https://doi.org/10.48550/arXiv.2609.34198) finds for coding agents that judges help much less when two similar versions
are compared (1.3 times) than when one is measured (1.6 times).

Two more come close, and we had missed the first. [Conformal Elo](https://doi.org/10.48550/arXiv.2606.13221) (Appendix E.2) compares a committee of eight with the *average* judge on 55 chatbots:
an error of 15.9 Elo against 18.5. Its two best judges alone reach 13.6 and 14.4 in the main table, so a plain average does not seem to beat the best judge (the two tables use slightly different tests). That fits our
result for the majority vote. [JudgeFolio](https://doi.org/10.48550/arXiv.2612.10937) learns weights for 30 judges and beats the best single judge, but it scores how often the panel
hits the right label, not how many human votes it saves.

**Before study 7** we read ten papers in full, with their appendices, and searched four more for this comparison. None says what learned weights are worth against the best judge on Arena chatbots that were left out, in human votes. What they do say points both ways:

- For a committee: [JudgeMoE](https://doi.org/10.48550/arXiv.2610.07109) beats the best of six small judges on 12 of 16 test sets, but hardly on Arena votes. [JudgeFolio](https://doi.org/10.48550/arXiv.2612.10937) wins in accuracy if one looks at the median, but mostly not at the mean.
- Against it: [SkillAggregation](https://doi.org/10.48550/arXiv.2410.10215) is level with its best judge on 34,297 Arena items (70.7% against 70.8% right). [Swapping the Judge](https://doi.org/10.48550/arXiv.2611.04090) and
  [When Majority Vote Hurts](https://doi.org/10.48550/arXiv.2612.11523) see a majority lose to the best judge. With 20 labels, [picking one agent](https://doi.org/10.48550/arXiv.2611.04805) beats every way of combining them on three of four exams.
- With another meaning or baseline: [BACON](https://doi.org/10.48550/arXiv.2607.16239) and [Hidden Measurement Error](https://doi.org/10.48550/arXiv.2604.11581) compare with the average or a single run of a judge,
  [How Many Humans Are 32 LLM Judges Worth?](https://doi.org/10.48550/arXiv.2609.21277) counts how many raters a panel replaces.

**Asking better questions (studies 2 and 3).** The closest is
[Human-Residual Steering](https://doi.org/10.48550/arXiv.2610.37868): it changes the inside of a judge with human ratings and then
reports 38 to 39% more effective votes. It does not test checklists. For the doubt in study 3 (has the new judge seen the public votes?) we
found papers about [judges that favour related models](https://doi.org/10.48550/arXiv.2502.01534) (not read in full), but none that
tests a judge on votes younger than itself.

**Choosing pairs (study 4).** The method is [active inference](https://doi.org/10.48550/arXiv.2403.03208), and choosing where the
judge is unsure goes back to [Neyman 1934](https://doi.org/10.2307/2342192) (not read in full). Papers report large gains:
[up to 5 times](https://doi.org/10.48550/arXiv.2601.20251) on exam questions with a right answer, where many questions are almost certain,
and [30 to 319%](https://doi.org/10.48550/arXiv.2408.15204) for texts. But the second paper also lists what the judge gives without
choosing. For its two plain averages, choosing adds only 2% and 8%. [GLIDE](https://doi.org/10.48550/arXiv.2605.31278) finds it "not
strictly dominant" on agents. Our 2% and 4% fit, and our formula says why: people's votes on two chatbots are close to a coin flip, so
there are hardly any pairs that are safe to skip. None of the papers states such a limit.

**Person or agent (study 5).** Judges believe agents that sound sure:
[on two agent tests](https://doi.org/10.48550/arXiv.2606.09863) no judge finds false "done" messages much better than chance. But
[a randomized test](https://doi.org/10.48550/arXiv.2609.34198) finds no harm from showing the agent's last message. We found nobody who
compares the person's words with the agent's report. The makers of the data name
[an automatic replacement for people's judgement](https://doi.org/10.48550/arXiv.2612.27331) as an open problem, and with our numbers
(100 answers are worth about 106) it stays open.

*By-product.* In 609 of 1,504 sessions our judge had read text that was written **after** the person had clicked. That alone turned an
unclear result into a "clear" one. [PULSE](https://doi.org/10.48550/arXiv.2510.09801), the closest study of satisfaction with agents,
averages all ratings of a session and does not say whether later text is kept out. This warning is probably the most useful thing in study 5.

**Head start (study 6).** [PAS](https://doi.org/10.48550/arXiv.2502.14166) is the same idea with better theory, and
[ANCHOR](https://doi.org/10.48550/arXiv.2609.19599) ranks a new chatbot without any vote for it, on 20 chatbots.
[Conformal Elo](https://doi.org/10.48550/arXiv.2606.13221) does so with honest intervals on 55, also in order of time. All three are stronger than ours.

## What is left to do that would matter

**Withdrawn on 25 Dec: "Do old votes still help when a new, stronger chatbot arrives?"** This was our recommendation for about an hour, with the claim
that nobody had tested it in order of time. That was wrong. [Conformal Elo](https://doi.org/10.48550/arXiv.2606.13221) does exactly this in
Appendix B.5, on the very data that we had picked (LMArena 140K). At three dates in May 2025 only older chatbots and older votes are used, and the 20 to 27
later chatbots are placed by AI judges. **The answer is yes, old votes help:** the corrected ratings are off by 25 Elo on average, against 67
without the correction, and the 90% intervals contain the truth 93% of the time. In our unit, 25 Elo is an error of about 3.6 points in a win rate near one half. That is what a poll
of roughly 120 people gives (our own rough conversion, which ignores ties and the luck in the human ratings). What the appendix leaves open is small: it does not show the strongest newcomers separately, and
its three dates lie within one month. That is not enough for a study of its own, so we did not run it.

*How we missed it.* The tool that reads web pages stopped after 100,000 characters, and this paper is almost twice as long. We had read "random splits" in the main text and taken it
for everything. After that we searched the full text of the 14 closest papers for the claims in this file that rest on them. One more passage had been missed (see "Committees" above). The other claims that we checked hold.

1. **A clean test of a strong judge** on votes that are younger than the judge. It settles the doubt of study 3. The 140K votes can't do it, because they are older than today's judges.
2. **How often do judges read past the click?** A short check of published satisfaction data sets. Cheap, and a clear warning for others.

*Done on 25 Dec: the question of study 1 on newer chatbots.* That was number 1 on this list. See `plan-7.md`.

*Checked on 25 Dec and dropped: one judge that says more, or more judges that say little?* See the next section.

Not worth more effort: more judges of the same kind, choosing pairs for a plain average, a better head start. **For the project itself, study 1 with study 7 as its limit is enough.**

## Checked and dropped: one judge that says more, or more judges that say little?

This was our recommendation after study 7. On the morning of 25 Dec we did the full search before any plan, and stopped there. No new study was run.

**The question in an example.** Three teachers each say only "essay A is better". One teacher gives six marks, for clarity, arguments and so on. Whom should you believe?

**Others have compared the two.** The answer depends on the task. Doing both helps most in the first two papers, but not in the last one.

| Paper | Task | One judge that says more | Several judges that say less | Both |
|---|---|---|---|---|
| [MAPLE](https://doi.org/10.18653/v1/2026.findings-acl.1351), ACL 2026 | Student essays | **0.832** (best judge, 4 to 6 criteria) | 0.822 (ten judges, one verdict each) | 0.838 |
| [Vaugrante & Hagendorff](https://doi.org/10.48550/arXiv.2610.05094), Appendix D.5 | Sentiment, toxicity | One detailed prompt: 32% less error per level on toxicity | Three models: 2.7% less (21% on sentiment). They lower the *average* bias more than three scales or three prompts of one model do | "complements rather than alternatives" |
| [JudgeBlender](https://doi.org/10.48550/arXiv.2412.13268) | Search results | Three prompts, one model: 0.244 | Three models: **0.262** (level on a second measure) | – |
| [Prompt Lottery](https://doi.org/10.48550/arXiv.2610.38076), Section 5.1 | Several | Reworded prompts of one model: **more reliable** (figures only) | Several models | tested, less reliable than reworded prompts |

(MAPLE: how often two essays are put in the right order. The 0.822 is our average of its Table 3, and which judge is best was only known afterwards. JudgeBlender: agreement with people, kappa.) Two more fit:
[four criteria for one small model](https://doi.org/10.48550/arXiv.2507.09488) come close to groups of models in a public contest, and in
[JudgeMoE](https://doi.org/10.48550/arXiv.2610.07109) marks with their probabilities help a committee more than bare marks do (0.310 against 0.263, both together 0.367).

No paper that we found has exactly our version: weights learned from people, chatbots that were left out, and the result in human votes. That gap is real but small, for three reasons.

1. **Our surprise was mostly an unfair comparison.** One judge gave *marks*, the committee gave *yes or no*. If each member may give one single mark, for helpfulness, the lead is gone in 2024 (−0.4%, 95% interval −0.9 to 0.1) and tiny in 2025
   (0.8%, 0.1 to 1.4). Helpfulness was the best of the six questions in 2024 and the second best in 2025, and we picked it after looking. That marks say more than a yes or no is known.
2. **Nobody has to choose.** Six marks come in the same call as one. So a committee can give them all too, and then it is ahead again, by 2.6% and 1.5% (study 7), for seven or eight times the price.
3. **We found no data for a fair test.** The idea came from the LMArena duels, so it needs others: several judges, marks for each criterion, and people's votes. The public sets that we found are too small or miss one of the three. With about 660 answers the
   interval would be around ±4% (our rough estimate), and the effect is 1 to 2%.

**One number of ours was wrong here.** In study 7 we wrote that one judge with six marks beats a committee that only says who is better by 4.1% and 1.8%. The "who is better" was not what the judges had said: we had taken the sign of their average mark. That is level in only 7 to 8% of
the cases, while the judges' own verdict is level in 30 to 34% (a tie, or another winner when the two answers were swapped). With their own verdicts the lead is **2.4%** (1.6 to 3.1) and **1.0%** (0.4 to 1.6). The two main results of study 7 don't use this number. Details in `plan-7.md`.

*How we searched:* about 30 searches (web, Consensus, OpenAlex, and the papers that cite MAPLE), more than 20 papers opened. MAPLE was read in full. In the others we searched the full text and read the passages that matter. Also searched, with nothing on this
comparison: [LLM-Rubric](https://doi.org/10.48550/arXiv.2501.00274), [JudgeProfile](https://doi.org/10.48550/arXiv.2609.36705), [Auto-Prompt Ensemble](https://doi.org/10.48550/arXiv.2510.06538), [Ask Which, Not How Good](https://doi.org/10.48550/arXiv.2609.27787),
[Decision Models vs. LLMs](https://doi.org/10.48550/arXiv.2609.29769), [LLM-as-a-jury](https://doi.org/10.48550/arXiv.2602.16610), [Not All Criteria Matter](https://doi.org/10.48550/arXiv.2610.19915) and [MatrixReward](https://doi.org/10.48550/arXiv.2610.00389).

## How far to trust this file

**Coverage.** Not counting the section above: about 40 searches (web, OpenAlex, the papers that cite Dorner et al. and Conformal Elo) on 25 Dec 2026. Most papers came to us as automatic summaries. For the 14 closest ones
we then searched the full text by keyword and read the passages that matter, but not every page. "Not found" is not "does not exist", as this file shows, and preprints of the
last weeks may be missing.
