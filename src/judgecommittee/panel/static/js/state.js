// What the panel remembers: the current setup, its history, the pinned result and the running jobs.

import { get, post } from './api.js'
import { toast } from './ui.js'

/** What the server told us at the start: settings, judges, chatbots, experiments. */
export let info = {}
export const lab = { history: [], at: -1, pinned: null }
const listeners = new Set()
export const listen = f => { listeners.add(f); return () => listeners.delete(f) }
const tell = what => listeners.forEach(f => f(what))

export async function start() {
  info = await get('state')
  info.control = Object.fromEntries(info.controls.map(c => [c.name, c]))
  info.judge = Object.fromEntries(info.judges.map(j => [j.name, j]))
  info.llms = info.judges.filter(j => j.kind !== 'rule')
  const kept = JSON.parse(localStorage.getItem(place()) || 'null')
  if (kept) Object.assign(lab, kept)
  if (!lab.history.length) lab.history = [{ setup: info.preregistered, label: 'Preregistered setup' }], lab.at = 0
  watchJobs()
}
const place = () => info.demo ? 'lab-demo' : 'lab'

// --- The setup and its history -----------------------------------------------------------------------

export const setup = () => lab.history[lab.at].setup
export const step = () => lab.history[lab.at]

/** Two setups are the same if everything that matters is the same. */
export const keyOf = values => JSON.stringify(shown(values))
/** Only the settings that matter, for example no penalty for a majority vote. */
export function shown(values) {
  return Object.fromEntries(info.controls.filter(c => visible(c, values)).map(c => [c.name, values[c.name]]))
}
export const visible = (control, values) =>
  Object.entries(control.shown_if || {}).every(([name, allowed]) => allowed.includes(values[name])) && (!control.needs || values[control.needs].length > 0)

export function inWords(name, value) {
  const c = info.control[name]
  if (c.options && Array.isArray(value)) return value.map(v => c.options[v]?.[0] ?? v).join(', ') || 'none'
  if (c.options) return c.options[value]?.[0] ?? String(value)
  if (c.control === 'judges') return value.length === 1 ? value[0] : `${value.length} judges`
  if (Array.isArray(value)) {
    if (!value.length) return name === 'question_types' ? 'all' : 'none'
    return value.length < 3 ? value.join(', ') : `${value.length} selected`
  }
  if (typeof value === 'boolean') return value ? 'yes' : 'no'
  return `${typeof value === 'number' ? Number(value.toPrecision(4)).toLocaleString('en') : value}${c.unit || ''}`
}
export function differences(values, from = info.preregistered) {
  const mine = shown(values), theirs = shown(from)
  return Object.keys(mine).filter(n => JSON.stringify(mine[n]) !== JSON.stringify(n in theirs ? theirs[n] : from[n]))
}
/** One line such as "Ridge, best 32, against best single judge". */
export function describeSetup(values) {
  const who = { best: `best ${values.k}`, random: `random ${values.k} (draw ${values.draw})`, chosen: `${values.chosen.length} chosen judges`, 'one per family': 'one per family' }[values.members]
  const extra = differences(values).filter(n => !['members', 'k', 'draw', 'chosen', 'voting', 'baseline', 'baseline_judge'].includes(n))
    .map(n => `${info.control[n].label.toLowerCase()}: ${inWords(n, values[n])}`)
  const against = values.baseline === 'one judge' ? values.baseline_judge : inWords('baseline', values.baseline).toLowerCase()
  return [`${inWords('voting', values.voting)}, ${who}, against ${against}`, ...extra].join(' · ')
}

let lastChange = 0
/** Move to a new setup. Quick changes of the same setting count as one step. */
export function change(values, label) {
  const next = { ...setup(), ...values }
  if (keyOf(next) === keyOf(setup())) {
    lab.history[lab.at].setup = next
    return tell('setup')
  }
  const current = step(), now = Date.now()
  const names = Object.keys(values)
  const text = label || names.map(n => `${info.control[n].label}: ${inWords(n, next[n])}`).join(', ')
  const again = names.length === 1 && current.changed === names[0] && now - lastChange < 1500 && lab.at === lab.history.length - 1
  lastChange = now
  if (again) {
    lab.history[lab.at] = { setup: next, label: text, changed: names[0] }
  } else {
    lab.history = [...lab.history.slice(0, lab.at + 1), { setup: next, label: text, changed: names.length === 1 ? names[0] : null }].slice(-40)
    lab.at = lab.history.length - 1
  }
  changed()
}
export function goTo(position) {
  if (position < 0 || position >= lab.history.length || position === lab.at) return
  lab.at = position
  changed()
}
export const undo = () => lab.at ? goTo(lab.at - 1) : toast('Nothing to undo.')
export const redo = () => lab.at < lab.history.length - 1 ? goTo(lab.at + 1) : toast('Nothing to redo.')
export const reset = () => change(info.preregistered, 'Back to the preregistered setup')
export function pin(result, name) {
  lab.pinned = result ? { setup: setup(), result, name } : null
  remember(); tell('pin')
}
function changed() { remember(); tell('setup') }
export function remember() { localStorage.setItem(place(), JSON.stringify(lab)) }

// --- Results: point values at once, intervals a moment later ----------------------------------------------

const known = new Map()
export async function evaluate(values, draws, signal) {
  const key = `${draws}|${keyOf(values)}`
  if (!known.has(key)) {
    known.set(key, await post('evaluate', { setup: values, draws }, signal))
    if (known.size > 200) known.delete(known.keys().next().value)
  }
  return known.get(key)
}

// --- Links: the address holds only the settings that differ --------------------------------------------------

export function link(values) {
  const parts = differences(values).map(n => `${n}=${encodeURIComponent(Array.isArray(values[n]) ? values[n].join('|') : values[n])}`)
  return `#/lab?${parts.join('&') || 'preregistered'}`
}
function fromHash() {
  const [, query] = location.hash.split('?')
  if (!query || !location.hash.startsWith('#/lab')) return null
  const values = { ...info.preregistered }
  for (const [name, raw] of new URLSearchParams(query)) {
    const c = info.control[name]
    if (!c) continue
    values[name] = Array.isArray(c.default) ? raw.split('|').filter(Boolean) : typeof c.default === 'boolean' ? raw === 'true' : typeof c.default === 'number' ? Number(raw) : raw
  }
  return values
}
export { fromHash }

// --- Jobs --------------------------------------------------------------------------------------------------------

/** `quiet` holds the jobs whose progress the open page shows anyway, so they need no message. */
export const jobs = { all: [], quiet: new Set() }
let timer
/** Ask the server how its jobs are doing, often while one runs and seldom otherwise. */
export async function watchJobs() {
  clearTimeout(timer)
  try {
    const before = jobs.all
    jobs.all = await get('jobs')
    for (const job of jobs.all) {
      const old = before.find(j => j.id === job.id)
      if (old && ['running', 'waiting'].includes(old.status) && !['running', 'waiting'].includes(job.status)) {
        if (jobs.quiet.has(job.id)) { /* the page shows it */ } else if (job.status === 'done') toast(`Finished: ${job.name}`)
        else if (job.status === 'failed') toast(`Stopped with an error: ${job.name}`)
        tell('runs')
      }
    }
    tell('jobs')
  } catch { /* the pages show their own message if the server is gone */ }
  const busy = jobs.all.some(j => ['running', 'waiting'].includes(j.status))
  timer = setTimeout(watchJobs, busy ? 700 : 8000)
}
/** Start a job and follow it: onstep gets every new state, the promise ends with the last one. */
export async function follow(path, body, onstep) {
  let job = await post(path, body)
  jobs.quiet.add(job.id)
  watchJobs()
  while (['waiting', 'running'].includes(job.status)) {
    onstep(job)
    await new Promise(done => setTimeout(done, 350))
    job = await get(`jobs/${job.id}`)
  }
  onstep(job)
  watchJobs()
  if (job.status === 'failed') throw new Error(job.error.split('\n')[0])
  return job
}
