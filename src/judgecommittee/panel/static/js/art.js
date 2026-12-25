// Small pictures: people, robots that judge, and the crowd of people that a poll is worth.

import { h, icon, s, tip } from './ui.js'

/** A mouth between sulking (0) and beaming (1). */
const mouth = joy => `M13 ${27 - 4 * joy}Q20 ${20.5 + 11.5 * joy} 27 ${27 - 4 * joy}`

/** A robot's face. It smiles more, the more often it agrees with people. Out of the team it sleeps. */
export function robot(joy, awake = true) {
  return s('svg', { viewBox: '0 0 40 36', class: `robot ${awake ? '' : 'asleep'}`, 'aria-hidden': 'true' },
    s('path', { class: 'aerial', d: 'M20 8V3.6' }), s('circle', { class: 'bulb', cx: 20, cy: 3, r: 2.2 }),
    s('rect', { class: 'face', x: 5, y: 8, width: 30, height: 24, rx: 8 }),
    awake ? [14, 26].map(x => s('circle', { class: 'eye', cx: x, cy: 17.5, r: 2.5 })) : [14, 26].map(x => s('path', { class: 'lid', d: `M${x - 3} 17q3 2.6 6 0` })),
    s('path', { class: 'mouth', d: awake ? mouth(joy) : 'M16.5 26h7' }))
}
/** How happy a judge looks: its place among all judges, from the worst (0) to the best (1). */
export function joyOf(judges) {
  const order = [...judges].sort((a, b) => a.agreement - b.agreement).map(j => j.name)
  return judge => order.indexOf(judge.name) / (order.length - 1)
}

/** Robots to switch on and off. Returns {node, draw(names of the team)}. */
export function robots(judges, onpick) {
  const joy = joyOf(judges)
  const buttons = new Map(judges.map(j => [j.name, tip(h('button', { type: 'button', class: 'bot', onclick: () => onpick(j.name) }), () => [
    h('b', {}, j.name), h('div', {}, `Agrees with people in ${Math.round(100 * j.agreement)} of 100 duels. Tossing a coin gives 50.`)])]))
  return {
    node: h('div', { class: 'bots', role: 'group', 'aria-label': 'AI judges' }, [...buttons.values()]),
    draw(team) {
      for (const j of judges) {
        const on = team.has(j.name), button = buttons.get(j.name)
        if (button.getAttribute('aria-pressed') === String(on)) continue
        button.setAttribute('aria-pressed', String(on))
        button.setAttribute('aria-label', `${j.name}, agrees with people in ${Math.round(100 * j.agreement)} of 100 duels`)
        button.replaceChildren(robot(joy(j), on))
      }
    },
  }
}

/** A crowd: `people` grey figures and `extra` green ones. New figures pop up one after the other. */
export function crowd() {
  const node = h('div', { class: 'crowd', role: 'img' })
  return {
    node,
    fit: count => figure(node.clientWidth || 300, node.clientHeight || 150, count),
    draw(people, extra, size) {
      node.style.setProperty('--size', `${size}px`)
      node.setAttribute('aria-label', extra ? `${people} people and ${extra} more` : `${people} people`)
      const total = people + extra
      while (node.children.length > total) node.lastChild.remove()
      let late = 0
      while (node.children.length < total) node.append(h('i', { style: { '--late': `${Math.min(900, 12 * late++)}ms` } }))
      ;[...node.children].forEach((one, i) => one.classList.toggle('extra', i >= people))
    },
  }
}
/** The width of one figure so that `count` of them fill the box but don't leave it. */
function figure(width, height, count) {
  for (let size = 21; size > 4; size -= 0.5) {
    if (Math.floor(width / (size + 2)) * Math.floor(height / (1.75 * size + 3)) >= count) return size
  }
  return 4
}

/** One duel: a question, two answers, and who picked which. */
export function duel({ question, answers, people, judges, remark }) {
  const answer = (text, i) => h('div', { class: `reply ${people === i ? 'picked' : ''}` },
    h('b', {}, `Chatbot ${'AB'[i]}`), h('p', {}, text),
    h('div', { class: 'votes' }, people === i && h('span', { class: 'person-vote' }, h('i', { class: 'figure' }), 'A person picks this'),
      h('span', { class: 'robot-vote' }, robot(0.7), `${judges[i]} of 32 AI judges`)))
  return h('div', { class: 'duel' }, h('p', { class: 'asked' }, h('span', {}, question)), h('div', { class: 'replies' }, answers.map(answer)), h('p', { class: 'small muted' }, remark))
}

export const tick = done => h('span', { class: `tick ${done ? 'done' : ''}` }, done && icon('yes'))
