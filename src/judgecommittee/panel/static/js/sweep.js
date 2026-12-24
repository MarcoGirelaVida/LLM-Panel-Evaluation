// Sweep: vary one setting over many values, and see the whole curve.

import { get } from './api.js'
import { bars, COLOUR, GROUP_COLOURS, lines } from './charts.js'
import { chartCard } from './card.js'
import { choice, h, plus, put, seconds, unit, when, worth, worthFine, worthName } from './ui.js'
import { describeSetup, differences, follow, info, inWords, jobs, listen, setup, visible } from './state.js'

const IDEAS = [
  ['How many judges?', { name: 'k' }], ['Which voting rule?', { name: 'voting' }],
  ['Size and voting rule together', { name: 'k', split_by: 'voting', values: [1, 2, 3, 5, 8, 12, 20, 32] }],
  ['Does the ridge penalty matter?', { name: 'penalty' }], ['One question type at a time', { name: 'question_types', needs: { min_pairs: 30 } }],
  ['Leave out one chatbot', { name: 'leave_out' }], ['Careless voters', { name: 'noise' }], ['A smaller dataset', { name: 'share' }],
  ['Against every single judge', { name: 'baseline_judge', needs: { baseline: 'one judge' } }],
]
const keep = { name: 'k', split_by: '', values: null, split_values: null, draws: 200, metric: 'worth', result: null, error: '' }

/** The values offered for a setting. A list setting takes one of its entries at a time. */
function offered(c) {
  if (c.control === 'options') return Object.keys(c.options)
  if (c.control === 'toggle') return [false, true]
  if (c.control === 'judge') return info.llms.map(j => j.name)
  if (c.control === 'chips') return info[c.source].map(t => [t.name])
  return c.sweep || []
}
const numeric = c => c.control === 'slider'
const label = (name, value) => Array.isArray(value) ? value[0] ?? 'all' : inWords(name, value)
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b)

export function sweepSetupLine() {
  return h('p', { class: 'small', style: { margin: '0 0 14px' } }, h('b', {}, 'Everything else stays as in the Lab: '), describeSetup(setup()), ' ', h('a', { href: '#/lab' }, 'Change it'))
}

/** The chart of a finished or running sweep. */
export function sweepCard(sweep, rows, metric, base = setup()) {
  const c = info.control[sweep.name], split = sweep.split_by && info.control[sweep.split_by]
  const isNumber = numeric(c), good = rows.filter(r => r.committee), groups = split ? sweep.split_values : [null]
  const names = isNumber ? null : sweep.values.map(v => label(sweep.name, v))
  const part = metric === 'gain' ? 'gain' : 'committee'
  const point = (r, what) => ({ x: isNumber ? r.x : sweep.values.findIndex(v => same(v, r.x)), y: r[what].value, low: r[what].low, high: r[what].high })
  const series = groups.map((g, i) => ({ name: split ? label(sweep.split_by, g) : metric === 'gain' ? 'gain' : 'committee', colour: GROUP_COLOURS[i % 5], points: good.filter(r => same(r.group ?? null, g)).map(r => point(r, part)) }))
  // With several curves, the baseline is only drawn if it is the same for all of them.
  const first = good.filter(r => same(r.group ?? null, groups[0]))
  const oneBaseline = good.every(r => first.some(f => same(f.x, r.x) && Math.abs(f.baseline.value - r.baseline.value) < 1e-9))
  if (metric === 'worth' && (!split || oneBaseline)) {
    series.push({ name: 'baseline', colour: COLOUR.baseline, dashed: !!split, points: first.map(r => split ? { ...point(r, 'baseline'), low: null, high: null } : point(r, 'baseline')) })
  }
  let far = false
  const format = metric === 'gain' ? v => plus(v) : v => worthFine(v)
  const axis = metric === 'gain' ? v => plus(v, 0) : v => unit.votes ? String(Number((100 * v).toFixed(1))) : v.toFixed(2)
  const reference = metric === 'gain' ? [1, 'same as the baseline'] : [2, 'twice the data']
  const card = chartCard({
    title: `${c.label}${split ? `, for each ${split.label.toLowerCase()}` : ''}`, name: `sweep-${sweep.name}-${metric}`,
    note: `${metric === 'gain' ? 'How much more a human vote is worth with the committee than with the baseline.' : ''}${good.some(r => r[part].low != null) ? ' Pale bands are 95% intervals.' : ''}`.trim(),
    legend: series.length > 1 ? series.map(a => [a.name, a.colour, isNumber ? 'line' : '']) : [],
    extra: metric === 'worth' && h('label', { class: 'switch small' }, h('input', { type: 'checkbox', onchange: e => { far = e.target.checked; card.update() } }), 'Show twice the data'),
    draw: w => {
      if (!good.length) return null
      if (!isNumber && !split) { // names read best as rows
        const ordered = c.control === 'chips' || c.control === 'judge' ? [...good].sort((a, b) => b[part].value - a[part].value) : good
        const all = good.flatMap(r => [r[part].low, r[part].high, r[part].value, ...(metric === 'worth' ? [r.baseline.value] : [])]).filter(v => v != null)
        const low = Math.min(...all, ...(metric === 'gain' ? [1] : [])), high = Math.max(...all, ...(metric === 'gain' ? [1] : far ? [2] : [])), room = (high - low || 0.1) * 0.06
        return bars(w, { rows: ordered.flatMap(r => [{ label: label(sweep.name, r.x), role: 'committee', ...r[part] }, metric === 'worth' && { label: '', role: 'baseline', note: 'baseline', ...r.baseline }].filter(Boolean)), dots: true, min: low - room, max: high + room, format: (v, isAxis) => isAxis ? axis(v) : format(v), axis: metric === 'gain' ? 'gain over the baseline' : worthName(), reference: metric === 'gain' || far ? reference : undefined, rowHeight: metric === 'worth' ? 19 : 26 })
      }
      return lines(w, { series, height: 380, x: c.label.toLowerCase(), y: metric === 'gain' ? 'gain over the baseline' : worthName(), categories: names, log: c.scale === 'log', formatX: v => inWords(sweep.name, v), formatY: (v, isAxis) => isAxis ? axis(v) : format(v), reference, showReference: far || metric === 'gain', marker: isNumber ? base[sweep.name] : null })
    },
    data: () => ({ columns: [c.label, ...(split ? [split.label] : []), 'committee τ', 'low', 'high', 'baseline τ', 'low', 'high', 'gain', 'low', 'high', 'chatbots'],
      rows: rows.map(r => [label(sweep.name, r.x), ...(split ? [label(sweep.split_by, r.group)] : []), ...(r.committee ? [r.committee, r.baseline, r.gain].flatMap(p => [p.value, p.low, p.high]) : Array(9).fill(null)), r.chatbots ?? r.problem]) }),
  })
  return card.node
}
export function sweepResult(sweep, rows, base) {
  const holder = h('div', {})
  const failed = rows.filter(r => r.problem)
  const draw = () => put(holder, h('div', { class: 'actions', style: { 'margin-bottom': '10px' } },
    choice({ worth: 'What 100 votes are worth', gain: 'Gain over the baseline' }, keep.metric, m => { keep.metric = m; draw() })), sweepCard(sweep, rows, keep.metric, base),
  ...(failed.length ? [h('p', { class: 'small muted', style: { 'margin-top': '10px' } }, `${failed.length} of ${rows.length} values can’t be computed: ${[...new Set(failed.map(r => r.problem.replace(/\.$/, '')))].join('; ')}.`)] : []))
  draw()
  return holder
}

export function page(main) {
  const form = h('section', { class: 'card' }), output = h('div', { class: 'stack' }), older = h('div', {})
  main.append(h('div', { class: 'head' }, h('div', {}, h('h1', {}, 'Sweep'), h('p', {}, 'Vary one setting over many values and see the whole curve instead of one point.'))),
    h('div', { class: 'chips', style: { 'margin-bottom': '14px' } }, IDEAS.map(([name, idea]) => h('button', { onclick: () => { pick(idea); run() } }, name))),
    h('div', { class: 'stack' }, form, output, older))
  let running = false, base = {}, here = true

  function pick(idea) { Object.assign(keep, { split_by: '', values: null, split_values: null }, idea); base = idea.needs || {}; drawForm() }
  const values = () => ({ ...setup(), ...base })
  const sweepable = info.controls.filter(c => c.control !== 'judges')

  function drawForm() {
    const c = info.control[keep.name], split = keep.split_by && info.control[keep.split_by]
    keep.values ??= offered(c)
    if (split) keep.split_values ??= offered(split).slice(0, 5)
    const now = values(), hidden = !visible(c, now) && !(split && c.shown_if?.[split.name])
    const count = keep.values.length * (split ? keep.split_values.length : 1)
    const each = now.learn_from === 'same votes' || keep.name === 'learn_from' ? 6 : { 0: 0.02, 200: 0.6, 2000: 5.5 }[keep.draws]
    const menu = (current, onpick, first) => h('select', { onchange: e => onpick(e.target.value) }, first, Object.entries(info.groups).map(([g, name]) => h('optgroup', { label: name },
      sweepable.filter(x => x.group === g).map(x => h('option', { value: x.name, selected: x.name === current }, x.label)))))
    put(form, sweepSetupLine(), h('div', { class: 'grid two' },
      h('div', { class: 'stack' }, h('label', { class: 'field' }, h('span', {}, 'Vary'), menu(keep.name, v => pick({ name: v }))), valuePicker(c, 'values')),
      h('div', { class: 'stack' }, h('label', { class: 'field' }, h('span', {}, 'For each (optional)'), menu(keep.split_by, v => { keep.split_by = v; keep.split_values = null; drawForm() }, h('option', { value: '' }, 'nothing, just one curve'))), split && valuePicker(split, 'split_values', 5))),
    hidden && h('p', { class: 'problem', style: { 'margin-top': '14px' } }, `“${c.label}” has no effect in this setup: it needs ${Object.entries(c.shown_if).map(([n, vs]) => `“${info.control[n].label}” to be ${vs.map(v => inWords(n, v)).join(' or ')}`).join(' and ')}.`),
    h('div', { class: 'actions', style: { 'margin-top': '16px' } },
      h('span', { class: 'small' }, 'Intervals'), choice({ 0: 'none', 200: 'quick', 2000: 'precise' }, keep.draws, v => { keep.draws = Number(v); drawForm() }),
      h('button', { class: 'main', disabled: running || !count || hidden, onclick: run }, running ? 'Running…' : `Run ${count} setups`),
      h('span', { class: 'small muted' }, `takes about ${seconds(count * each)}`)))
  }

  function valuePicker(c, slot, most = 60) {
    if (numeric(c)) {
      return h('label', { class: 'field' }, h('span', {}, 'Values'), h('input', { type: 'text', value: keep[slot].join(', '), onchange: e => {
        const list = e.target.value.split(/[,;\s]+/).filter(Boolean).map(Number).filter(v => v >= c.min && v <= c.max)
        keep[slot] = [...new Set(list)].sort((a, b) => a - b).slice(0, most)
        drawForm()
      } }), h('span', { class: 'small muted', style: { 'font-weight': 400 } }, `Numbers from ${c.min} to ${c.max.toLocaleString('en')}${most < 60 ? `, at most ${most}` : ''}`))
    }
    return h('div', { class: 'field' }, h('div', { class: 'chips' }, offered(c).map(v => {
      const on = keep[slot].some(x => same(x, v))
      return h('button', { 'aria-pressed': String(on), disabled: !on && keep[slot].length >= most, onclick: () => { keep[slot] = on ? keep[slot].filter(x => !same(x, v)) : offered(c).filter(x => same(x, v) || keep[slot].some(y => same(x, y))); drawForm() } }, label(c.name, v))
    })))
  }

  async function run() {
    if (running || !keep.values.length) return
    running = true; keep.error = ''; drawForm()
    const sweep = { name: keep.name, values: keep.values, split_by: keep.split_by || null, split_values: keep.split_by ? keep.split_values : [], draws: keep.draws }
    const c = info.control[keep.name], title = `Sweep: ${c.label}${keep.split_by ? ` for each ${info.control[keep.split_by].label.toLowerCase()}` : ''}`
    const frozen = values()
    let seen = 0
    try {
      const job = await follow('sweep', { setup: frozen, title, ...sweep }, now => {
        if (!here) return
        const rows = now.partial || []
        if (rows.length !== seen && rows.length > 1) { seen = rows.length; put(output, progress(now), sweepResult(sweep, rows, frozen)) } else if (!seen) put(output, progress(now))
        else output.firstChild?.replaceWith(progress(now))
      })
      if (job.status === 'done') keep.result = job.result
    } catch (e) { keep.error = e.message }
    running = false
    if (here) { drawForm(); drawOutput(); drawOlder() }
  }
  const progress = job => h('div', { class: 'progress card' }, h('div', { class: 'meter' }, h('i', { style: { width: `${100 * job.done}%` } })), h('span', { class: 'small muted' }, job.status === 'waiting' ? 'Waiting for the job before this one' : `${job.step || 'Starting'}${job.seconds_left ? `, about ${seconds(job.seconds_left)} left` : ''}`))

  function drawOutput() {
    const r = keep.result
    put(output, ...[keep.error && h('p', { class: 'problem' }, keep.error), r && sweepResult(r.sweep, r.rows, { ...info.preregistered, ...r.setup }),
      r && h('p', { class: 'small muted' }, 'Saved as ', h('a', { href: `#/runs/${r.id}` }, r.name), ` (${when(r.created)}).`)].filter(Boolean))
  }
  async function drawOlder() {
    const runs = (await get('runs')).filter(r => r.kind === 'sweep' && r.id !== keep.result?.id).slice(0, 8)
    if (!here) return
    put(older, ...(runs.length ? [h('h2', { style: { margin: '8px 0' } }, 'Earlier sweeps'), h('div', { class: 'chips' }, runs.map(r => h('button', { onclick: async () => { keep.result = await get(`runs/${r.id}`); drawOutput(); drawOlder() } }, `${r.name.replace('Sweep: ', '')}, ${when(r.created)}`)))] : []))
  }
  const stop = listen(what => { if (what === 'setup') drawForm() })
  drawForm(); drawOutput(); drawOlder()
  return () => { here = false; jobs.quiet.clear(); stop() }
}
