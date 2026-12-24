// Runs: everything that was saved. Compare runs, write notes, repeat them, copy a log entry.

import { get, patch, post, remove } from './api.js'
import { drawBlocks } from './blocks.js'
import { bars, spark } from './charts.js'
import { chartCard } from './card.js'
import { ask, choice, copy, download, h, icon, plus, put, seconds, toast, when, worth, worthFine, unit } from './ui.js'
import { change, describeSetup, info, inWords, listen, shown } from './state.js'
import { chatbotChart, chatbotTable, heroBars, verdictBox, weightsCard } from './lab.js'
import { sweepResult } from './sweep.js'

const KINDS = { all: 'All', lab: 'Lab', sweep: 'Sweeps', experiment: 'Experiments', starred: 'Starred' }
let filter = 'all', search = ''
const picked = new Set()
const full = run => ({ ...info.preregistered, ...run.setup })
const openInLab = run => { change(full(run), `Opened: ${run.name}`); location.hash = '#/lab' }

export function page(main, [id]) { return id ? one(main, id) : all(main) }

const star = (run, after) => h('button', { class: 'star', 'aria-pressed': String(run.starred), 'aria-label': 'Star', title: run.starred ? 'Remove the star' : 'Star this run', onclick: async e => {
  e.stopPropagation()
  await patch(`runs/${run.id}`, { starred: !run.starred })
  after()
} }, icon('star', run.starred))

function all(main) {
  let runs = [], here = true
  const list = h('div', {}), compare = h('div', {}), tools = h('div', { class: 'filters', style: { 'align-items': 'center' } })
  main.append(h('div', { class: 'head' }, h('div', {}, h('h1', {}, 'Runs'), h('p', {}, 'Every saved result, with its setup and the version of the code. Tick two or more runs of the Lab to compare them. The files are in results/runs, so git can keep them.'))), tools, h('div', { class: 'stack' }, compare, list))
  tools.append(...[h('div', { style: { flex: '0 0 auto' } }, choice(KINDS, filter, v => { filter = v; put(tools.firstChild, choice(KINDS, filter, () => {})); page.redraw() })), h('input', { type: 'search', placeholder: 'Search names and notes', value: search, oninput: e => { search = e.target.value; draw() } })])
  page.redraw = () => { put(tools.firstChild, choice(KINDS, filter, v => { filter = v; page.redraw() })); draw() }
  page.redraw()

  async function load() { runs = await get('runs'); if (here) draw() }
  function draw() {
    const visible = runs.filter(r => (filter === 'all' || (filter === 'starred' ? r.starred : r.kind === filter)) && `${r.name} ${r.note}`.toLowerCase().includes(search.toLowerCase()))
    for (const id of [...picked]) if (!runs.some(r => r.id === id)) picked.delete(id)
    if (!visible.length) {
      put(list, h('div', { class: 'card empty' }, runs.length ? 'No run fits this filter.' : 'Nothing saved yet. Press “Save run” in the Lab, or start a sweep or an experiment.', !runs.length && h('a', { class: 'button', href: '#/lab' }, 'Go to the Lab')))
    } else {
      const gains = runs.filter(r => r.gain).flatMap(r => [r.gain.low ?? r.gain.value, r.gain.high ?? r.gain.value])
      const low = Math.min(0.95, ...gains), high = Math.max(1.1, ...gains)
      put(list, h('section', { class: 'card scroll' }, h('table', {}, h('thead', {}, h('tr', {}, ['', '', 'Run', 'Setup', 'Worth', 'Gain over the baseline', ''].map((c, i) => h('th', { class: i === 4 && 'num' }, c)))),
        h('tbody', {}, visible.map(r => h('tr', { class: 'pick', onclick: e => { if (!e.target.closest('button, input, a')) location.hash = `#/runs/${r.id}` } },
          h('td', { style: { width: '26px' } }, r.kind === 'lab' && h('input', { type: 'checkbox', checked: picked.has(r.id), 'aria-label': `Compare ${r.name}`, onchange: e => { e.target.checked ? picked.add(r.id) : picked.delete(r.id); drawCompare() } })),
          h('td', { style: { width: '32px' } }, star(r, load)),
          h('td', {}, h('a', { href: `#/runs/${r.id}`, style: { 'font-weight': 600, color: 'inherit' } }, r.name), h('div', { class: 'small muted' }, `${when(r.created)}${r.note ? ` · ${r.note.slice(0, 80)}` : ''}`)),
          h('td', { class: 'small', style: { 'max-width': '330px' } }, r.changes.length || r.kind !== 'lab' ? describeSetup(full(r)) : h('span', { class: 'badge prereg' }, 'Preregistered')),
          h('td', { class: 'num' }, r.committee ? h('b', {}, worth(r.committee.value)) : ''),
          h('td', {}, r.gain && h('div', { style: { display: 'flex', 'align-items': 'center', gap: '8px' }, class: 'small num' }, spark(r.gain, low, high), plus(r.gain.value))),
          h('td', { style: { 'text-align': 'right', 'white-space': 'nowrap' } }, r.kind === 'lab' && h('button', { class: 'quiet', onclick: () => openInLab(r) }, 'Open in Lab'))))))))
    }
    drawCompare()
  }
  async function drawCompare() {
    const chosen = runs.filter(r => picked.has(r.id))
    if (chosen.length < 2) return put(compare, chosen.length ? h('p', { class: 'small muted' }, 'Tick one more run to compare.') : '')
    const settings = info.controls.filter(c => new Set(chosen.map(r => JSON.stringify(shown(full(r))[c.name]))).size > 1)
    const chart = (title, part, reference, format, axis) => chartCard({ title, plain: true, name: `compare-${part}`, draw: w => {
      const rows = chosen.map(r => ({ label: r.name, role: 'committee', ...r[part] }))
      const vs = rows.flatMap(r => [r.value, r.low, r.high]).filter(v => v != null).concat(part === 'gain' ? [1] : []), room = (Math.max(...vs) - Math.min(...vs) || 0.1) * 0.08
      return bars(w, { rows, dots: true, min: Math.min(...vs) - room, max: Math.max(...vs) + room, format: (v, onAxis) => onAxis ? axis(v) : format(v), reference, axis: '' })
    }, data: () => ({ columns: ['run', 'value', 'low', 'high'], rows: chosen.map(r => [r.name, r[part].value, r[part].low, r[part].high]) }) }).node
    put(compare, h('section', { class: 'card stack' }, h('div', { class: 'card-head', style: { margin: 0 } }, h('div', {}, h('h2', {}, `Comparing ${chosen.length} runs`)), h('button', { class: 'quiet', onclick: () => { picked.clear(); draw() } }, 'Clear')),
      h('div', { class: 'grid two' }, chart(unit.votes ? 'What 100 human votes are worth' : 'Saving factor τ', 'committee', undefined, v => worthFine(v), v => unit.votes ? String(Number((100 * v).toFixed(1))) : v.toFixed(2)), chart('Gain over the baseline', 'gain', [1, 'same as the baseline'], v => plus(v), v => plus(v, 0))),
      settings.length ? h('div', { class: 'scroll' }, h('table', {}, h('thead', {}, h('tr', {}, h('th', {}, 'Settings that differ'), chosen.map(r => h('th', {}, r.name.slice(0, 34))))), h('tbody', {}, settings.map(c => h('tr', {}, h('td', { style: { 'font-weight': 600 } }, c.label), chosen.map(r => h('td', {}, c.name in shown(full(r)) ? inWords(c.name, full(r)[c.name]) : '–'))))))) : h('p', { class: 'muted' }, 'These runs have the same setup.')))
  }
  const stop = listen(what => { if (what === 'runs') load() })
  load().catch(e => put(list, h('p', { class: 'problem' }, e.message)))
  return () => { here = false; stop() }
}

function one(main, id) {
  let here = true
  async function draw() {
    let run
    try { run = await get(`runs/${id}`) } catch (e) { return put(main, h('p', { class: 'problem' }, 'This run doesn’t exist any more. '), h('a', { href: '#/runs' }, 'All runs')) }
    if (!here) return
    const check = h('span', { class: 'small', role: 'status' })
    const repeat = h('button', { title: 'Compute the run again with the current code and compare every number', onclick: async () => {
      repeat.disabled = true; check.textContent = 'Computing again…'
      try {
        const { same, largest_difference: d } = await post(`runs/${id}/repeat`)
        check.textContent = same ? '✓ The current code gives exactly the same numbers.' : `The numbers differ by up to ${d.toFixed(4)}. The code or the data has changed since.`
      } catch (e) { check.textContent = e.message }
      repeat.disabled = false
    } }, 'Repeat and check')
    const changes = run.changes.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Setting', 'In this run', 'Preregistered'].map(c => h('th', {}, c)))), h('tbody', {}, run.changes.map(c => h('tr', {}, h('td', {}, c.label), h('td', {}, h('b', {}, c.here)), h('td', { class: 'muted' }, c.there))))) : run.kind === 'lab' ? h('span', { class: 'badge prereg' }, 'Exactly the preregistered setup')
      : h('p', {}, 'Starts from the preregistered setup and varies it, so the results are exploratory.')
    put(main, h('p', { class: 'small', style: { 'margin-bottom': '8px' } }, h('a', { href: '#/runs' }, '← All runs')),
      h('div', { class: 'head' }, h('div', {}, h('h1', {}, run.name, ' ', star(run, draw)), h('p', {}, `${when(run.created)} · code ${run.code}${run.draws ? ` · interval from ${run.draws.toLocaleString('en')} draws` : ''}${run.seconds ? ` · took ${seconds(run.seconds)}` : ''}`)),
        h('div', { class: 'actions' }, h('button', { class: 'main', onclick: () => openInLab(run) }, 'Open in Lab'), run.kind === 'lab' && repeat,
          h('button', { onclick: async () => copy(await get(`runs/${id}/log`), 'Copied. Paste it at the top of docs/AI/analysis-log.md and complete it.') }, 'Copy log entry'),
          h('button', { onclick: () => download(`${run.id}.json`, JSON.stringify(run, null, 1), 'application/json') }, 'Download'),
          h('button', { class: 'danger', onclick: async () => {
            if (!await ask(`Delete “${run.name}”?`, h('p', {}, `This removes the file results/runs/${run.id}.json.`), 'Delete')) return
            await remove(`runs/${id}`); toast('Deleted.'); location.hash = '#/runs'
          } }, 'Delete'))), check,
      h('div', { class: 'grid two even', style: { margin: '14px 0 16px' } },
        h('section', { class: 'card' }, h('h2', { style: { 'margin-bottom': '8px' } }, 'Setup'), changes),
        h('section', { class: 'card stack' }, h('label', { class: 'field' }, h('span', {}, 'Name'), h('input', { type: 'text', value: run.name, onchange: async e => { await patch(`runs/${id}`, { name: e.target.value || run.name }); toast('Name saved.'); draw() } })),
          h('label', { class: 'field' }, h('span', {}, 'Notes'), h('textarea', { placeholder: 'What did you learn from it?', onchange: async e => { await patch(`runs/${id}`, { note: e.target.value }); toast('Note saved.') } }, run.note)))),
      result(run))
  }
  function result(run) {
    if (run.kind === 'sweep') return sweepResult(run.sweep, run.rows, full(run))
    if (run.kind === 'experiment') return drawBlocks(run.blocks)
    const r = run.result
    return h('div', { class: 'stack' }, h('div', { class: 'grid two even' }, h('section', { class: 'card' }, chartCard({ title: 'What 100 human votes are worth', plain: true, draw: w => heroBars(w, r) }).node, verdictBox(r)),
      chartCard({ title: 'Every chatbot', draw: w => chatbotChart(w, r), data: () => chatbotTable(r) }).node), h('section', { class: 'card' }, weightsCard(r).node))
  }
  draw()
  return () => { here = false }
}
