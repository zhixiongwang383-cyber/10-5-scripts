import * as sf from './sorftime-ui.js'
import { daysOf, trend, spark, ring, ocean, opportunityPlot } from './charts.js'
import { FX, defaults, calc } from './profit.js'
import { profitPanel, bindProfit } from './profit-ui.js'
import { createDevelopment } from './development.js?v=20261223-dev1'
import {
  pageSizes,
  validPageSize,
  pageRange,
  qualified,
  parentCountNote,
  minOfferPrice,
  profileFields,
  profileText,
  growth,
  growthCell,
  trendSummary,
  timeline,
  feature,
  productPanel,
  offerHeaders,
  seriesHeaders,
  batchInstructions,
} from './selection-ui.js?v=20261223'
const $ = (s) => document.querySelector(s)
const main = $('main'),
  modal = $('#modal')
const esc = (s) =>
  String(s ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )
const icon = (id, n = 18) =>
  `<svg width="${n}" height="${n}" aria-hidden="true"><use href="/icons.svg#${id}"/></svg>`
const num = (x) => (x == null ? '—' : x.toLocaleString('zh-CN', { maximumFractionDigits: 3 }))
const pct = (x) => (x == null ? '—' : num(x) + '%')
const usd = (x) => (x == null ? '—' : '$' + x.toFixed(2))
const fmtDay = (s) => s?.slice(0, 10) || '—'
const stat = (r) => (r.status?.startsWith('待复核') ? '待复核' : r.status || r.state || '未标注')
const states = ['优先复核', '风险待核', '数据待补', '未达门槛', '历史重复', '已排除']
const pages = {
  home: ['选品总览', 'layout-dashboard'],
  sorftime: ['蓝海雷达', 'radar'],
  radar: ['历史雷达', 'clock-3'],
  directions: ['方向库', 'compass'],
  products: ['新品筛选', 'package'],
  development: ['确定开发', 'badge-check'],
  favorites: ['我的收藏', 'star'],
  settings: ['数据与规则', 'settings-2'],
}
const button = (act, title, ico = '', cls = 'btn') =>
  `<button class="${cls}" data-do="${act}">${ico ? icon(ico, 16) : ''}${title}</button>`
const subhead = (title, sub, actions) =>
  `<div class="pagehead"><div><h1>${title}</h1>${sub ? `<p>${sub}</p>` : ''}</div><div class="actions">${actions}</div></div>`
const opt = (list, active) =>
  list
    .map(
      (x) =>
        `<option value="${esc(x[0])}" ${String(active) === String(x[0]) ? 'selected' : ''}>${esc(x[1])}</option>`,
    )
    .join('')
const select = (id, list, active) =>
  `<label class="select"><select id="${id}" aria-label="${esc(list[0][1])}">${opt(list, active)}</select>${icon('chevron-down', 14)}</label>`
const empty = (msg, ico = 'inbox') => `<div class="empty">${icon(ico, 33)}${esc(msg)}</div>`
const hint = (txt) =>
  `<span class="info" title="${esc(txt)}" aria-label="${esc(txt)}">${icon('info', 15)}</span>`
const badge = (s) =>
  `<span class="badge ${{ 通过: 'green', 蓝海优选: 'green', 优先复核: 'green', 符合条件: 'blue', 待补数据: 'amber', 待复核: 'amber', '待复核-重点': 'amber', 风险待核: 'amber', 数据待补: 'blue', 不通过: 'red', 未达门槛: 'red', 已排除: 'red' }[s] || 'gray'}">${esc(s || '未标注')}</span>`
const clean = (v) =>
  String(v || '')
    .normalize('NFKC')
    .trim()
    .toLowerCase()
    .replace(/\s+/g, ' ')
const keyOf = (t, r) => t + ':' + (r.asin || r.key || (t === 'sorftime'
  ? [r.scope, r.month || r.date, clean(r.keyword)] : [r.month, clean(r.keyword)]).join(':'))
const idOf = (t, r) => t + ':' + r._index
const get = (id) => {
  const [t, i] = id.split(':')
  return [t, data[t][Number(i)]]
}
const isStar = (t, r) => data.favorites.includes(keyOf(t, r))
const star = (t, r) =>
  `<button title="${isStar(t, r) ? '取消收藏' : '收藏'}" class="icon star ${isStar(t, r) ? 'saved' : ''}" data-star="${idOf(t, r)}" aria-label="收藏" aria-pressed="${isStar(t, r)}">${icon('star', 17)}</button>`
const sortBy = (rows, field, asc = false) =>
  [...rows].sort((a, b) => {
    if (a[field] == null || b[field] == null) return Number(a[field] == null) - Number(b[field] == null)
    return (
      (asc ? 1 : -1) * (typeof a[field] === 'string' ? a[field].localeCompare(b[field]) : a[field] - b[field])
    )
  })
const refreshBtn = () => button('refresh', '刷新数据', 'refresh-cw')
const exportBtn = () => button('export', '导出数据', 'download', 'btn primary')
let data = {},
  page = 'home',
  activeBatch = '',
  tab = 'products',
  focusTab = 'sorftime',
  days = [],
  period = 14,
  list = [],
  view = '',
  toastTimer
let filters = {},
  pendingRoute,
  upload = '',
  activeRecord
const tables = ['sorftime', 'products', 'directions', 'radar']
const pageSizeKey = 'blueocean.us.products.pageSize'
let productPageSize = pageSizes[0]
try {
  productPageSize = validPageSize(localStorage.getItem(pageSizeKey))
} catch {
  // 浏览器禁用本地存储时，仅在当前页面记住选择。
}
let importKind = 'sorftime', lastWord = ''
const radarView = t => t === 'sorftime' || t === 'radar'
const sourceLabel = (t, r) => t === 'sorftime' ? r.date || r.month : t === 'radar' ? r.month : r.source
const productTools = { esc, num, icon, badge }
const productList = () => page === 'products' || page === 'development'
const development = createDevelopment({
  ...productTools, data, clean, usd, productName, profitCell, dialog, detail, notify,
  async save(r, suppliers, expectedSuppliers) {
    update(await api('development', { asin: r.asin, suppliers, expectedSuppliers }))
    nav()
    if (page === 'development') renderList({ keepScroll: true })
  },
})

function notify(text) {
  const el = modal.open ? $('#message') : $('#toast')
  clearTimeout(toastTimer)
  el.textContent = text
  el.classList.add('on')
  toastTimer = setTimeout(() => el.classList.remove('on'), 3500)
}

async function api(path, payload) {
  const options = payload
    ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }
    : {}
  const res = await fetch('/api/' + path, options)
  const d = await res.json()
  if (!res.ok) throw new Error(d.error || '读取数据失败')
  return d
}

function update(changes) {
  Object.assign(data, changes)
  for (const t of tables) {
    if (!changes[t]) continue
    data[t].forEach((r, i) => {
      r._index = i
      r._search = clean(
        [r.asin, r.parent, r.name, r.keyword, r.category, r.key, r.aliases?.join(' ')].join(' '),
      )
      if (radarView(t)) r._order = states.indexOf(r.state)
      if (t === 'products') {
        const s = r.selection
        Object.assign(r, {
          rank: s.rank,
          familySales: r.salesScope === 'family' ? r.sales : null,
          otherSales: r.salesScope === 'family' ? null : r.sales,
          externalPhoto: r.image?.startsWith('https://m.media-amazon.com/') ? r.image : null,
          ageMonths: s.ageMonths,
          mom: s.mom,
          yoy: s.yoy,
          annual: s.annual,
          decision: s.state,
          reason: s.reason,
          trendCount: s.trendCount,
          trafficState: s.trafficState,
          trafficReason: s.trafficReason,
          trendSlope: s.slope,
          trendMonths: s.windowMonths,
          quarterSearches: s.quarterSearches,
          prevQuarterSearches: s.prevQuarterSearches,
          yearAgoSearches: s.yearAgoSearches,
          quarterGrowth: s.quarterGrowth,
          quarterYoY: s.quarterYoY,
          long: r.dimensions?.[0],
          middle: r.dimensions?.[1],
          short: r.dimensions?.[2],
        })
      }
    })
  }
  // Sorftime 新版用服务端匹配的同词快照。旧雷达仅关联旧数据源。
  if (changes.products || changes.radar) {
    const markets = new Map(data.radar.map((k) => [k.month + ':' + clean(k.keyword), k]))
    for (const r of data.products) {
      const m = r.source === 'Sorftime' ? r.sfMarket : r.source === 'MJJL' ? markets.get(r.salesMonth + ':' + clean(r.keyword)) : null
      r.newShare = r.sfMarket?.newShare
      r.newSalesShare = r.sfMarket?.newSalesShare
      r.top3SalesShare = r.sfMarket?.top3SalesShare
      r.marketDate = r.sfMarket?.date
      r.ocean = r.selection.blueOcean ? '蓝海优选' : ''
      r.market = m
      r.marketResult = !m ? null : m.state === '优先复核' ? '雷达通过' : m.state === '历史重复' ? '历史重复' : m.state === '已排除' ? '雷达排除' : '雷达观察'
      r.marketReason = m?.reason
      r.marketSearches = m?.searches
      r.supplyDemandRatio = m?.supplyDemandRatio
      r.araClickRate = m?.araClickRate
    }
  }
  if (changes.products || changes.scenarios) {
    for (const row of data.products) updateProfit(row)
  }
  if (changes.directions) days = daysOf(data.directions)
}

// 保存的测算只改变利润展示，不修改筛选使用的真实售价、销量与商品证据。
function updateProfit(r) {
  const inputs = { ...defaults(r, data.meta), ...data.scenarios?.[r.asin] }
  const p = calc(inputs)
  const rounded = (v, rate = 1) => v == null ? null : +(v * rate).toFixed(2)
  Object.assign(r, {
    calcPrice: inputs.price, calcCost: inputs.cost, calcFreight: inputs.freight,
    calcExchange: FX, estimatedGross: rounded(p.gross), estimatedGrossCny: rounded(p.gross, FX),
    estimatedMargin: rounded(p.margin), estimatedAfter: rounded(p.net), estimatedAfterCny: rounded(p.net, FX),
    roomUsd: rounded(p.beforeCost), roomCny: rounded(p.beforeCost, FX),
    calcStatus: p.gross == null ? '待补' + p.missing.join('、') : data.scenarios?.[r.asin] ? '已保存试算' : '按原库采购价',
  })
}

function profitCell(r) {
  const known = r.estimatedGross != null
  if (!known && r.roomUsd == null) return `<span class="estimateNone" title="${esc(r.calcStatus)}">待补费用</span>`
  const dollars = known ? r.estimatedGross : r.roomUsd
  const yuan = known ? r.estimatedGrossCny : r.roomCny
  const state = !known ? 'open' : dollars < 0 ? 'loss' : 'earned'
  const label = known ? '预估毛利润' : '未扣采购成本，仅显示可用空间'
  return `<span class="estimateCell ${state}" title="${label} · 点击商品填写成本">${!known ? '<em>未扣采购</em>' : ''}<b>${usd(dollars)}</b><small>¥${yuan.toFixed(2)}</small></span>`
}

const doubleGrowth = (r) => r.mom > 0 && r.yoy > 0
const radarPick = (r) => r.selection.blueOcean === true

async function load(force = false) {
  try {
    main.setAttribute('aria-busy', 'true')
    update(await api(force ? 'refresh' : 'workspace', force ? {} : null))
    $('#connection').textContent = '本地服务在线'
    $('#light').className = 'online'
    if (force) {
      render()
      notify(page === 'development' ? '已刷新开发清单' : '已重新读取工作库和本地关键词')
    } else route()
  } catch (e) {
    $('#connection').textContent = '本地数据未更新'
    $('#light').className = ''
    main.innerHTML =
      empty(e.message + '，请检查服务与工作库。', 'circle-alert') + `<center>${refreshBtn()}</center>`
  } finally {
    main.removeAttribute('aria-busy')
  }
}

function navigate(dest, preset = {}) {
  pendingRoute = preset
  if (location.hash === '#' + dest) route()
  else location.hash = dest
}

function route() {
  document.body.classList.remove('menushown')
  if (modal.open) modal.close()
  const [name, params] = location.hash.slice(1).split('?')
  page = Object.hasOwn(pages, name) ? name : 'home'
  activeBatch = page === 'products' ? new URLSearchParams(params).get('batch') || '' : ''
  const trend = new URLSearchParams(params).get('growth')
  const initial = {
    page: 1,
    growthFilter:
      page === 'products' && ['radarPass', 'sustained', 'emerging', 'monthly', 'all', 'year', 'unknown'].includes(trend) ? trend : '',
    query: '',
    status: page === 'products' ? 'match' : '',
    source: '',
    gate: '',
    field: '',
    asc: false,
  }
  filters = { ...initial, ...pendingRoute }
  pendingRoute = null
  if (page === 'favorites') focusTab = tables.find((t) => data[t].some((r) => isStar(t, r))) || 'sorftime'
  render()
  window.scrollTo(0, 0)
}
function nav() {
  const counts = { development: development.count(), favorites: data.favorites.length }
  $('#current').textContent = pages[page][0]
  document.title = pages[page][0] + ' · 蓝海选品'
  $('nav').innerHTML = Object.entries(pages)
    .map(([k, [name, ico]]) => {
      const title = { home: '工作空间', directions: '选品管理', settings: '系统' }[k]
      return `${title ? `<small>${title}</small>` : ''}
   <a href="#${k}" class="${k === page ? 'active' : ''}" title="${name}">${icon(ico, 19)}<span>${name}</span>
   ${k === 'sorftime' ? '<em>Sorftime</em>' : k === 'radar' ? '<em>MJJL</em>' : counts[k] ? `<em>${counts[k]}</em>` : ''}</a>`
    })
    .join('')
}
function render() {
  if (!data.meta) return
  observer.disconnect()
  nav()
  if (page === 'home') home()
  else if (page === 'settings') settings()
  else library()
}

const observer = new ResizeObserver(() => drawChart())
function drawChart() {
  const el = $('#trend')
  if (el && el.clientWidth) trend(el, days.slice(-period))
  const plot = $('#plot')
  if (plot && plot.clientWidth) {
    $('#point').innerHTML = ''
    opportunityPlot(plot, list, data.rules, (id) => {
      const [, r] = get(id)
      $('#point').innerHTML = `<button class="point" data-record="${id}">
      <strong>${esc(r.keyword)}</strong><small>${esc(r.name || r.month)}</small>
      <span>${badge(r.state)} ${icon('arrow-up-right', 16)}</span>
      <div>供需比 <b>${num(r.supplyDemandRatio)}</b></div>
      <div>点击集中度 <b>${pct(r.araClickRate)}</b></div>
      <div>月搜索量 <b>${num(r.searches)}</b></div>
    </button>`
    })
  }
}
function home() {
  const { directions: d, products: p, meta } = data
  const totals = Object.fromEntries(
    ['待复核', '通过', '避雷', '不通过'].map((s) => [s, d.filter((r) => stat(r) === s).length]),
  )
  const chartDays = days.slice(-11)
  const cards = [
    [
      '调研方向总数',
      d.length,
      'layers',
      '#3575fc',
      'directions',
      '',
      chartDays.map((x) => x.total),
      '按调研日新增',
    ],
    [
      '待复核方向',
      totals['待复核'],
      'clock-3',
      '#fa9c2b',
      'directions',
      '待复核',
      chartDays.map((x) => x.review),
      '按首次调研日统计待复核数量',
    ],
    [
      '已通过方向',
      totals['通过'],
      'circle-check',
      '#11b897',
      'directions',
      '通过',
      chartDays.map((x) => x.pass),
      '按首次调研日统计已通过数量',
    ],
    [
      '收录 ASIN',
      p.length,
      'package',
      '#8862f5',
      'products',
      '',
      Array.from(
        { length: 11 },
        (_, i) => p.filter((r) => r.price != null && Math.min(10, Math.floor(r.price / 4)) === i).length,
      ),
      '按售价分布，每 4 美元一组，末组含 40 美元以上',
    ],
  ]
  main.innerHTML =
    subhead(
      '选品总览' +
        `<small class="dateStamp">${icon('calendar-days', 14)} 工作库截至 ${fmtDay(meta.latestDate)}</small>`,
      '',
      refreshBtn() + button('sfLive','Sorftime 在线选品','search','btn primary') + exportBtn(),
    ) +
    `<div class="metrics">${cards
      .map(
        ([label, value, ico, color, dest, status, stats, tip], i) =>
          `<button class="card metric" style="--color:${color}" data-go="${dest}" data-status="${status}">
     <span class="metric-label"><i>${icon(ico, 19)}</i>${label}</span>
     <strong>${num(value)}</strong>${spark(stats, 'spark' + i, color, tip)}
   </button>`,
      )
      .join('')}</div>
 <div class="charts">
   <section class="card graph"><div class="sectiontop"><h2>方向调研趋势 ${hint('按首次查询日统计，日期轴仅显示有记录的调研日。待复核按工作库当前状态统计。')}</h2>
    ${select(
      'period',
      [
        [7, '最近 7 个调研日'],
        [14, '最近 14 个调研日'],
        [1000, '全部调研日'],
      ],
      period,
    )}</div>
    <div class="keys"><span><i></i>新增方向</span><span><i></i>待复核</span></div><div id="trend"></div></section>
   <section class="card graph"><div class="sectiontop"><h2>方向状态分布</h2><button class="icon" title="查看方向库" data-go="directions">${icon('arrow-up-right', 19)}</button></div>
    <div class="donut">${ring(['避雷', '待复核', '通过', '不通过'].map((s, i) => [s, totals[s], ['#397af7', '#ffb148', '#16bfa1', '#f0717a'][i]]))}</div>
   </section>
 </div>
 <section class="card overview-table"><div class="sectiontop tabs">
  <div>${[
    ['products', '入选新品'],
    ['directions', '近期方向'],
    ['sorftime', '蓝海线索'],
  ]
    .map(([t, s]) => `<button data-tab="${t}" class="${t === tab ? 'chosen' : ''}">${s}</button>`)
    .join('')}</div>
  <button class="textbtn" data-go="${tab}">查看全部 ${icon('arrow-right', 16)}</button></div><div id="results"></div>
 </section>
 <footer>工作库最近记录　${fmtDay(meta.latestDate)}　 · 　Sorftime 关键词　${num(data.sorftime.length)} 条</footer>`
  view = tab
  list = defaultOrder(view, view === 'products' ? data.products.filter(qualified) : data[view])
  $('#results').innerHTML = table(view, list.slice(0, 6), true)
  observer.disconnect()
  observer.observe($('#trend'))
  drawChart()
}

function defaultOrder(t, rows) {
  if (t === 'sorftime') return sortBy(sortBy(rows, 'newShare'), 'searches').sort((a,b) => a._order - b._order)
  if (t === 'radar') return sortBy(rows, 'supplyDemandRatio').sort((a, b) => a._order - b._order)
  if (t === 'directions') return sortBy(sortBy(rows, 'id'), 'date')
  const ranked = sortBy(rows, 'rank', true)
  return ranked.sort((a, b) => Number(radarPick(b)) - Number(radarPick(a)))
}

document.addEventListener(
  'error',
  (event) => {
    const img = event.target
    if (img instanceof HTMLImageElement && img.matches('.namecell img, .detailtop img')) {
      img.outerHTML = `<span class="packicon">${icon('package', 22)}</span>`
    }
  },
  true,
)

function productName(r) {
  return `<div class="namecell">${r.image ? `<img loading="lazy" referrerpolicy="no-referrer" src="${esc(r.image)}" alt="">` : `<span class="packicon">${icon('package', 22)}</span>`}<div><b title="${esc(r.name)}">${esc(r.name || r.keyword || r.asin)}</b><small>${esc(r.asin)}${r.keyword ? ' · ' + esc(r.keyword) : ''}</small></div></div>`
}
function titleCell(r) {
  return `<div class="namecell"><div><b>${esc(r.keyword)}</b><small>${esc(r.name || '—')}</small></div></div>`
}
const cols = {
  products: [
    ['name', '产品信息', productName],
    [
      'parentListed',
      '父体上架日期',
      (r) =>
        r.parentListed
          ? `<span class="when">${esc(fmtDay(r.parentListed))}<small>${r.ageMonths == null ? '时长待核实' : num(r.ageMonths) + ' 个月'}</small></span>`
          : '<span class="estimateNone">待核实</span>',
    ],
    ['price', '售价', (r) => usd(r.price)],
    ['starRating', '星级', r => r.starRating == null ? '<span class="estimateNone">待核</span>'
      : `<span class="when${r.starRating < 3.5 ? ' overLimit' : ''}" title="在售 ASIN · ${esc(r.ratingDate || '日期待核')}">${num(r.starRating)} ★</span>`],
    ['newShare', '新品数占比', r => r.sfMarket
      ? `<span class="when ${r.newShare > data.sfRules.minShare ? 'sfHigh' : ''}" title="Sorftime · 数量占比与销量占比">${pct(r.newShare)}<small>销量 ${pct(r.newSalesShare)}</small></span>`
      : '<span class="estimateNone">待核</span>'],
    [
      'familySales',
      '父体月销',
      (r) =>
        `<span class="when">${num(r.familySales)}<small>${esc(r.familySales == null ? '待补数据' : r.salesMonth || '月份待核')}</small></span>`,
    ],
    ['variations', '变体数', (r) => num(r.variations)],
    [
      'parentReviewCount',
      '父体评分数',
      (r) =>
        r.parentReviewCount == null
          ? '<span class="estimateNone">待核实</span>'
          : `<span class="when${r.parentReviewCount > data.profile.maxParentReviews ? ' overLimit' : ''}" title="${parentCountNote}">${num(r.parentReviewCount)}<small>Ratings</small></span>`,
    ],
    ['estimatedGross', '预估毛利润', profitCell],
    ['estimatedMargin', '毛利率', (r) => r.estimatedMargin == null
      ? `<span class="estimateNone" title="${esc(r.calcStatus)}">${r.roomUsd != null ? '待核价' : '—'}</span>`
      : `<strong class="delta ${r.estimatedMargin < 0 ? 'down' : 'up'}">${r.estimatedMargin.toFixed(2)}%</strong>`],
    ['quarterGrowth', '近3月环比', r => growthCell(r.quarterGrowth)],
    ['quarterYoY', '近3月同比', r => r.selection.emerging && r.quarterYoY == null
      ? `<span class="estimateNone" title="${esc(r.trafficReason)}">新词 · ${r.selection.windowMonths}个月</span>` : growthCell(r.quarterYoY)],
    ['annual', '全年同比', (r) => growthCell(r.annual)],
    [
      'decision',
      '新品筛选',
      (r) =>
        `<span title="${esc(r.reason)}">${badge(radarPick(r) ? '蓝海优选' : r.decision)}</span>` +
        (r.market
          ? `<small title="${esc(r.marketReason)}" class="marketStatus ${r.market.state === '优先复核' ? 'marketPass' : ''}">${r.sfMarket ? 'Sorftime' : '历史'} · ${r.marketResult}</small>`
          : ''),
    ],
  ],
  directions: [
    ['keyword', '选品方向', titleCell],
    ['searchVolume', '月搜索量', (r) => num(r.searchVolume)],
    ['newShare', '新品数占比', (r) => pct(r.newShare)],
    ['source', '数据源', (r) => esc(r.source)],
    ['date', '最近查询', (r) => fmtDay(r.date)],
    ['status', '复查状态', (r) => badge(r.status)],
  ],
  sorftime: [
    ['keyword', '关键词', titleCell],
    ['searches', '月搜索量', r => num(r.searches)],
    ['newShare', '新品数占比', r => `<b class="${r.newShare > data.sfRules.minShare ? 'sfHigh' : ''}" title="${sf.scopeLabel(r)}">${pct(r.newShare)}</b>`],
    ['newSalesShare', '新品销量占比', r => pct(r.newSalesShare)],
    ['top3SalesShare', '前三商品销量占比', r => pct(r.top3SalesShare)],
    ['avgPrice', '均价', r => usd(r.avgPrice)],
    ['date', '查询日期', r => `<span class="when">${esc(fmtDay(r.date))}<small>${sf.scopeLabel(r)}</small></span>`],
    ['_order', '筛选结果', r => `<span title="${esc(r.reason)}">${badge(r.state)}</span>`],
  ],
  radar: [
    ['keyword', '关键词', titleCell],
    ['searches', '月搜索量', (r) => num(r.searches)],
    ['supplyDemandRatio', '供需比', (r) => `<strong class="ratio">${num(r.supplyDemandRatio)}</strong>`],
    ['araClickRate', '点击集中度', (r) => pct(r.araClickRate)],
    ['avgPrice', '均价', (r) => usd(r.avgPrice)],
    ['_order', '筛选结果', (r) => badge(r.state)],
  ],
}

function table(t, rows, compact = false) {
  if (!rows.length)
    return empty(
      page === 'favorites' && !filters.query
        ? '暂无符合条件的收藏，点击记录旁的星标即可收藏。'
        : '没有匹配记录，试试调整搜索词或筛选条件。',
      'scan-search',
    )

  const selected = compact
    ? { products: 'rank', directions: 'date', radar: 'supplyDemandRatio', sorftime: 'searches' }[t]
    : filters.field
  return `<div class="tablewrap"><table class="${t}"><thead><tr>${cols[t]
    .map(
      ([field, label]) =>
        `<th data-field="${field}"${selected === field && !compact ? ` aria-sort="${filters.asc ? 'ascending' : 'descending'}"` : ''}><button data-sort="${field}" title="按${label}排序">${label}${selected === field ? icon(!compact && filters.asc ? 'arrow-up' : 'arrow-down', 14) : compact ? '' : icon('chevrons-up-down', 13)}</button></th>`,
    )
    .join('')}<th>操作</th></tr></thead>
   <tbody>${rows.map((r) => `<tr data-record="${idOf(t, r)}" tabindex="0">${cols[t].map(([field, label, render]) => `<td data-field="${field}" data-label="${label}">${render(r)}</td>`).join('')}<td><div class="cell-actions">${star(t, r)}<button class="icon" title="查看详情" aria-label="查看详情">${icon('chevron-right', 17)}</button></div></td></tr>`).join('')}</tbody></table></div>`
}

const ruleFields = [
  ['minSearch', '月搜索量 >'],
  ['minRatio', '供需比 ≥'],
  ['maxClick', '点击集中度 ≤ (%)'],
  ['minPrice', '均价下限 ($)'],
  ['maxPrice', '均价上限 ($)'],
]
const describeRules = () =>
  `月搜索量 > ${num(data.rules.minSearch)}　供需比 ≥ ${num(data.rules.minRatio)}　点击集中度 ≤ ${pct(data.rules.maxClick)}　均价 ${usd(data.rules.minPrice)} – ${usd(data.rules.maxPrice)}`
// 批次由地址栏控制。搜索、重置和切换状态时，卡片、图表与列表仍来自同一批原始记录。
function scopedRows() {
  return activeBatch ? data.products.filter((r) => r.batch === activeBatch) : data[view]
}
function batchPicker() {
  const batches = new Map()
  for (const { batch, importedAt } of data.products) {
    if (!batch) continue
    const time = Date.parse(importedAt) || 0
    if (time >= (batches.get(batch) ?? 0)) {
      batches.delete(batch)
      batches.set(batch, time)
    }
  }
  if (!batches.size && !activeBatch) return ''
  const sorted = [...batches].reverse().sort((a, b) => b[1] - a[1])
  const options = [['', '全部批次'], ...sorted.map(([id]) => [id, id])]
  if (activeBatch && !batches.has(activeBatch)) options.push([activeBatch, '未找到此批次'])
  const link = activeBatch
    ? '<a href="#products" class="textbtn">返回全部批次</a>'
    : `<a href="#products?batch=${encodeURIComponent(sorted[0][0])}" class="textbtn">查看最新批次</a>`
  return `<span class="batchPicker"><label class="select">${icon('layers', 15)}
    <select id="batchFilter" aria-label="选择导入批次">${opt(options, activeBatch)}</select>
    ${icon('chevron-down', 14)}</label>${link}</span>`
}
function resultsPanel() {
  const products = productList()
  const sizePicker = products
    ? `<div class="pageSizes" role="group" aria-label="每页产品数量">每页
        <div>${pageSizes.map(size => `<label>
          <input type="radio" name="productPageSize" value="${size}" aria-label="每页 ${size} 条" ${size === productPageSize ? 'checked' : ''}>
          <b>${size}</b></label>`).join('')}</div>条
      </div>`
    : ''
  return `<div${products ? ' class="productResults"' : ''}>
    <div id="results"${products ? ` role="region" aria-label="${pages[page][0]}结果" tabindex="0"` : ''}></div>
    <div id="pager">
      <span id="pageRange" role="status"></span>${sizePicker}
      <div id="pageNav" role="group" aria-label="翻页"></div>
    </div>
  </div>`
}

function library() {
  if (page === 'development') {
    view = 'products'
    main.innerHTML = subhead('确定开发', '点击产品查看供应链，每款产品最多可添加 3 家供应商。',
      refreshBtn() + button('addDevelopment', '添加产品', 'plus', 'btn primary')) +
      development.library(filters, resultsPanel())
    renderList()
    return
  }
  const fav = page === 'favorites'
  view = fav ? focusTab : page
  const rows = scopedRows()
  const options = [...new Set(rows.map((r) => sourceLabel(view, r)).filter(Boolean))]
    .sort()
    .reverse()
  const statusList = radarView(view) ? states : [...new Set(rows.map(stat))]
  const subtitles = {
    sorftime: `Sorftime 美国站 · 搜索结果新品占比 · 已比对 ${num(data.meta.historyCount)} 个历史词`,
    radar: `卖家精灵关键词快照 · 最近统计月 ${options[0] || '待补'} · 已比对 ${num(data.meta.historyCount)} 个历史词`,
    directions: '保留工作库原始复查状态，可按两套历史门槛回看 Sorftime 数据。',
    products:
      `评估日 ${data.asOf}　·　父体销量与搜索趋势截至 ${data.salesPeriod}　·　` +
      (activeBatch
        ? `本批共 ${num(rows.length)} 款` +
          (rows.some((r) => r.market)
            ? `　·　${rows.filter(radarPick).length} 款蓝海优选`
            : '')
        : `工作库 ${data.meta.productCount} 款，另有 ${rows.length - data.meta.productCount} 款本地候选`),
    favorites: '星标保存在本机，可在详情页取消收藏。',
  }
  const tools =
    page === 'products'
      ? button('profile', '筛选条件', 'sliders-horizontal') +
        button('export', '导出', 'download') +
        button('offers', '导入商品与趋势', 'upload', 'btn primary')
      : page === 'sorftime'
        ? button('sfRules', '调整门槛', 'sliders-horizontal') + button('export', '导出', 'download') +
          button('sfImport', '导入', 'upload') + button('sfLive', '在线选品', 'search', 'btn primary')
      : page === 'radar'
        ? button('rules', '调整门槛', 'sliders-horizontal') +
          button('export', '导出', 'download') +
          button('legacyImport', '导入历史数据', 'upload')
        : refreshBtn() + exportBtn()
  main.innerHTML =
    subhead(pages[page][0] + (page === 'products' ? batchPicker() : ''), subtitles[page], tools) +
    (page === 'products' ? productPanel({ ...data, products: rows }, filters.status, productTools) : '') +
    (radarView(page)
      ? `<div class="card radarbox"><div class="summary">${['', ...states]
          .map(
            (s, i) =>
              `<button data-state="${s}" class="${filters.status === s ? 'picked' : ''}">${s || '全部线索'}<b>${num(s ? rows.filter((r) => r.state === s).length : rows.length)}</b></button>`,
          )
          .join(
            '',
          )}</div><div class="rulesline">${icon('list-filter', 17)}<span>${page === 'sorftime' ? sf.thresholds(data.sfRules) : describeRules()}</span><button class="textbtn" data-do="batchQuery">生成 Sorftime 查询 ${icon('arrow-up-right', 15)}</button></div></div>`
      : '') +
    (page === 'sorftime' ? sf.summary(data, {...productTools,pct}) : '') +
    (page === 'radar'
      ? `<section class="card plotcard">
   <div class="sectiontop"><h2>供需比与点击集中度 ${hint('横轴为点击集中度，越靠左越分散。纵轴为供需比，使用平方根刻度。浅绿色区满足这两项门槛，圆点越大表示搜索量越高。点击圆点查看详情。')}</h2>
   <div class="keys"><span><i></i>优先复核</span><span><i></i>风险待核</span><span><i></i>其他</span></div></div>
   <div class="plotinner"><div id="plot"></div><div id="point"></div></div>
   <small>横轴为点击集中度，纵轴为供需比。圆点越大，月搜索量越高。</small>
 </section>`
      : '') +
    `<section class="card library">
  ${fav ? `<div class="sectiontop tabs"><div>${tables.map((t) => `<button data-tab="${t}" class="${focusTab === t ? 'chosen' : ''}">${pages[t][0]} (${data[t].filter((r) => isStar(t, r)).length})</button>`).join('')}</div></div>` : ''}
  <div class="filters"><label class="input">${icon('search', 16)}<input type="search" id="query" placeholder="${view === 'products' ? '搜索父子 ASIN、产品或关键词' : '搜索关键词、中文名或类目'}" value="${esc(filters.query)}"></label>
  ${
    page === 'products'
      ? select(
          'ageBand',
          [
            ['', '父体上架时间'],
            ['recent', `父体近 ${data.profile.preferred} 个月上架`],
            ['year', `父体近 ${data.profile.months} 个月上架`],
          ],
          filters.ageBand,
        ) +
        select(
          'growthFilter',
          [
            ['', '全部趋势'],
            ['radarPass', '蓝海优选 · 主词整体增长'],
            ['sustained', '成熟词持续增长'],
            ['emerging', '新词增长'],
            ['all', '近3月环比、同比及全年增长'],
            ['monthly', '仅看单月环比与同比增长'],
            ['year', '全年增长'],
            ['unknown', '趋势缺项'],
          ],
          filters.growthFilter,
        )
      : !radarView(page)
        ? select('status', [['', '全部状态'], ...statusList.map((s) => [s, s])], filters.status)
        : ''
  }
  ${select('source', [['', view === 'sorftime' ? '全部日期' : view === 'radar' ? '全部月份' : '全部来源'], ...options.map((s) => [s, s])], filters.source)}
  ${
    view === 'directions'
      ? select(
          'gate',
          [
            ['', '全部历史记录'],
            ['default', 'V5.0 · >1,000 / >15%'],
            ['oct', '10 月批次 · >3,000 / >12%'],
            ['missing', '缺少可比数据'],
          ],
          filters.gate,
        )
      : ''
  }
  <button class="textbtn" data-do="reset">${icon('rotate-cw', 14)} 重置</button><span id="count"></span></div>
  ${resultsPanel()}</section>
  <footer>${view === 'sorftime' ? sf.scopeNote + ' 月搜索量取近 30 天，完整月趋势在商品详情中另算。' : view === 'radar' ? '关键词均价只辅助发现线索。按父体上架日期、评分数、月销量和变体数筛选，再核对在售规格的售价与包装尺寸。' : view === 'directions' ? '门槛回看仅比较 Sorftime 月搜索量和前三页近 3 个月新品数占比，剔除已避雷和不通过项。' : parentCountNote + '每个父 ASIN 仅保留一款达标规格。符合硬条件包含优先复核。优先复核需父体在优先期限内上架。近 3 月环比比较最近和此前各 3 个完整月的搜索量合计，单月波动不决定入选。核心词增长不等于商品销量增长。点击行查看证据和利润试算。'}</footer>`
  renderList()
  observer.disconnect()
  if ($('#plot')) observer.observe($('#plot'))
}
function renderList({ keepScroll = false } = {}) {
  const { query, status, source, gate, field, asc } = filters
  list = scopedRows().filter((r) => {
    if (page === 'development') return development.matches(r, filters)
    if (page === 'favorites' && !isStar(view, r)) return false
    if (query && !r._search.includes(clean(query))) return false
    if (page === 'products') {
      if (status === 'match' ? !qualified(r) : status && r.decision !== status) return false
      if (filters.ageBand === 'recent' && (!r.parentListed || !r.selection.recent)) return false
      if (filters.ageBand === 'year' && (!r.parentListed || r.ageMonths == null || r.ageMonths > data.profile.months))
        return false
      if (filters.growthFilter === 'all' && ![r.quarterGrowth, r.quarterYoY, r.annual].every(n => n > 0)) return false
      if (filters.growthFilter === 'sustained' && r.trafficState !== '持续增长') return false
      if (filters.growthFilter === 'emerging' && r.trafficState !== '新词增长') return false
      if (filters.growthFilter === 'monthly' && !doubleGrowth(r)) return false
      if (filters.growthFilter === 'radarPass' && !radarPick(r)) return false
      if (filters.growthFilter === 'year' && !(r.annual > 0)) return false
      if (filters.growthFilter === 'unknown' && r.trafficState !== '待补数据') return false
    } else if (status && stat(r) !== status) return false
    if (source && sourceLabel(view, r) !== source) return false
    if (gate) {
      const complete = r.searchVolume != null && r.newShare != null && r.source === 'Sorftime'
      if (gate === 'missing') return !complete
      if (!complete || ['避雷', '不通过'].includes(r.status)) return false
      return gate === 'default'
        ? r.searchVolume > 1000 && r.newShare > 15
        : r.searchVolume > 3000 && r.newShare > 12
    }
    return true
  })
  list = field ? sortBy(list, field, asc) : defaultOrder(view, list)
  if ($('#featured'))
    $('#featured').innerHTML = feature(
      list.find((r) => Object.keys(r.searchHistory || {}).length),
      data.salesPeriod,
      productTools,
    )
  const size = productList() ? productPageSize : pageSizes[0]
  const range = pageRange(list.length, filters.page, size)
  filters.page = range.page
  const results = $('#results')
  const visibleRows = list.slice(range.start, range.end)
  results.innerHTML = page === 'development'
    ? development.results(visibleRows, filters)
    : page === 'products' && !list.length
      ? activeBatch && !data.products.some((r) => r.batch === activeBatch)
        ? empty('未找到这个批次，请确认商品已导入或切换批次。')
        : empty('没有匹配的新品。可查看全部 ASIN、补录最新完整月数据或调整条件。') +
          `<div class="noHits"><button class="textbtn" data-do="reset">查看${activeBatch ? '本批' : ''}全部 ASIN</button></div>`
      : table(view, visibleRows)
  if (!keepScroll) results.scrollTop = 0
  $('#count').textContent = '共 ' + num(list.length) + ' 条'
  drawChart()
  $('#pageRange').textContent = `${list.length ? num(range.start + 1) : 0} – ${num(range.end)} / ${num(list.length)} 条`
  $('#pageNav').innerHTML = `
    <button class="icon" aria-label="上一页" data-page="${range.page - 1}" ${range.page === 1 ? 'disabled' : ''}>${icon('chevron-left')}</button>
    ${range.page} / ${range.pages}
    <button class="icon" aria-label="下一页" data-page="${range.page + 1}" ${range.page === range.pages ? 'disabled' : ''}>${icon('chevron-right')}</button>`
}

function settings() {
  const m = data.meta
  main.innerHTML =
    subhead(
      '数据与规则',
      '本地读取工作库，筛选偏好和新增关键词独立保存在本机。',
      refreshBtn() + button('sfLive','Sorftime 在线选品','search','btn primary'),
    ) +
    `<div class="settings">
 <article class="card"><h2>${icon('database')} 数据连接</h2>
 ${detailGrid([
   ['方向库', num(data.directions.length) + ' 条'],
   ['产品库', num(data.products.length) + ' 条'],
   ['内嵌商品图', num(m.photoCount) + ' 张'],
   ['查重词条', num(m.historyCount)],
   ['工作库最新记录', fmtDay(m.latestDate)],
   ['本地读取时间', m.loadedAt.slice(0, 19).replace('T', ' ')],
 ])}
 <p>${esc(m.file)}<br>按实际列名读取「共享查重数据库」和「产品库_ASIN模板」，合并历史检索词表。未读取旧模板或镜像表。</p></article>
 <article class="card"><h2>${icon('radar')} Sorftime · 美国站</h2>
 <p>已保存 ${num(data.sorftime.length)} 条关键词快照。使用本机更新的 Sorftime MCP 链接，在线查询消耗账户积分，刷新工作库不查接口。</p>
 <p>${sf.thresholds(data.sfRules)}。${sf.scopeNote}</p>
 <div class="actions">${button('sfRules','调整门槛','sliders-horizontal') + button('sfLive','在线选品与测试','scan-search')}</div></article>
 <article class="card"><h2>${icon('compass')} 方向与历史数据</h2>
 <p>历史方向库保留 Sorftime 前三页近 3 个月新品数占比。旧卖家精灵记录可在历史雷达查看，不参与 Sorftime 新品占比和搜索趋势的计算。</p>
 <p>蓝海优选要求在售商品至少 3.5 星、父体和规格达标、Sorftime 关键词通过，且反查主词持续增长或为增长新词。关键词未标明统计月时，使用本月查询的最新快照。</p>
 <div class="actions">${button('batchQuery','生成 Sorftime 查询','copy')}</div></article>
 <article class="card"><h2>${icon('calculator')} 新品选品与利润复核</h2>
 <p>${profileText(data.profile)}。按上一个完整月的父体销量和同父体变体总数筛选。${parentCountNote}子体上架日期仅供参考。每个父 ASIN 仅保留排名最高的达标规格。</p>
 <p>另按 V4.1 复核采购前剩余率是否大于 40%。采购前剩余金额为售价减去 FBA、佣金、退货预留和头程。未扣采购、广告及仓储。</p>
 <p>单件毛利润按 1 美元兑 ${FX} 元人民币换算。收入扣除采购、头程、其他商品成本、佣金、FBA 及仓储费用后为毛利润。营销和退货预留单列。无采购报价时只展示未扣采购的空间。保存的试算按 ASIN 保留在本机，不改变新品筛选和原工作簿。</p></article></div>`
}

function dialog(title, content, type = '') {
  modal.className = type
  modal.innerHTML = `<div class="modalhead"><h2>${title}</h2><button class="icon" aria-label="关闭" data-do="close">${icon('x', 20)}</button></div><div class="modalbody">${content}</div><div id="message" role="status"></div>`
  if (!modal.open) modal.showModal()
  modal.scrollTop = 0
}
function detailGrid(pairs) {
  return `<dl>${pairs.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v == null || v === '' ? '—' : v)}</dd></div>`).join('')}</dl>`
}
const block = (title, text) => (text ? `<h3>${title}</h3><p>${esc(text)}</p>` : '')
function detail(id) {
  activeRecord = id
  const [t, r] = get(id)
  const prod = t === 'products',
    rad = t === 'radar'
  let html = `<div class="detailtop">${prod && r.image ? `<img referrerpolicy="no-referrer" src="${esc(r.image)}" alt="">` : ''}<div><h2>${esc(prod ? r.name || r.asin : r.keyword)}</h2><p>${esc(prod ? r.asin : r.name)}</p>${badge(r.decision || r.state || r.status)}</div>${star(t, r)}</div>`
  if (prod) {
    html +=
      '<div id="developmentPanel"></div>' +
      profitPanel() +
      block('新品筛选依据', r.reason) +
      `<p>${parentCountNote}仅按父体上架日期判断新品，缺少父体证据时留待核实。</p>` +
      (r.sfMarket ? sfDetail(r.sfMarket) : r.market
        ? block(`历史雷达 · ${r.marketResult} · ${r.salesMonth}`, r.marketReason) +
          detailGrid([
            ['核心词月搜索量', num(r.marketSearches)],
            ['供需比', num(r.supplyDemandRatio)],
            ['点击集中度', pct(r.araClickRate)],
            ['关键词均价', usd(r.market.avgPrice)],
            ['PPC 竞价', usd(r.market.bid)],
          ])
        : '') +
      (r.previous ? block('历史批次对照', `${r.previous.source} · ${r.previous.batch || '工作库'} · ${r.previous.salesMonth || '月份待核'} ${r.previous.salesScope === 'family' ? '父体' : '其他口径'}销量 ${num(r.previous.sales)}。当前使用 Sorftime 重新核验。`) : '') +
      (r.batch ? block('开发备注', r.note) : '') +
      `<h3>核心词 · ${esc(r.keyword || '待核实')}</h3>
      ${trendSummary(r, data.salesPeriod, num)}
      ${timeline(r, data.salesPeriod, true)}
      <p><b>${esc(r.trafficState)}</b> · ${esc(r.trafficReason)}</p>
      <p>最近 3 个月合计 <b>${num(r.quarterSearches)}</b>，前 3 个月 <b>${num(r.prevQuarterSearches)}</b>，去年同期 <b>${num(r.yearAgoSearches)}</b>。全年同比比较连续两年各 12 个完整月。缺月或基数为零时显示「—」。</p>
      <p>近 ${num(r.trendMonths)} 个月拟合增量 ${r.trendSlope == null ? "—" : num(Math.round(r.trendSlope)) + " 次/月"}。单月参考　环比 ${growthCell(r.mom)}　同月同比 ${growthCell(r.yoy)}</p>` +
      detailGrid([
        ['在售星级', r.starRating == null ? '待核实' : num(r.starRating) + ' ★'],
        ['星级核验日', r.ratingDate || '—'],
        ['核实主引流词', r.trafficKeyword || '待反查'],
        ['自然位置', r.trafficPage && r.trafficRank ? `第 ${r.trafficPage} 页 · 第 ${r.trafficRank} 位` : '待核实'],
        ['自然曝光日', r.trafficDate || '—'],
        ['首次正搜索月（可见历史）', r.firstSearchMonth || '—'],
        ['父体上架日期', r.parentListed || '待核实'],
        ['父体上架时长', r.parentListed && r.ageMonths != null ? num(r.ageMonths) + ' 个月' : '待核实'],
        ['在售子体上架日期（仅参考）', r.listed || '—'],
        ['父体评分数（Ratings）', r.parentReviewCount == null ? '待核实' : num(r.parentReviewCount)],
        ['父 ASIN', r.parent || '待核实'],
        ['变体数', r.variations == null ? '待核实' : num(r.variations) + ' 个'],
        ['父体月销量', r.familySales == null ? '待核实' : num(r.familySales) + ' 件'],
        ['父体销量月份', r.salesScope === 'family' ? r.salesMonth : null],
        ['参考售价', usd(r.price)],
        ['原库状态', r.historyStatus],
        ...(r.otherSales == null
          ? []
          : [
              [r.salesScope === 'asin' ? '子体月销（仅参考）' : '历史销量（口径待核）', num(r.otherSales)],
              ['参考销量月份', r.salesMonth],
            ]),
        ['FBA 费用', usd(r.fba)],
        ['原库采购价', r.cost ? '¥' + num(r.cost) : '待核价'],
        ...(r.grossMargin == null && r.netMargin == null ? [] :
          [['原库采购后毛利率', pct(r.grossMargin)], ['原库预计净利率', pct(r.netMargin)]]),
        ['包装尺寸 (cm)', r.dimensions.map(num).join(' × ')],
        ['包装实重 (g，仅供试算)', r.weight > 0 ? num(r.weight * 1000) : '—'],
        ['来源', r.origin + ' · ' + r.source],
        ...(r.batch ? [['导入批次', r.batch]] : []),
        ['证据日期', r.date],
      ]) +
      referenceRoom(r) +
      (r.batch ? '' : block('开发备注', r.note)) +
      block('数据来源及核验记录', r.evidence)
  } else if (t === 'sorftime') {
    html += sfDetail(r) + block('当前门槛', sf.thresholds(data.sfRules)) +
      block('类目', r.category) +
      `<div class="actions">${button('copyKey','复制关键词','copy')}${button('sfAgain','在线查商品','search','btn primary')}</div>`
    const linked = data.products.filter(p => p.source === 'Sorftime' && clean(p.keyword) === clean(r.keyword))
    if (linked.length)
      html += '<h3>同词商品</h3>' + linked.map(p => `<button class="result" data-record="products:${p._index}">${productName(p)}${badge(radarPick(p) ? '蓝海优选' : p.decision)}</button>`).join('')
  } else if (rad) {
    html +=
      detailGrid([
        ['月搜索量', num(r.searches)],
        ['商品数', num(r.products)],
        ['供需比', num(r.supplyDemandRatio)],
        ['点击集中度', pct(r.araClickRate)],
        ['均价', usd(r.avgPrice)],
        ['PPC 竞价', usd(r.bid)],
        ['月购买量', num(r.purchases)],
        ['近 3 个月搜索增长率', pct(r.growth)],
        ['平均评分数', num(r.avgRatings)],
        ['统计月份', r.month],
        ['来源', 'MJJL · ' + r.sample],
      ]) +
      block('筛选依据', r.reason) +
      block('筛选门槛', describeRules()) +
      block('相关类目', r.category) +
      block(
        '后续核查',
        r.state === '优先复核'
          ? '用 Sorftime 重新核实关键词新品占比与父体证据。历史雷达数据仅作对照。'
          : '先处理当前筛选提示，历史重复与排除项不建议追加查询。',
      ) +
      `<div class="actions">${button('copyKey', '复制关键词', 'copy')}${r.state === '优先复核' ? button('verify', '生成 ASIN 复核指令', 'scan-search', 'btn primary') : ''}</div>`
  } else {
    html +=
      detailGrid([
        ['月搜索量', num(r.searchVolume)],
        ['近 3 个月新品数占比', pct(r.newShare)],
        ['首次查询', r.firstDate],
        ['最近查询', r.date],
        ['数据来源', r.source],
        ['历史编号', r.id],
      ]) +
      block('最近结果', r.result) +
      block('结论摘要', r.reason) +
      block('标准方向键', r.key) +
      block('来源脚本', r.script) +
      block('备注', r.note)
    const related = data.products.filter(
      (p) => clean(p.key) === clean(r.key) || clean(p.keyword) === clean(r.keyword),
    )
    if (related.length)
      html +=
        `<h3>关联产品</h3>` +
        related
          .map(
            (p) => `<button class="result" data-record="${idOf('products', p)}">${productName(p)}</button>`,
          )
          .join('')
    html += button('copyKey', '复制关键词', 'copy')
  }
  dialog(prod ? '产品详情' : t === 'sorftime' ? 'Sorftime 关键词' : rad ? '历史线索' : '方向详情', html, 'drawer')
  if (!prod) return
  development.bind($('#developmentPanel'), r)
  bindProfit(r, data.meta, data.scenarios?.[r.asin] || {}, async overrides => {
    update(await api('scenario', { asin: r.asin, overrides }))
    if (page === 'home') home()
    else if ($('#results')) renderList({ keepScroll: true })
  })
}

function referenceRoom(r) {
  const m = data.meta
  const inputs = defaults(r, m)
  const p = calc(inputs)
  if (p.beforeCost == null || p.afterSale == null) return block('V4.1 采购前复核', '原始费用或包装数据不足，暂无法复核。')
  const left = p.beforeCost - p.afterSale
  return '<h3>V4.1 采购前复核 · 原始数据</h3>' + detailGrid([
    ['单件采购前剩余金额', usd(left) + ' / ¥' + (left * FX).toFixed(2)],
    ['采购前剩余率', (100 * left / r.price).toFixed(2) + '%'],
  ]) + `<p>按参考售价、原始 FBA、头程 ¥${num(m.freightRate)}/kg、佣金 ${pct(m.commissionRate)} 和退货预留 ${pct(m.returnRate)} 复核。汇率 ${FX}，未扣采购、广告及仓储。上方自定义试算不影响此项。</p>`
}

function rulesDialog() {
  dialog(
    '调整蓝海筛选门槛',
    `<p>仅重算 MJJL 关键词，历史查重与排除规则始终生效。设置保存在本机。</p><form id="rulesForm"><div class="fields">
 ${ruleFields.map(([k, l]) => `<label>${l}<input type="number" required step="any" min="0" max="${k === 'maxClick' ? 100 : 1000000000}" name="${k}" value="${data.rules[k]}"></label>`).join('')}</div>
 <div class="submit"><button type="button" class="textbtn" data-do="defaults">恢复默认值</button><button class="btn primary">应用并重新筛选</button></div></form>`,
  )
}
function sfDetail(r) {
  return block('Sorftime · ' + r.state, r.reason) + detailGrid([
    ['新品数占比', pct(r.newShare)], ['新品销量占比', pct(r.newSalesShare)],
    [r.scope === 'results' && !r.month ? '近 30 天搜索量' : '月搜索量', num(r.searches)],
    ['前三商品销量占比', pct(r.top3SalesShare)], ['均价', usd(r.avgPrice)], ['口径', sf.scopeLabel(r)],
    ['查询日期', r.date], ['统计月份', r.month || '未指定'],
  ]) + (r.scope === 'results' ? block('数据说明',sf.scopeNote) : '')
}

function online(word = '') {
  sf.liveDialog(word, { $, dialog, api, esc, num, button, usd, notify,
    preview: async (res, keyword) => {
      importKind = 'sfPack'
      lastWord = keyword
      upload = JSON.stringify(res)
      await preview()
    }
  })
}

function verifyDialog(general = false) {
  const query = batchInstructions(data, general ? null : get(activeRecord)[1].keyword)
  dialog(
    'ASIN 复核指令',
    `<p>在已连接 Sorftime 的 Codex 会话中执行。也可以直接使用工作台的在线选品。</p><textarea id="ask" readonly>${esc(query)}</textarea>
 <div class="submit">${general ? button('offers', '导入商品与趋势', 'upload') : button('returnDetail', '返回详情')}${button('copyAsk', '复制指令', 'copy', 'btn primary')}</div>`,
  )
}

function profileDialog() {
  const inputs = profileFields
    .map(
      ([k, label]) =>
        `<label>${label}<input type="number" min="${k === 'maxPrice' ? minOfferPrice : ['minSales', 'maxVariations', 'maxParentReviews'].includes(k) ? 0 : ['months', 'preferred'].includes(k) ? 1 : 0.001}" step="${['months', 'preferred', 'minSales', 'maxVariations', 'maxParentReviews'].includes(k) ? '1' : 'any'}" required name="${k}" value="${data.profile[k]}"></label>`,
    )
    .join('')
  dialog(
    '新品筛选条件',
    `<p>按上海当地日期回推日历月，以父体首次上架日判断新品。销量取 ${data.salesPeriod} 父 ASIN 的完整月估算量，变体数统计该父体下全部规格。${parentCountNote}售价和包装尺寸按在售规格判断。售价下限固定为 $${minOfferPrice}，含上下限。</p><form id="profileForm"><div class="fields">${inputs}</div>
  <p>在售商品至少 3.5 星。主词看半年走势、近 3 个月合计与前期及去年同期对比，全年同比下滑时排除。新词至少需连续 3 个完整月。缺少必要证据时待核，单月回调可以入选。</p>
  <div class="submit"><button type="button" class="textbtn" data-do="profileDefaults">恢复默认值</button><button class="btn primary">保存并筛选</button></div></form>`,
  )
}

function importDialog() {
  if (importKind === 'sorftime') return dialog('导入 Sorftime 关键词',
    `<p>支持美国站 keyword_detail JSON、标准化记录和 UTF-8 CSV。${sf.scopeNote}</p>
    <input id="file" type="file" accept=".json,.csv,.txt,.tsv"><textarea id="raw" placeholder="${sf.headers}">${esc(upload)}</textarea>
    <p>百分比填写百分点，15 代表 15%。缺字段保留待补，不使用类目 Top 100 代替。</p>
    <div class="submit">${button('sfTemplate','下载 CSV 表头','download')}${button('preview','预览并查重','scan-search','btn primary')}</div>`)
  if (importKind !== 'radar') {
    const offers = importKind === 'sfOffers'
    return dialog(
      '导入商品与趋势',
      `<div class="tabs sectiontop"><div><button data-do="offers" class="${offers ? 'chosen' : ''}">ASIN 商品</button><button data-do="trends" class="${!offers ? 'chosen' : ''}">核心词月搜索量</button></div></div>
     <p>${offers ? '导入 Sorftime US 商品的标准化 JSON 或 CSV。父体上架日期、评分数与上个完整月销量均须来自父体本身。缺失留空，不能使用子体或滚动销量替代。' : '导入 Sorftime 的逐月搜索量 CSV 或标准化记录数组。同一核心词按月份匹配，全年同比需要连续 24 个月。'}</p>
     <input id="file" type="file" accept=".json,.csv,.txt,.tsv"><textarea id="raw" placeholder="${offers ? offerHeaders : seriesHeaders}">${esc(upload)}</textarea>
     <p>每批最多 2,000 行。确认后仅更新工作台本地记录，不改动 Excel。</p>
     <div class="submit">${button('offerTemplate', '下载 CSV 表头', 'download')}${button('preview', '预览并查重', 'scan-search', 'btn primary')}</div>`,
    )
  }
  dialog(
    '导入 MJJL 关键词',
    `<p>选择美国站 keyword_batch_info 的 JSON 或 UTF-8 CSV，也可直接粘贴。未标站点按美国站处理。单批最多 2,000 条。</p>
 <input id="file" type="file" accept=".json,.csv,.txt,.tsv">
 <textarea id="raw" placeholder="粘贴 data.items、JSON 数组或带表头的 CSV…">${esc(upload)}</textarea>
 <p>中文点击集中度按百分数填写，例如 25%。英文接口字段 araClickRate 按小数读取，例如 0.25。缺少月份或必要指标将标记待补。</p>
 <div class="submit">${button('template', '下载 CSV 表头', 'download')}${button('preview', '预览并查重', 'scan-search', 'btn primary')}</div>`,
  )
}
async function preview() {
  if (importKind !== 'sfPack') upload = $('#raw').value
  const res = await api('preview', { text: upload, kind: importKind })
  const what = ['radar','sorftime'].includes(importKind) ? '关键词' : importKind === 'sfOffers' ? '商品' : importKind === 'sfPack' ? 'Sorftime 查询' : '趋势'
  dialog(
    '确认' + (importKind === 'sfPack' ? ' Sorftime 查询结果' : what + '批次'),
    `<p>共 ${num(res.preview.length)} 项，将更新 ${res.updates} 条同 ASIN 或同词同周期记录。更新仅保存在本机，原工作簿只读。</p>
 <div class="preview">${res.preview.map(r => `<div><b>${esc(r.keyword)}</b> ${esc(r.month || r.date || '')} ${badge(r.state)}
 ${r.source === 'Sorftime' ? `<small>搜索量 ${num(r.searches)} · 新品数 ${pct(r.newShare)} · 新品销量 ${pct(r.newSalesShare)}</small>` : ''}
 ${r.ageMonths !== undefined ? `<small>${esc(r.name)} · 父体月销 ${num(r.sales)} · 评分数 ${num(r.reviews)}</small>` : ''}
 <small>${esc(r.reason)}</small></div>`).join('')}</div>
 <div class="submit">${button('back', '返回修改')}${button('confirm', importKind === 'sfPack' ? '保存结果' : '保存' + what, 'check', 'btn primary')}</div>`,
  )
}
function searchDialog() {
  dialog(
    '全局搜索',
    `<label class="input">${icon('search')}<input autofocus type="search" placeholder="输入中文、英文关键词或 ASIN" id="global"></label><div id="matches"></div>`,
  )
  $('#global').focus()
  matches('')
}
function matches(q) {
  let html = ''
  for (const t of tables) {
    const found = defaultOrder(
      t,
      data[t].filter((r) => r._search.includes(clean(q))),
    )
    if (!found.length) continue
    html +=
      `<h3>${pages[t][0]} · ${num(found.length)} <button data-find="${t}" class="textbtn">查看全部</button></h3>` +
      found
        .slice(0, q ? 5 : 2)
        .map(
          (r) =>
            `<button class="result" data-record="${idOf(t, r)}">${t === 'products' ? productName(r) : titleCell(r)}${badge(stat(r))}</button>`,
        )
        .join('')
  }
  $('#matches').innerHTML = html || empty('未找到相关记录')
}
function help() {
  dialog(
    '使用帮助',
    `<h3>查看历史选品</h3><p>切换总览中的调研日期范围，或点击状态环图进入方向库。用 Ctrl K 搜索中文、关键词或 ASIN。星标收藏保存在当前电脑。</p>
 <h3>发现蓝海线索</h3><p>进入蓝海雷达，点「在线选品」查询新品占比，预览并保存。点同词「在线查商品」可搜索在售 ASIN，选中一款核对父体与趋势，再预览保存。查询会消耗 Sorftime 积分。</p>
 <h3>按父体筛选新品</h3><p>${profileText(data.profile)}。${parentCountNote}缺少父体上架日期或评分数时请补齐父体证据。子体上架日期仅作参考。</p>
 <h3>确定开发与供应链</h3><p>在产品详情中点击「确定开发」，或在「确定开发」中点击「添加产品」。每款产品可记录最多 3 家供应商。供应商资料保存在当前工作区，不随产品列表导出。移出产品会一并删除其供应商资料。</p>
 <h3>更新与导出</h3><p>保存 Excel 后点击「刷新数据」。总览导出当前标签的完整列表，其他支持导出的页面导出全部筛选结果。刷新不消耗 Sorftime 积分。</p>
 <div class="submit">${button('sfLive','在线选品','search') + button('sfRules','调整门槛','sliders-horizontal','btn primary')}</div>`,
  )
}
const csvFields = {
  sorftime: [
    '关键词:keyword','中文翻译:name','来源:source','统计口径:scope','查询日期:date','统计月份:month',
    '月搜索量:searches','新品数占比:newShare','新品销量占比:newSalesShare','前三商品销量占比:top3SalesShare',
    '均价:avgPrice','类目:category','节点ID:nodeId','页码:page','风险备注:riskNote','排除原因:excludeNote',
    '筛选结果:state','筛选依据:reason',
  ],
  products: [
    'ASIN:asin',
    '父ASIN:parent',
    '父体上架日期:parentListed',
    '父体上架月数:ageMonths',
    '父体评分数:parentReviewCount',
    '变体数:variations',
    '父体月销量:familySales',
    '新品筛选:decision',
    '筛选依据:reason',
    '子体上架日期:listed',
    '销量月份:salesMonth',
    '销量归属:salesScope',
    '蓝海优选:ocean',
    'Sorftime新品数占比:newShare',
    'Sorftime新品销量占比:newSalesShare',
    '前三商品销量占比:top3SalesShare',
    '关键词查询日:marketDate',
    '蓝海雷达:marketResult',
    '雷达依据:marketReason',
    '核心词月搜索量:marketSearches',
    '供需比:supplyDemandRatio',
    '点击集中度:araClickRate',
    '包装长cm:long',
    '包装宽cm:middle',
    '包装高cm:short',
    '商品星级:starRating','星级核验日:ratingDate','核实主引流词:trafficKeyword','自然排名页:trafficPage',
    '页内自然位:trafficRank','自然曝光日:trafficDate','首次正搜索月:firstSearchMonth',
    '趋势月数:trendMonths','拟合增量每月:trendSlope','主词趋势:trafficState','判断依据:trafficReason','近3月搜索量:quarterSearches',
    '前3月搜索量:prevQuarterSearches','去年同期搜索量:yearAgoSearches',
    '近3月环比:quarterGrowth','近3月同比:quarterYoY',
    '月环比:mom',
    '同月同比:yoy',
    '全年同比:annual',
    '风险备注:riskNote',
    '排除原因:excludeNote',
    '产品名称:name',
    '关键词:keyword',
    '售价:price',
    '其他口径月销量:otherSales',
    'FBA费用:fba',
    '测算状态:calcStatus',
    '美元兑人民币:calcExchange',
    '测算售价USD:calcPrice',
    '测算采购成本CNY:calcCost',
    '测算头程CNY:calcFreight',
    '单件预估毛利润USD:estimatedGross',
    '单件预估毛利润CNY:estimatedGrossCny',
    '预估毛利率:estimatedMargin',
    '单件扣营销与售后后USD:estimatedAfter',
    '单件扣营销与售后后CNY:estimatedAfterCny',
    '未扣采购空间USD:roomUsd',
    '未扣采购空间CNY:roomCny',
    '原库采购价RMB:cost',
    '原库采购后毛利率:grossMargin',
    '原库预计净利率:netMargin',
    '原库状态:historyStatus',
    '数据来源:source',
    '导入批次:batch',
    '商品图链接:externalPhoto',
    '核验日:date',
    '核验记录:evidence',
    '亚马逊链接:url',
    '备注:note',
  ],
  directions: [
    '标准方向键:key',
    '关键词:keyword',
    '中文翻译:name',
    '月搜索量:searchVolume',
    '新品数占比:newShare',
    '来源:source',
    '复查状态:status',
    '最近查询:date',
    '最近结果:result',
    '结论摘要:reason',
  ],
  radar: [
    '关键词:keyword',
    '中文翻译:name',
    '月份:month',
    '月搜索量:searches',
    '点击集中度:araClickRate',
    '供需比:supplyDemandRatio',
    '均价:avgPrice',
    'PPC竞价:bid',
    '月购买量:purchases',
    '商品数:products',
    '平均评分数:avgRatings',
    '近3个月搜索增长率:growth',
    '类目:category',
    '是否品牌词:brand',
    '风险备注:riskNote',
    '排除原因:excludeNote',
    '筛选结果:state',
    '筛选依据:reason',
    '来源批次:sample',
  ],
}
function download(t, rows) {
  const fields = csvFields[t].map((f) => f.split(':'))
  const cell = (v) => {
    let s = String(v ?? '')
    if (typeof v === 'string' && /^\s*[=+@-]/.test(s) && !/^-\d+(\.\d+)?%$/.test(s)) s = "'" + s
    return '"' + s.replaceAll('"', '""') + '"'
  }
  const lines = [fields.map((f) => f[0]).join(',')]
  for (const row of rows)
    lines.push(
      fields
        .map(([, k]) =>
          cell(
            row[k] != null &&
              [
                'grossMargin',
                'estimatedMargin',
                'netMargin',
                'newShare', 'newSalesShare', 'top3SalesShare',
                'araClickRate',
                'growth',
                'mom',
                'yoy',
                'annual',
              ].includes(k)
              ? +row[k].toFixed(4) + '%'
              : row[k],
          ),
        )
        .join(','),
    )
  saveCSV(lines, '蓝海选品-' + pages[t][0] + (rows.length ? '-' + rows.length + '条' : '-导入模板') + '.csv')
}
function saveCSV(lines, filename) {
  const url = URL.createObjectURL(
    new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' }),
  )
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1500)
}

async function toggleStar(id) {
  const [t, r] = get(id)
  const add = !isStar(t, r)
  update(await api('favorite', { key: keyOf(t, r), add }))
  nav()
  document.querySelectorAll('[data-star="' + id + '"]').forEach((b) => (b.outerHTML = star(t, r)))
  if (page === 'favorites') library()
  notify(add ? '已加入我的收藏' : '已取消收藏')
}
function resetFilters() {
  filters = { page: 1, query: '', status: '', source: '', gate: '', field: '', asc: false }
}
function goToPage(nextPage) {
  filters.page = nextPage
  renderList()
  if (productList()) $('.productResults').scrollIntoView({ block: 'nearest' })
  else $('.library').scrollIntoView({ block: 'start' })
}
async function action(act) {
  switch (act) {
    case 'addDevelopment':
      development.pick()
      break
    case 'collapse':
      if (matchMedia('(max-width:850px)').matches) document.body.classList.toggle('menushown')
      else document.body.classList.toggle('smallnav')
      break
    case 'close':
      modal.close()
      break
    case 'search':
      searchDialog()
      break
    case 'help':
      help()
      break
    case 'refresh':
      await load(true)
      break
    case 'rules':
      rulesDialog()
      break
    case 'profile':
      profileDialog()
      break
    case 'profileDefaults':
      for (const [k] of profileFields) $('#profileForm').elements[k].value = data.meta.profileDefaults[k]
      break
    case 'batchQuery':
      verifyDialog(true)
      break
    case 'offerTemplate':
      saveCSV(
        [importKind === 'sfOffers' ? offerHeaders : seriesHeaders],
        importKind === 'sfOffers' ? 'ASIN商品模板.csv' : '核心词趋势模板.csv',
      )
      break
    case 'sfLive':
      online()
      break
    case 'sfAgain':
      online(get(activeRecord)[1].keyword)
      break
    case 'sfRules':
      sf.ruleForm(data, { dialog })
      break
    case 'sfDefaults':
      for (const [k,v] of Object.entries(data.meta.sfDefaults)) $('#sfRulesForm').elements[k].value = v
      break
    case 'sfTemplate':
      saveCSV([sf.headers], 'Sorftime关键词模板.csv')
      break
    case 'verify':
      verifyDialog()
      break
    case 'returnDetail':
      detail(activeRecord)
      break
    case 'offers':
    case 'trends':
    case 'sfImport':
    case 'legacyImport':
      importKind = {sfImport:'sorftime', legacyImport:'radar',offers:'sfOffers',trends:'sfTrends'}[act]
      upload = ''
      importDialog()
      break
    case 'preview':
      await preview()
      break
    case 'back':
      if (importKind === 'sfPack') online(lastWord)
      else importDialog()
      break
    case 'confirm':
      const live = importKind === 'sfPack' && JSON.parse(upload)
      update(await api('import', { text: upload, kind: importKind }))
      upload = ''
      modal.close()
      navigate(
        importKind === 'radar' ? 'radar' : importKind === 'sorftime' || live?.rows ? 'sorftime' : 'products',
        live?.offers ? {status:'', query:live.offers[0].asin} : live?.rows ? {query:lastWord} :
          importKind === 'sfOffers' ? {status:'',source:'Sorftime'} : {},
      )
      notify('已保存，并按当前条件重新筛选')
      break
    case 'copyAsk':
      await navigator.clipboard.writeText($('#ask').value)
      notify('查询已复制')
      break
    case 'copyKey':
      await navigator.clipboard.writeText(get(activeRecord)[1].keyword)
      notify('关键词已复制')
      break
    case 'export':
      if (list.length) download(view, list)
      else notify('当前没有可导出的记录')
      break
    case 'template':
      download('radar', [])
      break
    case 'defaults':
      for (const [k] of ruleFields) $('#rulesForm').elements[k].value = data.meta.defaults[k]
      break
    case 'reset':
      resetFilters()
      library()
      break
  }
}
document.addEventListener('click', async (e) => {
  const target = e.target.closest('button,a,[data-record],[data-filter],[data-do]')
  if (!target) {
    if (e.target === modal) modal.close()
    return
  }
  if (target.tagName === 'A') {
    document.body.classList.remove('menushown')
    if (target.getAttribute('href') === location.hash) {
      e.preventDefault()
      route()
    }
    return
  }
  const d = target.dataset
  try {
    if (d.do) await action(d.do)
    else if (d.go) navigate(d.go, d.status != null ? { status: d.status } : {})
    else if (d.filter) navigate('directions', { status: d.filter })
    else if (d.find) navigate(d.find, { query: $('#global').value, status: '' })
    else if (d.star) await toggleStar(d.star)
    else if (d.record) detail(d.record)
    else if (d.tab) {
      if (page === 'home') {
        tab = d.tab
        home()
      } else {
        focusTab = d.tab
        resetFilters()
        library()
      }
    } else if (d.sort) {
      if (page === 'home')
        navigate(tab, {
          field: d.sort,
          asc: d.sort === { products: 'sales', directions: 'date', radar: 'supplyDemandRatio', sorftime: 'searches' }[tab],
        })
      else {
        filters.asc = filters.field === d.sort ? !filters.asc : false
        filters.field = d.sort
        filters.page = 1
        renderList()
      }
    } else if (d.page) {
      goToPage(+d.page)
    } else if ('state' in d) {
      filters.status = d.state
      // 蓝海优选仅包含达标商品。切换到待补、淘汰或全部记录时解除该筛选。
      if (page === 'products' && filters.growthFilter === 'radarPass' && !['match', '优先复核'].includes(d.state))
        filters.growthFilter = ''
      filters.page = 1
      library()
    } else if (target.closest('[data-record]')) detail(target.closest('[data-record]').dataset.record)
  } catch (e) {
    notify(e.message)
  }
})
document.addEventListener('input', (e) => {
  const { id, value } = e.target
  if (id === 'query') {
    filters.query = value
    filters.page = 1
    renderList()
  }
  if (id === 'global') matches(value)
})
document.addEventListener('change', async (e) => {
  const { id, value } = e.target
  if (e.target.name === 'productPageSize') {
    productPageSize = validPageSize(value)
    try {
      localStorage.setItem(pageSizeKey, String(productPageSize))
    } catch {
      // 存储不可用时仍允许切换条数。
    }
    goToPage(1)
  }
  if (id === 'batchFilter') navigate(value ? 'products?batch=' + encodeURIComponent(value) : 'products')
  if (id === 'period') {
    period = +value
    drawChart()
  }
  if (['gate', 'status', 'source', 'ageBand', 'growthFilter'].includes(id)) {
    filters[id] = value
    filters.page = 1
    if (id === 'growthFilter' && value === 'radarPass' && !['match', '优先复核'].includes(filters.status)) {
      filters.status = 'match'
      library()
      return
    }
    renderList()
  }
  if (id === 'file' && e.target.files.length) {
    const file = e.target.files[0]
    if (file.size > 6 * 1024 * 1024) return notify('文件过大，请分成 6 MB 以下的批次')
    try {
      $('#raw').value = await file.text()
    } catch {
      notify('无法读取该文件')
    }
  }
})
document.addEventListener('submit', async (e) => {
  e.preventDefault()
  const rules = Object.fromEntries([...new FormData(e.target)].map(([k, v]) => [k, Number(v)]))
  try {
    const profile = e.target.id === 'profileForm'
    update(profile ? await api('profile', { profile: rules }) : await api(e.target.id === 'sfRulesForm' ? 'sorftime-rules' : 'rules', { rules }))
    modal.close()
    resetFilters()
    if (profile) filters.status = 'match'
    render()
    notify('已按新门槛重新筛选')
  } catch (e) {
    notify(e.message)
  }
})
document.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && data.meta) {
    e.preventDefault()
    searchDialog()
  }
  if (e.key === 'Escape') document.body.classList.remove('menushown')
  if (e.key === 'Enter' && e.target.matches('tr[data-record]')) detail(e.target.dataset.record)
})
$('.seas').innerHTML = ocean()
window.addEventListener('hashchange', () => {
  if (data.meta) route()
})
load()
