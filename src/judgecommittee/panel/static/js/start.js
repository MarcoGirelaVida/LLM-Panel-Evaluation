// Start: the whole idea as a picture to play with. No page before this one is needed to understand it.

import { post } from './api.js'
import { crowd, duel, robots, tick } from './art.js'
import { choice, h, icon, put, s } from './ui.js'
import { change, evaluate, info } from './state.js'

const DUELS = [
  { question: 'The leaves of my plant turn yellow. What should I do?', people: 0, judges: [27, 5],
    answers: ['You probably water it too much. Let the soil dry first, then water it once a week.', 'Plants are living things. They need light, air and water to grow.'],
    remark: 'A made-up example. Here most AI judges agree with the person.' },
  { question: 'Write a birthday wish for my best friend.', people: 1, judges: [21, 11],
    answers: ['On this joyous occasion I would like to convey my sincerest congratulations and wish you health, success and continued prosperity.', 'Happy birthday, you legend! Cake first, wisdom later.'],
    remark: 'A made-up example. Here most AI judges are wrong: they fall for the longer answer.' },
  { question: 'What is 17 times 6?', people: 0, judges: [30, 2],
    answers: ['102', '17 times 6 is 112, because 10 times 6 is 60 and 7 times 6 is 52.'],
    remark: 'A made-up example. Two AI judges can’t calculate either.' },
]
const FRIENDLY = { 'gpt-3.5-turbo': 'ChatGPT (2023)', 'gpt-4': 'GPT-4', 'claude-v1': 'Claude 1', 'claude-instant-v1': 'Claude Instant', 'palm-2': 'PaLM 2 (Google)', 'vicuna-13b': 'Vicuna 13B', 'vicuna-7b': 'Vicuna 7B' }
const callIt = name => FRIENDLY[name] || name
const RULES = { ridge: 'Better ones more, copycats less', majority: 'All count the same' }
const place = () => info.demo ? 'start-demo' : 'start'
const HUNDRED = 100

export function page(main) {
  const judges = [...info.llms].sort((a, b) => b.agreement - a.agreement), names = judges.map(j => j.name)
  const isGpt = j => j.family === 'GPT'
  const graded = info.chatbots.filter(c => c.pairs >= info.preregistered.min_pairs).map(c => c.name)
  const kept = JSON.parse(localStorage.getItem(place()) || '{}')
  const now = {
    team: new Set((kept.team || names).filter(n => names.includes(n))), rule: kept.rule || 'ridge', people: kept.people || 100,
    chatbot: graded.includes(kept.chatbot) ? kept.chatbot : graded.includes('vicuna-13b') ? 'vicuna-13b' : graded[0],
    done: new Set(kept.done), record: kept.record || 0,
  }
  let asked = 0, polls = null, worth = null, round = 0, alive = true, best = null
  const remember = () => localStorage.setItem(place(), JSON.stringify({ ...now, team: [...now.team], done: [...now.done] }))
  const setup = (team = now.team, rule = now.rule) => ({ ...info.preregistered, members: 'chosen', chosen: [...team].sort(), voting: rule })

  // --- The parts of the picture ---------------------------------------------------------------------------

  const people = crowd(), sum = crowd(), bots = robots(judges, name => {
    now.team.has(name) ? now.team.delete(name) : now.team.add(name)
    update()
  })
  const peopleCount = h('b', { class: 'big' }), teamCount = h('b', { class: 'big' }), sumCount = h('b', { class: 'big' })
  const slider = h('input', { type: 'range', min: 20, max: 300, step: 10, value: now.people, 'aria-label': 'People you ask' })
  slider.addEventListener('input', () => { now.people = Number(slider.value); asked = 0; update() })
  const ruleBox = h('div', {}), says = h('p', { class: 'says' }), presets = h('div', { class: 'quick' }, Object.entries({
    All: () => names, 'The best one': () => [names[0]], 'The 5 worst': () => names.slice(-5), 'No GPT': () => judges.filter(j => !isGpt(j)).map(j => j.name), Nobody: () => [],
  }).map(([name, pick]) => h('button', { onclick: () => { now.team = new Set(pick()); update() } }, name)))

  let example = 0
  const duelBox = h('div', {}), nextDuel = () => put(duelBox, duel(DUELS[example++ % DUELS.length]))
  nextDuel()

  const lanes = h('div', { class: 'chart lanes' }), told = h('p', { class: 'told', 'aria-live': 'polite' }), missions = { team: h('ol', { class: 'missions row' }), poll: h('ol', { class: 'missions' }) }
  const askOne = h('button', { class: 'main', onclick: () => ask(1) }), askMany = h('button', { onclick: () => ask(HUNDRED) }, 'Do that 100 times')
  const who = h('select', { 'aria-label': 'Chatbot', onchange: e => { now.chatbot = e.target.value; asked = 0; update() } },
    graded.map(name => h('option', { value: name, selected: name === now.chatbot }, callIt(name))))

  main.append(h('div', { class: 'start' },
    h('section', { class: 'opening' },
      h('div', {}, h('h1', {}, 'Can AI judges help people judge?'),
        h('p', {}, 'Which chatbot gives better answers? Ask people! They read two answers to the same question and pick the better one. But people are slow and cost money.'),
        h('p', {}, 'AI judges can pick as well, thousands of times and almost for free. But they make mistakes.'),
        h('p', {}, h('b', {}, 'So put both together. How much do the AI judges help? Find out by playing.'))),
      h('div', { class: 'card' }, h('header', { class: 'card-head' }, h('div', {}, h('h2', {}, 'This is one duel')), h('button', { class: 'quiet', onclick: nextDuel }, 'Next duel')), duelBox)),

    h('section', {}, h('h2', { class: 'step' }, h('span', {}, '1'), 'Put your team together'),
      h('div', { class: 'equation' },
        h('div', { class: 'card tile' }, h('header', {}, peopleCount, h('span', {}, 'people vote. You pay for every one of them.')), slider, people.node),
        h('b', { class: 'sign', 'aria-hidden': 'true' }, '+'),
        h('div', { class: 'card tile' }, h('header', {}, teamCount, h('span', {}, 'AI judges help. The happier a robot, the more often it agrees with people. Click it to send it to sleep.')), bots.node, presets, ruleBox),
        h('b', { class: 'sign', 'aria-hidden': 'true' }, '='),
        h('div', { class: 'card tile sum' }, h('header', {}, sumCount, h('span', {}, 'people: your result is as good as if you had asked that many, without any AI.')), sum.node, says)),
      h('div', { class: 'card tasks' }, h('h2', {}, 'Things to find out'), missions.team)),

    h('section', {}, h('h2', { class: 'step' }, h('span', {}, '2'), 'Try it out: does it really help?'),
      h('div', { class: 'trying' },
        h('div', { class: 'card' }, h('div', { class: 'asking' }, h('label', {}, 'How often does ', who, ' win its duels?'), askOne, askMany), told, lanes),
        h('div', { class: 'card' }, h('h2', {}, 'Things to find out'), missions.poll))),

    h('section', { class: 'card more' }, h('div', {}, h('h2', {}, 'Ready for more?'),
      h('p', { class: 'muted' }, 'In the Lab you can change every part of the study: how the judges vote, where they practise, how careless the people are and more. The numbers come from 5,240 real duels of 2023, in which people and 32 AI judges voted. The judges first learned from about 4,600 votes on other chatbots.')),
    h('button', { class: 'main', onclick: openLab }, icon('lab'), 'Open my team in the Lab'))))

  function openLab() {
    const all = now.team.size === names.length
    change({ ...info.preregistered, ...(all ? {} : { members: 'chosen', chosen: [...now.team].sort() }), voting: now.rule }, 'From the start page')
    location.hash = '#/lab'
  }

  // --- Asking people ------------------------------------------------------------------------------------------

  let timer
  function ask(count) {
    if (!polls) return
    clearInterval(timer)
    if (count === 1) { asked = Math.min(polls.alone.length, asked + 1); return drawPolls(true) }
    const goal = Math.min(polls.alone.length, asked + count)
    timer = setInterval(() => {
      asked = Math.min(goal, asked + 4); drawPolls(asked >= goal)
      if (asked >= goal) clearInterval(timer)
    }, 60)
  }

  // --- After every change ----------------------------------------------------------------------------------------

  async function update() {
    const here = ++round
    remember()
    bots.draw(now.team)
    put(peopleCount, now.people); put(teamCount, now.team.size)
    slider.style.setProperty('--at', `${(now.people - 20) / 280 * 100}%`)
    put(ruleBox, now.team.size > 1 && h('div', { class: 'who-counts' }, h('span', { class: 'small muted' }, 'If they disagree'), choice(RULES, now.rule, rule => { now.rule = rule; update() })))
    put(askOne, `Ask ${now.people} people`)
    const [result, poll] = await Promise.all([evaluate(setup(), 0), post('polls', { setup: setup(), chatbot: now.chatbot, people: now.people }),
      best || evaluate(setup([names[0]], 'ridge'), 0).then(r => { best = r.committee.value })])
    if (here !== round || !alive) return
    worth = result.committee.value; polls = poll
    if (worth > now.record && now.team.size) { now.record = worth; remember() }
    drawSum(); drawPolls(true)
  }

  function drawSum() {
    const total = Math.round(now.people * worth), extra = total - now.people
    put(sumCount, total)
    const size = Math.min(people.fit(now.people), sum.fit(total)) // the same size on both sides, so that the crowds can be compared
    people.draw(now.people, 0, size); sum.draw(now.people, extra, size)
    put(says, now.team.size === 0 ? 'Nobody helps, so your people count as what they are.' : [
      extra ? [h('b', { class: 'extra' }, `${extra} more people, for free. `)] : 'These judges don’t help at all. ',
      now.team.size > 1 && Math.abs(worth - best) > 0.005 && (worth > best ? `The best judge alone brings ${Math.round(now.people * best) - now.people}.` : `Not a good team: the best judge alone brings ${Math.round(now.people * best) - now.people}.`)])
  }

  const helps = () => now.team.size > 0 && polls.helped_within < 0.95 * polls.alone_within
  function drawPolls(settled) {
    const { truth, judges_say: say, alone, helped } = polls, hundred = v => Math.round(100 * v), name = callIt(now.chatbot)
    const last = asked - 1
    if (settled) {
      put(told, !asked ? `Press the button. ${now.people} people judge one duel each.`
        : asked < 20 ? [`${now.people} people say: ${name} wins `, h('b', {}, hundred(alone[last])), ' of 100 duels. The truth is ', h('b', {}, hundred(truth)), '. ',
          now.team.size ? ['With the help of your judges it becomes ', h('b', { class: 'extra' }, hundred(helped[last])), '. '] : '', asked === 1 ? 'Ask again: other people, another answer.' : `That was poll number ${asked}.`]
          : ['9 of 10 polls of people alone land within ', h('b', {}, (100 * polls.alone_within).toFixed(1)), ' of the truth. ', now.team.size > 0 && ['With your judges, within ', h('b', { class: 'extra' }, (100 * polls.helped_within).toFixed(1)), '.', !helps() && ' So they hardly help here.']])
      check()
    }
    put(lanes, polling(lanes.clientWidth || 600, { truth, say, alone: alone.slice(0, asked), helped: now.team.size ? helped.slice(0, asked) : [], within: asked >= 20 ? [polls.alone_within, polls.helped_within] : null, helps: helps(), span: Math.max(...alone.map(v => Math.abs(v - truth)), say == null ? 0 : Math.abs(say - truth)) + 0.02, name }))
  }

  // --- Things to find out --------------------------------------------------------------------------------------------

  const n = v => Math.round(100 * v)
  const noGpt = () => now.team.size > 1 && !judges.some(j => isGpt(j) && now.team.has(j.name))
  const MISSIONS = {
    team: [
      { id: 'nobody', title: 'Send all judges to sleep.', met: () => now.team.size === 0, learned: () => 'Without judges, 100 people count as 100. This is where you start.' },
      { id: 'one', title: 'Wake up one judge only. Which one helps most?', met: () => now.team.size === 1 && worth >= best - 1e-9, hint: () => now.team.size === 1 && `This one turns 100 people into ${n(worth)}. Another one is better.`,
        learned: () => `${names[0]}: it turns 100 people into ${n(best)}. No other judge does better alone.` },
      { id: 'weak', title: 'The best judge is a GPT. Can a team without any GPT beat it?', met: () => noGpt() && worth > best, hint: () => noGpt() && `${n(worth)} against ${n(best)}. Not yet.`,
        learned: () => 'Yes! Many weaker judges can beat a strong one, if better judges count more and copycats less.' },
      { id: 'equal', title: 'Take all judges and let all count the same.', met: () => now.team.size === names.length && now.rule === 'majority', learned: () => `Bad idea: only ${n(worth)}. The many poor judges outvote the few good ones.` },
      { id: 'double', title: 'Find a team that doubles your people.', met: () => worth >= 2, hint: () => `Nobody has managed it yet.${now.record > 1 ? ` Your best team turns 100 into ${n(now.record)}.` : ''}`, learned: () => 'Unbelievable. Please write a paper about it.' },
    ],
    poll: [
      { id: 'ask', title: 'Ask people. Then ask again.', met: () => asked >= 2, learned: () => 'Other people, another answer. A poll is almost never exactly right.' },
      { id: 'many', title: 'Ask 100 times. Which row is closest to the truth?', met: () => asked >= 100 && now.team.size > 0,
        learned: () => 'The green one. People alone are right on average, but they jump around. Judges alone never jump, but they can be wrong every time, and only people can tell you. Together they are best.' },
      { id: 'more', title: 'Ask more people. What happens to the rows?', met: () => asked >= 20 && now.people >= 200, learned: () => 'They get narrower, but slowly: to halve the error you need four times as many people. This is why free help is welcome.' },
    ],
  }
  const learned = JSON.parse(localStorage.getItem(`${place()}-learned`) || '{}')
  function check() {
    for (const [part, list] of Object.entries(MISSIONS)) {
      put(missions[part], list.map(m => {
        if (m.met()) { now.done.add(m.id); learned[m.id] = m.learned() }
        const done = now.done.has(m.id), text = done ? learned[m.id] : m.hint?.()
        return h('li', { class: done ? 'done' : '' }, tick(done), h('div', {}, h('span', {}, m.title), text && h('p', {}, text)))
      }))
    }
    remember()
    localStorage.setItem(`${place()}-learned`, JSON.stringify(learned))
  }

  let width = innerWidth
  const resize = () => { if (innerWidth !== width && worth) { width = innerWidth; drawSum(); drawPolls(false) } }
  addEventListener('resize', resize)
  update().catch(problem => put(told, problem.message))
  return () => { alive = false; clearInterval(timer); removeEventListener('resize', resize) }
}

/** Three rows of dots around the truth: people alone, people with judges, judges alone. */
function polling(width, { truth, say, alone, helped, within, span, name, helps }) {
  const narrow = width < 520, left = narrow ? 8 : 128, right = width - 12, middle = (left + right) / 2, reach = (right - left) / 2
  const x = v => middle + (v - truth) / span * reach, row = 92, top = 42
  const radius = 3.1, step = 2 * radius + 0.6
  const stack = values => {
    const heights = new Map()
    return values.map(v => { const bin = Math.round(x(v) / step), at = heights.get(bin) || 0; heights.set(bin, at + 1); return [bin * step, at] })
  }
  const lane = (i, label, values, kind, wide) => {
    const floor = top + (i + 1) * row - 14, dots = stack(values), tallest = Math.max(1, ...dots.map(d => d[1] + 1)), squeeze = Math.min(step, (row - (narrow ? 40 : 26)) / tallest)
    return s('g', { class: `lane ${kind}` },
      s('text', { x: narrow ? left : left - 12, y: narrow ? floor - row + 32 : floor - 22, 'text-anchor': narrow ? 'start' : 'end', class: 'strong halo' }, label[0], s('tspan', { x: narrow ? left + 100 : left - 12, dy: narrow ? 0 : 17, class: 'light' }, label[1])),
      wide && values.length > 0 && s('rect', { class: 'reach', x: x(truth - wide), y: floor + 1, width: x(truth + wide) - x(truth - wide), height: 6, rx: 3 }),
      s('line', { x1: left, x2: right, y1: floor, y2: floor, class: 'axis-line' }),
      dots.map(([cx, at], k) => s('circle', { cx, cy: floor - radius - 1 - at * squeeze, r: radius, class: k === values.length - 1 && values.length < 20 ? 'newest' : '' })))
  }
  const floor = top + 3 * row - 14, out = say != null, apart = 100 * span > 20 ? 10 : 5
  const ticks = Array.from({ length: 21 }, (_, i) => i * 5).filter(v => v % apart === 0 && Math.abs(v / 100 - truth) < span - 0.005)
  const line = s('line', { x1: x(truth), x2: x(truth), y1: 24, y2: floor + 8, class: 'truth' })
  return s('svg', { viewBox: `0 0 ${width} ${top + 3 * row + 36}`, height: top + 3 * row + 36, role: 'img', 'aria-label': 'Where the polls land' }, line,
    lane(0, ['People alone', 'jump around'], alone, 'alone', within?.[0]), lane(1, ['With judges', helps ? 'jump less' : 'jump as much'], helped, 'helped', within?.[1]),
    lane(2, ['Judges alone', out ? 'never move' : 'all asleep'], [], 'machines'),
    out && s('g', { class: 'marker', transform: `translate(${x(say) - 13} ${floor - 27})` }, s('g', { transform: 'scale(.65)' }, s('path', { d: 'M20 8V3.6', class: 'aerial' }), s('circle', { cx: 20, cy: 3, r: 2.4, class: 'bulb' }), s('rect', { x: 5, y: 8, width: 30, height: 24, rx: 8, class: 'face' }), s('circle', { cx: 14, cy: 17.5, r: 2.5, class: 'eye' }), s('circle', { cx: 26, cy: 17.5, r: 2.5, class: 'eye' }), s('path', { d: 'M13 25q7 4 14 0', class: 'mouth' }))),
    out && s('text', { x: x(say) + (x(say) > right - 95 || say < truth && x(say) > left + 95 ? -18 : 18), y: floor - 10, 'text-anchor': x(say) > right - 95 || say < truth && x(say) > left + 95 ? 'end' : 'start', class: 'strong halo' }, `They say ${Math.round(100 * say)}`),
    s('text', { x: x(truth), y: 15, 'text-anchor': 'middle', class: 'strong' }, `The truth: ${name} wins ${Math.round(100 * truth)} of 100`),
    ticks.map(v => s('text', { x: x(v / 100), y: floor + 24, 'text-anchor': 'middle' }, v)),
    s('text', { x: middle, y: floor + 43, 'text-anchor': 'middle', class: 'light' }, 'won duels of 100'))
}
