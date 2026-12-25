// Draws the results of experiments. The Python side sends blocks (see blocks.py), one kind per function here.

import { bars, cloud, COLOUR, colourOf, GROUP_COLOURS, lines, whole } from './charts.js'
import { chartCard } from './card.js'
import { h, percent, table } from './ui.js'

const number = v => v == null ? '–' : Math.abs(v) >= 100 ? v.toFixed(0) : v.toFixed(Math.abs(v) >= 10 ? 1 : 2)
const plain = v => Math.abs(v) >= 10 && Number.isInteger(v) ? String(v) : number(v) // for axes
const fine = v => v == null ? '–' : Math.abs(v) >= 100 ? v.toFixed(0) : v.toFixed(3)

const DRAW = {
  text: b => h('p', { class: 'card', style: { 'font-size': '16px' } }, b.body),
  numbers: b => h('div', { class: 'numbers' }, b.items.map(i => h('div', {}, h('span', { class: 'muted small' }, i.label), h('b', {}, i.value), h('span', { class: 'small' }, i.note)))),
  table: b => h('section', { class: 'card' }, h('div', { class: 'card-head' }, h('div', {}, h('h2', {}, b.title), b.note && h('p', {}, b.note))), table(b.columns, b.rows)),
  bars: b => chartCard({ title: b.title, note: b.note,
    draw: w => {
      const highs = b.rows.flatMap(r => [r.value, r.high]).filter(v => v != null), lows = b.rows.flatMap(r => [r.value, r.low]).filter(v => v != null)
      return bars(w, { rows: b.rows, min: Math.min(b.start, ...lows), max: Math.max(...highs, b.reference?.[0] ?? -Infinity) * 1.01, dots: b.start !== 0, format: (v, axis) => v == null ? '–' : Math.max(...highs) >= 100 ? v.toFixed(0) : axis ? number(v) : fine(v), reference: b.reference, axis: b.axis, label: b.title })
    }, data: () => ({ columns: ['', 'value', 'low', 'high'], rows: b.rows.map(r => [r.label, r.value, r.low ?? null, r.high ?? null]) }) }).node,
  lines: b => {
    const series = b.series.map((a, i) => ({ ...a, colour: a.colour || (a.role ? colourOf(a.role) : GROUP_COLOURS[i % 5]) }))
    let far = false
    const card = chartCard({ title: b.title, note: b.note, legend: series.length > 1 ? series.map(a => [a.name, a.colour, 'line']) : [],
      extra: b.reference && h('label', { class: 'switch small' }, h('input', { type: 'checkbox', onchange: e => { far = e.target.checked; card.update() } }), `Show “${b.reference[1]}”`),
      draw: w => lines(w, { series, x: b.x, y: b.y, log: b.log, reference: b.reference, showReference: far, formatY: (v, axis) => axis ? number(v) : fine(v), formatX: v => String(v) }),
      data: () => {
        const xs = [...new Set(series.flatMap(a => a.points.map(p => p.x)))].sort((x, y) => x - y)
        return { columns: [b.x, ...series.map(a => a.name)], rows: xs.map(x => [x, ...series.map(a => a.points.find(p => p.x === x)?.y ?? null)]) }
      } })
    return card.node
  },
  dots: b => {
    const groups = [...new Set(b.points.map(p => p.group).filter(Boolean))]
    const colour = p => p.role ? colourOf(p.role) : GROUP_COLOURS[Math.max(0, groups.indexOf(p.group))]
    return chartCard({ title: b.title, note: b.note, legend: groups.length > 1 ? groups.map((g, i) => [g, GROUP_COLOURS[i]]) : [],
      draw: w => cloud(w, { points: b.points.map(p => ({ ...p, colour: colour(p) })), x: b.x, y: b.y, formatX: plain, formatY: plain }),
      data: () => ({ columns: ['', b.x, b.y, 'group'], rows: b.points.map(p => [p.label, p.x, p.y, p.group ?? null]) }) }).node
  },
  split: b => {
    const colours = [COLOUR.baseline, COLOUR.committee, COLOUR.pinned, COLOUR.plain]
    const parts = b.parts.map((p, i) => ({ ...p, colour: colours[i] || COLOUR.plain }))
    const total = parts.reduce((a, p) => a + p.value, 0)
    return chartCard({ title: b.title, note: b.note, legend: parts.map(p => [p.label, p.colour]), draw: w => whole(w, { parts, mark: b.mark, format: v => percent(v / total, 1) }),
      data: () => ({ columns: ['part', 'share'], rows: b.parts.map(p => [p.label, p.value / total]) }) }).node
  },
}
export const drawBlocks = blocks => h('div', { class: 'stack' }, blocks.map(b => DRAW[b.type] ? DRAW[b.type](b) : h('p', { class: 'problem' }, `The panel can’t draw a block of type “${b.type}”.`)))
