// Judges: how good each one is, and how much it repeats what the others say.

import { post } from './api.js'
import { bars, cloud, COLOUR, similarity } from './charts.js'
import { chartCard } from './card.js'
import { choice, h, percent, put, worth, worthFine, worthName } from './ui.js'
import { change, info, setup, listen } from './state.js'

let chosen = 'gpt-4-1106-preview', map = 'votes', sort = 'tau', down = true

export function page(main) {
  let data = null, here = true
  const body = h('div', { class: 'stack' }, h('p', { class: 'muted checking' }, 'Computing every judge on its own…'))
  main.append(h('div', { class: 'head' }, h('div', {}, h('h1', {}, 'Judges'), h('p', {}, 'A useful member is good and different. Judges at the top left bring the most new information. Uses the data settings of the Lab.'))), body)

  const members = () => { const s = setup(); return s.members === 'chosen' ? s.chosen : null }
  function toggle(judge) {
    const now = members() || []
    change({ members: 'chosen', chosen: (now.includes(judge) ? now.filter(j => j !== judge) : [...now, judge]).sort() }, `${now.includes(judge) ? 'Without' : 'Added'} ${judge}`)
    draw()
  }

  const skill = chartCard({ title: 'Skill and likeness', note: 'Up: worth more on its own. Right: votes more like the other judges. Click a judge for its details.', name: 'judges',
    legend: [['chat model', COLOUR.committee], ['base model', COLOUR.committee, 'ring'], ['GPT', COLOUR.baseline], ['answer length', COLOUR.plain]],
    draw: w => data && cloud(w, { height: 500, x: 'average correlation with the other judges’ votes', y: worthName(), formatX: v => v.toFixed(2), formatY: v => worth(v), onpick: p => { chosen = p.label; draw() },
      points: data.judges.map(j => ({ label: j.name, x: j.alike, y: j.tau, strong: j.name === chosen, hollow: j.kind === 'base', colour: j.kind === 'closed' ? COLOUR.baseline : j.kind === 'rule' ? COLOUR.plain : COLOUR.committee,
        tip: () => [h('b', {}, j.name), h('div', {}, `alone: 100 votes are worth ${worth(j.tau)}`), h('div', {}, `agrees with people on ${percent(j.agreement, 1)}`), h('div', {}, `likeness ${j.alike.toFixed(2)}`)] })) }),
    data: () => ({ columns: ['judge', 'family', 'kind', 'agreement', 'τ alone', 'likeness'], rows: data.judges.map(j => [j.name, j.family, j.kind, j.agreement, j.tau, j.alike]) }) })
  const details = h('section', { class: 'card stack' }), tableCard = h('section', { class: 'card scroll' })
  const similar = chartCard({ title: 'Who votes like whom?', name: 'similarity', legend: () => [['stronger colour means more alike', COLOUR.committee]],
    extra: h('div', {}), draw: w => {
      if (!data) return
      const order = data.order, names = order.map(i => data.judges[i].name), matrix = order.map(i => order.map(j => data[map][i][j]))
      const off = matrix.flatMap((r, i) => r.filter((_, j) => i !== j))
      return similarity(w, { names, matrix, low: Math.min(...off), high: Math.max(...off), selected: chosen, onpick: n => { chosen = n; draw(); details.scrollIntoView({ block: 'center', behavior: 'smooth' }) }, format: v => v.toFixed(2) })
    }, data: () => ({ columns: ['judge', ...data.judges.map(j => j.name)], rows: data.judges.map((j, i) => [j.name, ...data[map][i]]) }) })
  const mapChoice = similar.node.querySelector('.card-head').children[1]

  function draw() {
    if (!data) return
    const j = data.judges.find(x => x.name === chosen) || data.judges[0], now = members()
    skill.update()
    const types = Object.entries(j.by_type).map(([label, value]) => ({ label, value, role: 'committee' })).sort((a, b) => b.value - a.value)
    put(details, h('div', { class: 'card-head', style: { margin: 0 } }, h('div', {}, h('h2', {}, j.name), h('p', {}, j.kind === 'rule' ? 'Not an LLM. It always votes for the longer answer.' : `${j.family}, ${j.size ? `${j.size} billion parameters` : 'size not public'}, ${{ base: 'base model', chat: 'chat model', closed: 'closed model' }[j.kind]}`)),
      j.kind !== 'rule' && h('button', { onclick: () => toggle(j.name) }, now?.includes(j.name) ? 'Remove from my committee' : 'Add to my committee')),
    h('dl', { style: { display: 'grid', 'grid-template-columns': 'auto 1fr', gap: '4px 14px', margin: 0 } }, [
      ['Alone', `100 human votes are worth ${worthFine(j.tau)}`], ['Agrees with people', `${percent(j.agreement, 1)} of all pairs`],
      ['Votes for the longer answer', `${percent(j.longer)} (people: ${percent(data.longer_people)})`], ['Most alike', j.nearest.map(n => `${n.name} (${n.alike.toFixed(2)})`).join(', ')],
    ].map(([a, b]) => [h('dt', { class: 'muted' }, a), h('dd', { style: { margin: 0 } }, b)])),
    chartCard({ title: 'Agreement with people by question type', plain: true, name: `types-${j.name}`, draw: w => bars(w, { rows: types, min: 0.5, max: 0.9, dots: true, rowHeight: 24, format: v => percent(v), axis: '', reference: [0.5, 'coin flip'] }), data: () => ({ columns: ['question type', 'agreement'], rows: types.map(t => [t.label, t.value]) }) }).node,
    now && h('p', { class: 'small' }, `My committee: ${now.length ? now.join(', ') : 'nobody yet'}. `, h('a', { href: '#/lab' }, 'See it in the Lab')))
    const columns = [['name', 'Judge'], ['family', 'Family'], ['size', 'Billion parameters'], ['agreement', 'Agrees with people'], ['tau', 'Alone, 100 votes are worth'], ['alike', 'Likeness'], ['longer', 'Votes for longer']]
    const rows = [...data.judges].sort((a, b) => (typeof a[sort] === 'string' ? a[sort].localeCompare(b[sort]) : a[sort] - b[sort]) * (down ? -1 : 1))
    put(tableCard, h('h2', { style: { 'margin-bottom': '8px' } }, 'All judges'), h('table', {}, h('thead', {}, h('tr', {}, columns.map(([key, name], i) => h('th', { class: i > 1 && 'num', 'aria-sort': sort === key ? (down ? 'descending' : 'ascending') : null }, h('button', { onclick: () => { down = sort === key ? !down : key !== 'name'; sort = key; draw() } }, name, sort === key ? (down ? ' ↓' : ' ↑') : ''))))),
      h('tbody', {}, rows.map(r => h('tr', { class: 'pick', 'aria-selected': String(r.name === chosen), onclick: () => { chosen = r.name; draw() } }, h('td', {}, h('b', {}, r.name)), h('td', {}, r.family), h('td', { class: 'num' }, r.size || '–'), h('td', { class: 'num' }, percent(r.agreement, 1)), h('td', { class: 'num' }, worthFine(r.tau)), h('td', { class: 'num' }, r.alike.toFixed(2)), h('td', { class: 'num' }, percent(r.longer)))))))
    put(mapChoice, choice({ votes: 'same votes', mistakes: 'same mistakes' }, map, v => { map = v; draw() }))
    similar.title('Who votes like whom?', map === 'votes' ? 'Correlation of the votes on the pairs of one chatbot, averaged over the chatbots. Similar judges are neighbours.' : 'Correlation of being wrong on the same pairs. If this is high, judges can’t correct each other.')
    similar.update()
  }
  async function load() {
    try { data = await post('judges', { setup: setup() }) } catch (e) { return put(body, h('p', { class: 'problem' }, e.message)) }
    if (!here) return
    if (!body.contains(skill.node)) put(body, h('div', { class: 'grid', style: { 'grid-template-columns': 'repeat(auto-fit, minmax(420px, 1fr))' } }, skill.node, details), tableCard, similar.node)
    draw()
  }
  const stop = listen(what => { if (what === 'setup') draw() })
  load()
  return () => { here = false; stop() }
}
