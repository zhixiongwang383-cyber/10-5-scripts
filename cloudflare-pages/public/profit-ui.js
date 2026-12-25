import { FX, calc, defaults } from './profit.js'

const sections = [
  ['income', '商品收入', [
    ['price', '商品售价', '$'],
    ['shipping', '买家运费', '$'],
  ]],
  ['goods', '商品成本', [
    ['cost', '采购成本', '¥'],
    ['freight', '头程运费', '¥'],
    ['other', '其他成本', '¥'],
  ]],
  ['amazon', '亚马逊扣费', [
    ['commission', '销售佣金率', '%'],
    ['fba', 'FBA 配送费', '$'],
    ['storage', '仓储费', '$'],
  ]],
  ['marketing', '营销成本', [
    ['ads', '站内广告', '%'],
    ['promo', '站内促销', '%'],
    ['offsite', '站外营销', '%'],
  ]],
  ['afterSale', '售后成本', [['returns', '退货预留率', '%']]],
]
const fields = sections.flatMap(([, , rows]) => rows)
const amount = new Intl.NumberFormat('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const pct = n => Number.isFinite(n) ? amount.format(n) + '%' : '—'
const money = (usd, symbol) => {
  const value = symbol === '¥' && usd != null ? usd * FX : usd
  if (!Number.isFinite(value)) return '—'
  return (value < 0 ? '−' : '') + symbol + amount.format(Math.abs(value))
}
const tone = n => n > 0 ? 'positive' : n < 0 ? 'negative' : ''
const icon = id => `<svg width="15" height="15" aria-hidden="true"><use href="/icons.svg#${id}"/></svg>`
const cell = (key, currency) => `<span data-pf-amount="${key}" data-unit="${currency}">—</span>`
const both = key => cell(key, '¥') + cell(key, '$')

function input(key, label, unit) {
  const quantity = key === 'qty'
  const limits = quantity ? 'step="1" min="1" max="9007199254740991" required' : 'step="any" min="0"' + (unit === '%' ? ' max="100"' : '')
  return `<label class="pf-input">
    <span aria-hidden="true">${unit}</span>
    <input type="number" name="${key}" aria-label="${label}" ${limits}
      inputmode="${quantity ? 'numeric' : 'decimal'}" placeholder="${key === 'cost' ? '待核价' : '待填'}">
  </label>`
}

function section([group, title, rows]) {
  const parts = rows.map(([key, label, unit]) => {
    const editor = input(key, label, unit)
    return `<div class="pf-row pf-line">
      <div class="pf-label"><span>${label}</span>${unit === '%' ? editor : ''}</div>
      ${unit === '¥' ? editor : cell(key, '¥')}
      ${unit === '$' ? editor : cell(key, '$')}
    </div>`
  }).join('')
  return `<details class="pf-group" ${group === 'income' || group === 'goods' ? 'open' : ''}>
    <summary class="pf-row">
      <span>${icon('chevron-right')}${group === 'income' ? '＋' : '−'} ${title}</span>${both(group)}
    </summary>
    ${parts}
    ${group === 'goods' ? '<div class="pf-explain" data-pf-freight></div>' : ''}
  </details>`
}

// 商品字段通过 DOM 的 value / textContent 赋值，避免把导入内容拼入 HTML。
export function profitPanel() {
  return `<section id="profitPanel" aria-labelledby="pf-title">
    <div class="pf-head">
      <h3 id="pf-title">${icon('calculator')} FBA 利润计算器</h3>
      <span>固定汇率　$1 = ¥${FX.toFixed(2)}</span>
    </div>
    <div class="pf-highlight" aria-live="polite">
      <div class="pf-key">
        <div><small data-pf-title>单件预估毛利润</small>${both('headline')}</div>
        <div><small>预估毛利率</small><strong data-pf-rate>—</strong></div>
      </div>
      <div class="pf-hint" data-pf-hint></div>
    </div>
    <div class="pf-row pf-legend"><span>每件收支</span><span>人民币 CNY</span><span>美元 USD</span></div>
    ${sections.map(section).join('')}
    <div class="pf-results">
      <div class="pf-row pf-quantity"><span>试算数量</span>${input('qty', '试算数量', '件')}</div>
      <div class="pf-row pf-total"><span>预估毛利润合计</span>${both('grossTotal')}</div>
      <div class="pf-row"><span>扣除营销与售后的余额 <b data-pf-net-rate></b></span>${both('netTotal')}</div>
    </div>
    <div class="pf-explain">毛利润按收入减去商品成本和亚马逊扣费计算。各项费率按商品售价与买家运费之和计提。</div>
    <div class="pf-actions">
      <span role="status"></span>
      <button class="btn" type="button" data-pf-reset>恢复默认</button>
      <button class="btn primary" type="button" data-pf-save>${icon('save')} 保存测算</button>
    </div>
  </section>`
}

function display(panel, values, meta) {
  const result = calc(values)
  const pending = result.gross == null && result.beforeCost != null
  const amounts = { ...result, headline: pending ? result.beforeCost : result.gross }
  for (const [key, , unit] of fields) {
    const n = values[key]
    if (n == null || n < 0 || (key === 'price' && n === 0)) continue
    if (unit === '%') {
      if (n <= 100 && result.income != null) amounts[key] = result.income * (n / 100)
    } else {
      amounts[key] = unit === '¥' ? n / FX : n
    }
  }
  if (result.qty != null) {
    if (result.gross != null) amounts.grossTotal = result.gross * result.qty
    if (result.net != null) amounts.netTotal = result.net * result.qty
  }
  for (const el of panel.querySelectorAll('[data-pf-amount]')) {
    const { pfAmount: key, unit } = el.dataset
    el.textContent = money(amounts[key], unit)
    if (key === 'grossTotal' || key === 'netTotal') el.dataset.tone = tone(amounts[key])
  }
  panel.querySelector('.pf-key').dataset.tone = pending ? 'pending' : tone(result.gross)
  panel.querySelector('[data-pf-title]').textContent = pending ? '单件余额 · 未扣采购成本' : '单件预估毛利润'
  panel.querySelector('[data-pf-rate]').textContent = pending ? '待核价' : pct(result.margin)
  panel.querySelector('[data-pf-net-rate]').textContent = result.netMargin == null ? '' : pct(result.netMargin)
  const hint = panel.querySelector('[data-pf-hint]')
  hint.textContent = result.missing.length
    ? (pending && result.missing.length === 1
      ? '填入采购成本即可查看预估毛利润和毛利率。'
      : '请补充或检查' + result.missing.join('、') + '。')
    : '单件毛利润尚未扣除营销与售后成本。'
  const rate = Number.isFinite(meta.freightRate) ? `，费率 ¥${meta.freightRate}/kg` : ''
  panel.querySelector('[data-pf-freight]').textContent = values.freight == null
    ? '头程运费可直接填入单件报价。'
    : `头程默认按实重和体积重中较大者计费${rate}，可改填单件报价。`
}

const normalize = n => n == null || n === '' || !Number.isFinite(Number(n)) ? null : Number(n)

export function bindProfit(r, meta, overrides, onSave) {
  const panel = document.getElementById('profitPanel')
  const inputs = [...panel.querySelectorAll('input')]
  const status = panel.querySelector('[role="status"]')
  const save = panel.querySelector('[data-pf-save]')
  const reset = panel.querySelector('[data-pf-reset]')
  const base = defaults(r, meta)
  const fill = values => {
    for (const el of inputs) el.value = normalize(values[el.name]) ?? ''
  }
  const read = () => Object.fromEntries(inputs.map(el => [el.name, normalize(el.value)]))
  const changes = () => Object.fromEntries(Object.entries(read()).filter(([k, v]) => v !== normalize(base[k])))
  const update = () => {
    const values = read()
    const price = panel.querySelector('[name="price"]')
    price.setCustomValidity(values.price === 0 ? '售价必须大于零' : '')
    display(panel, values, meta)
  }
  panel.querySelector('[name="price"]').required = normalize(base.price) != null
  fill({ ...base, ...overrides })
  update()
  status.textContent = Object.keys(overrides || {}).length ? '已使用本地测算' : '仅保存到本机'
  panel.addEventListener('input', () => {
    update()
    status.textContent = '尚未保存'
  })
  reset.addEventListener('click', () => {
    fill(base)
    update()
    status.textContent = '已恢复默认，保存后生效'
  })
  save.addEventListener('click', async () => {
    const invalid = inputs.find(el => !el.validity.valid)
    if (invalid) {
      const group = invalid.closest('details')
      if (group) group.open = true
      invalid.reportValidity()
      return
    }
    const edits = changes()
    const controls = [...inputs, save, reset]
    for (const el of controls) el.disabled = true
    status.textContent = '正在保存…'
    try {
      await onSave(edits)
      status.textContent = Object.keys(edits).length ? '测算已保存到本机' : '已使用默认值'
    } catch (err) {
      status.textContent = err?.message || '保存失败，请重试'
    } finally {
      for (const el of controls) el.disabled = false
    }
  })
}
