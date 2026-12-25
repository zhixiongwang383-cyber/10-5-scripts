import test from 'node:test'
import assert from 'node:assert/strict'
import { jpyToCny, japanMoney, rateForVisit } from '../public/jp-money.js'
import { exportColumns } from '../public/jp-data.js'

const quote = { date: '2026-12-21', cnyPer100: 4.1475 }

test('仅跨天且采用中行牌价时更新，失败保留旧值，手动设置不被覆盖', async () => {
  let calls = 0,
    checked
  const cache = {
    getItem: () => checked,
    setItem: (key, value) => {
      checked = value
    },
  }
  const fresh = { quote: { date: '2026-12-22', cnyPer100: 4.15 }, manual: null }
  const api = async (path) => {
    assert.equal(path, 'exchange-refresh')
    calls++
    return fresh
  }
  const manual = { quote, manual: 23 }
  const bank = { quote, manual: null }
  assert.equal(await rateForVisit(manual, api, '2026-12-22', cache), manual)
  assert.equal(await rateForVisit(bank, api, '2026-12-21', cache), bank)
  assert.equal(calls, 0)
  assert.equal(
    await rateForVisit(
      bank,
      async () => {
        throw Error('offline')
      },
      '2026-12-22',
      cache,
    ),
    bank,
  )
  assert.equal(await rateForVisit(bank, api, '2026-12-22', cache), fresh)
  assert.equal(await rateForVisit(bank, api, '2026-12-22', cache), bank)
  assert.equal(calls, 1)
})

test('按中行每百日元牌价换算，两位小数包含正负半分、零和缺失值', () => {
  const money = japanMoney(() => ({ quote }))
  assert.equal(money.converted(2480), 102.86)
  assert.equal(money.converted(1780), 73.83)
  assert.equal(money.converted(1000), 41.48)
  assert.equal(money.converted(200), 8.3)
  assert.equal(money.converted(-200), -8.3)
  assert.equal(money.converted(0), 0)
  assert.equal(money.cell(null), '—')
  assert.match(money.cell(0), /人民币 0\.00/)
  assert.doesNotMatch(money.cell(undefined), /0\.00/)
  for (const bad of [null, undefined, '5', 0, -5, NaN, Infinity]) {
    assert.equal(jpyToCny(100, bad), null)
  }
})

test('按人民币兑日元调整展示，保留单品测算汇率', () => {
  const state = { quote, manual: 25 }
  const money = japanMoney(() => state)
  assert.equal(money.text(2000), '2,000 日元 ≈ 人民币 80.00 元')
  assert.match(money.cell(420, 20), /人民币 21\.00/)
  assert.match(money.button(), /手动/)
  state.manual = null
  assert.match(money.button(), /中行 2026-12-21/)
  assert.equal(money.converted(2000), 82.95)
  assert.equal(money.converted(420, 20), 21)
})

test('导出同时保留原币、折算值和汇率，收益字段按测算汇率换算', () => {
  const money = japanMoney(() => ({ quote, manual: 25 }))
  const schema = exportColumns('products', money)
  const product = {
    price: 2000,
    fba: 0,
    fields: { fx: 20 },
    calc: { beforeAds: 900, profitCny: 15, adCost: 600 },
  }
  assert.equal(schema.售价JPY, 'price')
  assert.equal(schema.售价CNY(product), 80)
  assert.equal(schema.FBA费用CNY(product), 0)
  assert.equal(schema.参考佣金CNY(product), null)
  assert.equal(schema.投放前贡献CNY(product), 45)
  assert.equal(schema.每单广告费CNY(product), 30)
  assert.equal(schema.广告后贡献CNY(product), 15)
  assert.equal(schema.单品测算每元人民币兑日元(product), 20)
  assert.equal(schema.展示汇率每元人民币兑日元(), 25)
  assert.equal(schema.牌价日期(), '')
  assert.equal(exportColumns('rows', money).均价CNY({ avgPrice: 800 }), 32)
  assert.equal(exportColumns('rows', money).参考点击费折算人民币({ cpc: 10 }), 0.4)
  assert.ok(!('展示汇率来源' in exportColumns('directions', money)))
})
