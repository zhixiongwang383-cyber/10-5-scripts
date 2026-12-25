import test from 'node:test'
import { japanMoney } from '../public/jp-money.js'
import assert from 'node:assert/strict'
import { batches, batchId, imageUrl, orderProducts, productRow, productViews } from '../public/jp-products.js'

const data = {
  asin: 'B0AA333333',
  styleName: '磁吸挂钩',
  name: 'フック',
  price: 1780,
  fba: 312,
  commissionRef: 196.06,
  batch: 'jp-20261221-12',
  sales: 812,
  salesScope: 'family',
  salesMonth: '2026-11',
  fields: {},
  selection: { ageMonths: 8.2, mom: 0, yoy: -2, annual: null },
  calc: { beforeAds: null, profit: null, margin: null, missing: ['采购成本'] },
}
const mark = {
  current: true,
  channel: 'firstPage',
  searches: 1300,
  low100Share: 33.33,
  top3ClickShare: 21,
  cpc: 29,
}
const view = productViews({
  esc: (v) => String(v ?? '').replaceAll('<', '&lt;'),
  num: (v) => String(v ?? '—'),
  money: japanMoney(() => ({ manual: 25 })),
  pct: (v) => (v == null ? '—' : v + '%'),
  star: () => '',
  icon: () => '',
  badge: () => '',
})
const row = (properties = {}, m = mark) =>
  productRow({ ...data, ...properties }, m, { name: '挂钩' }, '2026-11')

test('保留首次选品批次，半年新品在前，未标批次与自定义批次独立计数', () => {
  const entries = [
    data,
    { ...data, batch: 'jp-20261221-extra' },
    { ...data, batch: 'jp-20261221-h6' },
    { ...data, lastBatch: 'other' },
    {},
    { batch: 'manual' },
  ]
  assert.deepEqual(
    batches(entries).map((b) => [b.id, b.label, b.date, b.count]),
    [
      ['jp-20261221-h6', '半年新品', '2026-12-21', 1],
      ['jp-20261221-extra', '扩展选品', '2026-12-21', 1],
      ['jp-20261221-12', '初始 12 方向', '2026-12-21', 2],
      ['manual', 'manual', '', 1],
      [batchId({}), '未标批次', '', 1],
    ],
  )
  assert.match(view.picker(entries, data.batch), /value="jp-20261221-12" selected/)
  assert.match(view.batchCell(row()), /data-do="batch"/)
  assert.match(view.nameCell(row()), /初始 12 方向 · 2026-12-21/)
})

test('重点看款仅展示当前入选的理由，缺失报价不推算人民币', () => {
  const item = row({
    batch: 'jp-20261221-h6',
    productCategory: '工具园艺',
    price: null,
    qualified: true,
    pickReason: '试用<挂钩>',
  })
  assert.equal(item.category, '工具园艺')
  const html = view.gallery([item])
  assert.match(html, /半年新品/)
  assert.match(html, /暂无报价/)
  assert.match(html, /试用&lt;挂钩>/)
  assert.doesNotMatch(view.gallery([{ ...item, qualified: false }]), /试用/)
  assert.match(view.table([item], 'overview', {}), /暂无报价/)
  assert.match(view.table([item], 'specs', {}), /暂无报价/)
})

test('按同月同父体展示月销，保留零值，不借用过期搜索证据', () => {
  const p = row()
  assert.equal(p.familySales, 812)
  assert.equal(row({ sales: 0 }).familySales, 0)
  assert.equal(row({ salesScope: 'asin' }).familySales, null)
  assert.equal(row({ salesMonth: '2026-10' }).familySales, null)
  assert.equal(row({}, { ...mark, current: false }).searches, undefined)
  assert.equal(p.mom, 0)
  assert.equal(p.low100, 33.33)
  assert.equal(p.newShare, undefined)
  assert.match(view.growth(0), />0.00%/)
  assert.match(view.growth(null), /—/)
  assert.match(view.growth(-2), /down/)
})

test('缺采购时只标参考余额，成本与实际测算保留独立口径', () => {
  const p = row()
  assert.equal(p.reference, 1271.94)
  assert.equal(p.estimatedGross, null)
  assert.equal(p.estimatedMargin, null)
  assert.match(view.profitCell(p), /未扣采购/)
  assert.match(view.profitCell(row({ commissionRef: null })), /待补费用/)
  assert.match(view.profitCell(row({ fields: { cost: 0 } })), /待补费用/)
  const calculated = row({
    calc: { beforeAds: 420, profit: 220, margin: 11 },
    fields: { price: 2000, fx: 20 },
  })
  assert.equal(calculated.estimatedMargin, 21)
  assert.equal(calculated.margin, 11)
  assert.equal(calculated.price, 1780)
  assert.doesNotMatch(view.profitCell(calculated), /未扣采购/)
  assert.match(view.profitCell(calculated), /人民币 21.00/)
  assert.match(view.profitCell(p), /人民币 50.88/)
  assert.match(view.gallery([p]), /人民币 71.20/)
})

test('毛利润排序先比较已核价商品，再比较同口径参考余额，缺少费用的放到最后', () => {
  const pending = row({ price: 1700 })
  const noFee = row({ fba: null })
  const high = row({ price: 2600 })
  const known = row({ calc: { beforeAds: 10 } })
  const sorted = (asc) => orderProducts([pending, noFee, high, known], { field: 'estimatedGross', asc })
  assert.deepEqual(sorted(false), [known, high, pending, noFee])
  assert.deepEqual(sorted(true), [known, pending, high, noFee])
})

test('双向排序均将缺失值置底，排序不修改原批次顺序', () => {
  const items = [null, 0, 23, undefined, -1].map((v) => ({ value: v }))
  const values = (asc) => orderProducts(items, { field: 'value', asc }).map((r) => r.value)
  assert.deepEqual(values(false), [23, 0, -1, null, undefined])
  assert.deepEqual(values(true), [-1, 0, 23, null, undefined])
  assert.deepEqual(
    items.map((i) => i.value),
    [null, 0, 23, undefined, -1],
  )
})

test('竞争字段按来源展示，界面中的缩略图只接受有效的亚马逊 CDN 地址', () => {
  const image = 'https://m.media-amazon.com/images/I/aa%2BB.jpg'
  assert.equal(imageUrl(image, 160), image.replace('.jpg', '._SL160_.jpg'))
  assert.equal(imageUrl(image), image)
  assert.equal(imageUrl('https://m.media-amazon.com.evil.org/images/I/aa.jpg', 160), '')
  assert.equal(imageUrl(image + '?q=1', 500), '')
  const p = row({ image, styleName: '<b>商品名称' })
  const html = view.table([p], 'overview', { field: 'price', asc: true })
  assert.match(html, /低评数占比/)
  assert.doesNotMatch(html, /新品数占比/)
  assert.match(html, /&lt;b>商品名称/)
  assert.match(html, /aria-sort="ascending"/)
  assert.match(html, /data-original=/)
  assert.match(view.gallery([p]), /._SL500_.jpg/)
  assert.match(view.table([p], 'specs', {}), /参考佣金/)
  const historical = row({}, { current: true, channel: 'results', newShare: 12, newSalesShare: 8 })
  const html2 = view.table([historical], 'overview', {})
  assert.match(html2, /新品数占比/)
  assert.doesNotMatch(html2, /低评数占比/)
})
