// The setup as a picture in five steps. It changes with every switch and says in plain words what happens.

import { joyOf, robot } from './art.js'
import { h, put, s } from './ui.js'
import { info, inWords } from './state.js'

const many = v => Math.round(v).toLocaleString('en')

/** Five judges vote on one duel. Their size shows how much each one counts. */
const VOTERS = [[1, 'A'], [0.8, 'A'], [0.55, 'B'], [0.5, 'B'], [0.2, 'B']] // skill and vote
const SIZES = { majority: () => 1, average: () => 1, 'log-odds': skill => 0.55 + 0.75 * skill, ridge: (skill, i) => i === 3 ? 0.55 : 0.55 + 0.75 * skill }
function ballots(rule, members) {
  if (!members) return h('p', {}, '–')
  const size = SIZES[rule] || (() => 1)
  const each = VOTERS.slice(0, members).map(([skill, vote], i) => ({ skill, vote, size: size(skill, i) }))
  const forA = each.filter(v => v.vote === 'A').reduce((a, v) => a + v.size, 0) / each.reduce((a, v) => a + v.size, 0)
  const share = rule === 'majority' ? Math.sign(forA - 0.5) / 2 + 0.5 : forA
  return h('div', { class: 'ballots' },
    h('div', { class: 'row' }, each.map(v => h('span', { class: `voter ${v.vote}`, style: { width: `${26 * v.size}px` } }, robot(v.skill), h('b', {}, v.vote)))),
    h('div', { class: 'score' }, share > 0 && h('i', { class: 'A', style: { width: `${100 * share}%` } }, 'A'), share < 1 && h('i', { class: 'B', style: { width: `${100 * (1 - share)}%` } }, 'B')))
}

const bubbles = few => s('svg', { viewBox: '0 0 120 54', class: 'bubbles', 'aria-hidden': 'true' },
  [0, 1, 2].map(i => s('g', { opacity: few && i ? 0.25 : 1, transform: `translate(${4 + 39 * i} 0)` },
    s('rect', { x: 2, y: 2, width: 30, height: 13, rx: 5, class: 'question' }),
    s('rect', { x: 0, y: 20, width: 16, height: 26, rx: 4, class: 'answer' }), s('rect', { x: 19, y: 20, width: 16, height: 26, rx: 4, class: 'answer' }),
    [26, 31, 36].map((y, k) => [3, 22].map((x, side) => s('path', { d: `M${x} ${y}h${side ? 10 : 10 - 3 * k}`, class: 'words' }))))))

const book = kind => s('svg', { viewBox: '0 0 120 54', class: `book ${kind}`, 'aria-hidden': 'true' },
  s('g', { transform: 'translate(8 6) scale(1.12)' }, ...robot(0.7).cloneNode(true).childNodes),
  s('path', { d: 'M66 14c8-4 16-4 22 0 6-4 14-4 22 0v30c-8-4-16-4-22 0-6-4-14-4-22 0zM88 14v30', class: 'pages' }),
  kind === 'cheating' ? s('path', { d: 'M70 20l36 18M106 20L70 38', class: 'cross' }) : [21, 27, 33].map(y => [71, 93].map(x => s('path', { d: `M${x} ${y}h12`, class: 'words' }))))

export function story(onpick) {
  const node = h('ol', { class: 'story', 'aria-label': 'Your setup as a picture' })
  const steps = Object.fromEntries([['duels', 'The duels', 'question_types'], ['practice', 'The judges practise', 'learn_from'], ['team', 'The team', 'members'], ['vote', 'They vote', 'voting'], ['result', 'What it brings', 'baseline']].map(([key, title, target]) => {
    const picture = h('div', { class: 'picture' }), text = h('p', {})
    const box = h('li', { class: key }, h('button', { type: 'button', onclick: () => onpick(target), title: 'Show the switches for this step' }, h('b', {}, title), picture, text))
    node.append(box)
    return [key, { box, picture, text, said: null }]
  }))
  function say(key, words, picture, more = '') {
    const step = steps[key], said = [words, more].flat().join('')
    if (step.said === said) return
    if (step.said) { step.box.classList.remove('new'); void step.box.offsetWidth; step.box.classList.add('new') }
    step.said = said
    put(step.text, words); put(step.picture, picture())
  }

  function draw(values, result) {
    const judges = result.voters.filter(v => info.judge[v.judge].kind !== 'rule').sort((a, b) => info.judge[b.judge].agreement - info.judge[a.judge].agreement)
    const inside = judges.filter(v => v.seat >= 0.5), size = Math.round(judges.reduce((sum, v) => sum + v.seat, 0)), joy = joyOf(info.llms)
    const types = values.question_types
    const few = types.length || values.leave_out.length || values.share < 100 || values.new_judge_pairs
    say('duels', [`Two chatbots answer, one person picks the better answer. ${few ? 'You use only some duels' : `${many(info.pairs)} duels`}${types.length ? ` (${types.length === 1 ? types[0] : `${types.length} kinds of questions`})` : ''}. ${result.chatbots.length} chatbots get a grade.`,
      values.noise ? ` ${values.noise} of 100 people press the wrong button.` : ''], () => bubbles(few))
    say('practice', {
      'other chatbots': `First they see how people voted on other chatbots${result.learned_from ? `: ${many(result.learned_from)} votes` : ''}. So we learn whom to trust.`,
      'same votes': `They may only learn from the ${values.n} votes that also count for the grade. That is very little.`,
      cheating: 'They have already seen the answers of the exam. So the number looks better than it really is.',
    }[values.learn_from], () => book(values.learn_from))
    const extra = values.length ? ' “The longer answer” votes too.' : ''
    say('team', (size === 0 ? 'Nobody is in the team.' : size === 1 ? `Only one judge${inside[0] ? `: ${inside[0].judge}` : ''}.` : size === info.llms.length ? `All ${size} AI judges.` : `${size} of ${info.llms.length} AI judges: ${{ best: 'those that agree most often with people', random: 'drawn by lot', chosen: 'picked by you', 'one per family': 'the best one of every family' }[values.members]}.`) + extra
      + (values.extras.length ? ` Extra help: ${inWords('extras', values.extras)}.` : ''),
    () => h('div', { class: 'heads' }, judges.map(v => robot(joy(info.judge[v.judge]), v.seat >= 0.5))))
    say('vote', size === 0 ? 'Without judges there is nothing to vote on.' : size === 1 ? 'There is only one judge, so it decides alone.' : { majority: 'One judge, one vote. The majority wins, no matter how clearly.', average: 'One judge, one vote. A clear 30 to 2 counts more than a close 17 to 15.', 'log-odds': 'Better judges count more. Here the bigger a robot, the more it counts.', ridge: 'Better judges count more, and judges that copy each other count less.' }[values.voting] || info.control.voting.options[values.voting][1], () => ballots(values.voting, Math.min(5, size)), Math.min(5, size))
    const mine = Math.round(100 * result.committee.value), other = Math.round(100 * result.baseline.value)
    const against = { nobody: null, length: 'Voting for the longer answer', hindsight: 'The best judge in hindsight', 'one judge': values.baseline_judge }[values.baseline]
    say('result', `100 people with this team are as good as ${mine} people without it.${values.baseline === 'nobody' ? '' : ` ${against || 'The best judge alone'}: ${other}.`}`,
      () => h('div', { class: 'worths' }, [['', 100], ['team', mine]].map(([kind, value]) => h('div', { class: kind }, h('i', { style: { width: `${100 * Math.min(100, value) / Math.max(200, mine)}%` } }), kind && h('i', { class: value >= 100 ? 'extra' : 'less', style: { width: `${100 * Math.abs(value - 100) / Math.max(200, mine)}%` } }), h('b', {}, value)))))
  }
  return { node, draw }
}
