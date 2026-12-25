// Small helpers that every page uses: building elements, formatting numbers, tooltips, dialogs.

const SVG = 'http://www.w3.org/2000/svg'

function fill(node, attributes, children) {
  for (const [name, value] of Object.entries(attributes || {})) {
    if (value === undefined || value === null || value === false) continue
    if (name.startsWith('on')) node.addEventListener(name.slice(2), value)
    else if (name === 'value') node.value = value
    else if (name === 'style' && typeof value === 'object') {
      for (const [key, v] of Object.entries(value)) node.style.setProperty(key, v)
    } else node.setAttribute(name, value === true ? '' : value)
  }
  for (const child of children.flat(4)) {
    if (child === undefined || child === null || child === false) continue
    node.append(child) // text becomes a text node, never markup
  }
  return node
}

/** An HTML element: h('p', {class: 'muted'}, 'Hello'). */
export const h = (tag, attributes, ...children) => fill(document.createElement(tag), attributes, children)

/** Replace what is inside a node. Leaves out false, null and undefined, like h() does. */
export function put(node, ...children) {
  node.replaceChildren()
  return fill(node, {}, children)
}

/** An SVG element. */
export const s = (tag, attributes, ...children) => fill(document.createElementNS(SVG, tag), attributes, children)

const PATHS = {
  start: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM10 8.5l5.5 3.5-5.5 3.5z',
  lab: 'M9 3h6M10 3v6l-5.2 8.6A2.3 2.3 0 0 0 6.8 21h10.4a2.3 2.3 0 0 0 2-3.4L14 9V3M7.5 15h9',
  sweep: 'M3 20h18M5 16l4-6 4 3 6-9',
  experiments: 'M4 5h16M4 12h16M4 19h10M18 16l3.5 2.5L18 21z',
  runs: 'M5 4h14v17l-7-4-7 4z',
  judges: 'M12 4v16M7 20h10M5 8h14M5 8l-3 6h6zM19 8l-3 6h6z',
  pairs: 'M3 5h8v12H7l-4 3zM21 5h-8v12h4l4 3z',
  whatif: 'M4 7h9M17 7h3M4 17h3M11 17h9M15 4.5v5M9 14.5v5',
  guide: 'M9.5 9a2.5 2.5 0 1 1 3.6 2.2c-.8.4-1.1 1-1.1 1.8M12 16.5v.1M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z',
  undo: 'M8 5L4 9l4 4M4 9h10a6 6 0 0 1 0 12h-3', redo: 'M16 5l4 4-4 4M20 9H10a6 6 0 0 0 0 12h3',
  pin: 'M9 3h6l-1 7 4 4H6l4-4zM12 14v7', save: 'M12 4v11M7 10l5 5 5-5M4 20h16',
  yes: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM8 12.2l2.8 2.8L16 9.5',
  no: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9 9l6 6M15 9l-6 6',
  unclear: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM8 12h8',
  star: 'M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9L12 16.9l-5.2 2.8 1-5.9L3.5 9.7l5.9-.8z',
  table: 'M4 5h16v14H4zM4 10h16M10 10v9', image: 'M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4',
  data: 'M12 4v11M7 10l5 5 5-5M5 20h14', link: 'M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1',
}
/** A line icon by name. */
export const icon = (name, solid) => s('svg', {
  viewBox: '0 0 24 24', fill: solid ? 'currentColor' : 'none', stroke: 'currentColor',
  'stroke-width': 1.8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true',
}, s('path', { d: PATHS[name] }))

// --- Numbers ---------------------------------------------------------------------------------

export const unit = {
  get votes() { return localStorage.getItem('unit') !== 'tau' },
  set(name) { localStorage.setItem('unit', name) },
}
/** A saving factor, either as "139" (what 100 votes are worth) or as "1.39". */
export const worth = tau => tau == null ? '–' : unit.votes ? String(Math.round(100 * tau)) : tau.toFixed(2)
export const worthFine = tau => tau == null ? '–' : unit.votes ? (100 * tau).toFixed(1) : tau.toFixed(3)
export const worthName = () => unit.votes ? 'what 100 human votes are worth' : 'saving factor τ'
export const percent = (x, digits = 0) => x == null ? '–' : `${(100 * x).toFixed(digits)}%`
/** A gain such as 1.089 as "+8.9%". */
export const plus = (gain, digits = 1) => {
  if (gain == null) return '–'
  const value = 100 * (gain - 1)
  return `${value >= 0 ? '+' : '−'}${Math.abs(value).toFixed(digits)}%`
}
/** The change between two saving factors, as votes or as τ. */
export const change = difference => {
  const value = unit.votes ? 100 * difference : difference
  const text = Math.abs(value).toFixed(unit.votes ? 1 : 3)
  return Number(text) === 0 ? '±0' : `${value > 0 ? '+' : '−'}${text}`
}
export const seconds = t => t == null ? '' : t < 60 ? `${Math.max(1, Math.round(t))} s` : `${Math.round(t / 60)} min`
export const when = text => new Date(text).toLocaleString([], { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })

// --- Tooltip ------------------------------------------------------------------------------------

const box = document.getElementById('tooltip')
function place(event) {
  const target = event.clientX === undefined || event.type === 'focus' ? event.target.getBoundingClientRect() : null
  const x = target ? target.right : event.clientX, y = target ? target.top : event.clientY
  const { offsetWidth: w, offsetHeight: hgt } = box
  box.style.left = `${Math.max(8, x + 14 + w > innerWidth ? x - w - 14 : x + 14)}px`
  box.style.top = `${Math.max(8, Math.min(innerHeight - hgt - 8, y + 14))}px`
}
export function showTip(event, content) {
  put(box, content())
  box.hidden = false
  place(event)
}
export const hideTip = () => { box.hidden = true }
/** Shows content() while the pointer or the keyboard focus is on the node. */
export function tip(node, content) {
  node.addEventListener('pointerenter', e => showTip(e, content))
  node.addEventListener('pointermove', place)
  node.addEventListener('pointerleave', hideTip)
  node.addEventListener('focus', e => showTip(e, content))
  node.addEventListener('blur', hideTip)
  return node
}
/** One line of a tooltip: a value, its name and the colour of its mark. */
export const tipRow = (value, name, colour) => h('div', { class: 'row' },
  colour && h('i', { style: { background: colour } }), h('b', {}, value), h('span', {}, name))

// --- Messages and dialogs --------------------------------------------------------------------------

export function toast(message) {
  const node = h('div', { class: 'toast' }, message)
  document.getElementById('toasts').append(node)
  setTimeout(() => node.remove(), 4200)
}
/** A dialog with a form. Resolves to the form's values, or null if it was closed. */
export function ask(title, fields, action) {
  return new Promise(resolve => {
    const form = h('form', { method: 'dialog' }, h('h2', {}, title), fields,
      h('div', { class: 'actions', style: { 'justify-content': 'flex-end' } },
        h('button', { type: 'button', onclick: () => dialog.close() }, 'Cancel'),
        h('button', { class: 'main', value: 'ok' }, action)))
    const dialog = h('dialog', {}, form)
    dialog.addEventListener('close', () => {
      resolve(dialog.returnValue === 'ok' ? Object.fromEntries(new FormData(form)) : null)
      dialog.remove()
    })
    document.body.append(dialog)
    dialog.showModal()
  })
}
export async function copy(text, message) {
  try {
    await navigator.clipboard.writeText(text)
  } catch {
    const area = h('textarea', { style: { position: 'fixed', opacity: 0 } }, text)
    document.body.append(area); area.select(); document.execCommand('copy'); area.remove()
  }
  toast(message)
}
export function download(name, content, type) {
  const url = URL.createObjectURL(content instanceof Blob ? content : new Blob([content], { type }))
  h('a', { href: url, download: name }).click()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}

/** A group of buttons of which one is chosen. options: {value: label}. */
export function choice(options, current, onpick, kind = 'inline') {
  return h('div', { class: `options ${kind}`, role: 'radiogroup' },
    Object.entries(options).map(([value, label]) => h('button', {
      type: 'button', role: 'radio', 'aria-checked': String(value === String(current)), onclick: () => onpick(value),
    }, label)))
}
export const table = (columns, rows) => h('div', { class: 'scroll' }, h('table', { class: 'data' },
  h('thead', {}, h('tr', {}, columns.map((c, i) => h('th', { class: numeric(rows, i) && 'num' }, c)))),
  h('tbody', {}, rows.map(r => h('tr', {}, r.map((v, i) => h('td', { class: numeric(rows, i) && 'num' }, show(v))))))))
const numeric = (rows, i) => rows.some(r => typeof r[i] === 'number')
const show = v => v == null ? '–' : typeof v === 'number' ? (Number.isInteger(v) ? String(v) : v.toFixed(3)) : v
