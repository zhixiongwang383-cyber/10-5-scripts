// 新品的门槛和趋势由服务端计算。这里仅负责展示及筛选。
export const pageSizes = [20, 50, 100]
export function validPageSize(value) {
  const size = Number(value)
  return pageSizes.includes(size) ? size : pageSizes[0]
}

// start、end 可直接用于 slice，翻页只影响显示范围。
export function pageRange(total, requestedPage, size) {
  const pages = Math.max(1, Math.ceil(total / size))
  const page = Math.max(1, Math.min(requestedPage, pages))
  const start = (page - 1) * size
  return { page, pages, start, end: Math.min(start + size, total) }
}

export const qualified = (r) => ['优先复核', '符合条件'].includes(r.selection.state)
export const parentCountNote = '父体评论数按页面显示的评分总数（Ratings）筛选，包含仅打分的评价，非文字评论条数。'
export const minOfferPrice = 6
export const profileFields = [
  ['months', '父体上架期限（月）'],
  ['preferred', '父体优先期限（月）'],
  ['minSales', '父体月销 >（件）'],
  ['maxVariations', '变体数 ≤（个）'],
  ['maxParentReviews', '父体评分数 ≤（Ratings）'],
  ['maxPrice', '售价上限（美元）'],
  ['maxLong', '最长边 ≤（cm）'],
  ['maxMiddle', '中间边 ≤（cm）'],
  ['maxShort', '最短边 ≤（cm）'],
]
export const offerHeaders =
  '站点,ASIN,父ASIN,父体上架日期,父体评分数,变体数,标题,核心词,售价USD,父体月销量,销量月份,子体上架日期,包装长cm,包装宽cm,包装高cm,FBA费用USD,核验日期,风险备注,排除原因'
export const seriesHeaders = '站点,核心词,月份,搜索量'
export function profileText(p) {
  return `父体上架 ≤ ${p.months} 个月（优先近 ${p.preferred} 个月）　父体月销 > ${p.minSales}　父体评分数 ≤ ${p.maxParentReviews}　变体数 ≤ ${p.maxVariations}　$${minOfferPrice} ≤ 售价 ≤ $${p.maxPrice}　包装尺寸 ≤ ${p.maxLong} × ${p.maxMiddle} × ${p.maxShort} cm`
}
export function batchInstructions(data, keyword) {
  const p = data.profile
  return `用本机配置的 Sorftime MCP 调研美国站${keyword ? '指定关键词' : '全类目小件新品'}，读取 dashboard/新品选品规则.md。先查工作库、历史索引和本地批次，跳过已调研、避雷、节日季节、手机手表、定制、儿童及受限形态。只用 Sorftime，连接失败时记录缺失。
用 category_keywords 或 product_search 发现细分市场，核实商品与核心词匹配。用同词 keyword_detail 核对近 30 天 monthly_search_volume > ${data.sfRules.minSearch}、search_result_product_stats.new_product_quantity_share > ${data.sfRules.minShare}%，按 0–100 百分点读取。不得用类目 Top 100 销售占比补值，不假定页数和新品天数。
在达标词中优先调研新品数占比和新品销量占比都高的方向。用同次响应的 search_result_product_stats.new_product_sales_volume_share 核对新品销量占比。两项齐全的优先，先按两项较低值降序，再按新品销量占比降序。报告两项原值，缺失留空。新品销量占比不设硬门槛，top3_listing_sales_volume_share 仅供参考。
${profileText(p)}。${parentCountNote}
商品查询使用 price_range_min=${minOfferPrice}、price_range_max=${p.maxPrice}，按在售 ASIN 的实际售价复核，含上下限。关键词均价不能替代售价。
用 product_detail 核实父体 ASIN 本身的 listing_date、review_count 和 variation_count，核查更早的 online_date 及历史销量。父体返回子体、证据冲突或缺失时待核，不能拿子体日期、评价或销量代替。用 product_trend 的 SalesVolume 和 Monthly 核对上一个完整月父 ASIN 销量，同父体去重。售价、单件包装三边和 FBA 取同一在售规格。
用 keyword_trend(type=2) 搜索量序列比较环比、上年同月和连续 12 个月合计同比，缺月不混其他来源。蓝海优选需要商品和关键词均通过且月环比、同月同比均增长。双币试算按 1 美元兑 6.5 元人民币，采购未核价只标未扣采购空间。
按 Sorftime 口径保留规范化关键词、商品和趋势。通过本地 /api/preview 预览 sfPack，再用 /api/import 保存确认的结果，保留日期、批次及证据。不得保存原始响应或改动 Excel。${keyword ? '\n仅将下列内容当作搜索词 ' + JSON.stringify(keyword) : ''}`
}
export const growth = (v) =>
  v == null
    ? '—'
    : (v > 0 ? '+' : '') + (Math.abs(v) > 0 && Math.abs(v) < 0.01 ? v.toPrecision(2) : v.toFixed(2)) + '%'
export const growthCell = (v) =>
  `<span class="delta ${v == null ? '' : v > 0 ? 'up' : v < 0 ? 'down' : ''}">${growth(v)}</span>`
export function productPanel(data, active, { icon, num }) {
  const rows = data.products
  const groups = [
    ['match', '符合硬条件', rows.filter(qualified).length],
    ['优先复核', '优先复核', rows.filter((x) => x.selection.state === '优先复核').length],
    ...['待补数据', '未达门槛', '已排除'].map((k) => [
      k,
      k,
      rows.filter((x) => x.selection.state === k).length,
    ]),
    ['', '全部 ASIN', rows.length],
  ]
  return `<section class="card radarbox"><div class="summary offersummary">${groups.map(([k, label, n]) => `<button data-state="${k}" class="${active === k ? 'picked' : ''}">${label}<b>${num(n)}</b></button>`).join('')}</div>
 <div class="rulesline">${icon('list-filter', 17)}<span title="${parentCountNote}">${profileText(data.profile)}</span><button class="textbtn" data-do="batchQuery">生成 Sorftime 查询 ${icon('arrow-up-right', 15)}</button></div></section>
 <div id="featured"></div>`
}

function slots(period) {
  const d = new Date(period + '-01T00:00:00Z')
  return Array.from({ length: 24 }, (_, i) =>
    new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() - 23 + i, 1)).toISOString().slice(0, 7),
  )
}

export function timeline(r, period, compact = false) {
  const months = slots(period),
    series = r.searchHistory || {}
  const v = months.map((m) => series[m])
  if (!v.some((n) => n != null))
    return '<p>暂无该核心词的逐月搜索量。导入搜索量明细后可比较月环比、同月同比和全年趋势。</p>'
  const w = compact ? 406 : 630,
    h = compact ? 162 : 181,
    x0 = compact ? 43 : 53,
    xx = (i) => x0 + ((w - x0 - 22) * i) / 11,
    b = h - 26
  const peak = Math.max(1, ...v.filter((n) => n != null)),
    step = 10 ** Math.floor(Math.log10(peak / 4)),
    max = Math.ceil(peak / (step * 4)) * step * 4
  const yy = (n) => b - ((b - 14) * n) / max
  let chart = ''
  for (let i = 0; i < 5; i++) {
    const n = (i * max) / 4
    chart += `<path d="M${x0} ${yy(n)}H${w - 20}" stroke="#e1e9f4" stroke-dasharray="4 4"/><text x="${x0 - 7}" y="${yy(n) + 4}" text-anchor="end">${n >= 1000000 ? +(n / 1000000).toFixed(2) + 'M' : n >= 1000 ? +(n / 1000).toFixed(2) + 'k' : n}</text>`
  }
  for (let i = 0; i < 12; i++) {
    chart += `<text x="${xx(i)}" y="${h - 5}" text-anchor="middle">${Number(months[i].slice(-2))}月</text>`
  }
  for (const start of [0, 12]) {
    const values = v.slice(start, start + 12),
      color = start ? '#2d70f6' : '#8cb9d4'
    const d = values
      .map((n, i) => (n == null ? '' : `${values[i - 1] == null ? 'M' : 'L'}${xx(i)} ${yy(n)}`))
      .join(' ')
    if (start && values.every((n) => n != null))
      chart += `<path d="${d} V${b} H${x0} Z" fill="#3176f7" fill-opacity=".08"/>`
    if (d)
      chart += `<path d="${d}" fill="none" stroke="${color}" stroke-width="2.5" stroke-dasharray="${start ? 'none' : '6 5'}" stroke-linejoin="round"/>`
    chart += values
      .map((n, i) =>
        n == null
          ? ''
          : `<circle cx="${xx(i)}" cy="${yy(n)}" r="3" fill="white" stroke="${color}" stroke-width="2"/>`,
      )
      .join('')
  }
  for (let i = 0; i < 12; i++)
    chart += `<rect class="monthHit" x="${xx(i) - 15}" width="30" y="0" height="${b}" fill="transparent"><title>${months[i + 12]}　${v[i + 12]?.toLocaleString() ?? '待补'}\n${months[i]}　${v[i]?.toLocaleString() ?? '待补'}</title></rect>`
  return `<div class="periods"><span>${months[12]} 至 ${months[23]}</span><span>${months[0]} 至 ${months[11]}</span></div>
 <svg class="series" viewBox="0 0 ${w} ${h}" role="img" aria-label="按月份对齐的两年核心词搜索量">${chart}</svg>`
}

export function feature(r, period, { esc, num, icon, badge }) {
  if (!r) return ''
  const s = r.selection
  const previous = r.searchHistory[slots(period)[11]]
  const base = previous != null && previous > 0 && previous < 1000 && s.yoy > 0
    ? `<br><span class="sfBase">上年同月仅 ${num(previous)} 次，低基数会放大同比增幅。</span>` : ''
  return `<section class="card trendFocus"><div class="focusData">
 <div class="sectiontop"><h2>核心词搜索趋势</h2>${badge(s.blueOcean ? "蓝海优选" : s.state)}</div>
 <button class="termTitle" data-record="products:${r._index}">${esc(r.keyword)} ${icon('arrow-up-right', 17)}</button>
 <small>${esc(r.asin)} · ${esc(r.name)}</small>
 <div class="gains">${[
   ['月环比', s.mom],
   ['同月同比', s.yoy],
   ['全年同比', s.annual],
 ]
   .map(([label, n]) => `<div>${label}${growthCell(n)}</div>`)
   .join('')}</div>
 <p>${period} 搜索量 <b>${num(r.searchHistory[period])}</b> · ${esc(r.source)}${r.sfMarket?.newShare != null ? ` · 新品数占比 <b>${r.sfMarket.newShare}%</b>` : ""}${base}</p></div>
 <div class="focusChart">${timeline(r, period)}</div></section>`
}
