import { modes, batchId, batches, productRow, productViews, orderProducts } from './jp-products.js'
import { ocean } from './charts.js'
import { mountProfit } from './jp-profit.js'
import { openImport, exportCsv } from './jp-data.js'
import { japanMoney, editExchange, rateText, rateForVisit } from './jp-money.js'

const $ = (s) => document.querySelector(s)
const main = $('main'),
  modal = $('#modal')
const pages = {
  home: ['选品总览', 'layout-dashboard'],
  sorftime: ['蓝海雷达', 'radar'],
  directions: ['方向库', 'compass'],
  products: ['新品筛选', 'package'],
  review: ['合规复核', 'shield-alert'],
  favorites: ['我的收藏', 'star'],
  settings: ['数据与规则', 'settings-2'],
}
const qualified = '符合条件'
const suggested = '重点看款'
const productStages = (row, status) => {
  if (status === qualified) return row.qualified
  if (status === suggested) return row.qualified && !!row.pickReason
  return !status || row.state === status
}
const esc = (v) =>
  String(v ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )
const icon = (id, n = 17) =>
  `<svg width="${n}" height="${n}" aria-hidden="true"><use href="/icons.svg#${id}"/></svg>`
const btn = (action, title, id = '', cls = 'btn', arg = '') =>
  `<button type="button" class="${cls}" data-do="${action}" data-arg="${esc(arg)}">${id ? icon(id) : ''}${esc(title)}</button>`
const num = (v) => (v == null ? '—' : v.toLocaleString('zh-CN', { maximumFractionDigits: 2 }))
const pct = (v) => (v == null ? '—' : num(v) + '%')
const money = japanMoney(() => data?.exchange)
const clean = (v) =>
  String(v ?? '')
    .normalize('NFKC')
    .toLowerCase()
    .trim()
    .replace(/\s+/g, ' ')
const good = ['可小批试投', '常规机会', '长尾机会', '符合条件', '重点看款']
const badge = (s) =>
  `<span class="badge ${good.includes(s) ? 'green' : ['待复核', '继续观察', '待测算'].includes(s) ? 'amber' : ['已排除', '未达门槛', '利润不足'].includes(s) ? 'red' : s === '待补数据' ? 'blue' : 'gray'}">${esc(s)}</span>`
const jump = (dest, label, id = '', cls = 'textbtn') =>
  `<a class="${cls}" href="#${dest}">${id ? icon(id) : ''}${esc(label)}</a>`
const external = (url, name) =>
  `<a class="link" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(name)} ${icon('external-link', 14)}</a>`
const options = (list, selected) =>
  list.map((x) => `<option ${x === selected ? 'selected' : ''} value="${esc(x)}">${esc(x)}</option>`).join('')
const intro = (title, sub, actions = '') =>
  `<div class="pagehead"><div><h1>${esc(title)}</h1><p class="jp-subtitle"><span>${esc(sub)}</span>${['home', 'sorftime', 'settings', 'favorites'].includes(page) ? money.button() : ''}</p></div><div class="actions">${actions}</div></div>`
const empty = (msg, extra = '') => `<div class="j-empty">${icon('inbox', 31)}<p>${esc(msg)}</p>${extra}</div>`
const importBtn = () => btn('import', '导入数据', 'upload', 'btn primary')
const queryBtn = (word) => btn('lookup', '去查询', 'scan-search', 'textbtn', word)
const channelName = (r) =>
  ({ firstPage: '首页竞争', results: '搜索结果', unavailable: '暂无数据' })[r.channel] || '搜索结果'
const directionWord = (r) => clean(r.directionKeyword) || r.word
const productDirection = (p) => directionWord(latest.get(p.word) || p)
const productLink = (d) => 'products?direction=' + encodeURIComponent(d.word)
const qualifiedLink = (d) => productLink(d) + '&state=' + encodeURIComponent(qualified)
const directionTotals = (d) => {
  if (!d.productCount) return '0 / 0'
  const eligible = d.qualifiedCount ? jump(qualifiedLink(d), num(d.qualifiedCount)) : '0'
  return `<span title="当前符合条件 / 累计入库">${eligible} / ${jump(productLink(d), num(d.productCount))}</span>`
}
const lookupTerm = (d) => d.mark?.keyword || d.keyword
const replacement = (d) => (d.mark && d.word !== d.mark.word ? d.mark.keyword : '')
let data,
  page,
  catalog,
  catalogByWord,
  latest,
  filtered = [],
  offset = 0,
  noticeTimer,
  keyword = '',
  hits = [],
  hitWord = '',
  busy = false
const pageSize = 20
const defaultSort = () => ({ field: 'familySales', asc: false })
let homeTab = 'products',
  batch = '',
  mode = 'overview',
  sort = defaultSort(),
  query = '',
  filter = '',
  stockOnly = false,
  directionFilter = '',
  categoryFilter = '',
  showHistory = false
const key = (r) => (r.asin ? 'p:' + r.asin : 'k:' + directionWord(r))
const saved = (r) => data.favorites.includes(key(r))
const star = (r) =>
  `<button type="button" class="icon star ${saved(r) ? 'saved' : ''}" aria-label="${saved(r) ? '取消收藏' : '收藏'}" aria-pressed="${saved(r)}" data-do="star" data-arg="${esc(key(r))}">${icon('star')}</button>`
const product = (asin) => data.products.find((p) => p.asin === asin)

const productsUI = productViews({ esc, icon, num, money, pct, badge, star })
// 普通长表随窗口滚动并固定表头。额外字段导致表格过宽时优先保留横向滚动。
const productTableSize = new ResizeObserver((entries) => {
  for (const { target } of entries) {
    const frame = target.closest('.jp-table-scroll')
    if (frame?.isConnected)
      frame.classList.toggle('jp-fits', frame.querySelector('table').offsetWidth <= frame.clientWidth)
  }
})
const batchProducts = () => data.products.filter((p) => !batch || batchId(p) === batch)
const scopedProducts = () =>
  batchProducts().filter((p) =>
    categoryFilter
      ? p.category === categoryFilter
      : !directionFilter || productDirection(p) === directionFilter,
  )
const sortKey = () => (sort.field === 'familySales' && !sort.asc ? '' : (sort.asc ? '+' : '-') + sort.field)
function notify(message) {
  const el = modal.open ? $('#message') : $('#toast')
  if (!el) return
  clearTimeout(noticeTimer)
  el.textContent = message
  el.classList.add('on')
  noticeTimer = setTimeout(() => el.classList.remove('on'), 3600)
}
async function api(action, body) {
  const res = await fetch(
    '/api/jp/' + action,
    body === undefined
      ? {}
      : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) },
  )
  const result = await res.json()
  if (!res.ok) throw Error(result.error || '工作台请求失败')
  return result
}
async function loadWorkspace() {
  const workspace = await api('workspace')
  const today = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Shanghai' }).format(new Date())
  let cache
  try {
    cache = window.sessionStorage
  } catch {
    /* 离线或隐私窗口 */
  }
  workspace.exchange = await rateForVisit(workspace.exchange, api, today, cache)
  return workspace
}
function changeDisplayRate(state) {
  data.exchange = state
  // 更换参考汇率时保留正在编辑的筛选条件和查询文本。
  if (page === 'settings') {
    $('.jp-exchange').outerHTML = money.button()
    return
  }
  const draft = $('#quick input, #asin')
  const value = draft?.value,
    expanded = draft?.closest('details')?.open
  render()
  const current = $('#quick input, #asin')
  if (draft && current) {
    current.value = value
    if (expanded) current.closest('details').open = true
  }
}
function accept(workspace) {
  data = workspace
  latest = new Map(data.rows.filter((r) => r.latest).map((r) => [r.word, r]))
  const pool = new Map(data.directions.map((d) => [d.word, d]))
  // 同用途替代词只影响方向归档。趋势、成交证据仍按实际查询词查找。
  const marks = new Map()
  for (const r of latest.values()) {
    const word = directionWord(r)
    if (!pool.has(word))
      pool.set(word, { word, keyword: r.directionKeyword || r.keyword, name: r.name, category: r.category })
    if (!marks.has(word)) marks.set(word, r)
  }
  const families = new Map()
  const qualifiedCounts = new Map()
  for (const p of data.products) {
    if (!p.word) continue
    const word = productDirection(p)
    if (!pool.has(word)) pool.set(word, { word, keyword: p.keyword })
    if (!families.has(word)) families.set(word, new Set())
    families.get(word).add(p.parent || p.asin)
    if (p.qualified) qualifiedCounts.set(word, (qualifiedCounts.get(word) || 0) + 1)
  }
  catalog = [...pool.values()].map((d) => ({
    ...d,
    mark: marks.get(d.word),
    productCount: families.get(d.word)?.size || 0,
    qualifiedCount: qualifiedCounts.get(d.word) || 0,
    state: marks.get(d.word)?.state || (families.has(d.word) ? '已核验商品' : '待调研'),
  }))
  catalogByWord = new Map(catalog.map((d) => [d.word, d]))
  data.products = data.products.map((p) =>
    productRow(p, latest.get(p.word), catalogByWord.get(productDirection(p)), data.months[0]),
  )
  $('#connection').textContent = '日本站工作库已连接'
  $('#light').className = 'online'
  render()
}
function open(title, content, wide = false) {
  modal.className = 'j-dialog' + (wide ? ' j-wide' : '')
  modal.innerHTML = `<div class="modalhead"><h2>${esc(title)}</h2>${btn('close', '', 'x', 'icon')}</div><div class="modalbody">${content}<div id="message" role="status"></div></div>`
  modal.querySelector('[data-do="close"]').setAttribute('aria-label', '关闭')
  if (!modal.open) modal.showModal()
  modal.scrollTop = 0
}
function go(hash) {
  if (modal.open) modal.close()
  if (location.hash === '#' + hash) route()
  else location.hash = hash
}
function route() {
  const [name, params] = location.hash.slice(1).split('?')
  const search = new URLSearchParams(params)
  page = Object.hasOwn(pages, name) ? name : 'home'
  homeTab = ['directions', 'sorftime'].includes(search.get('tab')) ? search.get('tab') : 'products'
  batch = ['home', 'products'].includes(page) ? search.get('batch') || '' : ''
  mode = page === 'products' && Object.hasOwn(modes, search.get('view')) ? search.get('view') : 'overview'
  const sorting = search.get('sort') || ''
  const fields = ['familySales', ...productsUI.columns(mode, data?.products || []).map((c) => c.key)]
  sort =
    /^[+-]/.test(sorting) && fields.includes(sorting.slice(1))
      ? { field: sorting.slice(1), asc: sorting[0] === '+' }
      : defaultSort()
  query = search.get('q') || ''
  filter = search.get('state') ?? (page === 'products' && !search.has('direction') ? qualified : '')
  stockOnly = page === 'directions' && search.get('stock') === '1'
  directionFilter = page === 'products' ? clean(search.get('direction')) : ''
  categoryFilter = page === 'products' && !directionFilter ? search.get('category') || '' : ''
  showHistory = false
  offset = 0
  document.body.classList.remove('menushown')
  if (modal.open) modal.close()
  $('dialog.jp-lightbox[open]')?.close()
  if (data) render()
  window.scrollTo(0, 0)
}
function render() {
  productTableSize.disconnect()
  $('#current').textContent = pages[page][0]
  $('nav').innerHTML = Object.entries(pages)
    .map(
      ([id, [title, i]], index) =>
        `${index === 0 ? '<small>日本站选品</small>' : index === 5 ? '<small>工作区</small>' : ''}<a href="#${id}" title="${title}" class="${page === id ? 'active' : ''}">${icon(i, 19)}<span>${title}</span>${id === 'sorftime' ? '<em>JP</em>' : ''}</a>`,
    )
    .join('')
  if (page === 'home') home()
  else if (page === 'settings') settings()
  else if (page === 'favorites') favorites()
  else library()
}
function metric(label, count, sub, color, i, dest) {
  return `<a class="card metric" href="#${dest}" style="--color:${color}"><span class="metric-label"><i>${icon(i, 19)}</i>${label}</span><strong>${num(count)}</strong><small>${esc(sub)}</small>${icon('chevron-right', 15)}</a>`
}
function home() {
  const marks = [...latest.values()],
    todo = catalog.filter((d) => d.state === '待调研'),
    unavailable = catalog.filter((d) => d.mark?.channel === 'unavailable').length
  const p = data.products,
    ready = p.filter((r) => r.state === '可小批试投'),
    review = p.filter((r) => r.state === '待复核')
  const opportunities = marks.filter((r) => good.includes(r.state))
  const selected = p.filter((row) => row.qualified)
  const picks = selected.filter((row) => row.pickReason)
  const r = data.rules
  const sample = todo.slice(0, 6)
  const withData = p.length || marks.length
  if (!p.length && homeTab === 'products' && !batch && !location.hash.includes('tab=products'))
    homeTab = marks.length ? 'sorftime' : 'directions'
  const tableView = homeTab === 'products'
  const url = new URLSearchParams()
  if (tableView && batch) url.set('batch', batch)
  if (tableView && sortKey()) url.set('sort', sortKey())
  const target = homeTab + (url.size ? '?' + url : '')
  url.set('view', 'photos')
  const entry = tableView ? '查看全部' : homeTab === 'directions' ? '全部方向' : '全部线索'
  filtered = tableView
    ? orderProducts(
        scopedProducts().filter((p) => p.qualified),
        sort,
      )
    : []
  const tabs = [
    ['products', '入选新品'],
    ['directions', '近期方向'],
    ['sorftime', '蓝海线索'],
  ]
  main.innerHTML =
    intro(
      '日本站选品总览',
      `东京 ${data.asOf} · 销量基准月 ${data.months[0]}`,
      btn('refresh', '刷新数据', 'refresh-cw') + importBtn(),
    ) +
    `<div class="metrics">
      ${metric('调研方向', catalog.length, `${todo.length} 个待调研` + (unavailable ? ` · ${unavailable} 个暂无数据` : ''), '#316df1', 'compass', 'directions')}
      ${metric('符合条件', selected.length, `近 ${r.months} 个月 · 月销 > ${r.minSales}`, '#009f90', 'radar', 'products')}
      ${metric('重点看款', picks.length, '查看图片和推荐理由', '#8054db', 'package', 'products?view=photos&state=重点看款')}
      ${metric('可小批试投', ready.length, `${review.length} 款待人工复核`, '#de8616', 'target', 'products?state=可小批试投')}
    </div>
    <section class="card overview-table jp-overview">
      <div class="sectiontop tabs">
        <div>${tabs
          .map(
            ([id, title]) =>
              `<button type="button" data-do="tab" data-arg="${id}" class="${homeTab === id ? 'chosen' : ''}" aria-pressed="${homeTab === id}">${title}</button>`,
          )
          .join('')}</div>
        ${tableView ? productsUI.picker(p, batch) : ''}
        ${tableView && p.length ? jump('products?' + url, '看图选款', 'layout-dashboard', 'textbtn jp-home-gallery') : ''}
        ${jump(target, entry, 'arrow-right')}
      </div>
      ${
        withData || homeTab !== 'directions'
          ? tableView
            ? filtered.length
              ? productsUI.table(filtered.slice(0, 6), 'overview', sort, true)
              : empty('当前范围暂无入选新品。', jump(target, '查看商品库'))
            : overviewTerms(homeTab === 'directions', marks, opportunities)
          : `
      <p>从具体用途出发，先查日文原词。以下为选题建议，尚无市场数据。</p>
      <div class="j-seeds">${sample
        .map(
          (d) => `<div>
        <button data-do="direction" data-arg="${esc(d.word)}"><b lang="ja">${esc(d.keyword)}</b><small>${esc(d.name)}</small></button>
        <span>${esc(d.category)}</span>${queryBtn(d.keyword)}</div>`,
        )
        .join('')}</div>`
      }
    </section>
    <div class="j-grid j-home-tools">
      <section class="card j-panel j-quick">
      <div class="sectiontop"><h2>${icon('radar', 20)}Sorftime 日本站</h2><span class="j-tag">JP</span></div>
      <p>输入日文核心词，进入雷达查需求和竞品。</p>
      <form id="quick" class="j-row"><input class="j-input" aria-label="日文核心词" placeholder="例　引き出し 仕切り" maxlength="200" required><button class="btn primary">进入雷达 ${icon('arrow-right')}</button></form>
      </section>
      <section class="card j-panel j-method">
      <div class="sectiontop"><h2>${icon('sliders-horizontal', 19)}当前筛选条件</h2>${jump('settings', '调整条件')}</div>
      ${step('01', '父体上架时间', `近 ${r.months} 个月，${data.since} 起（含当天）。`)}
      ${step('02', '父体月销量', `${data.months[0]} 销量 > ${r.minSales} 件。售价不限，同父体只计一款。`)}
      <p>关键词、评分、变体、尺寸和利润仅供参考。复核与试投进度另列。</p>
      </section>
    </div>`
  bindBatch()
}
function overviewTerms(dirs, marks, opportunities) {
  const rows = dirs
    ? [...catalog].sort((a, b) => (b.mark?.date || '').localeCompare(a.mark?.date || '')).slice(0, 6)
    : [...opportunities, ...marks.filter((m) => !good.includes(m.state))].slice(0, 6)
  if (!rows.length) return empty('还没有同词查询记录。', jump('sorftime', '进入蓝海雷达'))
  const headers = dirs
    ? ['选品方向', '品类', '近 30 天搜索量', '符合 / 入库', '最近查询', '关键词判断']
    : [
        '核心词（中 / 日）',
        '月搜索量',
        '自然位数',
        '低评分数占比（100 档）',
        '前三点击占比',
        '参考 CPC',
        '方向判断',
      ]
  return `<div class="j-scroll"><table><thead><tr>${headers.map((h) => '<th>' + h + '</th>').join('')}</tr></thead>
    <tbody>${rows
      .map((row) => {
        const r = dirs ? row.mark : row
        const id = dirs ? row.word : data.rows.indexOf(row)
        const action = dirs ? 'direction' : 'mark'
        const cells = dirs
          ? [
              esc(row.category || '—'),
              num(r?.searches),
              directionTotals(row),
              esc(r?.date || '—'),
              badge(row.state),
            ]
          : [
              num(r.searches),
              num(r.organicCount),
              pct(r.low100Share),
              pct(r.top3ClickShare),
              money.cell(r.cpc),
              badge(r.state),
            ]
        return `<tr data-do="${action}" data-arg="${esc(id)}"><td><div class="namecell">${star(row)}<button data-do="${action}" data-arg="${esc(id)}"><b>${esc(row.name || row.keyword)}</b><small lang="ja">${esc(row.name ? row.keyword : '')}</small></button></div></td>${cells.map((v, i) => `<td data-label="${headers[i + 1]}">${v}</td>`).join('')}</tr>`
      })
      .join('')}</tbody></table></div>`
}
function bindBatch() {
  const el = $('#batchFilter')
  if (el) el.onchange = () => selectBatch(el.value)
}
function selectBatch(value) {
  if (page !== 'products' && page !== 'home') {
    go('products?batch=' + encodeURIComponent(value))
    return
  }
  batch = value
  if ((directionFilter || categoryFilter) && !scopedProducts().length) {
    directionFilter = ''
    categoryFilter = ''
  }
  offset = 0
  syncFilters()
  render()
}
function step(n, title, sub) {
  return `<div class="j-step"><span>${n}</span><div><b>${title}</b><p>${esc(sub)}</p></div></div>`
}
function favorites() {
  const p = orderProducts(data.products.filter(saved), sort),
    d = catalog.filter(saved)
  filtered = p
  main.innerHTML =
    intro('我的收藏', `日本站收藏 · ${d.length} 个方向 · ${p.length} 个在售规格`) +
    `<div class="card j-panel">${p.length + d.length ? '' : empty('尚未收藏，点击关键词或商品旁的星标即可保存。', jump('directions', '打开方向库'))}
     ${d.map((r) => `<div class="j-row j-fav">${star(r)}<button data-do="direction" data-arg="${esc(r.word)}">${esc(r.keyword)}　${esc(r.name)}</button>${badge(r.state)}</div>`).join('')}
     ${p.length ? productsUI.table(p, 'overview', sort, true) : ''}</div>`
}
function directionPicker() {
  const counts = new Map()
  const categories = new Map()
  for (const p of batchProducts().filter((p) => productStages(p, filter))) {
    const word = productDirection(p)
    if (word) counts.set(word, (counts.get(word) || 0) + 1)
    if (p.category) categories.set(p.category, (categories.get(p.category) || 0) + 1)
  }
  if (!counts.size && !categoryFilter && !directionFilter && !batchProducts().length) return ''
  const n = counts.size
  if (categoryFilter && !categories.has(categoryFilter)) categories.set(categoryFilter, 0)
  const groups = [...categories]
    .sort((a, b) => b[1] - a[1])
    .map(
      ([category, count]) =>
        `<option data-category value="cat:${esc(category)}" ${category === categoryFilter ? 'selected' : ''}>${esc(category)} · ${count} 款</option>`,
    )
  if (directionFilter && !counts.has(directionFilter)) counts.set(directionFilter, 0)
  const choices = [...counts]
    .sort((a, b) => b[1] - a[1])
    .map(([word, count]) => {
      const d = catalogByWord.get(word)
      const label = d?.name || d?.keyword || word
      return `<option value="${esc(word)}" ${word === directionFilter ? 'selected' : ''} title="${esc(d?.keyword || word)}">${esc(label)} · ${count} 款</option>`
    })
  return `<select id="jp-direction" class="j-input" aria-label="按品类或方向筛选" title="当前批次和筛选状态下的品类、方向和款数">
    <option value="">全部方向（${n}）</option>
    ${groups.length ? `<optgroup label="按品类">${groups.join('')}</optgroup>` : ''}
    <optgroup label="按具体方向">${choices.join('')}</optgroup></select>`
}
function productLibrary() {
  const rows = scopedProducts(),
    list = batches(data.products)
  const recent = list.find((r) => r.id !== '~')
  const shortcut = batch
    ? btn('batch', '返回全部批次', '', 'textbtn')
    : recent
      ? btn('batch', '查看最新批次', '', 'textbtn', recent.id)
      : ''
  const active = catalogByWord.get(directionFilter)
  const states = [qualified, suggested, '', '未达门槛']
  const allStates = [qualified, suggested, ...data.stages]
  main.innerHTML = `<div class="pagehead"><div>
    <h1 class="jp-products-title">新品筛选${productsUI.picker(data.products, batch)}${shortcut}</h1>
    <p class="jp-subtitle"><span>父体近 ${data.rules.months} 个月上架 · ${data.months[0]} 月销 &gt; ${data.rules.minSales} 件 · 售价不限</span>${money.button()}</p></div>
    <div class="actions">${btn('rules', '筛选条件', 'sliders-horizontal') + btn('export', '导出 CSV', 'download') + importBtn()}</div></div>
    <section class="card j-lib jp-library">
    ${categoryFilter ? `<div class="j-scope"><span>商品品类　<b>${esc(categoryFilter)}</b></span>${btn('unscope', '取消品类筛选', 'x', 'textbtn')}</div>` : ''}
    ${directionFilter ? `<div class="j-scope"><span>原始方向　<b>${esc(active?.keyword || directionFilter)}</b>　${esc(active?.name)}</span>${btn('unscope', '取消方向筛选', 'x', 'textbtn')}</div>` : ''}
    <div class="summary offersummary jp-states">${states
      .map(
        (s) =>
          `<button type="button" data-do="stage" data-arg="${s}">${s || '全部款式'}<b>${s ? rows.filter((r) => productStages(r, s)).length : rows.length}</b></button>`,
      )
      .join('')}</div>
    <div class="j-filters">
      <label>${icon('search')}<input type="search" id="q" aria-label="搜索当前列表" placeholder="搜款式、品牌、ASIN 或日文词" value="${esc(query)}"></label>
      ${directionPicker()}
      <select id="stage" class="j-input" aria-label="筛选状态"><option value="">全部款式</option>${options(allStates, filter)}</select>
      <div class="jp-views" role="group" aria-label="商品展示方式">${Object.entries(modes)
        .map(
          ([k, label]) =>
            `<button type="button" data-do="view" data-arg="${k}" aria-pressed="${mode === k}">${icon(k === 'photos' ? 'layout-dashboard' : k === 'specs' ? 'package' : 'list-checks', 15)}${label}</button>`,
        )
        .join('')}</div>
      <span id="j-count" aria-live="polite"></span>
    </div><div id="records"></div></section>
    <footer class="jp-help">点图放大，点商品行看详情。重点看款列出建议优先调研的款式和理由，仍需核价和复核。增长率按核心词完整月搜索量计算。未扣采购时只展示售价减参考佣金和 FBA 后的余额。日本站毛利按投放前贡献计算。</footer>`
  bindBatch()
  $('#q').oninput = (e) => {
    query = e.target.value
    offset = 0
    syncFilters()
    productTable()
  }
  $('#jp-direction')?.addEventListener('change', (e) => {
    const option = e.target.selectedOptions[0]
    categoryFilter = option?.hasAttribute('data-category') ? option.value.slice(4) : ''
    directionFilter = categoryFilter ? '' : e.target.value
    offset = 0
    syncFilters()
    productLibrary()
  })
  $('#stage').onchange = (e) => selectStage(e.target.value)
  productTable()
}
function selectStage(next) {
  filter = next
  offset = 0
  syncFilters()
  productLibrary()
}
function productTable() {
  productTableSize.disconnect()
  const text = clean(query)
  filtered = orderProducts(
    scopedProducts().filter((r) => productStages(r, filter) && (!text || searchable(r).includes(text))),
    sort,
  )
  if (offset >= filtered.length || offset < 0) offset = 0
  $('#j-count').textContent = `共 ${filtered.length} 条`
  $('#stage').value = filter
  for (const el of document.querySelectorAll('.jp-states button')) {
    el.classList.toggle('picked', el.dataset.arg === filter)
    el.setAttribute('aria-pressed', String(el.dataset.arg === filter))
  }
  if (!filtered.length) {
    $('#records').innerHTML = data.products.length
      ? empty(
          '当前批次或条件下没有匹配款式。可切换至全部款式查看历史记录。',
          btn('clear', '清除筛选', '', 'textbtn'),
        )
      : empty('还没有在售规格，先核验日本站商品。', jump('sorftime', '打开蓝海雷达'))
    return
  }
  const items = filtered.slice(offset, offset + pageSize)
  const cols = productsUI.columns(mode, filtered)
  const menu = [...cols]
  if (!menu.some((c) => c.key === 'familySales')) menu.push({ key: 'familySales', title: '父体月销' })
  const sorts = menu.flatMap((c) =>
    [false, true].map(
      (asc) =>
        `<option value="${asc ? '+' : '-'}${c.key}" ${sort.field === c.key && sort.asc === asc ? 'selected' : ''}>${c.title} ${asc ? '↑' : '↓'}</option>`,
    ),
  )
  const sorter = `<div class="jp-sortbar${mode === 'photos' ? ' in-gallery' : ''}"><label>排序 <select aria-label="商品排序" id="jp-order">${sorts.join('')}</select></label></div>`
  $('#records').innerHTML =
    sorter + (mode === 'photos' ? productsUI.gallery(items) : productsUI.table(items, mode, sort)) + pager()
  const table = $('#records .jp-products')
  if (table) {
    productTableSize.observe(table)
    productTableSize.observe(table.parentElement)
  }
  $('#jp-order').onchange = (e) => {
    const k = e.target.value
    changeSort(k.slice(1), k.startsWith('+'))
  }
}
function changeSort(field, asc) {
  sort = { field, asc }
  offset = 0
  syncFilters()
  const frame = $('.jp-table-scroll')
  const x = frame?.scrollLeft || 0
  const pinned = frame?.classList.contains('jp-fits') && frame.getBoundingClientRect().top < 0
  if (page === 'home') home()
  else if (page === 'favorites') favorites()
  else productTable()
  const fresh = $('.jp-table-scroll')
  if (fresh) {
    fresh.scrollLeft = x
    if (pinned) fresh.scrollIntoView({ block: 'start' })
    fresh.querySelector('th[aria-sort]:not([aria-sort="none"]) button')?.focus({ preventScroll: true })
  }
}
function library() {
  if (page === 'products') return productLibrary()
  const directions = page === 'directions',
    radar = page === 'sorftime',
    review = page === 'review'
  const descriptions = {
    directions: '前一个数字是当前符合条件的款数，后一个是累计入库款数。点击数字看商品。关键词判断仅供参考。',
    sorftime: '关键词分析仅供参考，商品入选只看父体上架日期和上月销量。',
    review: '按实物、目标年龄、材质、进口方式及宣传语核对。未命中关键词也需要人工复核。',
  }
  const actions = directions
    ? btn('export', '导出 CSV', 'download') + btn('add', '新增方向', 'plus', 'btn primary')
    : review
      ? btn('checks', '查看法规清单', 'book-open')
      : btn('rules', '筛选条件', 'sliders-horizontal') + btn('export', '导出 CSV', 'download') + importBtn()
  const states =
    radar || directions
      ? [
          ...(directions ? ['已核验商品', '待调研'] : []),
          '常规机会',
          '长尾机会',
          '待复核',
          '继续观察',
          '待补数据',
          '历史快照',
          '已排除',
        ]
      : data.stages
  main.innerHTML =
    intro(pages[page][0], descriptions[page], actions) +
    (radar ? livePanel() : '') +
    `<section class="card j-lib">
      <div class="j-filters"><label>${icon('search')}<input id="q" aria-label="搜索当前列表" placeholder="${radar || directions ? '搜索日文词、中文名或类目' : '搜索商品、ASIN、中文方向名或核心词'}" value="${esc(query)}"></label>
      <select id="stage" class="j-input" aria-label="筛选状态"><option value="">全部状态</option>${options(states, filter)}</select>
      ${directions ? `<label class="j-history"><input type="checkbox" id="stock" ${stockOnly ? 'checked' : ''}> 仅看有入库商品</label>` : ''}
      ${radar ? `<label class="j-history"><input type="checkbox" id="history" ${showHistory ? 'checked' : ''}> 历史版本</label>` : ''}
      <span id="j-count"></span></div><div id="records"></div></section>
      ${review ? `<section class="card j-panel j-foot"><h2>适用范围与官方资料</h2>${checks(data.checks)}</section>` : ''}`
  $('#q').oninput = (e) => {
    query = e.target.value
    offset = 0
    if (directions || page === 'products') syncFilters()
    table()
  }
  $('#stage').onchange = (e) => {
    filter = e.target.value
    offset = 0
    if (directions || page === 'products') syncFilters()
    table()
  }
  if (directions) {
    $('#stock').onchange = (e) => {
      stockOnly = e.target.checked
      offset = 0
      syncFilters()
      table()
    }
  }
  if (radar) {
    $('#history').onchange = (e) => {
      showHistory = e.target.checked
      offset = 0
      table()
    }
    $('#term').oninput = (e) => {
      keyword = e.target.value
    }
    $('#term').onkeydown = (e) => {
      if (e.key === 'Enter' && !e.isComposing) $('#live-keyword').click()
    }
  }
  table()
}
function syncFilters() {
  const params = new URLSearchParams()
  if (page === 'home' && (homeTab !== 'products' || !data.products.length)) params.set('tab', homeTab)
  if (batch) params.set('batch', batch)
  if (mode !== 'overview') params.set('view', mode)
  if (sortKey()) params.set('sort', sortKey())
  if (stockOnly) params.set('stock', '1')
  if (directionFilter) params.set('direction', directionFilter)
  if (categoryFilter) params.set('category', categoryFilter)
  if (query) params.set('q', query)
  if (filter || (page === 'products' && !directionFilter)) params.set('state', filter)
  history.replaceState(history.state, '', '#' + page + (params.size ? '?' + params : ''))
}
function searchable(r) {
  const d = r.asin ? catalogByWord.get(productDirection(r)) : null
  return clean(
    [
      r.keyword,
      r.directionKeyword,
      r.mark?.keyword,
      r.name,
      r.asin,
      r.parent,
      r.category,
      r.batch,
      r.batchName,
      r.batchDate,
      r.lastBatch,
      r.brand,
      r.styleName,
      r.pickReason,
      r.focus,
      d?.name,
      d?.keyword,
    ].join(' '),
  )
}
function table() {
  if (page === 'products') return productTable()
  const radar = page === 'sorftime',
    dirs = page === 'directions',
    review = page === 'review'
  const rows = radar
    ? data.rows.filter((r) => showHistory || r.latest)
    : dirs
      ? catalog
      : review
        ? data.products.filter(
            (p) =>
              p.checks.length ||
              p.state === '待复核' ||
              p.review.status ||
              p.riskNote ||
              latest.get(p.word)?.riskNote,
          )
        : data.products
  const text = clean(query)
  filtered = rows.filter(
    (r) =>
      (!stockOnly || r.productCount > 0) &&
      (!filter || r.state === filter) &&
      (!text || searchable(r).includes(text)),
  )
  if (offset >= filtered.length) offset = 0
  $('#j-count').textContent = `共 ${filtered.length} 条`
  if (!filtered.length) {
    $('#records').innerHTML = rows.length
      ? empty('当前条件下没有记录。', btn('clear', '清除筛选', '', 'textbtn'))
      : empty(
          radar
            ? '还没有日本站关键词快照。查询日文词或导入 Sorftime 文件后即可查看。'
            : review
              ? '尚无待核对记录。可在下方查看适用法规。'
              : '还没有在售规格。先搜索商品，核验父体后再确认导入。',
          review
            ? ''
            : jump(radar ? 'directions' : 'sorftime', radar ? '从方向库选词' : '打开蓝海雷达', 'arrow-right'),
        )
    return
  }
  // 混合批次各口径单独成列，缺值直接留空。
  const results = radar && filtered.some((r) => !r.channel || r.channel === 'results')
  const firstPage = radar && (!results || filtered.some((r) => r.channel === 'firstPage'))
  const heads = dirs
    ? ['原始方向', '品类', '规格与差异点', '符合 / 入库', '关键词判断', '调研']
    : radar
      ? [
          '查询词 / 日期',
          '月搜',
          '近 3 月中位数',
          ...(firstPage ? ['自然位数', '低评分数占比（100 档）', '前三点击占比', '广告位数'] : []),
          ...(results ? ['新品数占比', '新品销量占比', '前三销量占比'] : []),
          '参考 CPC',
          '方向判断',
        ]
      : ['商品 / ASIN', '核对项目', '复核进度', '选品阶段']
  const size = pageSize
  $('#records').innerHTML =
    `<div class="j-scroll"><table class="${radar ? 'j-radar' : ''}"><thead><tr>${heads.map((h) => `<th>${h}</th>`).join('')}</tr></thead><tbody>${filtered
      .slice(offset, offset + size)
      .map((r) => {
        const id = dirs ? r.word : radar ? data.rows.indexOf(r) : r.asin
        const doIt = dirs ? 'direction' : radar ? 'mark' : 'product'
        const title = r.name || r.keyword || r.asin
        const subtitle = dirs
          ? r.name
            ? r.keyword
            : '自定义方向'
          : radar
            ? [r.name && r.keyword, r.month || r.date, channelName(r)].filter(Boolean).join(' · ')
            : [r.asin, r.keyword].join(' · ')
        const alias =
          dirs && replacement(r)
            ? '查询词　' + replacement(r)
            : radar && directionWord(r) !== r.word
              ? '原词　' + r.directionKeyword
              : ''
        const cells = dirs
          ? [
              esc(r.category || '—'),
              `<span class="j-wrap">${esc(r.focus || '点击查看调研记录')}</span>`,
              directionTotals(r),
              badge(r.state),
              queryBtn(lookupTerm(r)),
            ]
          : radar
            ? [
                num(r.searches),
                num(r.median),
                ...(firstPage
                  ? [num(r.organicCount), pct(r.low100Share), pct(r.top3ClickShare), num(r.adCount)]
                  : []),
                ...(results ? [pct(r.newShare), pct(r.newSalesShare), pct(r.top3SalesShare)] : []),
                money.cell(r.cpc),
                badge(r.state),
              ]
            : [
                `<span class="j-wrap">${esc(r.checks.map((c) => c.label).join('、') || r.riskNote || latest.get(r.word)?.riskNote || '实物与日文宣传')}</span>`,
                esc({ checked: '已复核', blocked: '已排除' }[r.review.status] || '待复核'),
                badge(r.state),
              ]
        if (review)
          return `<tr data-do="product" data-arg="${esc(id)}"><td>${productsUI.nameCell(r)}</td>${cells.map((c, i) => `<td data-label="${heads[i + 1]}">${c}</td>`).join('')}</tr>`
        return `<tr data-do="${doIt}" data-arg="${esc(id)}"><td><div class="namecell">${star(r)}<button data-do="${doIt}" data-arg="${esc(id)}" title="${esc(title)}"><b>${esc(title)}</b><small>${esc(subtitle)}</small>${alias ? `<small class="j-alias" title="${esc(alias)}">${esc(alias)}</small>` : ''}</button></div></td>${cells.map((c, i) => `<td data-label="${heads[i + 1]}">${c}</td>`).join('')}</tr>`
      })
      .join('')}</tbody></table></div>` + pager()
}
function pager() {
  const total = Math.ceil(filtered.length / pageSize)
  if (total < 2) return ''
  return `<div class="j-row j-pager">${offset ? btn('prev', '上一页') : ''}<small>${1 + offset / pageSize} / ${total}</small>${offset + pageSize < filtered.length ? btn('next', '下一页') : ''}</div>`
}
function livePanel() {
  return `<section class="card j-panel j-live">
    <div class="sectiontop"><h2>${icon('radio', 19)}Sorftime 在线选品</h2>${btn('live', '测试连接', 'activity', 'textbtn', 'test')}</div>
    <div class="j-row"><input id="term" class="j-input" aria-label="日文核心词" value="${esc(keyword)}" maxlength="200" placeholder="输入日文关键词，如 ケーブルタグ">
      <button id="live-keyword" class="btn primary" data-do="live" data-arg="keyword">${icon('radar')}查关键词</button>${btn('live', '查趋势', 'chart-line', 'btn', 'trend')}${btn('live', '查商品', 'search', 'btn', 'search')}</div>
    <details><summary>指定 ASIN 核验父体</summary><div class="j-row"><input class="j-input" maxlength="10" id="asin" placeholder="10 位在售 ASIN，使用上方核心词" aria-label="在售 ASIN">${btn('live', '核验并预览', 'scan-search', 'btn', 'verify')}</div></details>
    <small>仅查日本站。在线查询可能消耗账户积分，核验仅查商品详情和父体销量，关键词趋势可另查。预览后确认入库。</small>
    <p id="live-note" role="status">${busy ? '正在查询，请稍候…' : ''}</p>
    ${hitWord ? `<div class="j-hits"><h3>${esc(hitWord)} · ${hits.length} 个线索</h3><small>按用途和规格选择。点击一项核验父体日期和上月销量。</small>${hits.map((h) => `<button class="j-summary" data-do="verify-hit" data-arg="${esc(h.asin)}">${productsUI.photo(h, 160, false)}<span class="j-hit-title"><b>${esc(h.title || h.asin)}</b><small>${esc(h.asin)}　${money.text(h.price)}</small></span>核验 ${icon('chevron-right')}</button>`).join('')}</div>` : ''}
  </section>`
}
function importing(pack) {
  if (modal.open) modal.close()
  openImport({
    money,
    modal,
    api,
    pack,
    onSaved: (state) => {
      accept(state)
      notify('已写入日本站工作库')
    },
  })
}
async function live(mode, asin) {
  if (busy) return
  const term = (asin ? hitWord : keyword).trim()
  if (asin && clean(keyword) !== clean(hitWord)) throw Error('核心词已改变，请重新查商品或恢复原词。')
  if (!term && mode !== 'test') throw Error('请先填写日文核心词。')
  busy = true
  const note = $('#live-note')
  note.textContent = '正在查询日本站…'
  const buttons = document.querySelectorAll('.j-live button')
  buttons.forEach((b) => (b.disabled = true))
  try {
    const result = await api('sorftime-live', { mode, keyword: term, asin: asin || $('#asin')?.value })
    if (!note.isConnected) return
    note.textContent = ''
    if (mode === 'test')
      note.textContent = `连接成功 · ${result.tools} 个工具 · 剩余 ${result.credits} 积分 · ${result.time}`
    else if (mode === 'search') {
      hits = result.hits
      hitWord = term
      busy = false
      render()
    } else {
      // 搜索主图只随本次点选的同一 ASIN 进入预览。手输 ASIN 不借用其他规格的图。
      if (mode === 'verify' && asin && term === hitWord) {
        const source = hits.find((h) => h.asin === asin)
        const offer = result.offers?.find((p) => p.asin === asin)
        if (source?.image && offer && !offer.imageUrl) offer.imageUrl = source.image
      }
      importing(result)
    }
  } catch (err) {
    note.textContent = err.message
  } finally {
    busy = false
    buttons.forEach((b) => (b.disabled = false))
    if (!note.isConnected && $('#live-note')) $('#live-note').textContent = '页面已更新，请重新查询。'
  }
}
function facts(items) {
  return `<div class="j-facts">${items.map(([label, v, id, currency]) => `<div><small>${esc(label)}</small><b${id ? ' id="' + esc(id) + '"' : ''}>${currency ? money.cell(v, currency.fx) : esc(v ?? '—')}</b></div>`).join('')}</div>`
}
function checks(items) {
  return `<div class="j-checks">${items.map((c) => `<div>${external(c.url, c.label)}<p>${esc(c.hint)}</p></div>`).join('')}</div>`
}
function trend(word, p) {
  const series = data.trends[word] || {}
  const max = Math.max(1, ...data.months.map((m) => series[m] || 0))
  return `<h3>近六个完整月</h3><div class="j-trend">${data.months
    .slice()
    .reverse()
    .map(
      (m) =>
        `<div><small>${num(series[m])}</small><div><i style="height:${((series[m] || 0) * 100) / max}%"></i></div><small>${m}</small>${p ? `<b>${num(p.parentSalesHistory[m])}</b>` : ''}</div>`,
    )
    .join('')}</div>
    <p>柱形为核心词搜索量${p ? '，下排为父体销量' : ''}。横线代表缺失。</p>`
}
function markInfo(r) {
  if (!r) return '<p>暂无同词快照。如需了解搜索量和竞争情况，可在雷达单独查询。</p>'
  const competition =
    r.channel === 'firstPage'
      ? [
          ['首页自然位数', num(r.organicCount)],
          ['低评分数占比（100 档）', pct(r.low100Share)],
          ['前三点击占比', pct(r.top3ClickShare)],
          ['首页广告位数', num(r.adCount)],
        ]
      : r.channel === 'unavailable'
        ? []
        : [
            ['新品数占比', pct(r.newShare)],
            ['新品销量占比', pct(r.newSalesShare)],
            ['前三销量占比', pct(r.top3SalesShare)],
            ['均价', r.avgPrice, '', {}],
          ]
  return (
    `<div class="j-status">${badge(r.state)} ${esc(r.reason)}</div>` +
    facts([
      ['原始方向', r.directionKeyword || r.keyword],
      ['实际查询词', r.keyword],
      ['竞争口径', channelName(r)],
      ['统计月 / 查询日', r.month || r.date],
      ['近 30 天搜索量', num(r.searches)],
      ['近 3 月搜索中位数', num(r.median)],
      ['近 3 月较前 3 月', pct(r.growth)],
      ['参考 CPC', r.cpc, '', {}],
      ...competition,
    ]) +
    (r.channel === 'firstPage'
      ? '<p>100 档按自然位商品的累计评分条数分组。低评分数占比反映评价积累门槛，不能推断新品销量。广告位数和参考 CPC 仅供观察。</p>'
      : '') +
    (r.riskNote ? `<p>${esc(r.riskNote)}</p>` : '')
  )
}
function direction(word, record) {
  const d = catalogByWord.get(word) || {
      word,
      keyword: record?.directionKeyword || record?.keyword || word,
      name: record?.name,
      productCount: 0,
    },
    r = record || d.mark,
    term = r?.keyword || d.keyword,
    termWord = r?.word || d.word
  open(
    '方向详情',
    `<div class="sectiontop"><h2>${esc(d.keyword)} ${star(d)}</h2>${queryBtn(term)}</div>
    <p>${esc([d.name, d.category, d.focus].filter(Boolean).join(' · '))}</p>
    ${markInfo(r)}${data.trends[termWord] ? trend(termWord) : ''}${checks(r?.checks || [])}
    <div class="actions">${d.qualifiedCount ? jump(qualifiedLink(d), `符合条件 · ${d.qualifiedCount} 款`, 'package', 'btn primary') : ''}${jump(productLink(d), `入库商品 · ${d.productCount} 款`, 'package', 'btn')}${jump('sorftime?q=' + encodeURIComponent(term), '查看雷达记录', 'radar', 'btn')}</div>`,
    true,
  )
}
function basisNote(p) {
  return p.fields.fx > 0 ? '本款测算按 1 元人民币兑 ' + rateText(p.fields.fx) + ' 日元。' : ''
}
function productDetail(asin) {
  const p = product(asin),
    rev = p.review
  const mark = latest.get(p.word)
  const batchLink = 'products?batch=' + encodeURIComponent(batchId(p))
  open(
    '在售规格 · 日本站',
    `
    <div class="detailtop jp-detail">
      ${productsUI.photo(p, 500)}
      <div class="jp-detail-info"><h2>${esc(p.displayName)}</h2>
        ${p.name && p.name !== p.displayName ? `<p lang="ja">${esc(p.name)}</p>` : ''}
        <div class="j-row">${external(p.url, asin)} ${btn('copy-asin', '复制 ASIN', 'copy', 'textbtn', asin)}
        ${jump(batchLink, [p.batchDate, p.batchName].filter(Boolean).join(' · '), 'layers')}</div></div>${star(p)}
    </div>
    ${p.qualified && p.pickReason ? `<div class="jp-pick-note"><strong>重点看款</strong>${esc(p.pickReason)}</div>` : ''}
    <div id="jp-decision" class="j-status">${p.qualified ? badge(qualified) : ''} ${badge(p.state)} ${esc(p.reason)}</div>
    <div class="j-row j-anchor">${btn('scroll', '市场证据', 'chart-line', 'textbtn', 'market-evidence')}${btn('scroll', '单件测算', 'calculator', 'textbtn', 'jp-calc')}${btn('scroll', '复核与试投', 'shield-alert', 'textbtn', 'jp-review')}</div>
    <div id="market-evidence">
    ${facts([
      ['选品方向', p.directionName || p.keyword],
      ['品类', p.category],
      ['品牌', p.brand],
      ['商品星级', p.starRating == null ? '—' : p.starRating.toFixed(1) + ' / 5'],
      ['选品批次', p.batch || '未标批次'],
      ['数据来源', p.source],
      ['核验日期', p.date],
      ['在售规格上架日期', p.listed],
      ...(p.lastBatch ? [['最近复核批次', p.lastBatch]] : []),
      ['父 ASIN', p.parent],
      ['父体上架日期', p.parentListed],
      ['父体上架时长', p.ageMonths == null ? '—' : num(p.ageMonths) + ' 个月'],
      ['父体评分数 (Ratings)', num(p.parentReviewCount)],
      ['变体数', num(p.variations)],
      ...data.months.slice(0, 3).map((m) => [m + ' 父体月销', num(p.parentSalesHistory[m])]),
      ...(p.salesScope === 'family' && p.salesMonth && !data.months.slice(0, 3).includes(p.salesMonth)
        ? [[p.salesMonth + ' 核验父体月销', num(p.sales)]]
        : []),
      p.price == null ? ['在售价', '暂无报价'] : ['在售价', p.price, '', {}],
      ['FBA 配送费', p.fba, '', {}],
      ['参考佣金', p.commissionRef, '', {}],
      ['参考 CPC', p.cpc, '', {}],
      ['包装尺寸 (cm)', p.dimensions.length === 3 ? p.dimensions.map(num).join(' × ') : '—'],
      ['包装实重 (g)', p.weight > 0 ? num(p.weight * 1000) : '—'],
      ['预估毛利润', p.estimatedGross, 'jp-saved-gross', { fx: p.fields.fx }],
      ['毛利率', pct(p.estimatedMargin), 'jp-saved-margin'],
    ])}
    <p>${esc(p.selection.reason)}</p>
    ${p.reference != null ? `<p class="jp-reference">在售价减去参考佣金和 FBA 配送费后为 <b>${money.text(p.reference)}</b>，尚未扣采购、头程、税费和广告等费用。</p>` : ''}
    <p>毛利按保存的投放前贡献计算。采购等成本不全时保留空值。<span id="jp-saved-fx">${basisNote(p)}</span></p>
    ${p.evidence || p.note || p.riskNote ? `<details><summary>原始核验记录</summary><p>${esc([p.evidence, p.note, p.riskNote].filter(Boolean).join('\n'))}</p></details>` : ''}
    <h3>核心词　${esc([mark?.name || p.directionName, p.keyword].filter(Boolean).join(' · ') || '待补')} ${p.keyword ? queryBtn(p.keyword) : ''}</h3>
    <div class="gains">${[
      ['月环比', p.mom],
      ['同月同比', p.yoy],
      ['全年同比', p.annual],
    ]
      .map(([label, v]) => `<div>${label}${productsUI.growth(v)}</div>`)
      .join('')}</div>
    <p>完整月搜索量趋势。全年同比比较最近两段连续 12 个月的总量，缺月或基数为零时留空。</p>
    ${markInfo(mark)}${trend(p.word, p)}
    </div><div id="jp-calc"></div>
    <section id="jp-review"><h3>实物与合规复核</h3>
    <p>确认日文尺寸、材质、用途和适龄范围。核查商标、进口责任、包装标识与宣传依据。仅按关键词提示，未命中也需复核。</p>
    ${checks(p.checks)}${mark?.riskNote ? `<p>${esc(mark.riskNote)}</p>` : ''}
    <details><summary>全部官方核对清单</summary>${checks(data.checks)}</details>
    <h3>日文试投计划</h3>
    <p>把用途词、尺寸词和假名写法分别记录。先小额测试精准词与同用途 ASIN，自动投放单独探索。按搜索词报告排除错配流量，用实际 CPC 和转化率复算。样本不足时暂缓扩量，保本线以下仍需检查目标贡献率。${external('https://advertising.amazon.com/ja-jp/library/guides/targeting-with-sponsored-products', 'Amazon Ads 指南')}</p>
    ${rev.outdated ? '<p class="j-status">规格或风险提示已变化，请重新核对。上次填写的内容仍保留在下方。</p>' : ''}
    <form id="review-form" class="j-form" data-asin="${asin}">
    <label>核对依据与文件位置<textarea class="j-input" name="evidence" maxlength="1200" placeholder="记录适用法规、报告编号、日文标签与授权核对结果，或写明排除原因。">${esc(rev.evidence)}</textarea></label>
    <label>规格差异与推广计划<textarea class="j-input" name="plan" maxlength="1200" placeholder="材质与尺寸差异、日文精准词、可比 ASIN、首批数量和试投预算">${esc(rev.plan)}</textarea></label>
    <div class="submit"><select aria-label="人工复核状态" class="j-input" name="status">${[
      ['pending', '待复核'],
      ['checked', '已核对实物与合规'],
      ['blocked', '排除商品'],
    ]
      .map(([v, t]) => `<option value="${v}" ${rev.status === v ? 'selected' : ''}>${t}</option>`)
      .join(
        '',
      )}</select><small>${rev.date ? '上次记录 ' + esc(rev.date) : ''}</small><button class="btn primary">保存复核</button></div>
    </form></section>`,
    true,
  )
  mountProfit(
    $('#jp-calc'),
    p,
    p.fields,
    async (fields) => {
      accept(await api('scenario', { asin, fields }))
      const fresh = product(asin)
      if ($('#jp-decision') && $('#review-form')?.dataset.asin === asin) {
        $('#jp-decision').innerHTML =
          (fresh.qualified ? badge(qualified) + ' ' : '') + badge(fresh.state) + ' ' + esc(fresh.reason)
        $('#jp-saved-gross').innerHTML = money.cell(fresh.estimatedGross, fresh.fields.fx)
        $('#jp-saved-fx').textContent = basisNote(fresh)
        $('#jp-saved-margin').textContent = pct(fresh.estimatedMargin)
      }
    },
    data.trialMargin,
    money,
  )
}
function rulesForm() {
  return `<form id="rules" class="j-form">
    <small>只按父体上架日期和上个完整自然月销量筛选，同父体只计一款。</small>
    <div class="j-fields">
      <label>近多少个月上架<input required class="j-input" type="number" name="months" min="1" max="1200" step="1" value="${data.rules.months}"></label>
      <label>父体月销量大于（件）<input required class="j-input" type="number" name="minSales" min="0" max="1000000000" step="1" value="${data.rules.minSales}"></label>
    </div>
    <p>售价不限。关键词、评分数、变体、包装、费用与试投进度不影响入选。</p>
    <div class="submit">${btn('defaults', '恢复默认值', 'rotate-cw')}<button class="btn primary">保存并重算</button></div></form>`
}
function settings() {
  main.innerHTML =
    intro('日本站数据与规则', '保存后重新判定日本站全部批次，历史记录保留。', importBtn()) +
    `<div class="j-grid"><section class="card j-panel"><h2>筛选条件</h2>${rulesForm()}</section>
    <div class="j-stack"><section class="card j-panel"><h2>${icon('database')}日本站工作库</h2><p>shared-direction-database-jp-working.sqlite3</p>
    ${facts([
      ['快照', data.rows.length],
      ['在售 ASIN', data.products.length],
      ['趋势词', Object.keys(data.trends).length],
      ['基准月', data.months[0]],
    ])}
    <div class="actions">${btn('export-all', '关键词', 'download', 'textbtn', 'rows')}${btn('export-all', '商品', 'download', 'textbtn', 'products')}${btn('export-all', '趋势', 'download', 'textbtn', 'trends')}</div></section>
    <section class="card j-panel"><h2>判断依据</h2>
    ${step('01', '上架日期', `从东京当天往前推 ${data.rules.months} 个月，包含 ${data.since}。只取已核实的父体日期。`)}
    ${step('02', '父体销量', `只取 ${data.months[0]} 的父体月销售件数，最低 ${data.rules.minSales + 1} 件。缺数据列为待补。`)}
    ${step('03', '入选后再核价', `成本、合规与试投单独复核。广告后贡献率参考目标 ${data.trialMargin}%，不影响入选。`)}
    </section></div></div>`
}
function addDirection() {
  open(
    '新增调研方向',
    `<form id="add" class="j-form">${[
      ['keyword', '日文关键词'],
      ['name', '中文名'],
      ['category', '品类'],
      ['focus', '规格与差异点'],
    ]
      .map(
        ([key, v]) =>
          `<label>${v}<input name="${key}" class="j-input" ${key === 'keyword' ? 'required maxlength="200"' : 'maxlength="500"'}></label>`,
      )
      .join('')}<button class="btn primary">保存到方向库</button></form>`,
  )
}
function globalSearch() {
  open(
    '搜索日本站',
    `<input class="j-input" type="search" id="global" autofocus placeholder="日文原词、中文名或 ASIN"><div id="results"></div>`,
  )
  const input = $('#global')
  input.oninput = () => {
    const text = clean(input.value)
    const list = [...data.products, ...catalog].filter((r) => searchable(r).includes(text)).slice(0, 20)
    $('#results').innerHTML =
      list
        .map(
          (r) =>
            `<button class="j-summary" data-do="${r.asin ? 'product' : 'direction'}" data-arg="${esc(r.asin || r.word)}">${r.asin ? productsUI.photo(r, 160, false) : ''}<span class="j-hit-title"><b>${esc(r.displayName || r.keyword || r.asin)}</b><small>${esc([r.asin, r.name, replacement(r)].filter(Boolean).join(' · '))}</small></span>${badge(r.state)}</button>`,
        )
        .join('') || empty('日本站工作库中暂无匹配。')
  }
  input.focus()
  input.oninput()
}
async function action(act, arg, target) {
  switch (act) {
    case 'tab':
      homeTab = arg
      syncFilters()
      home()
      break
    case 'batch':
      if (page === 'home') go('products?batch=' + encodeURIComponent(arg))
      else selectBatch(arg)
      break
    case 'stage':
      selectStage(arg)
      break
    case 'view':
      mode = arg
      if (
        sort.field !== 'familySales' &&
        !productsUI.columns(mode, data.products).some((c) => c.key === sort.field)
      )
        sort = defaultSort()
      syncFilters()
      productLibrary()
      break
    case 'sort':
      changeSort(
        arg,
        sort.field === arg ? !sort.asc : ['displayName', 'brand', 'state', 'parent'].includes(arg),
      )
      break
    case 'photo': {
      const current = product(arg)
      if (!current) break
      const sequence = !modal.open && filtered.some((p) => p.asin === arg) ? filtered : [current]
      productsUI.preview(sequence, arg, productDetail, modal.open)
      break
    }
    case 'close':
      modal.close()
      break
    case 'collapse':
      document.body.classList.toggle(matchMedia('(max-width:850px)').matches ? 'menushown' : 'smallnav')
      break
    case 'help':
      open(
        '日本站选品流程',
        `
      ${step('01', '查找款式', '在蓝海雷达输入用途词查询商品，或输入对应的在售 ASIN 核验。查关键词和趋势可单独进行。')}
      ${step('02', '核验商品', '核对父体上架日和上月销量，售价不限。关键词分析可选，已有文件可以直接导入。')}
      ${step('03', '小批试投', '在新品筛选点击商品，补齐测算并保存人工复核。可小批试投仅是选品建议，工作台不会下单或投放。')}
      <p>点击新品筛选的批次选择器可以限定范围。选品数据和规格与费用均可按表头排序，切换看图选款可查看大图。点击主图后用左右方向键翻款，按 Esc 返回。</p>
      <p>按 Ctrl + K 搜索日本站。切换站点前请保存编辑。</p>`,
      )
      break
    case 'search':
      globalSearch()
      break
    case 'add':
      addDirection()
      break
    case 'lookup':
      keyword = arg
      hits = []
      hitWord = ''
      go('sorftime')
      break
    case 'mark':
      direction(directionWord(data.rows[arg]), data.rows[arg])
      break
    case 'direction':
      direction(arg)
      break
    case 'product':
      productDetail(arg)
      break
    case 'copy-asin':
      await navigator.clipboard.writeText(arg)
      notify('已复制 ' + arg)
      break
    case 'checks':
      open('日本站核查清单', checks(data.checks), true)
      break
    case 'scroll':
      document.getElementById(arg)?.scrollIntoView({ block: 'start' })
      break
    case 'live':
      await live(arg)
      break
    case 'verify-hit':
      await live('verify', arg)
      break
    case 'star': {
      target.disabled = true
      const add = !data.favorites.includes(arg)
      try {
        accept(await api('favorite', { key: arg, add }))
        target.classList.toggle('saved', add)
        target.setAttribute('aria-pressed', String(add))
        target.setAttribute('aria-label', add ? '取消收藏' : '收藏')
        notify(add ? '已收藏到日本站' : '已取消收藏')
      } finally {
        target.disabled = false
      }
      break
    }
    case 'exchange':
      editExchange({
        state: data.exchange,
        money,
        modal,
        open,
        api,
        notify,
        apply: changeDisplayRate,
      })
      break
    case 'rules':
      open('日本站筛选条件', rulesForm())
      break
    case 'defaults':
      for (const [k, v] of Object.entries(data.defaults)) $('#rules').elements[k].value = v
      break
    case 'clear':
      go(page === 'products' ? 'products?state=' : page)
      break
    case 'unscope':
      directionFilter = ''
      categoryFilter = ''
      offset = 0
      syncFilters()
      library()
      break
    case 'next':
    case 'prev':
      offset += act === 'next' ? pageSize : -pageSize
      table()
      $('.j-lib').scrollIntoView()
      break
    case 'refresh':
      accept(await loadWorkspace())
      notify('已刷新日本站本地数据')
      break
    case 'import':
      importing()
      break
    case 'export':
      if (filtered.length) exportCsv(page === 'sorftime' ? 'rows' : page, filtered, money)
      else notify('暂无匹配记录')
      break
    case 'export-all':
      if (Object.keys(data[arg]).length) exportCsv(arg, data[arg], money)
      else notify('暂无数据')
      break
  }
}
document.addEventListener(
  'error',
  (e) => {
    if (e.target instanceof HTMLImageElement) productsUI.handleImageError(e.target)
  },
  true,
)
document.addEventListener('click', (e) => {
  if (e.target === modal) {
    modal.close()
    return
  }
  const target = e.target.closest('[data-do],[data-go],a')
  if (!target) return
  if (target.tagName === 'A') {
    if (target.getAttribute('href')?.startsWith('#') && target.hash === location.hash) {
      e.preventDefault()
      route()
    }
    return
  }
  if (target.dataset.go) {
    go(target.dataset.go)
    return
  }
  action(target.dataset.do, target.dataset.arg, target).catch((e) => notify(e.message))
})
document.addEventListener('submit', async (e) => {
  e.preventDefault()
  const form = e.target,
    values = Object.fromEntries(new FormData(form))
  if (form.id === 'quick') {
    keyword = form.querySelector('input').value.trim()
    hitWord = ''
    hits = []
    go('sorftime')
    return
  }
  try {
    let result
    if (form.id === 'rules')
      result = await api('rules', {
        rules: Object.fromEntries(Object.entries(values).map(([k, v]) => [k, Number(v)])),
      })
    else if (form.id === 'add') result = await api('direction', values)
    else if (form.id === 'review-form') result = await api('review', { asin: form.dataset.asin, ...values })
    else return
    if (modal.open) modal.close()
    accept(result)
    if (form.id === 'add') go('directions?q=' + encodeURIComponent(values.keyword))
    notify('已保存并更新日本站')
  } catch (err) {
    notify(err.message)
  }
})
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') document.body.classList.remove('menushown')
  if (
    (e.ctrlKey || e.metaKey) &&
    e.key.toLowerCase() === 'k' &&
    !modal.open &&
    !$('dialog.jp-lightbox[open]') &&
    data
  ) {
    e.preventDefault()
    globalSearch()
  }
})
$('.seas').innerHTML = ocean()
window.addEventListener('hashchange', route)
route()
loadWorkspace()
  .then(accept)
  .catch((e) => {
    $('#connection').textContent = '日本站工作库未连接'
    main.innerHTML = empty(e.message, btn('refresh', '重试', 'refresh-cw'))
  })
