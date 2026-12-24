// The charts, drawn as SVG by hand so that the panel needs no libraries and works offline.
// Every function takes the data and the available width, and returns one <svg>.

import { h, s, tip, tipRow } from './ui.js'

export const COLOUR = {
  committee: 'var(--committee)', baseline: 'var(--baseline)', pinned: 'var(--pinned)',
  other: 'var(--pinned)', plain: 'var(--plain)', ink: 'var(--ink)',
}
/** Colours for the groups of a split sweep, always in this order. */
export const GROUP_COLOURS = [
  'var(--committee)', 'var(--pinned)', 'var(--group-3)', 'var(--group-4)', 'var(--group-5)',
]
export const colourOf = role => COLOUR[role] || role || COLOUR.committee

// --- Scales and text -------------------------------------------------------------------------------

const pen = document.createElement('canvas').getContext('2d')
export function textWidth(text, bold) {
  pen.font = `${bold ? 650 : 400} 13px "Schibsted Grotesk", sans-serif`
  return pen.measureText(text).width
}
const widest = texts => Math.max(0, ...texts.map(t => textWidth(t, true)))
function shorten(text, width) {
  if (textWidth(text) <= width) return text
  while (text.length > 2 && textWidth(`${text}…`) > width) text = text.slice(0, -1)
  return `${text}…`
}
const linear = (d0, d1, r0, r1) => x => r0 + (x - d0) / ((d1 - d0) || 1) * (r1 - r0)
const logarithmic = (d0, d1, r0, r1) => {
  const inner = linear(Math.log(d0), Math.log(d1), r0, r1)
  return x => inner(Math.log(x))
}
/** Round positions between low and high, about `count` of them. */
export function ticks(low, high, count = 5) {
  const rough = (high - low) / count || 1
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 2.5, 5, 10].map(m => m * power).find(v => v >= rough * 0.999)
  const out = []
  for (let v = Math.ceil(low / step - 1e-9) * step; v <= high + step * 1e-9; v += step) out.push(Number(v.toFixed(10)))
  return out
}
const canvas = (width, height, label) =>
  s('svg', { viewBox: `0 0 ${width} ${height}`, width, height, role: 'img', 'aria-label': label })
const line = (x1, y1, x2, y2, cls, style) => s('line', { x1, y1, x2, y2, class: cls, style })
const text = (x, y, content, attributes = {}) => s('text', { x, y, ...attributes }, content)

/** A bar whose far end is rounded and whose start is square. */
function bar(x0, x1, y, height, colour) {
  const r = Math.min(4, Math.abs(x1 - x0), height / 2), way = Math.sign(x1 - x0) || 1
  return s('path', {
    d: `M${x0} ${y}H${x1 - way * r}Q${x1} ${y} ${x1} ${y + r}V${y + height - r}Q${x1} ${y + height} ${x1 - way * r} ${y + height}H${x0}Z`,
    fill: colour,
  })
}
const dot = (cx, cy, colour, r = 5.5) =>
  s('circle', { cx, cy, r, fill: colour, stroke: 'var(--panel)', 'stroke-width': 2 })
/** A 95% interval as a thin line with small caps. */
const whisker = (x0, x1, y) => s('path', { d: `M${x0} ${y - 4}v8M${x0} ${y}H${x1}M${x1} ${y - 4}v8`, class: 'whisker', fill: 'none' })

// --- Horizontal bars, or dots with intervals ------------------------------------------------------------

/**
 * rows: {label, value, low, high, role, note, tip}. With `dots`, values are drawn as dots, which is
 * the honest form when the axis doesn't start at zero.
 */
export function bars(width, { rows, min, max, format, reference, axis, dots, rowHeight = 26, barHeight = 14, label = 'Bars', onpick, values = true }) {
  const numbers = rows.flatMap(r => [r.value, r.low, r.high]).filter(v => v != null)
  let low = min ?? Math.min(0, ...numbers), high = max ?? Math.max(...numbers, reference?.[0] ?? -Infinity)
  if (high === low) high = low + 1
  const left = Math.min(width * 0.42, widest(rows.map(r => r.label)) + 16)
  const right = values ? widest(rows.map(r => format(r.value))) + 14 : 10
  const top = reference ? 22 : 6, bottom = axis === false ? 6 : axis ? 42 : 24
  const height = top + rows.length * rowHeight + bottom
  const x = linear(low, high, left, width - right)
  const svg = canvas(width, height, label)
  if (axis !== false) {
    for (const t of ticks(low, high, Math.max(2, Math.floor((width - left) / 90)))) {
      svg.append(line(x(t), top, x(t), height - bottom, 'grid-line'))
      svg.append(text(x(t), height - bottom + 16, format(t, true), { 'text-anchor': 'middle' }))
    }
    if (axis) svg.append(text((left + width - right) / 2, height - 6, axis, { 'text-anchor': 'middle' }))
  }
  if (reference) svg.append(...referenceLine(x(reference[0]), top, height - bottom, reference[1], width))
  if (!dots) svg.append(line(x(Math.max(low, 0)), top, x(Math.max(low, 0)), height - bottom, 'axis-line'))
  rows.forEach((row, i) => {
    const y = top + i * rowHeight, middle = y + rowHeight / 2
    const group = s('g', { class: onpick && 'click', onclick: onpick && (() => onpick(row)) })
    const name = text(left - 12, middle + 4.5, shorten(row.label, left - 14), { 'text-anchor': 'end', class: row.strong && 'strong' })
    group.append(name)
    let end = x(low)
    if (row.value != null) {
      end = x(row.value)
      if (dots) {
        if (row.low != null) group.append(whisker(x(Math.max(low, row.low)), x(Math.min(high, row.high)), middle))
        group.append(dot(end, middle, colourOf(row.role)))
      } else {
        group.append(bar(x(Math.max(low, 0)), end, middle - barHeight / 2, barHeight, colourOf(row.role)))
        if (row.low != null) group.append(whisker(x(Math.max(low, row.low)), x(Math.min(high, row.high)), middle))
      }
    }
    if (values) {
      const place = Math.max(end, row.high != null ? x(Math.min(high, row.high)) : end, x(Math.max(low, 0)))
      group.append(text(place + 9, middle + 4.5, format(row.value), { class: 'strong' }))
    }
    group.append(tip(s('rect', { x: 0, y, width, height: rowHeight, class: 'hit' }), () => row.tip ? row.tip() : [
      h('b', {}, `${format(row.value)} `), row.label,
      row.low != null && h('div', {}, `95% interval ${format(row.low)} to ${format(row.high)}`),
      row.note && h('div', {}, row.note)]))
    svg.append(group)
  })
  return svg
}

function referenceLine(x, top, bottom, name, width) {
  const half = textWidth(name) / 2
  return [line(x, top - 2, x, bottom, 'ref'),
    text(Math.min(width - half - 2, Math.max(half + 2, x)), top - 8, name, { 'text-anchor': 'middle' })]
}

// --- One row per chatbot: baseline and committee, joined by a line ------------------------------------------

export function pairsOfDots(width, { rows, format, min, max, reference, axis }) {
  const rowHeight = 25, top = 24, bottom = 42
  const left = Math.min(width * 0.4, widest(rows.map(r => r.name)) + 18), right = 16
  const height = top + rows.length * rowHeight + bottom
  const x = linear(min, max, left, width - right)
  const svg = canvas(width, height, 'Committee and baseline for every chatbot')
  for (const t of ticks(min, max, Math.max(3, Math.floor((width - left) / 80)))) {
    svg.append(line(x(t), top, x(t), height - bottom, 'grid-line'), text(x(t), height - bottom + 16, format(t, true), { 'text-anchor': 'middle' }))
  }
  svg.append(text((left + width - right) / 2, height - 6, axis, { 'text-anchor': 'middle' }))
  if (reference) svg.append(...referenceLine(x(reference[0]), top, height - bottom, reference[1], width))
  rows.forEach((row, i) => {
    const y = top + i * rowHeight + rowHeight / 2
    svg.append(text(left - 14, y + 4.5, shorten(row.name, left - 16), { 'text-anchor': 'end' }))
    const [low, high] = row.committee_range
    if (low != null) svg.append(s('line', { x1: x(Math.max(min, low)), x2: x(Math.min(max, high)), y1: y, y2: y, stroke: COLOUR.committee, 'stroke-width': 7, opacity: 0.22, 'stroke-linecap': 'round' }))
    svg.append(s('line', { x1: x(row.baseline), x2: x(row.committee), y1: y, y2: y, stroke: 'var(--axis)', 'stroke-width': 2 }))
    if (row.pinned != null) svg.append(s('circle', { cx: x(row.pinned), cy: y, r: 4.5, fill: 'var(--panel)', stroke: COLOUR.pinned, 'stroke-width': 2.5 }))
    svg.append(dot(x(row.baseline), y, COLOUR.baseline), dot(x(row.committee), y, COLOUR.committee, 6))
    svg.append(tip(s('rect', { x: 0, y: y - rowHeight / 2, width, height: rowHeight, class: 'hit' }), () => [
      h('b', {}, row.name), h('div', {}, `wins ${Math.round(100 * row.win_rate)}% of its ${row.pairs} pairs`),
      tipRow(format(row.committee), low != null ? `committee (${format(low)} to ${format(high)})` : 'committee', COLOUR.committee),
      tipRow(format(row.baseline), 'baseline', COLOUR.baseline),
      row.pinned != null && tipRow(format(row.pinned), 'pinned', COLOUR.pinned)].filter(Boolean)))
  })
  return svg
}

// --- Lines ------------------------------------------------------------------------------------------------------

/**
 * series: {name, role, colour, dashed, points: [{x, y, low, high}]}. With `categories` (a list of
 * names) the x values are positions in that list and are drawn as dots with intervals.
 */
export function lines(width, { series, height = 320, x: xName, y: yName, formatX = String, formatY = v => v.toFixed(2), reference, showReference, log, categories, marker, ondot }) {
  series = series.filter(a => a.points.some(p => p.y != null))
  const all = series.flatMap(a => a.points).filter(p => p.y != null)
  const ys = all.flatMap(p => [p.y, p.low, p.high]).filter(v => v != null)
  if (reference && showReference) ys.push(reference[0])
  let low = Math.min(...ys), high = Math.max(...ys)
  const room = (high - low || Math.abs(high) * 0.1 || 1) * 0.08
  low -= room; high += room
  const yTicks = ticks(low, high, 5)
  const named = series.length <= 5 && !categories && width > 420
  const left = widest(yTicks.map(t => formatY(t, true))) + 14
  const right = named ? Math.min(width * 0.3, widest(series.map(a => a.name)) + 20) : 14
  const top = 30, tilted = categories && widest(categories) > (width - left - right) / categories.length - 8
  const bottom = tilted ? Math.min(150, widest(categories) * 0.72 + 34) : 46
  height += tilted ? bottom - 46 : 0
  const svg = canvas(width, height, `${yName} against ${xName}`)
  const y = linear(low, high, height - bottom, top)
  const xs = categories ? categories.map((_, i) => i) : [...new Set(all.map(p => p.x))].sort((a, b) => a - b)
  const slot = (width - left - right) / (categories?.length || 1)
  const x = categories ? i => left + slot * (i + 0.5)
    : (log ? logarithmic : linear)(xs[0], xs.at(-1), left + 10, width - right - 10)
  for (const t of yTicks) svg.append(line(left, y(t), width - right, y(t), 'grid-line'), text(left - 8, y(t) + 4.5, formatY(t, true), { 'text-anchor': 'end' }))
  svg.append(text(0, 14, yName))
  svg.append(line(left, height - bottom, width - right, height - bottom, 'axis-line'))
  if (categories) {
    categories.forEach((name, i) => svg.append(tilted
      ? text(x(i) + 4, height - bottom + 16, shorten(name, 150), { 'text-anchor': 'end', transform: `rotate(-40 ${x(i) + 4} ${height - bottom + 16})` })
      : text(x(i), height - bottom + 18, name, { 'text-anchor': 'middle' })))
  } else {
    let last = -Infinity
    for (const t of log || xs.length <= 8 ? xs : ticks(xs[0], xs.at(-1), Math.floor(width / 90))) {
      if (x(t) - last < textWidth(formatX(t)) + 12) continue
      last = x(t)
      svg.append(text(last, height - bottom + 18, formatX(t), { 'text-anchor': 'middle' }))
    }
    svg.append(text((left + width - right) / 2, height - 6, xName, { 'text-anchor': 'middle' }))
  }
  if (reference && reference[0] >= low && reference[0] <= high) {
    svg.append(line(left, y(reference[0]), width - right, y(reference[0]), 'ref'),
      text(left + 8, y(reference[0]) - 7, reference[1]))
  }
  const ends = []
  series.forEach((a, index) => {
    const colour = a.colour || colourOf(a.role), points = a.points.filter(p => p.y != null)
    const shift = categories ? (index - (series.length - 1) / 2) * Math.min(16, slot / (series.length + 1)) : 0
    if (categories) {
      for (const p of points) {
        if (p.low != null) svg.append(s('line', { x1: x(p.x) + shift, x2: x(p.x) + shift, y1: y(p.low), y2: y(p.high), class: 'whisker' }))
        svg.append(dot(x(p.x) + shift, y(p.y), colour))
      }
      return
    }
    if (points.length > 1 && points.every(p => p.low != null)) {
      const over = points.map(p => `${x(p.x)} ${y(p.high)}`), under = points.map(p => `${x(p.x)} ${y(p.low)}`).reverse()
      svg.append(s('path', { d: `M${over.join('L')}L${under.join('L')}Z`, fill: colour, opacity: 0.14 }))
    }
    svg.append(s('path', { d: `M${points.map(p => `${x(p.x)} ${y(p.y)}`).join('L')}`, fill: 'none', stroke: colour, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-dasharray': a.dashed && '5 4' }))
    if (series.every(b => b.points.length <= 14) && !a.dashed) for (const p of points) svg.append(dot(x(p.x), y(p.y), colour, 4.5))
    ends.push({ name: a.name, y: y(points.at(-1).y), x: x(points.at(-1).x), colour })
  })
  if (named && series.length > 1) {
    // Push the names at the line ends apart if they would overlap.
    ends.sort((a, b) => a.y - b.y)
    ends.forEach((e, i) => { e.place = Math.max(e.y, i ? ends[i - 1].place + 17 : -Infinity) })
    const over = Math.max(0, (ends.at(-1)?.place ?? 0) - (height - bottom - 2))
    for (const e of ends) svg.append(text(width - right + 6, e.place - over + 4.5, shorten(e.name, right - 8), { class: 'strong' }))
  }
  if (marker != null && !categories && marker >= xs[0] && marker <= xs.at(-1)) {
    svg.append(s('path', { d: `M${x(marker)} ${height - bottom}l-5 7h10z`, fill: 'var(--ink)' }))
  }
  // One invisible column per x value carries the tooltip, so the pointer doesn't have to hit a dot.
  const cursor = line(0, top, 0, height - bottom, 'axis-line', { visibility: 'hidden' })
  svg.append(cursor)
  const spots = xs.map(x)
  xs.forEach((value, i) => {
    const from = i ? (spots[i - 1] + spots[i]) / 2 : left, to = i < xs.length - 1 ? (spots[i] + spots[i + 1]) / 2 : width - right
    const column = tip(s('rect', { x: from, y: top, width: Math.max(1, to - from), height: height - bottom - top, class: `hit ${ondot ? 'click' : ''}`, onclick: ondot && (() => ondot(value)) }), () => [
      h('b', {}, categories ? categories[value] : `${xName}: ${formatX(value)}`),
      ...series.map(a => [a, a.points.find(p => p.x === value)]).filter(([, p]) => p?.y != null).map(([a, p]) =>
        tipRow(formatY(p.y), p.low != null ? `${a.name} (${formatY(p.low)} to ${formatY(p.high)})` : a.name, a.colour || colourOf(a.role)))])
    column.addEventListener('pointerenter', () => { cursor.setAttribute('x1', spots[i]); cursor.setAttribute('x2', spots[i]); cursor.style.visibility = categories ? 'hidden' : 'visible' })
    column.addEventListener('pointerleave', () => { cursor.style.visibility = 'hidden' })
    svg.append(column)
  })
  return svg
}

// --- The committee as a parliament ------------------------------------------------------------------------------

/** seats: {judge, family, seat (0 to 1), weight, baseline}. Families sit together. */
export function parliament(width, { seats, onpick, tipFor, middle }) {
  const size = Math.min(width, 600), rows = [8, 11, 13], pad = 66
  const outer = size / 2 - pad, step = outer * 0.245, seat = Math.min(step * 0.42, 17)
  const cx = width / 2, cy = outer + seat + 30, height = cy + seat + 12
  const svg = canvas(width, height, 'The judges as seats of a parliament')
  svg.setAttribute('role', 'group')
  const places = rows.flatMap((count, r) => {
    const radius = outer - (rows.length - 1 - r) * step
    return Array.from({ length: count }, (_, i) => ({ angle: Math.PI * (1 - i / (count - 1)), radius }))
  }).sort((a, b) => b.angle - a.angle || a.radius - b.radius)
  const strongest = Math.max(...seats.map(a => Math.abs(a.weight)), 1e-9)
  const families = new Map()
  seats.forEach((a, i) => {
    const place = places[i]
    if (!place) return
    const x = cx + place.radius * Math.cos(place.angle), y = cy - place.radius * Math.sin(place.angle)
    families.set(a.family, [...(families.get(a.family) || []), place.angle])
    const inside = a.seat > 0.01
    const share = Math.abs(a.weight) / strongest
    const group = s('g', { class: 'seat', role: 'checkbox', tabindex: 0, 'aria-checked': String(a.seat >= 0.5), 'aria-label': a.judge })
    group.append(s('circle', {
      cx: x, cy: y, r: seat, stroke: inside ? COLOUR.committee : 'var(--axis)', 'stroke-width': inside ? 1.5 : 1.25,
      fill: inside ? 'var(--committee-wash)' : 'none', 'stroke-dasharray': !inside && '3 3',
    }))
    if (inside) {
      const r = Math.max(2.5, (seat - 2.5) * Math.sqrt(share))
      group.append(a.weight >= 0 ? s('circle', { cx: x, cy: y, r, fill: COLOUR.committee, opacity: 0.35 + 0.65 * a.seat })
        : s('circle', { cx: x, cy: y, r, fill: 'none', stroke: 'var(--ink-2)', 'stroke-width': 2 }))
    }
    if (a.baseline > 0.02) group.append(s('circle', { cx: x, cy: y, r: seat + 3.5, fill: 'none', stroke: COLOUR.baseline, 'stroke-width': 2.5, opacity: 0.15 + 0.85 * a.baseline }))
    group.addEventListener('click', () => onpick(a.judge))
    group.addEventListener('keydown', e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); onpick(a.judge) } })
    svg.append(tip(group, () => tipFor(a)))
  })
  for (const [family, angles] of families) {
    const angle = angles.reduce((a, b) => a + b, 0) / angles.length, radius = outer + seat + 13
    const x = cx + radius * Math.cos(angle), y = cy - radius * Math.sin(angle)
    const side = Math.cos(angle)
    svg.append(text(x, y + 4, family, { 'text-anchor': side > 0.25 ? 'start' : side < -0.25 ? 'end' : 'middle' }))
  }
  svg.append(text(cx, cy - 20, middle[0], { 'text-anchor': 'middle', class: 'strong', style: { 'font-size': '30px', 'font-weight': 750 } }),
    text(cx, cy, middle[1], { 'text-anchor': 'middle' }))
  return svg
}

// --- A cloud of named points ---------------------------------------------------------------------------------------

/** points: {label, x, y, colour, hollow, strong, tip}. Names appear where there is room. */
export function cloud(width, { points, height = 440, x: xName, y: yName, formatX, formatY, onpick, references = [] }) {
  const span = (values, room) => {
    const low = Math.min(...values), high = Math.max(...values), extra = (high - low || 1) * room
    return [low - extra, high + extra]
  }
  const [x0, x1] = span(points.map(p => p.x), 0.08), [y0, y1] = span(points.map(p => p.y), 0.09)
  const yTicks = ticks(y0, y1, 5), left = widest(yTicks.map(formatY)) + 14, right = 14, top = 28, bottom = 46
  const x = linear(x0, x1, left, width - right), y = linear(y0, y1, height - bottom, top)
  const svg = canvas(width, height, `${yName} against ${xName}`)
  for (const t of yTicks) svg.append(line(left, y(t), width - right, y(t), 'grid-line'), text(left - 8, y(t) + 4.5, formatY(t), { 'text-anchor': 'end' }))
  for (const t of ticks(x0, x1, Math.floor(width / 75))) svg.append(text(x(t), height - bottom + 18, formatX(t), { 'text-anchor': 'middle' }))
  svg.append(line(left, height - bottom, width - right, height - bottom, 'axis-line'), text(0, 14, yName),
    text((left + width - right) / 2, height - 6, xName, { 'text-anchor': 'middle' }))
  for (const r of references) if (r.x > x0 && r.x < x1) svg.append(...referenceLine(x(r.x), top, height - bottom, r.name, width))
  const taken = points.map(p => [x(p.x) - 8, y(p.y) - 8, 16, 16])
  const free = b => b[0] > left && b[0] + b[2] < width - 2 && b[1] > top - 6 && !taken.some(t => b[0] < t[0] + t[2] && b[0] + b[2] > t[0] && b[1] < t[1] + t[3] && b[1] + b[3] > t[1])
  const names = []
  for (const p of [...points].sort((a, b) => (b.strong ? 1 : 0) - (a.strong ? 1 : 0) || b.x - a.x)) {
    const w = textWidth(p.label, p.strong) + 2, px = x(p.x), py = y(p.y), gap = p.strong ? 15 : 10
    const spot = [[px + gap, py - 8], [px - w - gap, py - 8], [px - w / 2, py - 15 - gap], [px - w / 2, py - 1 + gap]].find(([a, b]) => free([a, b, w, 16]))
    if (!spot) continue
    taken.push([...spot, w, 16])
    names.push(text(spot[0] + 1, spot[1] + 12.5, p.label, { class: p.strong && 'strong' }))
  }
  for (const p of points) {
    const group = s('g', { class: onpick && 'click', onclick: onpick && (() => onpick(p)) })
    if (p.strong) group.append(s('circle', { cx: x(p.x), cy: y(p.y), r: 11, fill: 'none', stroke: 'var(--ink)', 'stroke-width': 1.5 }))
    group.append(p.hollow ? s('circle', { cx: x(p.x), cy: y(p.y), r: 5, fill: 'var(--panel)', stroke: p.colour, 'stroke-width': 2.5 }) : dot(x(p.x), y(p.y), p.colour, 6.5))
    group.append(tip(s('circle', { cx: x(p.x), cy: y(p.y), r: 13, class: 'hit' }), () => p.tip ? p.tip() : [h('b', {}, p.label), h('div', {}, `${xName}: ${formatX(p.x)}`), h('div', {}, `${yName}: ${formatY(p.y)}`)]))
    svg.append(group)
  }
  svg.append(...names)
  return svg
}

// --- Maps: one square per combination --------------------------------------------------------------------------------

/** How strongly a square is filled, from 0 to 1. One colour, from pale to full. */
const shade = t => `color-mix(in oklab, var(--committee) ${Math.round(100 * Math.max(0, Math.min(1, t)))}%, var(--sunken))`

export function similarity(width, { names, matrix, low, high, selected, onpick, format }) {
  const left = Math.min(width * 0.35, widest(names) + 10), cell = (width - left - 2) / names.length
  const row = Math.max(cell, 14), svg = canvas(width, row * names.length + 4, 'How similar the judges are')
  names.forEach((name, i) => {
    svg.append(text(left - 8, row * (i + 0.5) + 4.5, shorten(name, left - 10), { 'text-anchor': 'end', class: `click ${selected === name ? 'strong' : ''}`, onclick: () => onpick(name) }))
    names.forEach((other, j) => {
      const value = matrix[i][j]
      const box = s('rect', { x: left + j * cell, y: i * row, width: cell - 1, height: row - 1, class: 'click', style: { fill: i === j ? 'var(--panel)' : shade((value - low) / (high - low)) }, onclick: () => onpick(name) })
      if (i !== j) tip(box, () => [h('b', {}, format(value)), h('div', {}, `${name} and ${other}`)])
      svg.append(box)
    })
  })
  return svg
}

/** The what-if map: saving factor for every skill (x) and likeness (y), with the line of 2×. */
export function skillMap(width, { map, point, real, format, onpick, height = 420 }) {
  const left = 52, right = 14, top = 28, bottom = 46
  const xs = map.x, ys = map.y, high = 3
  const x = linear(xs[0], xs.at(-1), left, width - right), y = linear(ys[0], ys.at(-1), height - bottom, top)
  const svg = canvas(width, height, 'Saving factor for every skill and likeness of the judges')
  const w = (width - right - left) / (xs.length - 1), hgt = (height - bottom - top) / (ys.length - 1)
  // The possible combinations lie left of the edge.
  const edge = map.edge.map((v, i) => `${x(Math.min(v, xs.at(-1)))} ${y(ys[i])}`)
  const known = `M${left} ${y(0)}L${edge.join('L')}L${left} ${y(1)}Z`
  const inside = s('g', { 'clip-path': 'url(#possible)', 'shape-rendering': 'crispEdges' })
  svg.append(s('clipPath', { id: 'possible' }, s('path', { d: known })))
  const highest = Math.min(high, Math.max(...map.tau.flat().map(v => v ?? high)))
  for (let i = 0; i < ys.length - 1; i++) for (let j = 0; j < xs.length - 1; j++) {
    const corners = [map.tau[i][j], map.tau[i][j + 1], map.tau[i + 1][j], map.tau[i + 1][j + 1]].map(v => v ?? high)
    const value = corners.reduce((p, q) => p + q, 0) / 4
    inside.append(s('rect', { x: x(xs[j]), y: y(ys[i + 1]), width: w + 0.6, height: hgt + 0.6, style: { fill: shade((Math.min(value, highest) - 1) / (highest - 1)) } }))
  }
  svg.append(inside)
  for (const t of [0.5, 0.6, 0.7, 0.8, 0.9]) svg.append(text(x(t), height - bottom + 18, `${Math.round(t * 100)}%`, { 'text-anchor': 'middle' }))
  for (const t of [0, 0.25, 0.5, 0.75, 1]) svg.append(text(left - 8, y(t) + 4.5, t.toFixed(2), { 'text-anchor': 'end' }))
  svg.append(text(0, 14, 'how alike the judges vote (correlation)'), text((left + width - right) / 2, height - 6, 'how often one judge agrees with a person', { 'text-anchor': 'middle' }))
  for (const { level, x: skills } of map.lines) {
    const track = skills.map((v, i) => [v, ys[i]]).filter(([v]) => v <= xs.at(-1))
    if (track.length < 2) continue
    svg.append(s('path', { d: `M${track.map(([p, q]) => `${x(p)} ${y(q)}`).join('L')}`, fill: 'none', stroke: 'var(--ink)', 'stroke-width': level === 2 ? 2.5 : 1, 'stroke-dasharray': level === 2 ? null : '4 4', opacity: level === 2 ? 1 : 0.55 }))
    const [p, q] = track.at(-1)
    svg.append(text(x(p) - 7, y(q) + 16, format(level), { class: 'strong', 'text-anchor': 'end' }))
  }
  const free = width - right - x(Math.min(map.edge[8], xs.at(-1)))
  if (free > 150) svg.append(text(width - right - 6, height - bottom - 34, 'impossible: people', { 'text-anchor': 'end' }), text(width - right - 6, height - bottom - 18, 'agree too rarely', { 'text-anchor': 'end' }))
  const surface = s('rect', { x: left, y: top, width: width - left - right, height: height - top - bottom, class: 'hit click' })
  const where = e => {
    const box = svg.getBoundingClientRect(), scale = width / box.width
    const back = (v, d0, d1, r0, r1) => Math.max(d0, Math.min(d1, d0 + (v - r0) / (r1 - r0) * (d1 - d0)))
    return [back((e.clientX - box.left) * scale, xs[0], xs.at(-1), left, width - right), back((e.clientY - box.top) * scale, 0, 1, height - bottom, top)]
  }
  surface.addEventListener('pointerdown', e => { surface.setPointerCapture(e.pointerId); onpick(...where(e)) })
  surface.addEventListener('pointermove', e => { if (e.buttons) onpick(...where(e)) })
  svg.append(surface)
  for (const r of real) {
    svg.append(tip(dot(x(r.x), y(r.y), COLOUR.pinned, 7), () => [h('b', {}, r.name), h('div', {}, `agree with people ${(100 * r.x).toFixed(1)}%, alike ${r.y.toFixed(2)}`)]))
    svg.append(text(x(r.x) + 14, y(r.y) + 4.5, r.name, { class: 'strong', style: { 'paint-order': 'stroke', stroke: 'var(--panel)', 'stroke-width': '3px' } }))
  }
  svg.append(s('circle', { cx: x(point[0]), cy: y(point[1]), r: 10, fill: 'none', stroke: 'var(--panel)', 'stroke-width': 6, 'pointer-events': 'none' }),
    s('circle', { cx: x(point[0]), cy: y(point[1]), r: 10, fill: 'none', stroke: 'var(--ink)', 'stroke-width': 3, 'pointer-events': 'none' }))
  return svg
}
// --- One whole, divided into parts -----------------------------------------------------------------------------------------

export function whole(width, { parts, mark, format }) {
  const total = parts.reduce((a, p) => a + p.value, 0), height = 78, top = 26
  const svg = canvas(width, height, parts.map(p => `${p.label} ${format(p.value)}`).join(', '))
  let at = 0
  parts.forEach((p, i) => {
    const from = at / total * width, to = (at += p.value) / total * width
    const colour = p.colour || [COLOUR.baseline, COLOUR.committee, COLOUR.pinned, COLOUR.plain][i] || COLOUR.plain
    svg.append(tip(s('rect', { x: from + (i ? 1 : 0), y: top, width: Math.max(1, to - from - 2), height: 30, fill: colour, rx: 3 }), () => [h('b', {}, format(p.value)), ` ${p.label}`]))
    if (to - from > textWidth(format(p.value), true) + 10) svg.append(text((from + to) / 2, top + 20, format(p.value), { 'text-anchor': 'middle', class: 'on' }))
  })
  if (mark) svg.append(...referenceLine(mark[0] / total * width, top - 4, top + 40, mark[1], width))
  return svg
}

/** A small interval for tables: a dot with its whisker and the line at 1. */
export function spark({ value, low, high }, min, max, role = 'committee') {
  const width = 150, height = 22, x = linear(min, max, 8, width - 8)
  const svg = s('svg', { viewBox: `0 0 ${width} ${height}`, width, height, 'aria-hidden': 'true', class: 'spark' })
  svg.append(line(x(1), 2, x(1), height - 2, 'ref'))
  if (low != null) svg.append(whisker(x(Math.max(min, low)), x(Math.min(max, high)), height / 2))
  svg.append(dot(x(Math.max(min, Math.min(max, value))), height / 2, colourOf(role), 5))
  return svg
}
