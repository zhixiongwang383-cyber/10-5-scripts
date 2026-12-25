import test from 'node:test'
import assert from 'node:assert/strict'
import { FX, defaults, calc } from '../public/profit.js'

const meta = { commissionRate: 15, returnRate: 8, freightRate: 15, exchangeRate: 6.7 }
const row = { price: 15.99, dimensions: [23.622, 8.128, 5.08], weight: 0.1496854821, fba: 4.36 }
const close = (actual, expected) => {
  assert.ok(Number.isFinite(actual) && Math.abs(actual - expected) < 1e-8, `${actual} ≠ ${expected}`)
}

test('汇率固定为 6.5，未核采购价时只显示采购前的毛利空间', () => {
  assert.equal(FX, 6.5)
  const form = defaults({ ...row, rawCost: 10, cost: null }, meta)
  assert.equal(form.freight, 2.44)
  assert.equal(form.cost, '')
  const estimate = calc(form)
  assert.deepEqual(estimate.missing, ['采购成本'])
  for (const field of ['goods', 'gross', 'margin', 'net', 'netMargin']) assert.equal(estimate[field], null)
  close(estimate.beforeCost * FX, 57.56475)
  const withQuote = calc({ ...form, cost: '13' })
  close(withQuote.gross * FX, 44.56475)
  close(withQuote.margin, 42.8775196036)
  close(withQuote.netMargin, 34.8775196036)
  assert.equal(form.cost, '')
})

test('头程取实重和体积重的较大值，缺证时允许手动录入', () => {
  assert.equal(defaults({ ...row, weight: 1.5 }, meta).freight, 22.5)
  for (const bad of [{ weight: null }, { weight: 0 }, { dimensions: [] }, { dimensions: [3, null, 2] }]) {
    const form = defaults({ ...row, cost: 8, ...bad }, meta)
    assert.equal(form.freight, '')
    assert.equal(calc(form).gross, null)
    assert.equal(calc(form).beforeCost, null)
    assert.deepEqual(calc(form).missing, ['头程运费'])
    assert.deepEqual(calc({ ...form, freight: '0' }).missing, [])
  }
  assert.equal(defaults(row, { ...meta, freightRate: null }).freight, '')
})

test('各组以单件美元计算，广告、促销与退货预留只从毛利中再扣一次', () => {
  const form = {
    price: '18', shipping: '2', cost: 13, freight: '6.50', other: '3.25', commission: '15',
    fba: 3, storage: 0.5, ads: 8, promo: 2, offsite: 1, returns: 4, qty: '10',
  }
  const result = calc(form)
  assert.deepEqual(result.missing, [])
  assert.equal(result.qty, 10)
  const expected = {
    income: 20, goods: 3.5, commissionFee: 3, amazon: 6.5, marketing: 2.2, afterSale: 0.8,
    beforeCost: 12, gross: 10, margin: 50, net: 7, netMargin: 35,
  }
  for (const [key, value] of Object.entries(expected)) close(result[key], value)
  close(result.gross * result.qty * FX, 650)
})

test('合法零费用与亏损不被隐藏，缺失费用不按零处理', () => {
  const form = { price: 1, cost: '0', freight: 0, fba: 0, commission: 0, returns: 0 }
  assert.equal(calc(form).margin, 100)
  assert.equal(calc({ ...form, fba: 1 }).gross, 0)
  assert.equal(calc({ ...form, cost: 13 }).margin, -100)
  for (const field of ['price', 'cost', 'commission', 'freight', 'fba']) {
    for (const invalid of ['', '  ', null, NaN, Infinity, false, '0x12', 'a2', -1]) {
      const result = calc({ ...form, [field]: invalid })
      assert.equal(result.gross, null)
      assert.equal(result.margin, null)
      assert.equal(result.missing.length, 1)
    }
  }
  assert.equal(calc({ ...form, price: 0 }).income, null)
  assert.equal(calc({ ...form, ads: 101 }).net, null)
  assert.equal(calc({ ...form, commission: 101 }).gross, null)
  assert.equal(calc({ ...form, returns: null }).netMargin, null)
  assert.equal(calc({ ...form, qty: 1.5 }).qty, null)
  assert.equal(calc({ ...form, qty: 0 }).qty, null)
})
