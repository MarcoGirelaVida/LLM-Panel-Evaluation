// The Lab: change the setup on the left, see on the right what it does.

import { post } from './api.js'
import { bars, COLOUR, lines, pairsOfDots, parliament } from './charts.js'
import { chartCard } from './card.js'
import { ask, change as changeText, choice, copy, h, icon, plus, put, toast, unit, worth, worthFine, worthName } from './ui.js'
import { change, describeSetup, differences, evaluate, goTo, info, inWords, keyOf, lab, link, listen, pin, redo, remember, reset, setup, step, undo } from './state.js'
import { setupPanel } from './setup.js'
import { story } from './story.js'

const QUICK_DRAWS = 400
const baselineName = () => setup().baseline === 'one judge' ? setup().baseline_judge : inWords('baseline', setup().baseline)
const format = v => worth(v), fine = v => worthFine(v)
const axisWorth = v => unit.votes ? String(Math.round(100 * v)) : v.toFixed(2)
const twice = () => [2, unit.votes ? 'twice the data: 200' : 'twice the data: τ = 2']
let shortcuts = {}
/** Runs the action of a key and says whether there was one. */
export const shortcut = key => { shortcuts[key]?.(); return key in shortcuts }

export function verdictBox(result, waiting) {
  const { gain, verdict, ahead, chatbots } = result
  const count = `Ahead for ${ahead} of ${chatbots.length} chatbots.`
  if (verdict === 'no interval') {
    return h('div', { class: 'verdict' }, icon('unclear'), h('div', { class: waiting ? 'checking' : '' },
      h('b', {}, `${plus(gain.value)} compared with the baseline. `), count, ' ', waiting ? 'Checking how sure this is…' : 'This mode has no interval, so read small differences with care.'))
  }
  const range = `95% interval ${plus(gain.low)} to ${plus(gain.high)}`
  const [name, sign, text] = {
    better: ['Better than the baseline. ', 'yes', `Each human vote is worth ${plus(gain.value).slice(1)} more (${range}). Luck alone hardly explains this.`],
    worse: ['Worse than the baseline. ', 'no', `Difference ${plus(gain.value)} (${range}).`],
    unclear: ['No clear difference. ', 'unclear', `${plus(gain.value)}, but the ${range} includes zero. It could be luck.`],
  }[verdict]
  return h('div', { class: `verdict ${verdict}` }, icon(sign), h('div', {}, h('b', {}, name), text, ' ', count))
}

/** Bars for people only, baseline, committee and the pinned result. */
export function heroBars(width, result, pinned, against = 'Baseline') {
  const range = part => ({ value: part.value, low: part.low, high: part.high })
  const rows = [
    { label: 'People only', value: 1, role: 'plain' }, { label: against, role: 'baseline', ...range(result.baseline) },
    { label: 'Your committee', role: 'committee', strong: true, ...range(result.committee) },
    pinned && { label: 'Pinned', role: 'pinned', ...range(pinned.committee), note: pinned.name },
  ].filter(Boolean)
  return bars(width, { rows, min: 0, max: Math.max(2.05, 1.05 * (result.committee.high || result.committee.value)), format, reference: twice(), axis: false, rowHeight: 31, barHeight: 17, label: 'What 100 human votes are worth' })
}

export function chatbotChart(width, result, pinned, order = 'saving') {
  const others = new Map((pinned?.chatbots || []).map(c => [c.name, c.committee]))
  const rows = result.chatbots.map(c => ({ ...c, pinned: others.get(c.name) }))
  rows.sort(order === 'saving' ? (a, b) => b.committee - a.committee : order === 'wins' ? (a, b) => b.win_rate - a.win_rate : (a, b) => a.name.localeCompare(b.name))
  const all = rows.flatMap(r => [r.committee, r.baseline, r.pinned, ...r.committee_range]).filter(v => v != null)
  return pairsOfDots(width, { rows, format: (v, axis) => axis ? axisWorth(v) : worth(v), min: Math.min(1, ...all), max: Math.max(2.04, ...all), reference: twice(), axis: worthName() })
}
export const chatbotTable = result => ({
  columns: ['chatbot', 'pairs', 'win rate', 'committee τ', 'low', 'high', 'baseline τ', 'low', 'high'],
  rows: result.chatbots.map(c => [c.name, c.pairs, c.win_rate, c.committee, ...c.committee_range, c.baseline, ...c.baseline_range]),
})

export function page(main) {
  let result = null, round = 0, problem = null, order = 'saving', tab = localStorage.getItem('lab-tab') || 'weights'
  const panel = setupPanel(), picture = story(panel.show)
  const notice = h('div', { class: 'notice' }), headline = h('div', { class: 'hero' }), verdict = h('div', {})
  const trail = h('div', { class: 'trail' }), trailCard = h('section', { class: 'card' }, h('header', { class: 'card-head' }, h('div', {}, h('h2', {}, 'What your changes did'), h('p', {}, 'Every change with its effect. Click one to go back to it.'))), trail)
  const problemBox = h('div', { class: 'problem', hidden: true })

  const heroCard = chartCard({ title: 'What 100 human votes are worth', name: 'worth', plain: true,
    draw: w => result && heroBars(w, result, lab.pinned && { ...lab.pinned.result, name: lab.pinned.name }, baselineName()),
    data: () => ({ columns: ['', 'τ', 'low', 'high'], rows: [['committee', ...triple(result.committee)], ['baseline', ...triple(result.baseline)], ['gain', ...triple(result.gain)]] }) })
  const seatsCard = chartCard({ title: 'The committee', note: 'Click a seat to add or remove a judge. A fuller seat has more weight.', name: 'committee',
    legend: () => [['member', COLOUR.committee], ['best single judge', COLOUR.baseline, 'ring']],
    draw: w => result && parliament(w, { seats: seats(), onpick: toggleSeat, tipFor: seatTip, middle: [String(Math.round(result.voters.filter(v => info.judge[v.judge].kind !== 'rule').reduce((a, v) => a + v.seat, 0))), 'of 32 seats'] }),
    data: () => ({ columns: ['judge', 'family', 'size (billion)', 'mean weight', 'share of chatbots with this member', 'share as baseline'], rows: result.voters.map(v => [v.judge, info.judge[v.judge].family, info.judge[v.judge].size || null, v.weight, v.seat, v.baseline]) }) })
  seatsCard.node.append(h('div', { class: 'quick' }, Object.entries(QUICK).map(([name, pick]) => h('button', { onclick: () => change(pick(), `Members: ${name}`) }, name))))
  const chatbotsCard = chartCard({ title: 'Every chatbot', name: 'chatbots', note: 'How much a vote is worth when you grade this chatbot. A pale band is the 95% interval.',
    legend: () => [['committee', COLOUR.committee], ['baseline', COLOUR.baseline], ...(lab.pinned ? [['pinned', COLOUR.pinned, 'ring']] : [])],
    extra: h('select', { 'aria-label': 'Order', style: { width: 'auto' }, onchange: e => { order = e.target.value; chatbotsCard.update() } },
      h('option', { value: 'saving' }, 'by saving'), h('option', { value: 'wins' }, 'by win rate'), h('option', { value: 'name' }, 'by name')),
    draw: w => result && chatbotChart(w, result, lab.pinned?.result, order), data: () => chatbotTable(result) })
  const insideCard = h('section', { class: 'card' })

  main.append(h('div', { class: 'head' },
    h('div', {}, h('h1', {}, 'Lab'), h('p', {}, 'Change anything on the left. The picture shows what you are doing, the number what it brings.')),
    h('div', { class: 'actions' },
      h('button', { class: 'icon', title: 'Undo (Ctrl+Z)', 'aria-label': 'Undo', onclick: undo }, icon('undo')),
      h('button', { class: 'icon', title: 'Redo (Ctrl+Y)', 'aria-label': 'Redo', onclick: redo }, icon('redo')),
      h('button', { title: 'Copy a link to this setup', onclick: () => copy(location.origin + location.pathname + link(setup()), 'Link copied. It opens this setup in the panel.') }, icon('link'), 'Link'),
      h('button', { title: 'Keep this result on screen to compare with (P)', onclick: () => pinNow() }, icon('pin'), 'Pin'),
      h('button', { class: 'main', title: 'Compute the precise interval and save the run (S)', onclick: () => saveNow() }, icon('save'), 'Save run'))),
  notice, picture.node, h('div', { class: 'lab' }, panel.node, h('div', { class: 'stack' }, problemBox, h('div', { class: 'stack results' },
    h('div', { class: 'grid lab-top' }, h('section', { class: 'card' }, headline, heroCard.node, verdict), seatsCard.node),
    trailCard, chatbotsCard.node, insideCard))))

  // --- Actions --------------------------------------------------------------------------------------------------

  function pinNow() {
    if (lab.pinned && keyOf(lab.pinned.setup) === keyOf(setup())) { pin(null); return toast('Pin removed.') }
    if (!result) return
    pin(result, describeSetup(setup()))
    toast('Pinned. It stays on screen in violet while you change things.')
  }
  async function saveNow() {
    const values = setup(), same = !differences(values).length
    const answer = await ask('Save this run', [
      h('label', { class: 'field' }, h('span', {}, 'Name'), h('input', { type: 'text', name: 'name', required: true, value: same ? 'Preregistered analysis' : describeSetup(values).slice(0, 90) })),
      h('label', { class: 'field' }, h('span', {}, 'Why did you try this?'), h('textarea', { name: 'note', placeholder: 'One sentence for the analysis log' })),
      h('p', { class: 'small muted' }, 'Saving computes the interval with 2,000 draws, which takes about 5 seconds. The run becomes a file in results/runs.')], 'Save')
    if (!answer) return
    toast('Computing the precise interval…')
    try {
      const saved = await post('runs', { setup: values, name: answer.name, note: answer.note, draws: values.learn_from === 'same votes' ? 0 : 2000 })
      toast(`Saved: ${saved.name}`)
      if (keyOf(setup()) === keyOf(values)) { result = saved.result; render(false) }
    } catch (e) { toast(e.message) }
  }
  shortcuts = { p: pinNow, s: saveNow }

  function toggleSeat(judge) {
    const values = setup()
    const members = values.members === 'chosen' ? values.chosen
      : result.voters.filter(v => v.seat >= 0.5 && info.judge[v.judge].kind !== 'rule').map(v => v.judge)
    const inside = members.includes(judge)
    change({ members: 'chosen', chosen: (inside ? members.filter(j => j !== judge) : [...members, judge]).sort() }, `${inside ? 'Without' : 'Added'} ${judge}`)
  }

  // --- Computing ---------------------------------------------------------------------------------------------------

  async function refresh() {
    const here = ++round, values = setup(), at = step()
    drawNotice(); panel.draw()
    history.replaceState(null, '', link(values))
    const slow = values.learn_from === 'same votes'
    heroCard.node.classList.toggle('stale', slow)
    if (slow) put(verdict, h('div', { class: 'verdict' }, icon('unclear'), h('div', { class: 'checking' }, 'Repeating the few votes 300 times. This takes about 6 seconds…')))
    try {
      const quick = await evaluate(values, 0)
      if (here !== round) return
      problem = null; result = quick
      keep(at, quick); render(!slow)
      if (lab.history.some(s => !s.tau)) fillTrail()
      if (slow) return
      await new Promise(done => setTimeout(done, 300))
      if (here !== round) return
      const sure = await evaluate(values, QUICK_DRAWS)
      if (here !== round) return
      result = sure
      keep(at, sure); render(false)
    } catch (e) {
      if (here !== round) return
      problem = e.message; render(false)
    }
  }
  /** Steps that were left before their number arrived get it now. */
  async function fillTrail() {
    for (const s of [...lab.history]) {
      if (s.tau || s.setup.learn_from === 'same votes') continue
      try { keep(s, await evaluate(s.setup, 0)) } catch { s.tau = null }
    }
    drawTrail()
  }
  function keep(at, r) {
    at.tau = r.committee.value; at.gain = r.gain.value; at.verdict = r.verdict
    remember()
  }

  // --- Drawing -----------------------------------------------------------------------------------------------------------

  function render(waiting) {
    problemBox.hidden = !problem
    put(problemBox, problem && `This setup can’t be computed: ${problem.replace(/\.$/, '')}. `,
      problem?.includes('enough pairs') && h('button', { style: { 'margin-left': '8px' }, onclick: () => change({ min_pairs: 30 }) }, 'Set it to 30'))
    main.querySelector('.results').classList.toggle('stale', !!problem)
    heroCard.node.classList.remove('stale')
    picture.node.hidden = !result
    if (!result) return
    put(headline, h('b', { class: 'num' }, problem ? '–' : worth(result.committee.value)), h('span', {}, problem ? 'No result for this setup. Below you still see the one before it.' : [
      unit.votes ? 'With your committee, 100 human votes are as good as this many without it. ' : 'is the saving factor τ of your committee. ',
      `The baseline (${baselineName().toLowerCase()}) reaches ${worth(result.baseline.value)}.`,
      result.learned_from && ` The weights come from ${Math.round(result.learned_from).toLocaleString('en')} other human votes.`]))
    put(verdict, problem ? '' : verdictBox(result, waiting))
    if (!problem) picture.draw(setup(), result)
    heroCard.update(); seatsCard.update(); chatbotsCard.update()
    drawTrail(); drawInside()
  }

  function drawNotice() {
    const different = differences(setup()), tried = new Set(lab.history.map(s => keyOf(s.setup))).size
    put(notice, ...(different.length ? [
      h('span', { class: 'badge explore', title: 'Anything that differs from the preregistration must be reported as exploratory.' }, 'Exploratory'),
      h('span', {}, 'Differs from the preregistration in ', different.map((n, i) => [i ? ', ' : '', h('b', {}, info.control[n].label.toLowerCase())]), '.'),
      h('button', { class: 'quiet', onclick: reset, title: 'Shortcut: R' }, 'Back to the preregistration'),
      tried > 5 && h('span', { class: 'muted' }, `You have tried ${tried} setups. The best of many looks better than it is.`),
    ] : [h('span', { class: 'badge prereg' }, icon('yes'), 'Preregistered setup'), h('span', { class: 'muted', title: 'The README fixes the idea. The details, such as at least 400 pairs per chatbot, were fixed in the pilot log before the main analysis.' }, 'The plan that was written down before anybody saw the results.')]).flat())
    notice.querySelectorAll('svg').forEach(n => { n.style.width = n.style.height = '16px' })
  }

  function drawTrail() {
    trailCard.hidden = lab.history.length < 2
    put(trail, ...lab.history.map((s, i) => {
      const before = lab.history[i - 1], difference = before?.tau && s.tau ? s.tau - before.tau : null
      return h('button', { 'aria-current': i === lab.at && 'step', onclick: () => goTo(i), title: describeSetup(s.setup) },
        h('span', {}, s.label), h('span', {}, h('b', { class: 'num' }, worthFine(s.tau)), ' ',
          difference != null && h('span', { class: `delta num ${difference > 0.0005 ? 'up' : difference < -0.0005 ? 'down' : 'muted'}` }, changeText(difference))))
    }))
    const now = trail.children[lab.at]
    if (now) trail.scrollLeft = now.offsetLeft - trail.clientWidth / 2 + now.clientWidth / 2
  }

  const insideTabs = { weights: 'Weights', growth: 'Adding judges', less: 'One judge less or more' }
  const cache = new Map()
  async function fetchOnce(path, values, key) {
    const name = `${path}${key}`
    if (!cache.has(name)) cache.set(name, await post(path, { setup: values }))
    return cache.get(name)
  }
  async function drawInside() {
    const here = round, values = setup(), body = h('div', {})
    put(insideCard, h('div', { class: 'tabs', role: 'tablist' }, Object.entries(insideTabs).map(([key, name]) => h('button', {
      role: 'tab', 'aria-selected': String(key === tab), onclick: () => { tab = key; localStorage.setItem('lab-tab', key); drawInside() },
    }, name))), body)
    if (problem) return
    if (tab === 'weights') return put(body, h('div', { class: 'stack' }, weightsCard(result).node, result.extras.length > 0 && extrasCard(result).node))
    if (values.learn_from === 'same votes') return body.append(h('p', { class: 'muted' }, 'This view needs hundreds of runs, which is too slow while the weights are learned from the same few votes. Switch “Learn from” back to use it.'))
    body.append(h('p', { class: 'muted checking' }, 'Computing…'))
    try {
      if (tab === 'growth') {
        const curves = await fetchOnce('growth', values, keyOf({ ...values, members: 'best', k: 32 }))
        if (here !== round || tab !== 'growth') return
        put(body, growthCard(curves, values, result).node)
      } else {
        const { rows } = await fetchOnce('without-one', values, keyOf(values))
        if (here !== round || tab !== 'less') return
        put(body, lessCard(rows).node)
      }
    } catch (e) { put(body, h('p', { class: 'problem' }, e.message)) }
  }

  const seats = () => result.voters.filter(v => info.judge[v.judge].kind !== 'rule').map(v => ({ ...v, family: info.judge[v.judge].family }))
    .sort((a, b) => a.family.localeCompare(b.family) || info.judge[a.judge].size - info.judge[b.judge].size)
  function seatTip(a) {
    const j = info.judge[a.judge], total = result.voters.reduce((sum, v) => sum + Math.abs(v.weight), 0) || 1
    return [h('b', {}, a.judge), h('div', {}, `${j.family}, ${j.size ? `${j.size} billion parameters` : 'size not public'}, ${{ base: 'base model', chat: 'chat model', closed: 'closed model' }[j.kind]}`),
      a.seat > 0.01 ? h('div', {}, `${(100 * Math.abs(a.weight) / total).toFixed(1)}% of all weight${a.weight < 0 ? ', but against its vote' : ''}${a.seat < 0.99 ? `, member for ${Math.round(100 * a.seat)}% of the chatbots` : ''}`) : h('div', {}, 'not a member'),
      a.baseline > 0.01 && h('div', {}, a.baseline > 0.99 ? 'this is the baseline judge' : `the baseline judge for ${Math.round(100 * a.baseline)}% of the chatbots`)].filter(Boolean)
  }

  const stop = listen(what => {
    if (what === 'setup') refresh()
    if (what === 'pin') render(false)
  })
  drawNotice(); panel.draw(); refresh()
  return () => { stop(); round++; shortcuts = {} }
}

const triple = part => [part.value, part.low, part.high]
const only = test => () => ({ members: 'chosen', chosen: info.llms.filter(test).map(j => j.name).sort() })
const QUICK = {
  'All 32': () => ({ members: 'best', k: 32 }), 'Best 5': () => ({ members: 'best', k: 5 }), 'Best 2': () => ({ members: 'best', k: 2 }),
  'No GPT': only(j => j.family !== 'GPT'), 'Up to 7B': only(j => j.size > 0 && j.size <= 7), 'Over 30B': only(j => j.size > 30),
  'Chat models': only(j => j.kind === 'chat'), 'Base models': only(j => j.kind === 'base'),
}

export function weightsCard(result) {
  const inside = result.voters.filter(v => v.seat > 0.01), equal = inside.every(v => v.seat > 0.99 && Math.abs(v.weight - inside[0].weight) < 1e-9)
  if (equal) {
    return { node: h('p', { class: 'muted' }, inside.length ? `All ${inside.length} members have the same weight. With the voting rules “Ridge” and “Log-odds” they get different ones.` : 'The committee is empty. Click some seats, or use one of the buttons under them.') }
  }
  const rows = result.voters.filter(v => v.seat > 0.01).sort((a, b) => b.weight - a.weight)
    .map(v => ({ label: v.judge, value: v.weight, role: 'committee', note: v.seat < 0.99 ? `member for ${Math.round(100 * v.seat)}% of the chatbots` : '' }))
  return chartCard({ title: 'Who decides?', name: 'weights', plain: true, note: 'Mean weight of each member over the chatbots. Negative weights count against the judge’s own vote: they correct for what similar judges have in common.',
    draw: w => bars(w, { rows, format: (v, axis) => v.toFixed(axis ? 2 : 3), rowHeight: 22, barHeight: 11, min: Math.min(0, ...rows.map(r => r.value)) * 1.35, label: 'Weights of the members' }),
    data: () => ({ columns: ['judge', 'mean weight'], rows: rows.map(r => [r.label, r.value]) }) })
}
/** The weights of the extra information, the largest ones first. */
function extrasCard(result) {
  const rows = [...result.extras].sort((a, b) => Math.abs(b.weight) - Math.abs(a.weight)).slice(0, 16).map(e => ({ label: e.name, value: e.weight, role: 'pinned' }))
  const low = Math.min(0, ...rows.map(r => r.value)), high = Math.max(0, ...rows.map(r => r.value))
  return chartCard({ title: 'What does the extra information add?', name: 'extra-weights', plain: true, note: `The ${rows.length} largest weights of ${result.extras.length}. Right: an answer with more of this gets a higher score, if the judges’ votes are the same.`,
    draw: w => bars(w, { rows, format: (v, axis) => v.toFixed(axis ? 2 : 3), rowHeight: 22, barHeight: 11, min: low * 1.35, max: high * 1.1, label: 'Weights of the extra information' }),
    data: () => ({ columns: ['information', 'mean weight'], rows: result.extras.map(e => [e.name, e.weight]) }) })
}
function growthCard(curves, values, result) {
  let far = false
  const now = Math.round(result.voters.filter(v => info.judge[v.judge].kind !== 'rule').reduce((a, v) => a + v.seat, 0))
  const card = chartCard({ title: 'Is a bigger committee better?', name: 'adding-judges', plain: true,
    note: `Judges join one after the other, with the voting rule “${inWords('voting', values.voting)}”. The triangle marks your committee’s size.`,
    legend: [['best judges first', COLOUR.committee, 'line'], ['random order, average of 8', COLOUR.baseline, 'line']],
    extra: h('label', { class: 'switch small' }, h('input', { type: 'checkbox', onchange: e => { far = e.target.checked; card.update() } }), 'Show twice the data'),
    draw: w => lines(w, { series: [{ name: 'Best first', role: 'committee', points: curves.best }, { name: 'Random order', role: 'baseline', points: curves.random }], x: 'number of judges', y: worthName(), formatY: (v, axis) => axis ? axisFine(v) : fine(v), reference: twice(), showReference: far, marker: now, ondot: k => change({ members: 'best', k }) }),
    data: () => ({ columns: ['judges', 'best first τ', 'random order τ'], rows: curves.best.map(p => [p.x, p.y, curves.random.find(q => q.x === p.x)?.y ?? null]) }) })
  return card
}
const axisFine = v => unit.votes ? String(Number((100 * v).toFixed(1))) : v.toFixed(2)
function lessCard(rows) {
  const scaled = [...rows].sort((a, b) => (a.member === b.member ? a.change - b.change : a.member ? -1 : 1))
  return chartCard({ title: 'What if one judge leaves, or joins?', name: 'one-judge-less', plain: true,
    note: 'Change of the saving when this member leaves (green) or this outsider joins (violet). A bar to the left means that the committee gets worse.',
    legend: [['a member leaves', COLOUR.committee], ...(rows.some(r => !r.member) ? [['an outsider joins', COLOUR.pinned]] : [])],
    draw: w => bars(w, { rows: scaled.map(r => ({ label: r.judge, value: r.change, role: r.member ? 'committee' : 'pinned', note: `the committee is then worth ${worthFine(r.tau)}` })), format: v => changeText(v), rowHeight: 22, barHeight: 11, min: Math.min(-0.004, ...rows.map(r => r.change)) * 1.3, max: Math.max(0.004, ...rows.map(r => r.change)) * 1.2, label: 'Change when one judge leaves or joins' }),
    data: () => ({ columns: ['judge', 'member', 'change of τ', 'τ afterwards'], rows: scaled.map(r => [r.judge, r.member ? 'yes' : 'no', r.change, r.tau]) }) })
}
