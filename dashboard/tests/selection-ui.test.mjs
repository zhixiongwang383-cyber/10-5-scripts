import test from 'node:test'
import assert from 'node:assert/strict'
import { batchInstructions, profileText, pageSizes, validPageSize, pageRange, trendSummary, timeline, offerHeaders } from '../public/selection-ui.js'
import { summary } from '../public/sorftime-ui.js'

const profile = {
  months: 12, preferred: 6, minSales: 500, maxParentReviews: 1000, maxVariations: 5,
  maxPrice: 20, maxLong: 30, maxMiddle: 20, maxShort: 10,
}

test('新词显示可见起点、终点和拟合增量，成熟词显示长期涨幅', () => {
  const period = '2026-11'
  const row = {
    selection: { emerging: true, slope: 385, windowMonths: 3, mom: -30 },
    searchHistory: { '2026-09': 130, '2026-10': 1600, '2026-11': 900 },
  }
  const recent = trendSummary(row, period, String)
  assert.match(recent, /2026-09 搜索/)
  assert.match(recent, /\+385/)
  assert.doesNotMatch(recent, /-30|—/)
  row.selection = { quarterGrowth: 40, quarterYoY: 18, annual: 7, mom: -30 }
  const mature = trendSummary(row, period, String)
  for (const amount of ['+40.00%', '+18.00%', '+7.00%']) assert.ok(mature.includes(amount))
  assert.doesNotMatch(mature, /-30/)
  assert.match(offerHeaders, /商品星级.*核实主引流词.*首次正搜索月/)
  const instruction = batchInstructions({ profile, sfRules: {minSearch: 1000, minShare: 15} })
  assert.match(instruction, /star_range_min=3\.5/)
  assert.match(instruction, /单月环比仅供参考/)
  assert.doesNotMatch(instruction, /月环比、同月同比均增长/)
})

test('新词从首个有量月绘图，成熟词保留双年曲线，空缺月份不补零', () => {
  const r = {
    firstSearchMonth: '2026-08',
    selection: { emerging: true },
    searchHistory: { '2026-08': 457, '2026-09': 12839, '2026-10': 29902, '2026-11': 24433 },
  }
  const chart = timeline(r, '2026-11')
  assert.match(chart, /2026-08 至 2026-11/)
  assert.equal(chart.match(/class="monthHit"/g).length, 4)
  assert.equal(chart.match(/<circle/g).length, 4)
  assert.doesNotMatch(chart, /NaN|Infinity|stroke-dasharray="6 5"/)
  const mature = timeline({ ...r, selection: {}, searchHistory: { ...r.searchHistory, '2025-09': 35 } }, '2026-11', true)
  assert.match(mature, /2024-12 至 2025-11/)
  assert.equal(mature.match(/class="monthHit"/g).length, 12)
  assert.equal(mature.match(/<circle/g).length, 5)
  assert.match(mature, /2025-08　待补/)
})

test('新品每页仅支持 20、50、100 条，无效偏好回退到 20 条', () => {
  assert.deepEqual(pageSizes, [20, 50, 100])
  for (const size of pageSizes) assert.equal(validPageSize(String(size)), size)
  for (const value of [null, '', 'abc', '0', '-1', '30', '101', '1000'])
    assert.equal(validPageSize(value), 20)
})

test('165 条结果按三档分页，末页完整，逐页查看无重复或遗漏', () => {
  const items = Array.from({ length: 165 }, (_, i) => i + 1)
  for (const [size, pages, lastStart] of [[20, 9, 160], [50, 4, 150], [100, 2, 100]]) {
    const seen = []
    for (let page = 1; page <= pages; page++) {
      const range = pageRange(items.length, page, size)
      assert.equal(range.pages, pages)
      assert.equal(range.start, (page - 1) * size)
      seen.push(...items.slice(range.start, range.end))
    }
    assert.deepEqual(seen, items)
    assert.deepEqual(pageRange(165, pages + 1, size), { page: pages, pages, start: lastStart, end: 165 })
  }
})

test('筛选结果为空、少于一页或恰好整页时，页码和范围有效', () => {
  assert.deepEqual(pageRange(0, 2, 100), { page: 1, pages: 1, start: 0, end: 0 })
  assert.deepEqual(pageRange(18, 0, 20), { page: 1, pages: 1, start: 0, end: 18 })
  assert.deepEqual(pageRange(200, 3, 100), { page: 2, pages: 2, start: 100, end: 200 })
})

test('美国站展示固定售价下限，生成指令沿用当前上限与雷达门槛', () => {
  assert.ok(profileText(profile).includes('$6 ≤ 售价 ≤ $20'))
  const data = { profile: { ...profile, maxPrice: 16.5 }, sfRules: { minSearch: 1500, minShare: 17 } }
  for (const term of [null, 'door hinge repair kit']) {
    const prompt = batchInstructions(data, term)
    for (const part of ['$6 ≤ 售价 ≤ $16.5', 'price_range_min=6', 'price_range_max=16.5',
      'monthly_search_volume > 1500', 'new_product_quantity_share > 17%',
      'new_product_sales_volume_share', '新品销量占比不设硬门槛']) assert.ok(prompt.includes(part), part)
  }
})

test('雷达摘要按新品数量及销量两项中的较低值降序，平手时销量占比高的排前', () => {
  const row = (id, count, sales) => ({
    _index: id, keyword: 'term ' + id, scope: 'results', state: '优先复核',
    newShare: count, newSalesShare: sales,
  })
  const sorftime = [
    row(1, 90, null), row(2, 90, 0), row(3, 90, 20), row(4, 20, 30), row(5, 48, 32),
    { ...row(6, 100, 90), scope: 'top3_3m' }, { ...row(7, 99, 99), state: '历史重复' },
  ]
  const tools = { esc: String, num: String, pct: x => x == null ? '—' : x + '%', icon: () => '' }
  const html = summary({ sorftime, products: [] }, tools)
  assert.deepEqual([...html.matchAll(/data-record="sorftime:(\d+)"/g)].map(x => x[1]), ['5', '4', '3', '2'])
  assert.match(html, /48%<\/strong><span>32%/)
  assert.deepEqual(sorftime.map(r => r._index), [1, 2, 3, 4, 5, 6, 7])
  const single = summary({ sorftime: [sorftime[0]], products: [] }, tools)
  assert.match(single, /90%<\/strong><span>—/)
})
