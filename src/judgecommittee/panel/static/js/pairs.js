// Pairs: read the questions and answers behind the numbers.

import { post } from './api.js'
import { h, icon, put, tip } from './ui.js'
import { describeSetup, info, listen, setup } from './state.js'

const keep = { show: 'wrong', question_type: '', chatbot: '', search: '', open: null }

export function page(main, [number]) {
  let rows = [], found = 0, here = true, round = 0
  if (number) keep.open = Number(number)
  const list = h('div', { class: 'card list' }), reader = h('section', { class: 'card stack' }), count = h('p', { class: 'small muted' })
  const menu = (name, first, options) => h('select', { class: name === 'show' && 'wide', 'aria-label': first || name, onchange: e => { keep[name] = e.target.value; load() } }, first && h('option', { value: '' }, first), options.map(([v, label]) => h('option', { value: v, selected: keep[name] === v }, label)))
  let waiting
  main.append(h('div', { class: 'head' }, h('div', {}, h('h1', {}, 'Pairs'), h('p', {}, 'Read the questions and answers behind the numbers, for example where people and the committee disagree. Use the arrow keys to move through the list.'))),
    h('div', { class: 'filters' }, menu('show', '', Object.entries(info.show)), menu('question_type', 'All question types', info.question_types.map(t => [t.name, `${t.name} (${t.pairs})`])), menu('chatbot', 'All chatbots', info.chatbots.map(t => [t.name, `${t.name} (${t.pairs})`])),
      h('input', { type: 'search', placeholder: 'Search in questions and answers', value: keep.search, oninput: e => { clearTimeout(waiting); waiting = setTimeout(() => { keep.search = e.target.value; load() }, 300) } })),
    h('div', { class: 'reader' }, h('div', { class: 'stack', style: { gap: '8px' } }, count, list), reader))

  async function load(more) {
    const now = ++round
    if (!more) list.classList.add('stale')
    try {
      const page = await post('pairs', { setup: setup(), show: keep.show, question_type: keep.question_type, chatbot: keep.chatbot, search: keep.search, start: more ? rows.length : 0 })
      if (now !== round || !here) return
      rows = more ? [...rows, ...page.rows] : page.rows; found = page.found
    } catch (e) { return put(list, h('p', { class: 'problem' }, e.message)) }
    list.classList.remove('stale')
    if (!more && !(number && keep.open === Number(number))) keep.open = rows[0]?.id ?? null
    number = null
    drawList(); open()
  }
  const winner = r => r.human > 0 ? r.chatbots[0] : r.chatbots[1]
  function drawList() {
    count.textContent = `${found.toLocaleString('en')} of ${info.pairs.toLocaleString('en')} pairs, committee: ${describeSetup(setup()).split(',').slice(0, 2).join(',').toLowerCase()}`
    put(list, ...(rows.length ? rows.map(r => h('button', { class: 'item', 'data-id': r.id, 'aria-current': r.id === keep.open && 'true', onclick: () => { keep.open = r.id; drawList(); open() } },
      h('span', { class: 'q' }, r.question), h('span', { class: 'small muted' }, `${r.type} · person: ${winner(r)}`))) : [h('p', { class: 'empty' }, 'No pair fits these filters.')]),
    rows.length < found ? h('button', { class: 'quiet', style: { width: '100%' }, onclick: () => load(true) }, 'Show more') : '')
  }
  async function open() {
    if (keep.open == null) return put(reader, h('p', { class: 'empty' }, 'Choose a pair on the left.'))
    const id = keep.open, p = await post(`pairs/${id}`, { setup: setup() })
    if (!here || id !== keep.open) return
    history.replaceState(null, '', `#/pairs/${id}`)
    const side = i => i === 0 ? 1 : -1, score = p.score, sure = Math.abs(score)
    const names = Object.entries(p.votes).sort((a, b) => a[0].localeCompare(b[0]))
    const answer = i => h('article', { class: `answer ${p.human === side(i) ? 'won' : ''}` },
      h('header', {}, p.chatbots[i], p.human === side(i) && h('span', { class: 'badge prereg' }, 'chosen by the person'), h('span', { class: 'muted small', style: { 'margin-left': 'auto', 'font-weight': 400 } }, `${p.words[i]} words`)),
      h('div', { class: 'prose' }, p.answers[i] || '(empty answer)'),
      h('div', { class: 'small' }, h('b', {}, `${names.filter(([, v]) => v === side(i)).length} of ${names.length} judges `), 'prefer this answer'),
      h('div', { class: 'chips' }, names.filter(([, v]) => v === side(i)).map(([n]) => h('span', { class: 'badge', style: { 'font-weight': 500 } }, n))))
    const right = score * p.human > 0
    const bar = h('div', { style: { position: 'relative', height: '12px', background: 'var(--sunken)', 'border-radius': '6px', margin: '4px 0' } },
      h('div', { style: { position: 'absolute', top: 0, bottom: 0, 'border-radius': '6px', background: 'var(--committee)', width: `${sure * 50}%`, left: score > 0 ? `${50 - sure * 50}%` : '50%' } }), h('div', { style: { position: 'absolute', left: '50%', top: '-3px', bottom: '-3px', width: '2px', background: 'var(--ink-2)' } }))
    tip(bar, () => [h('b', {}, `Score ${score.toFixed(2)}`), h('div', {}, 'from +1 (sure of the left answer) to −1 (sure of the right answer)')])
    put(reader, h('div', { class: 'actions' }, h('span', { class: 'badge' }, p.type), h('span', { class: 'small muted' }, `pair ${id}`),
      h('span', { class: 'badge', style: { 'margin-left': 'auto' } }, icon(right ? 'yes' : 'no'), right ? 'committee agrees with the person' : 'committee disagrees with the person'), h('span', { class: 'badge' }, `best judge: ${p.best * p.human > 0 ? 'right' : p.best ? 'wrong' : 'no vote'}`)),
    h('div', { class: 'question' }, p.question),
    h('div', {}, h('div', { class: 'small', style: { display: 'flex', 'justify-content': 'space-between' } }, h('span', {}, 'left answer'), h('b', {}, `The committee is ${sure > 0.75 ? 'very sure:' : sure > 0.35 ? 'fairly sure:' : 'undecided, leaning'} ${score > 0 ? 'left' : 'right'}`), h('span', {}, 'right answer')), bar),
    h('div', { class: 'answers' }, answer(0), answer(1)))
    reader.querySelectorAll('.badge svg').forEach(n => { n.style.width = n.style.height = '15px' })
  }
  function keys(e) {
    if (!['ArrowDown', 'ArrowUp'].includes(e.key) || e.target.closest?.('input, select, textarea, .prose')) return
    const at = rows.findIndex(r => r.id === keep.open), next = rows[at + (e.key === 'ArrowDown' ? 1 : -1)]
    if (!next) return
    e.preventDefault()
    keep.open = next.id; drawList(); open()
    list.querySelector(`[data-id="${next.id}"]`)?.scrollIntoView({ block: 'nearest' })
  }
  addEventListener('keydown', keys)
  const stop = listen(what => { if (what === 'setup') load() })
  load()
  return () => { here = false; stop(); removeEventListener('keydown', keys); clearTimeout(waiting) }
}
