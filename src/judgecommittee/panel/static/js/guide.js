// Guide: the words, the pages, the shortcuts, and how to add your own ideas.

import { h } from './ui.js'

const code = text => h('pre', {}, text)
const card = (id, title, ...body) => h('section', { class: 'card stack', id: `guide-${id}` }, h('h2', {}, title), body)

export function page(main, [part]) {
  main.append(h('div', { class: 'head' }, h('div', {}, h('h1', {}, 'Guide'), h('p', {}, 'What the numbers mean, what each page is for, and how to add your own ideas.'))), h('div', { class: 'guide' },
    card('idea', 'The idea in one example', h('p', {}, 'You want to know how often a chatbot wins against others. 100 people vote on 100 pairs of answers. That gives an estimate with some noise. Now LLM judges vote on the same pairs, and on thousands more, almost for free. If the judges often agree with people, their cheap votes remove part of the noise. With a good judge, 100 human votes can be worth as much as 127 without judges. This number is what the panel shows.'),
      h('p', {}, 'The question of the project: can a committee of judges make them worth 200, twice the data? And does it beat the best single judge?')),
    card('words', 'Words', h('dl', {}, [
      ['Saving factor τ', 'What one human vote is worth. τ = 1.39 means that 100 votes are worth 139. τ = 1 / (1 − R²), where R² is the share of the human votes’ spread that the judges can predict.'],
      ['Gain', 'τ of the committee divided by τ of the baseline. +9% means that each human vote is worth 9% more with the committee than with the baseline.'],
      ['95% interval', 'How far the result moves if we had drawn other questions. If the interval of the gain includes 0%, the difference may be luck.'],
      ['Preregistered', 'Decided and published before the main analysis. (The agreement of single judges had been looked at before.) Everything else is exploratory: good for ideas, weak as evidence.'],
      ['Learn from other chatbots', 'Weights for grading GPT-4 come only from pairs without GPT-4. So no human vote is used twice. But it needs about 4,600 votes on other chatbots. Choose “The same few votes” to see what remains without them.'],
      ['Ridge', 'A regression that finds the weights which predict the human vote best, pulled towards zero so that it doesn’t learn noise.'],
      ['Log-odds', 'Each judge’s weight comes from its own agreement with people, as if all judges made their mistakes independently.'],
      ['Extra information', 'What the ridge rule may use besides the votes: GPT-4’s checklist for both answers, their length and layout, and who the opponent is. Exploratory.'],
      ['Likeness', 'Correlation between the votes of two judges on the pairs of one chatbot. High likeness means that the second judge adds little.'],
    ].map(([a, b]) => [h('dt', {}, a), h('dd', {}, b)]))),
    card('pages', 'Pages', h('dl', {}, [
      ['Start', 'The idea as a game: put a team together and ask the crowd again and again.'],
      ['Lab', 'One setup, its result, and the effect of every change you made.'], ['Sweep', 'One setting over many values, as a curve. Optionally one curve per value of a second setting.'],
      ['Experiments', 'Studies that need more than one setup. You can add your own.'], ['Runs', 'Everything saved. Compare, annotate, repeat, copy a log entry.'],
      ['Judges', 'Skill and likeness of each judge.'], ['Pairs', 'The questions and answers themselves.'], ['What if', 'A small model that shows what would be needed for twice the data.'],
    ].map(([a, b]) => [h('dt', {}, h('a', { href: `#/${a.toLowerCase().replace(' ', '')}` }, a)), h('dd', {}, b)]))),
    card('keys', 'Keyboard', h('dl', {}, [[['Ctrl', 'Z'], 'undo'], [['Ctrl', 'Y'], 'redo'], [['P'], 'pin the current result (Lab)'], [['S'], 'save the run (Lab)'], [['R'], 'back to the preregistered setup (Lab)'], [['1'], 'to 9: go to a page'], [['?'], 'this guide']]
      .map(([keys, what]) => [h('dt', {}, keys.map(k => [h('kbd', {}, k), ' '])), h('dd', {}, what)]))),
    card('rule', 'Add a voting rule', h('p', {}, 'Write a function in ', h('code', {}, 'src/judgecommittee/rules.py'), '. It gets the training votes and returns one weight per judge. Press “Reload code” at the bottom left, and it appears in the Lab, in sweeps and in the experiments.'),
      code(`@rule("squared", "Weights that grow with the square of a judge's skill.")
def squared(train: Training, members: Index, penalty: float) -> Array:
    return on(members, train, (2 * train.agreement[members] - 1) ** 2)`)),
    card('experiment', 'Add an experiment', h('p', {}, 'Write a function in ', h('code', {}, 'src/judgecommittee/studies.py'), '. Its arguments become input fields and its docstring becomes the explanation. It returns blocks: text, numbers, bars, lines, dots, split or table. Then press “Reload code”.'),
      code(`@experiment("GPT-4 against the rest", minutes=0.1)
def gpt4_or_rest(run: Run, draws: int = 400) -> list[Block]:
    """Is a committee without GPT-4 as good as GPT-4 alone?"""
    others = tuple(j for j in run.engine.voters if not j.startswith(("gpt-4", "answer")))
    outcome = run.engine.run(replace(run.setup, members="chosen", chosen=others), draws)
    row = {"label": "without GPT-4", "role": "committee", **outcome.gain}
    return [blocks.bars("Gain over the best judge", [row], start=0.9, reference=(1.0, "same"))]`)),
    card('setting', 'Add a setting', h('p', {}, 'Add a field to ', h('code', {}, 'Setup'), ' in ', h('code', {}, 'src/judgecommittee/setup.py'), ' with its label, help text and control, and use it in ', h('code', {}, 'engine.py'), '. The Lab, the sweeps, the links and the saved runs then know it. Its default must be the preregistered value.')),
    card('files', 'Where things are', h('p', {}, 'Saved runs are JSON files in ', h('code', {}, 'results/runs'), '. Commit the ones that matter. The dataset stays in ', h('code', {}, 'data/raw'), ', which git ignores because its licence doesn’t allow sharing it. The panel only answers on this computer.'))))
  if (part) document.getElementById(`guide-${part}`)?.scrollIntoView()
}
