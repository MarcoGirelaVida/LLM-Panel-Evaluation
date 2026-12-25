# Plan of the fifth study: whom should a judge listen to, the person or the AI agent?

25 Dec 2026, night. Written before any judge has read a session and before anything was compared with the human answers.

## Why something completely different

The first three studies used votes on pairs of chat answers. These votes have been public since 2023 and 2024, so the biggest doubt of the third study was that Claude Opus
may simply know some of them. And people now use AI for whole tasks, not only for answers. So we ask the same question ("what is a human answer worth with the help of
a judge?") in a new place.

**An example.** A person asks an agent for an Excel file. The agent works, and in the end writes "Done! Your file is ready." Then the website asks the
person: was the task completed? The person clicks *no*, because the file is empty. A judge that reads only the agent's last message hears "Done!". A judge
that reads only the person's messages sees "there is nothing in it" and "please try again". Which of the two is the better witness?

## Data

[Agent Arena](https://huggingface.co/datasets/lmarena-ai/agent-arena-10k): 10,000 sessions of people with 32 AI agents, published on 17 Dec 2026. In 5,343 sessions the person
answered yes or no at least once. All answers are from June to December 2026 and were published after the training of the judge.

- One answered task per session, drawn by chance. 47 sessions for each of the 32 agents: **1,504 sessions** by 1,489 people.
- Left out: sessions with sexual words (the word list of the second study, English only) and sessions without any text of the person or the agent.
- What we have seen so far: the share of yes in the whole dataset (83%), and that likes and dislikes that people give along the way go with
  the final answer. We use no such click for the judge, and we look at nothing that came after the answer.

## The judge

Claude Opus 5.6 reads every session three times, each time with another reader, who sees another part:

| Reading | What it sees |
|---|---|
| **person** | what the person wrote: the first message and the last five others |
| **agent** | the first message of the person, and the agent's last message before the question |
| **both** | what the person wrote, and the agent's last message |

It never sees what the agent did in between, the files, or which agent it was. Long texts are cut (first message 700 characters, others 400, agent 1,600; beginning and end are kept).

Each time it gives two numbers from 0 to 100: `done`, how likely the agent really completed the task, and `yes`, how likely the person clicked yes. A missing answer counts as the average.

**Free numbers,** which need no judge: how many messages the person wrote, how long the first message, all messages and the agent's last message are, and how many tools the agent used
(each as a logarithm).

## What we compute

τ = 1 / (1 − ρ²) as always: 100 human answers are worth 100 · τ. Here ρ is the correlation *within* the agents: we take away each agent's average, so
a judge earns nothing by knowing which agents are good. If a setup has several columns, their weights are learned on the 31 other agents (ridge, penalty 20, as in the second and the third
study). Intervals: estimate ± z · spread of 2,000 bootstrap samples of whole people, on the log scale. Two main comparisons, so each gets a 97.5% interval.

## The two main comparisons

**1. Is a judge worth anything here?** τ of `both` with the free numbers, divided by τ of the free numbers alone. We expect it to be above 1.
*What would prove us wrong:* the interval contains 1 or lies below it.

**2. Whom to listen to?** τ of `person`, divided by τ of `agent`. We expect it to be above 1: the person's own words tell more than the agent's report, although the judge
then doesn't know what the agent answered. *Below 1:* the agent's report is the better witness. *Contains 1:* no clear difference.

## Also reported, but only as a description

What the agent's report adds to the person's words and the other way round; `done` against `yes`; all three readings together; τ against twice the data; whether the judge puts the 32 agents in the
same order as the people do; whether it favours agents from its own company; the results per number of messages.

## Can we see anything with 1,504 sessions?

A rehearsal with made-up answers and scores (`python scripts/run_agents.py --rehearsal`) gives 97.5% intervals of about ±3.3% for both comparisons when τ is small. If the judge is good, the intervals get wider.

## Limits that we know already

- Only people who clicked are in the data. Most people don't.
- "Was the task completed?" is the person's opinion. The person can be wrong.
- The judge sees short parts of the sessions, no files and no pictures.
- The texts are in many languages.
- One reader gets many sessions in one go. It knows a little about this project from its memory, and is told to judge only by the text.

## Rules

Nothing above changes after the first comparison with human answers. Everything is reported. The judge's answers are uploaded before the comparison. No text of a session goes into this repository:
they are messages of real people, and the agents' answers have terms of their own.

## What happened during the reading (written before the comparison)

- 39 readers read the 4,512 texts (1,504 sessions, three times), no reader more than one kind of text. Every item was answered. In three of the 4,512 answers the quote was too short or not in the text, so they count as missing.
- No session was left out.
- The judge thinks better of the agents when it sees the agent's report: the average of `done` is 61 with the person's words only and 70 with the report. Its two numbers are nearly the same
  in every reading (correlation 0.97). So `done` against `yes` can't show much.
- The script was tested with mixed-up human answers: every τ is about 1.00, and both main comparisons contain 1.

## Correction, 25 Dec 2026: the judge had read too much (written before the second reading)

**What was wrong.** The plan says "we look at nothing that came after the answer". That was not true. The dataset gives each answer to the *last* turn of its task, and we cut the sessions there.
But the person often clicked earlier and then went on talking. In 609 of the 1,504 sessions the judge has seen at least one message that the person wrote after the click.

**An example.** The person clicks *no* after the third message, writes "please fix the chart", and the agent answers "Fixed!". The judge that listens to the person reads "please fix the chart", which was written
because of the *no*. The judge that listens to the agent reads "Fixed!", a report that the person never graded. Both help the person's side in our second comparison.

**Who found it.** One of the separate checkers, after the comparison. We checked it with our own code: the last click of the task agrees with the answer in 1,489 of 1,494 sessions. In 10 sessions there is no click on record.

**What we have already seen** (old cut): the judge on top of the free numbers 1.064 (97.5% interval: 1.027 to 1.102), person instead of agent 1.036 (1.010 to 1.063). In the 885 sessions
that were cut in the right place, the second comparison is 1.021 (0.991 to 1.052), so *not* clear. The old numbers are in `results/agents/first_cut/`, and they don't count any more.

**The repair.**

1. Every session now ends at the turn at which the person really clicked. The 10 sessions without a click are left out, so 1,494 sessions remain.
2. New readers read the 609 changed sessions, again in three versions, with the same task text word for word. The other 885 keep their first reading: their texts have not changed by a single letter.
3. New readers could be stricter or milder than the old ones. So they also read 120 unchanged sessions, drawn by chance, without being told. If the new numbers for these are more than 3 points higher or lower
   on average, or their correlation with the old ones is below 0.8, we say so next to the result. These second readings are used for nothing else.
4. The same two main comparisons, the same script, the same intervals. The repaired result replaces the old one, whatever it is.
5. The second part of the fourth study (choosing sessions of the agents) and the exploratory numbers used the same reading. They are computed again too.
6. In the order of the 32 agents, "all other sessions" wrongly held 763 further answers from the sessions that the judge had read. They are now taken out.

This second reading is not blind: we know the old result. That is why nothing else changes.

## Outcome of the repair, 25 Dec 2026

- **Were the new readers stricter or milder?** No. On the 120 sessions that both groups read, the new numbers are between 2.0 points lower and 0.3 points higher on average, and their correlation with the old ones is 0.90 to 0.96. Both are inside
  the limits that we had set (3 points, 0.8). Two of the 2,187 new answers could not be used.
- **Main comparison 1,** the judge on top of the free numbers: **1.054** (97.5% interval: 1.019 to 1.090). Still clear.
- **Main comparison 2,** the person instead of the agent: **1.017** (0.993 to 1.040). **Not clear any more.** With the mistake it looked clear (1.036, 1.010 to 1.063).

So the leak had made one of our two results. We can't say whether a judge should listen to the person or to the agent's report.

**Other remarks of the checker** that a reader should know:

- The person's words and the agent's report differ in length, too, so "a better witness" would have been too strong in any case.
- 13 answered turns without any text of the agent were left out, and all of these people had said "no".
- In 11 reports of agents and 7 texts of people the name of the agent's family appears.
- For 273 answers the first message of the session belongs to an earlier task.
- The judge sorts the agents well, but its level is about 13 points too low. Without human answers it would give every agent a wrong grade.
