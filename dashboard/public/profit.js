// 表单中的采购、头程和其他商品成本用人民币。计算结果统一为美元/件，百分比以百分点表示。
export const FX = 6.5

const labels = {
  price: '商品售价',
  shipping: '买家运费',
  cost: '采购成本',
  freight: '头程运费',
  other: '其他成本',
  commission: '佣金率',
  fba: 'FBA 配送费',
  ads: '站内广告',
  promo: '站内促销',
  offsite: '站外营销',
  returns: '退货预留率',
  storage: '仓储费',
  qty: '数量',
}
const rates = new Set(['commission', 'ads', 'promo', 'offsite', 'returns'])
const optional = { shipping: 0, other: 0, ads: 0, promo: 0, offsite: 0, storage: 0, qty: 1 }

function read(key, value) {
  if (typeof value === 'string') {
    if (!/^(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(value.trim())) return null
    value = Number(value)
  }
  if (!Number.isFinite(value) || value < 0) return null
  if (key === 'price' && value === 0) return null
  if (key === 'qty' && (!Number.isSafeInteger(value) || value === 0)) return null
  if (rates.has(key) && value > 100) return null
  return value
}

function estimateFreight({ dimensions, weight }, rate) {
  const positive = (n) => Number.isFinite(n) && n > 0
  if (!positive(weight) || !Array.isArray(dimensions) || dimensions.length !== 3 ||
      !dimensions.every(positive) || read('freight', rate) == null) return ''
  const volumetricKg = dimensions.reduce((volume, side) => volume * side, 1) / 6000
  const yuan = Math.max(weight, volumetricKg) * rate
  return Number.isFinite(yuan) ? Math.round(yuan * 100) / 100 : ''
}

export function defaults(r = {}, meta = {}) {
  return {
    ...optional,
    price: read('price', r.price) ?? '',
    cost: read('cost', r.cost) ?? '',
    freight: estimateFreight(r, meta.freightRate),
    commission: read('commission', meta.commissionRate) ?? '',
    fba: read('fba', r.fba) ?? '',
    returns: read('returns', meta.returnRate) ?? '',
  }
}

// 各费用组独立求值，缺报价时仍可核对其他费用，避免把空值自动转换为零。
function compute(fn, ...numbers) {
  if (!numbers.every(Number.isFinite)) return null
  const amount = fn(...numbers)
  return Number.isFinite(amount) ? amount : null
}
const sum = (...values) => compute((...xs) => xs.reduce((a, b) => a + b), ...values)
const percent = (amount, rate) => compute((x, r) => x * (r / 100), amount, rate)
const marginOf = (profit, revenue) => compute((x, y) => (x / y) * 100, profit, revenue)

export function calc(values = {}) {
  const input = { ...optional, ...values }
  const missing = []
  for (const [key, label] of Object.entries(labels)) {
    input[key] = read(key, input[key])
    if (input[key] == null) missing.push(label)
  }
  const { price, shipping, cost, freight, other, commission, fba, ads, promo, offsite, returns, storage, qty } = input
  const income = sum(price, shipping)
  const goods = compute((c, f, o) => (c + f + o) / FX, cost, freight, other)
  const marketing = percent(income, sum(ads, promo, offsite))
  const afterSale = percent(income, returns)
  const commissionFee = percent(income, commission)
  const amazon = sum(commissionFee, fba, storage)
  const beforeCost = compute((i, a, f, o) => i - a - (f + o) / FX, income, amazon, freight, other)
  const gross = compute((i, g, a) => i - g - a, income, goods, amazon)
  const net = compute((g, m, r) => g - m - r, gross, marketing, afterSale)
  return {
    income, goods, marketing, afterSale, amazon, commissionFee, beforeCost, gross,
    margin: marginOf(gross, income), net, netMargin: marginOf(net, income), qty, missing,
  }
}
