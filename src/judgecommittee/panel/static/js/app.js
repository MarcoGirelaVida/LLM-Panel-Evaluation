// The frame around the pages: navigation, keyboard, units, theme and the running job.

import { get, post } from './api.js'
import { choice, h, hideTip, icon, put, seconds, toast, unit } from './ui.js'
import { fromHash, info, jobs, listen, change, redo, reset, setup, start, undo, describeSetup } from './state.js'
import { setProvenance } from './card.js'
import * as Start from './start.js'
import * as Lab from './lab.js'
import * as Sweep from './sweep.js'
import * as Experiments from './experiments.js'
import * as Runs from './runs.js'
import * as Judges from './judges.js'
import * as Pairs from './pairs.js'
import * as WhatIf from './whatif.js'
import * as Guide from './guide.js'

const PAGES = [
  ['start', 'Start', Start, 'The idea as a game'], ['lab', 'Lab', Lab, 'Change every part of the study and see what it brings'],
  ['sweep', 'Sweep', Sweep, 'Try all values of one switch'], ['experiments', 'Experiments', Experiments, 'Ready-made studies'], ['runs', 'Runs', Runs, 'Results that you saved'],
  ['judges', 'Judges', Judges, 'Who are the 32 AI judges, and who copies whom?'], ['pairs', 'Pairs', Pairs, 'Read the real questions and answers'], ['whatif', 'What if', WhatIf, 'Make up judges of your own'], ['guide', 'Guide', Guide, 'What everything means, and how to add code'],
]
const main = document.getElementById('page')
let leave = () => {}, current = ''

function show() {
  hideTip()
  const [path] = location.hash.slice(2).split('?'), [name, ...rest] = path.split('/')
  const page = PAGES.find(p => p[0] === name) || PAGES[0]
  const values = page[0] === 'lab' && fromHash()
  if (values) change(values, 'Opened from a link')
  if (page[0] === 'lab' && current === 'lab') return
  leave()
  current = page[0]
  document.title = `${page[1]} · Judge committee lab`
  put(main)
  leave = page[2].page(main, rest.map(decodeURIComponent)) || (() => {})
  scrollTo(0, 0)
  drawNavigation()
}
/** Draw the open page again, for example after the unit was switched. */
function again() { const old = current; current = ''; const y = scrollY; show(); current = old; scrollTo(0, y) }

function drawNavigation() {
  put(document.getElementById('pages'), ...PAGES.flatMap(([name, label, , about], i) => [i === 2 && h('span', { class: 'more-pages' }, 'For research'),
    h('a', { href: `#/${name}`, 'aria-current': name === current && 'page', title: `${about} (key ${i + 1})` }, icon(name), label)].filter(Boolean)))
  document.body.dataset.page = current
}

function drawFoot() {
  const job = jobs.all.find(j => j.status === 'running'), waiting = jobs.all.filter(j => j.status === 'waiting').length
  const theme = document.documentElement.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
  put(document.getElementById('rail-foot'), ...[
    job && h('div', { class: 'running' }, h('b', {}, job.name), h('div', { class: 'meter' }, h('i', { style: { width: `${100 * job.done}%` } })),
      h('span', {}, job.step || 'starting', job.seconds_left ? `, about ${seconds(job.seconds_left)} left` : '', waiting ? `, ${waiting} waiting` : ''),
      h('button', { onclick: () => post(`jobs/${job.id}/stop`) }, 'Stop')),
    info.demo && h('b', {}, 'Demo: these votes are made up.'),
    h('div', { class: 'units' }, 'Show savings as'),
    choice({ votes: 'votes', tau: 'τ' }, unit.votes ? 'votes' : 'tau', name => { unit.set(name); drawFoot(); again() }),
    h('button', { onclick: () => {
      const next = theme === 'dark' ? 'light' : 'dark'
      document.documentElement.dataset.theme = next
      localStorage.setItem('theme', next)
      drawFoot()
    } }, theme === 'dark' ? 'Light colours' : 'Dark colours'),
    h('div', { class: 'code' }, h('span', { title: 'The commit of the code. A + means that files in src were changed since.' }, info.code),
      h('button', { title: 'Use the Python code as it is now, for example after you added a voting rule', onclick: reloadCode }, 'Reload code')),
  ].filter(Boolean))
}

/** Restart the server with the current Python code, then load the page again. The Lab keeps its setup. */
async function reloadCode(e) {
  const button = e.target
  button.disabled = true; button.textContent = 'Checking…'
  try {
    const { started } = await post('reload')
    button.textContent = 'Restarting…'
    for (let i = 0; i < 60; i++) {
      await new Promise(done => setTimeout(done, 400))
      const now = await get('state').catch(() => null)
      if (now && now.started !== started) return location.reload()
    }
    throw new Error('The server did not come back. Its terminal shows why.')
  } catch (problem) {
    const [title, ...details] = problem.message.split('\n\n')
    drawFoot()
    if (!details.length) return toast(title)
    const dialog = h('dialog', { class: 'wide' }, h('h2', {}, title), h('pre', {}, details.join('\n\n')),
      h('div', { class: 'actions', style: { 'justify-content': 'flex-end' } }, h('button', { class: 'main', onclick: () => dialog.close() }, 'Close')))
    dialog.addEventListener('close', () => dialog.remove())
    document.body.append(dialog)
    dialog.showModal()
  }
}

addEventListener('hashchange', show)
addEventListener('keydown', e => {
  if (e.target.closest?.('input:not([type=range]), textarea, select, dialog')) return
  const key = e.key.toLowerCase()
  if ((e.ctrlKey || e.metaKey) && key === 'z') { e.preventDefault(); return e.shiftKey ? redo() : undo() }
  if ((e.ctrlKey || e.metaKey) && key === 'y') { e.preventDefault(); return redo() }
  if (e.ctrlKey || e.metaKey || e.altKey) return
  if (key >= '1' && key <= String(PAGES.length)) location.hash = `#/${PAGES[key - 1][0]}`
  else if (key === '?') location.hash = '#/guide'
  else if (key === 'r' && current === 'lab') { reset(); toast('Back to the preregistered setup. Ctrl+Z undoes this.') }
  else if (current === 'lab' && Lab.shortcut(key)) e.preventDefault()
})

try {
  await Promise.all([start(), document.fonts.load('13px "Schibsted Grotesk"')])
  setProvenance(() => `${info.demo ? 'made-up votes · ' : ''}${describeSetup(setup())} · code ${info.code}`)
  listen(what => { if (what === 'jobs') drawFoot() })
  drawFoot()
  if (!location.hash) history.replaceState(null, '', '#/start')
  show()
} catch (problem) {
  put(main, h('p', { class: 'problem' }, problem.message))
  console.error(problem)
}
