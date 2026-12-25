# Is it worth it? The six studies against the literature

Written on 25 Dec 2026, after studies 4 to 6 were finished. That order was wrong: this check should have come first, and from now on
it does. For each study: who has done it, who has answered something close, and would anybody care about the answer?

**In one line:** studies 1 and 5 ask something that we found nowhere else, study 4 explains why a popular trick gives so little here,
study 6 repeats a known idea, and studies 2 and 3 are small steps with one open doubt.

| Study | Is it new? | Would the field care? | Verdict |
|---|---|---|---|
| 1. A committee of 32 judges against the best one, in real human votes | The question yes, the method no | Yes. Panels are popular, and their price in human votes is rarely measured | **Keep. This is the core** |
| 2. A checklist instead of one question | The unit (human votes) seems new, checklists are not | A little. The gain is 4% | Keep as a side result |
| 3. A newer judge with two questions | No | Only if the judge can't know the votes. Ours may | Repeat with fresh votes, or drop |
| 4. Let the judges choose the pairs for people | The method no. Why it gives so little: not found elsewhere, but it is close to textbook | Yes, as a warning | Keep the explanation, drop the hope |
| 5. Whom should a judge listen to, the person or the AI agent? | Not found elsewhere | Yes, but our answer is "can't tell" | Keep, with its by-product below |
| 6. A head start from the judges | No. Two papers do it better | Yes, that is why it exists already | Drop as a contribution |

## What others have found

**Committees (study 1).** The review of 10 December still holds: nobody reports what a committee is worth against its own best judge in
real votes. Three newer papers come close. [PP-Rank](https://doi.org/10.48550/arXiv.2611.13186) averages ten judges and cuts the error
by 36%, but its "humans" are simulated by a reward model. An
[anonymous preprint written by AI agents](https://doi.org/10.5281/zenodo.25462488) shows that a panel can look 9 or 24 times better on
paper and give only 1.2 to 1.3 times at 64 labels, because its weights have to be learned from the same few votes. We saw the same:
with only the same 100 votes, 32 judges reach 128 and GPT-4 alone 125.
[Frozen Judges](https://doi.org/10.48550/arXiv.2609.34198) finds for coding agents that judges help much less when two similar versions
are compared (1.3 times) than when one is measured (1.6 times).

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
does not say where it cuts the sessions. This warning is probably the most useful thing in study 5.

**Head start (study 6).** [PAS](https://doi.org/10.48550/arXiv.2502.14166) is the same idea with better theory, and
[ANCHOR](https://doi.org/10.48550/arXiv.2609.19599) ranks a new chatbot without any vote for it, on 20 chatbots.
[Conformal Elo](https://doi.org/10.48550/arXiv.2606.13221) does so with honest intervals on 55. All three are stronger than ours.

## What is left to do that would matter

1. **Do old votes still help when a new, stronger chatbot arrives?** *(our recommendation)* ANCHOR and Conformal Elo assume that a judge
   is wrong in the same way about new chatbots as about old ones. Both test it by leaving out chatbots at random, not in the order in
   which they appeared, and the second one says that time could break it. Two warnings point to trouble:
   [on exam questions](https://doi.org/10.48550/arXiv.2605.06939) a borrowed correction can turn a comparison around, and for coding
   agents it raised the error from 4 to 20 points. In study 6 the strongest chatbot, GPT-4, was the one that was hurt. Nobody seems to
   have tested it for chat, with real votes and in order of time. Both answers are useful: if it holds, new chatbots need few new votes. If not,
   every release needs its own. The data exist (135,634 public votes on 53 chatbots, April to July 2025, with dates, CC-BY 4.0).
2. **A clean test of a strong judge** on votes that are younger than the judge. It settles the doubt of study 3, and the same data as in
   point 1 can't do it, because those votes are older than today's judges.
3. **How often do judges read past the click?** A short check of published satisfaction data sets. Cheap, and a clear warning for others.

Not worth more effort: more judges of the same kind, choosing pairs for a plain average, a better head start.

**Coverage.** About 25 searches (web, OpenAlex, the papers that cite Dorner et al.) on 25 Dec 2026. The papers came to me as automatic
summaries of their full text, except for the two that I read as text (Frozen Judges, in parts, and the anonymous preprint), so check an
exact number in the paper before you reuse it. "Not found" is not "does not exist": preprints of the last weeks may be missing.
