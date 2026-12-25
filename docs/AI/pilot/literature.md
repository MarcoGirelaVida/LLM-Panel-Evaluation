# Is it worth it? The six studies against the literature

Written on 25 Dec 2026, after studies 4 to 6 were finished. That order was wrong: this check should have come first, and from now on
it does. **Corrected later that night, after a wrong claim of ours: see "What is left to do".** For each study: who has done it, who has answered something close, and would anybody care about the answer?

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

1. **One judge that says more, or more judges that say little, for the same money?** *(our recommendation now)*. Study 7 found by accident that one judge with six marks is worth more than a committee of seven or eight that only
   says who is better. Preference Dissection points the same way: GPT-4's vote with its checklist is worth 143, the votes of all 32 judges 139. That marks beat plain verdicts for a *single* judge is known
   ([Wang, Zhang & Choi](https://doi.org/10.48550/arXiv.2503.03064), not read in full; [Sahoo et al.](https://doi.org/10.48550/arXiv.2506.02945)). We did not find a comparison with a committee at the same price, but this was a **quick look only**
   (three web searches and one on OpenAlex). The full search has to come before a plan.
2. **A clean test of a strong judge** on votes that are younger than the judge. It settles the doubt of study 3. The 140K votes can't do it, because they are older than today's judges.
3. **How often do judges read past the click?** A short check of published satisfaction data sets. Cheap, and a clear warning for others.

*Done on 25 Dec: the question of study 1 on newer chatbots.* That was number 1 on this list. See `plan-7.md`.

Not worth more effort: more judges of the same kind, choosing pairs for a plain average, a better head start.

**Coverage.** About 40 searches (web, OpenAlex, the papers that cite Dorner et al. and Conformal Elo) on 25 Dec 2026. Most papers came to us as automatic summaries. For the 14 closest ones
we then searched the full text by keyword and read the passages that matter, but not every page. "Not found" is not "does not exist", as this file shows, and preprints of the
last weeks may be missing.
