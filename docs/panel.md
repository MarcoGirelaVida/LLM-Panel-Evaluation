# The control panel

A local web page to change the analysis, run experiments and see at once what a change does. The main
number is always the same: how much are 100 human votes worth if a committee of LLM judges helps?

## Start

```
git fetch && git switch ai-pilot
pixi run panel
```

The first start installs the packages and downloads the data (a few minutes). Later it takes a few
seconds. The browser opens <http://localhost:8032>. Stop it with Ctrl+C.

`pixi run panel-demo` runs the same panel on made-up votes, without the dataset.

Everything runs on your computer. The page only answers to your own browser, and the dataset is never
sent or committed.

## New here? Two minutes on the Start page

The panel opens on **Start**, which needs no knowledge at all. You put a team together (some people, some AI judges), see how large a
crowd the team is worth, and press "ask again" to watch how much luck is in a small poll. "Things to find out" gives you small missions.

When you want to change the real study, go to the **Lab**. It opens in the **Simple** view with only the few switches that matter most. At the top, a picture in five
steps shows what the computer does with your setup: *duels, practice, team, vote, result*. It changes with every switch. "All settings"
shows the rest.

## The pages

| Page | What it is for |
|---|---|
| **Start** | The idea as a game. The polls are made up on your computer, but the judges are as good as in the real data. |
| **Lab** | Change one thing and see the result: members, voting rule, baseline, where the weights are learned, which data. A trail shows the effect of every change. Pin a result to compare against it. |
| **Sweep** | One setting over many values as a curve, for example the number of judges from 1 to 32. Optionally one curve per value of a second setting. |
| **Experiments** | Studies that need more than one setup, for example all 20 committees side by side, or "What else could a judge tell us?". You can add your own. |
| **Runs** | Everything you saved. Compare runs, add notes, repeat a run to check it, copy an entry for the analysis log. |
| **Judges** | How good each judge is, how alike they vote, who copies whom. |
| **Pairs** | The questions and answers themselves, for example the ones where all 32 judges disagree with the person. |
| **What if** | A small model: how good and how different would judges have to be for twice the data? |
| **Guide** | What the words mean, keyboard shortcuts, and code to copy for your own ideas. |

## Extra information

A vote only says which answer is better. In the Lab, under "Extra information", the ridge rule may also
use GPT-4's checklist (20 ratings of both answers and the errors it found), the length and layout of
the answers, and which chatbot is the opponent. The tab "Weights" then shows what each of them adds.
This is exploratory: the preregistered committee only uses votes.

**One judge of today.** You can also switch on the two answers of Claude Opus 5.6 from the third study: which answer is better, and which
gives more of what the person needs. Opus read only 1,500 of the 5,240 pairs, so the panel then grades on these pairs. For a fair comparison,
the committee without Opus has to be graded on them too: switch on "Grade on the pairs that Claude Opus 5.6 read". The
committee is then worth 135, not 139. The page "Experiments" shows the saved results of studies 2 to 7 (their names start with "Saved").

## Preregistered or exploratory

The panel starts with the preregistered setup. As soon as you change anything, it says "Exploratory" and
lists the differences. Saved runs and the log entries remember them too, so nobody can mix them up
later. A run also stores the version of the code (a `+` means that files were changed since the last
commit).

A warning that no tool can take away: whoever tries 50 setups finds one that looks good by luck. Use
the panel to understand the result, not to pick the prettiest one.

## Add your own ideas

After each change, press **Reload code** at the bottom left. If the new code has a mistake, the panel
shows it and keeps running with the old code.

| You want to add | Where | What you write |
|---|---|---|
| a voting rule | `src/judgecommittee/rules.py` | a function that returns one weight per judge, with `@rule(...)` above it |
| an experiment | `src/judgecommittee/studies.py` | a function that returns charts and tables, with `@experiment(...)` above it |
| a setting | `src/judgecommittee/setup.py` and `engine.py` | a field with its label, help text and control, and the line of the engine that uses it |

The Guide page has an example for each that you can copy. New settings appear in the Lab, in sweeps, in
links and in saved runs by themselves.

## How the code is organised

```
setup.py         one experiment = one Setup. Its defaults are the preregistration
rules.py         voting rules
engine.py        runs a Setup: learn on other chatbots, grade this one, bootstrap interval
same_votes.py    the hard case: learn from the same few votes that grade the chatbot
extras.py        information besides the votes: GPT-4's checklist, layout, opponent
experiments.py   sweeps, and what an experiment is
studies.py       exploratory studies: why does the committee stop where it stops?
theory.py        the formulas behind "What if"
saved_studies.py  the results of studies 2 to 7 as experiments
panel/server.py  answers the page's questions
panel/polls.py   the made-up polls of the Start page
panel/static/    the page: plain JavaScript, no build step. start.js is the game, story.js the five-step
                 picture, art.js draws the people and the robots
```

The engine gives the same numbers as the first, slower analysis (`analysis.py`). A test checks this for
the preregistered committee, its interval and six other committees.

## If something goes wrong

- *"The panel's server doesn't answer"*: look at the terminal where you started it.
- *Port in use*: `pixi run python -m judgecommittee.panel.server --port 8040`.
- *"No chatbot has enough pairs"*: your data settings leave too few pairs. Lower "Pairs a chatbot needs".
- pixi is set up for Linux (`linux-64`) only. For a Mac or Windows laptop, add its platform to
  `pixi.toml`.
