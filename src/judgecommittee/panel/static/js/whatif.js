// What if: a small model of a committee, to see which knob matters.

import { get, post } from './api.js'
import { COLOUR, lines, skillMap } from './charts.js'
import { chartCard } from './card.js'
import { h, percent, put, unit, worth, worthFine, worthName } from './ui.js'

const keep = { agreement: 0.72, alike: 0.71, judges: 5, human_agreement: 0.75, votes_per_pair: 1 }
const SLIDERS = [
  ['agreement', 'How often one judge agrees with a person', 0.5, 0.95, 0.005, v => percent(v, 1), 'A coin flip gives 50%. The best judge in our data gives 79%.'],
  ['alike', 'How alike the judges vote', 0, 1, 0.01, v => v.toFixed(2), 'Correlation between the votes of two judges. 1 means that they are copies.'],
  ['judges', 'Number of judges', 1, 100, 1, String, ''],
  ['human_agreement', 'How often two people agree', 0.55, 1, 0.005, v => percent(v, 1), 'Our data has one vote per pair, so nobody knows this number for it. Published numbers for this website are around 70 to 80%.'],
  ['votes_per_pair', 'Human votes per pair', 1, 9, 1, String, 'With several votes per pair, the truth is their average, which is less noisy. But each vote costs money.'],
]

export function page(main) {
  let now = null, real = [], round = 0, here = true, waiting
  const outputs = {}, inputs = {}, big = h('div', { class: 'hero' }), words = h('div', { class: 'verdict' })
  const controls = h('section', { class: 'card setup', style: { 'padding-top': '16px' } }, SLIDERS.map(([name, label, min, max, step, format, help]) => {
    const input = inputs[name] = h('input', { type: 'range', min, max, step, value: keep[name], 'aria-label': label, oninput: () => set({ [name]: Number(input.value) }) })
    outputs[name] = [h('output', {}), format]
    return h('div', { class: 'setting' }, h('div', { class: 'top' }, label, outputs[name][0]), input, help && h('p', { class: 'hint' }, help))
  }), h('h3', { style: { margin: '14px 0 6px' } }, 'Start from our data'), h('div', { class: 'chips' }))
  const map = chartCard({ title: 'Skill against likeness', name: 'what-if-map', note: 'Stronger green saves more. The thick line is twice the data. Click or drag to move the circle. Violet points are our data.',
    draw: w => now && skillMap(w, { map: now.map, point: [keep.agreement, keep.alike], real, format: v => worth(v), onpick: (x, y) => set({ agreement: Math.round(x * 200) / 200, alike: Math.round(y * 100) / 100 }) }) })
  const curve = chartCard({ title: 'More judges of the same kind', name: 'what-if-curve', note: 'The curve flattens quickly, because similar judges repeat each other.',
    draw: w => now && lines(w, { height: 250, series: [{ name: 'committee', role: 'committee', points: now.curve.filter(p => p.y != null) }, now.limit && { name: 'endless judges', colour: COLOUR.pinned, dashed: true, points: now.curve.map(p => ({ x: p.x, y: now.limit })) }].filter(Boolean),
      x: 'number of judges', y: worthName(), log: true, formatY: (v, axis) => axis ? (unit.votes ? String(Number((100 * v).toFixed(1))) : v.toFixed(2)) : worthFine(v), marker: keep.judges, reference: [2, 'twice the data'], showReference: now.limit > 1.8 }),
    data: () => ({ columns: ['judges', 'τ'], rows: now.curve.map(p => [p.x, p.y]) }) })
  main.append(h('div', { class: 'head' }, h('div', {}, h('h1', {}, 'What if'), h('p', {}, 'What would it take to reach twice the data? A simple model: all judges are equally good and equally alike, and half of the answers win.'))),
    h('div', { class: 'lab' }, controls, h('div', { class: 'stack' }, h('div', { class: 'grid two even' }, h('section', { class: 'card' }, big, words), curve.node), map.node)))

  function set(values) { Object.assign(keep, values); refresh() }
  async function refresh() {
    for (const [name, , min, max] of SLIDERS) {
      const [output, format] = outputs[name]
      output.textContent = format(keep[name]); inputs[name].value = keep[name]
      inputs[name].style.setProperty('--at', `${(keep[name] - min) / (max - min) * 100}%`)
    }
    const mine = ++round
    clearTimeout(waiting)
    waiting = setTimeout(async () => {
      try {
        const answer = await post('what-if', keep)
        if (mine !== round || !here) return
        now = answer; draw()
      } catch (e) { put(words, h('div', {}, e.message)) }
    }, 25)
  }
  function draw() {
    put(big, ...(now.possible ? [h('b', { class: 'num' }, worth(now.tau)), h('span', {}, unit.votes ? 'is what 100 human votes would be worth.' : 'would be the saving factor τ.', ` These ${keep.judges} judges know as much as ${now.effective_judges.toFixed(1)} independent ones.`)]
      : [h('span', {}, h('strong', {}, 'This combination is impossible. '), 'The judges would explain more of a vote than another person can. Judges that agree this often with people must also agree with each other.')]))
    const needed = now.needed_likeness, lines = []
    if (now.possible) {
      lines.push(h('div', {}, h('b', {}, `The limit of this kind of judge is ${now.limit ? worth(now.limit) : 'above everything'}. `), 'More judges can’t get past it.'))
      if (keep.votes_per_pair === 1) lines.push(h('div', {}, needed >= 1 ? 'A single judge of this skill can already reach twice the data.' : `For twice the data, judges of this skill must be less alike than ${needed.toFixed(2)}${keep.alike > needed ? `; now they are at ${keep.alike.toFixed(2)}` : ''}.`))
    }
    lines.push(h('div', {}, `People set the last limit: if two people agree on ${percent(keep.human_agreement)}, even a perfect judge ${now.ceiling ? `stops at ${worth(now.ceiling)}` : 'has no limit'}.`))
    put(words, h('div', { class: 'stack', style: { gap: '6px' } }, lines))
    map.update(); curve.update()
  }
  get('typical').then(rows => {
    if (!here) return
    real = rows.map(r => ({ name: r.name, x: r.agreement, y: r.alike }))
    put(controls.querySelector('.chips'), ...rows.map(r => h('button', { onclick: () => set({ agreement: r.agreement, alike: r.alike, judges: r.judges }) }, r.name)))
    if (now) map.update()
  }).catch(() => {})
  refresh()
  return () => { here = false; clearTimeout(waiting) }
}
