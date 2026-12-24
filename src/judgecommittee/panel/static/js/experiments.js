// Experiments: the library from experiments.py. Forms and results are drawn from descriptions.

import { get } from './api.js'
import { drawBlocks } from './blocks.js'
import { h, put, seconds, when } from './ui.js'
import { follow, info, jobs, setup } from './state.js'
import { sweepSetupLine } from './sweep.js'

const keep = {} // the last result of every experiment, so that switching pages loses nothing

export function page(main, [wanted]) {
  let chosen = info.experiments.find(e => e.name === wanted) || info.experiments[0], here = true
  const menu = h('div', { class: 'menu' }), body = h('div', { class: 'stack' })
  main.append(h('div', { class: 'head' }, h('div', {}, h('h1', {}, 'Experiments'), h('p', {}, 'Ready-made studies that need more than one setup. Results are saved in Runs.'))), h('div', { class: 'library' }, menu, body))

  function drawMenu() {
    put(menu, ...info.experiments.map(e => h('button', { 'aria-current': e.name === chosen.name && 'true', onclick: () => { chosen = e; history.replaceState(null, '', `#/experiments/${encodeURIComponent(e.name)}`); drawMenu(); draw() } },
      h('b', {}, e.name), h('span', { class: 'small muted' }, `takes about ${seconds(e.minutes * 60)}`))),
    h('a', { href: '#/guide/experiment', class: 'small', style: { padding: '8px 4px' } }, 'Add your own experiment'))
  }

  function field(a) {
    const value = a.default
    if (typeof value === 'boolean') return h('label', { class: 'switch' }, h('input', { type: 'checkbox', name: a.name, checked: value }), a.label)
    if (Array.isArray(value)) return h('label', { class: 'field' }, h('span', {}, a.label), h('input', { type: 'text', name: a.name, value: value.join(', ') }))
    return h('label', { class: 'field' }, h('span', {}, a.label), h('input', { type: typeof value === 'number' ? 'number' : 'text', step: 'any', name: a.name, value }))
  }
  function read(form) {
    return Object.fromEntries(chosen.arguments.map(a => {
      const input = form.elements[a.name], d = a.default
      return [a.name, typeof d === 'boolean' ? input.checked : Array.isArray(d) ? input.value.split(/[,;]+/).map(v => v.trim()).filter(Boolean).map(v => typeof d[0] === 'number' ? Number(v) : v) : typeof d === 'number' ? Number(input.value) : input.value]
    }))
  }

  function draw() {
    const e = chosen, status = h('div', {}), result = h('div', {}), button = h('button', { class: 'main' }, 'Run')
    const form = h('form', { class: 'stack', onsubmit: async event => {
      event.preventDefault()
      button.disabled = true
      let shown = 0
      try {
        const job = await follow('experiment', { setup: setup(), name: e.name, arguments: read(form) }, now => {
          put(status, h('div', { class: 'progress' }, h('div', { class: 'meter' }, h('i', { style: { width: `${100 * now.done}%` } })), h('span', { class: 'small muted' }, now.status === 'waiting' ? 'Waiting for the job before this one' : `${now.step || 'Starting'}${now.seconds_left ? `, about ${seconds(now.seconds_left)} left` : ''}`)))
          if (now.partial?.length && now.partial.length !== shown) { shown = now.partial.length; put(result, drawBlocks(now.partial)) }
        })
        put(status, job.status === 'stopped' ? h('p', { class: 'muted' }, 'Stopped.') : '')
        if (job.status === 'done') { keep[e.name] = job.result; if (here && chosen === e) show() }
      } catch (problem) { put(status, h('p', { class: 'problem' }, problem.message)) }
      button.disabled = false
    } }, e.uses_setup ? sweepSetupLine() : h('p', { class: 'small muted' }, 'This experiment doesn’t use the setup from the Lab.'),
    e.arguments.length > 0 && h('div', { style: { display: 'grid', gap: '14px', 'grid-template-columns': 'repeat(auto-fill, minmax(190px, 250px))', 'align-items': 'end' } }, e.arguments.map(field)), h('div', { class: 'actions' }, button), status)
    put(body, h('section', { class: 'card stack' }, h('div', {}, h('h2', {}, e.name), h('p', { class: 'muted', style: { 'max-width': '75ch', 'margin-top': '4px' } }, e.help)), form), result)
    const show = () => {
      const r = keep[e.name]
      put(result, r ? h('div', { class: 'stack' }, r.changes?.length > 0 && h('p', {}, h('span', { class: 'badge explore' }, 'Changed setup'), ' ', r.changes.map(c => `${c.label}: ${c.here}`).join(', '), '.'), drawBlocks(r.blocks), h('p', { class: 'small muted' }, 'Saved as ', h('a', { href: `#/runs/${r.id}` }, r.id), `, ${when(r.created)}, took ${seconds(r.seconds)}.`)) : h('div', { class: 'card empty' }, 'No result yet. Press Run.'))
    }
    if (keep[e.name]) return show()
    put(result, h('p', { class: 'muted' }, 'Looking for an earlier result…'))
    get('runs').then(async runs => {
      const last = runs.find(r => r.experiment === e.name)
      if (last) keep[e.name] = await get(`runs/${last.id}`)
      if (here && chosen === e) show()
    })
  }
  drawMenu(); draw()
  return () => { here = false; jobs.quiet.clear() }
}
