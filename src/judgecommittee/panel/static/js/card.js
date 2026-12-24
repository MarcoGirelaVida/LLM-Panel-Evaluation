// A chart in a white panel, with a table view and downloads. Redraws when its width changes.

import { copy, download, h, icon, put, table, toast } from './ui.js'

let provenance = () => ''
/** Every exported picture says which setup and which version of the code it came from. */
export const setProvenance = f => { provenance = f }

/**
 * options: title, note, name (for file names), draw(width) → svg, data() → {columns, rows},
 * legend: [[name, colour, kind]] or a function, extra: nodes for the header.
 */
export function chartCard({ title, note, name, draw, data, legend, extra, plain }) {
  const place = h('div', { class: 'chart' }), key = h('div', { class: 'legend' })
  const heading = h('h2', {}, title), under = h('p', { hidden: !note }, note || '')
  let asTable = false, width = 0
  const items = () => typeof legend === 'function' ? legend() : legend || []
  const toggle = h('button', { class: 'quiet icon', title: 'Show the numbers as a table', 'aria-pressed': 'false', onclick: () => {
    asTable = !asTable
    toggle.setAttribute('aria-pressed', String(asTable))
    toggle.title = asTable ? 'Show the chart' : 'Show the numbers as a table'
    update()
  } }, icon('table'))
  const file = () => (name || heading.textContent).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
  const tools = h('div', { class: 'card-tools' }, data && toggle,
    h('button', { class: 'quiet icon', title: 'Save as a picture (PNG). With Shift: SVG', onclick: e => save(e.shiftKey ? 'svg' : 'png') }, icon('image')),
    data && h('button', { class: 'quiet icon', title: 'Save the numbers (CSV)', onclick: () => {
      const { columns, rows } = data()
      const cell = v => v == null ? '' : /[",\n]/.test(String(v)) ? `"${String(v).replaceAll('"', '""')}"` : String(v)
      download(`${file()}.csv`, [columns, ...rows].map(r => r.map(cell).join(',')).join('\n') + '\n', 'text/csv')
    } }, icon('data')))
  const node = h(plain ? 'div' : 'section', { class: plain ? '' : 'card' },
    h('header', { class: 'card-head' }, h('div', {}, heading, under), extra, tools), key, place)

  function update() {
    if (!width) return
    put(key, ...items().map(([label, colour, kind]) => h('span', {}, h('i', { class: kind || '', style: kind === 'ring' ? { 'border-color': colour } : { background: colour } }), label)))
    key.hidden = asTable || !items().length
    if (asTable) {
      const { columns, rows } = data()
      put(place, table(columns, rows))
    } else {
      const drawn = draw(Math.max(260, Math.floor(width)))
      if (drawn) put(place, drawn)
    }
  }
  new ResizeObserver(entries => {
    const now = entries[0].contentRect.width
    if (Math.abs(now - width) > 1) { width = now; update() }
  }).observe(place)

  async function save(kind) {
    const svg = place.querySelector('svg')
    if (!svg) return toast('Switch back to the chart first.')
    const picture = await standalone(svg, heading.textContent, items())
    if (kind === 'svg') return download(`${file()}.svg`, picture, 'image/svg+xml')
    const image = new Image()
    image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(picture)}`
    await image.decode()
    const canvas = h('canvas', { width: image.width * 3, height: image.height * 3 })
    canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height)
    canvas.toBlob(blob => download(`${file()}.png`, blob))
  }
  return { node, update, title: (t, n) => { heading.textContent = t; if (n !== undefined) { under.textContent = n; under.hidden = !n } } }
}

let font
/** The chart as a file of its own: light colours, title, legend and font included. */
async function standalone(svg, title, legend) {
  font ??= fetch('fonts/schibsted-grotesk.woff2').then(r => r.blob()).then(blob => new Promise(done => {
    const reader = new FileReader(); reader.onload = () => done(reader.result); reader.readAsDataURL(blob)
  }))
  const width = svg.viewBox.baseVal.width, height = svg.viewBox.baseVal.height
  const holder = svg.parentElement
  holder.style.colorScheme = 'light'
  const clone = svg.cloneNode(true), from = svg.querySelectorAll('*'), to = clone.querySelectorAll('*')
  const keep = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'opacity', 'font-size', 'font-weight', 'visibility', 'paint-order']
  from.forEach((node, i) => {
    const style = getComputedStyle(node)
    to[i].setAttribute('style', keep.map(k => `${k}:${style.getPropertyValue(k)}`).join(';'))
  })
  const colours = legend.map(([, colour]) => {
    const probe = h('i', { style: { color: colour } }); holder.append(probe)
    const value = getComputedStyle(probe).color; probe.remove(); return value
  })
  holder.style.colorScheme = ''
  clone.querySelectorAll('.hit').forEach(n => n.remove())
  const safe = t => t.replace(/[<&]/g, c => c === '<' ? '&lt;' : '&amp;')
  const pad = 18, head = 34 + (legend.length ? 24 : 0), foot = 26
  let at = 0
  const { textWidth } = await import('./charts.js')
  const key = legend.map(([label], i) => {
    const here = `<rect x="${at}" y="-9" width="11" height="11" rx="3" fill="${colours[i]}"/><text x="${at + 17}" y="1" font-size="13" fill="#53625c">${safe(label)}</text>`
    at += 17 + textWidth(label) + 18
    return here
  }).join('')
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width + 2 * pad}" height="${height + head + foot + pad}" font-family="Schibsted Grotesk, sans-serif">
<style>@font-face{font-family:"Schibsted Grotesk";src:url(${await font});font-weight:400 900}</style>
<rect width="100%" height="100%" fill="#fff"/><text x="${pad}" y="${pad + 14}" font-size="17" font-weight="700" fill="#14201c">${safe(title)}</text>
<g transform="translate(${pad} ${pad + 36})">${key}</g><g transform="translate(${pad} ${pad + head - 4})">${new XMLSerializer().serializeToString(clone)}</g>
<text x="${pad}" y="${height + head + pad + 16}" font-size="11" fill="#7b8a84">${safe(provenance())}</text></svg>`
}

/** A button that copies a Markdown or plain text. */
export const copyButton = (label, content, message) => h('button', { class: 'quiet', onclick: async () => copy(await content(), message) }, icon('link'), label)
