// Draws the controls of the setup. Everything comes from the descriptions in setup.py, so a new
// setting shows up here without any change to this file.

import { choice, h, put } from './ui.js'
import { change, differences, info, inWords, setup, visible } from './state.js'

const toSlider = (c, v) => c.scale === 'log' ? Math.log10(v) : v
const fromSlider = (c, v) => c.scale === 'log' ? nice(10 ** v) : Number(v)
/** 1, 2 or 5 times a power of ten, or the values between, with two digits. */
const nice = v => Number(v.toPrecision(v > 1 ? 1 : 2))

export function control(c, value, onchange) {
  if (c.control === 'options') {
    const words = Object.values(c.options).map(o => o[0])
    const long = words.some(w => w.length > 17)
    return h('div', {}, h('div', { class: `options ${long || words.length === 3 && words.join('').length > 34 ? 'three' : ''}`, role: 'radiogroup', 'aria-label': c.label },
      Object.entries(c.options).map(([key, [name, help]]) => h('button', {
        type: 'button', role: 'radio', 'aria-checked': String(key === value), title: help, onclick: () => onchange(key),
      }, name))), h('p', { class: 'hint', style: { 'margin-top': '6px' } }, c.options[value]?.[1]))
  }
  if (c.control === 'slider') {
    const low = toSlider(c, c.min), high = toSlider(c, c.max), now = toSlider(c, value)
    const input = h('input', { type: 'range', min: low, max: high, step: c.scale === 'log' ? 'any' : c.step, value: now, 'aria-label': c.label, style: { '--at': `${(now - low) / (high - low) * 100}%` } })
    input.addEventListener('input', () => {
      input.style.setProperty('--at', `${(input.value - low) / (high - low) * 100}%`)
      onchange(fromSlider(c, input.value))
    })
    return input
  }
  if (c.control === 'judge') {
    return h('select', { 'aria-label': c.label, onchange: e => onchange(e.target.value), value },
      info.llms.map(j => h('option', { value: j.name, selected: j.name === value }, j.name)))
  }
  if (c.control === 'chips') {
    return h('div', { class: 'chips' }, info[c.source].map(({ name, pairs }) => h('button', {
      type: 'button', 'aria-pressed': String(value.includes(name)), title: `${pairs} pairs`,
      onclick: () => onchange(value.includes(name) ? value.filter(v => v !== name) : [...value, name].sort()),
    }, name)))
  }
  if (c.control === 'several') {
    return h('div', { class: 'chips' }, Object.entries(c.options).map(([key, [name, help]]) => h('button', {
      type: 'button', 'aria-pressed': String(value.includes(key)), title: help,
      onclick: () => onchange(value.includes(key) ? value.filter(v => v !== key) : [...value, key].sort()),
    }, name)))
  }
  return null
}

/** The same control in everyday words, for the simple view. */
const simpler = c => ({ ...c, label: c.simple || c.label, options: c.options && Object.fromEntries(Object.entries(c.options).map(([key, [name, help]]) => [key, [c.simple_options?.[key] || name, help]])) })

/** The left column of the Lab. */
export function setupPanel() {
  let view = localStorage.getItem('setup-view') || 'simple'
  const node = h('aside', { class: 'card setup', 'aria-label': 'Setup' })
  const open = new Set(JSON.parse(localStorage.getItem('open-chips') || '[]'))
  let dragging = false
  node.addEventListener('pointerdown', e => { dragging = e.target.type === 'range' })
  addEventListener('pointerup', () => { if (dragging) { dragging = false; draw() } })

  /** The change in the words of the button, for the trail below. */
  const words = (c, v) => c.options && !Array.isArray(v) ? c.options[v][0] : `${c.label}${c.label.endsWith('?') ? '' : ':'} ${inWords(c.name, v)}`

  function row(c, values, different) {
    const set = v => change({ [c.name]: v }, c.simple && view === 'simple' ? words(c, v) : undefined)
    const value = values[c.name], isNew = different.includes(c.name)
    const back = isNew && h('button', {
      class: 'changed', title: `Back to the preregistered value: ${inWords(c.name, info.preregistered[c.name])}`,
      onclick: () => change({ [c.name]: info.preregistered[c.name] }),
    }, 'changed ↺')
    if (c.control === 'toggle') {
      return h('div', { class: 'setting' }, h('label', { class: 'switch' },
        h('input', { type: 'checkbox', checked: value, onchange: e => set(e.target.checked) }), c.label), h('p', { class: 'hint' }, c.help), back)
    }
    if (c.control === 'judges') {
      return h('div', { class: 'setting' }, h('div', { class: 'top' }, c.label, h('output', {}, `${value.length} of ${info.llms.length}`)))
    }
    const top = h('div', { class: 'top' }, c.label, back, c.control === 'slider' && h('output', {}, inWords(c.name, value)))
    if (c.control === 'chips') {
      const details = h('details', { open: open.has(c.name) || isNew, ontoggle: () => {
        details.open ? open.add(c.name) : open.delete(c.name)
        localStorage.setItem('open-chips', JSON.stringify([...open]))
      } }, h('summary', {}, h('span', { class: 'top', style: { display: 'inline-flex' } }, c.label, h('output', { class: 'muted', style: { 'font-weight': 500 } }, inWords(c.name, value)), back)),
      h('p', { class: 'hint', style: { margin: '4px 0 8px' } }, c.help), control(c, value, set))
      return h('div', { class: 'setting', 'data-name': c.name }, details)
    }
    const slider = c.control === 'slider'
    return h('div', { class: 'setting', 'data-name': c.name }, top,
      control(c, value, v => {
        if (slider) top.querySelector('output').textContent = inWords(c.name, v)
        set(v)
      }), c.control !== 'options' && h('p', { class: 'hint' }, c.help, c.control === 'several' && value.map(v => ` ${c.options[v][1]}`)))
  }

  function draw() {
    if (dragging) return // redrawing now would take the slider out of the person's hand
    const values = setup(), different = differences(values), focus = document.activeElement?.closest?.('[data-name]')?.dataset.name
    const scroll = node.scrollTop
    const simple = view === 'simple', here = info.controls.filter(c => visible(c, values) && (!simple || c.simple || different.includes(c.name)))
    const switcher = h('div', { class: 'view' }, choice({ simple: 'Simple', all: 'All settings' }, view, v => { view = v; localStorage.setItem('setup-view', v); draw() }))
    const sections = simple ? [h('section', {}, here.map(c => row(simpler(c), values, different)))]
      : Object.entries(info.groups).map(([group, name]) => h('section', {}, h('h2', {}, name), here.filter(c => c.group === group).map(c => row(c, values, different))))
    put(node, switcher, ...sections)
    node.scrollTop = scroll
    if (focus) node.querySelector(`[data-name="${focus}"] :is(input, [aria-checked=true])`)?.focus({ preventScroll: true })
  }
  /** Scroll to one setting and let it flash. */
  function show(name) {
    const target = node.querySelector(`[data-name="${name}"]`)
    if (!target) return
    target.closest('.setup').scrollHeight > node.clientHeight + 4 && getComputedStyle(node).overflowY === 'auto' ? node.scrollTo({ top: target.offsetTop - 60, behavior: 'smooth' }) : target.scrollIntoView({ block: 'center', behavior: 'smooth' })
    target.classList.remove('flash'); void target.offsetWidth; target.classList.add('flash')
  }
  return { node, draw, show }
}
