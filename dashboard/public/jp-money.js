// 日本站的原始价格、门槛和排序始终使用日元。手工保存的单品汇率独立于页面展示汇率。
const yenNumber = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 })
const yuanNumber = new Intl.NumberFormat('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const rateNumber = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 10, useGrouping: false })
const valid = (value) => Number.isFinite(value) && value > 0
export const yen = (value) => (Number.isFinite(value) ? yenNumber.format(value) + ' 日元' : '—')
export const yuan = (value) => (Number.isFinite(value) ? '人民币 ' + yuanNumber.format(value) : '—')
export const rateText = (value) => (valid(value) ? rateNumber.format(+value.toPrecision(8)) : '—')

export function jpyToCny(amount, jpyPerCny) {
  if (!Number.isFinite(amount) || !valid(jpyPerCny)) return null
  // 排除倒数运算引入的尾数误差。人民币按分四舍五入，负值与正值对称。
  const abs = Math.abs(amount / jpyPerCny) * 100
  const cents = Math.round(+abs.toPrecision(14))
  return cents ? (Math.sign(amount) * cents) / 100 : 0
}

export function japanMoney(read) {
  const rate = () => {
    const exchange = read()
    return exchange?.manual ?? (valid(exchange?.quote?.cnyPer100) ? 100 / exchange.quote.cnyPer100 : null)
  }
  const converted = (value, fx) => jpyToCny(value, fx ?? rate())
  function text(value, fx) {
    const other = converted(value, fx)
    return yen(value) + (other == null ? '' : ' ≈ ' + yuan(other) + ' 元')
  }
  function cell(value, fx, prefix = '') {
    if (!Number.isFinite(value)) return '—'
    const other = converted(value, fx)
    const basis = fx == null ? '展示汇率' : '已保存的单品汇率'
    return `<span class="jp-money" title="${text(value, fx)} · ${basis} 1 元人民币兑 ${rateText(fx ?? rate())} 日元">
      <span class="jp-yen">${prefix}${yen(value)}</span>${other == null ? '' : '<small class="jp-yuan">' + yuan(other) + '</small>'}</span>`
  }
  function button() {
    const state = read()
    if (!state) return ''
    const source = state.manual ? '手动' : '中行 ' + state.quote.date
    const price = state.manual ? 100 / state.manual : state.quote.cnyPer100
    return `<button type="button" data-do="exchange" class="jp-exchange" aria-label="调整日元人民币展示汇率" title="点击调整汇率，已保存的单品测算不受影响">
      <span>100 日元 ≈ ${rateText(price)} 元人民币</span><small>${source}</small><span class="jp-exchange-edit">调整</span></button>`
  }
  const report = () => ({
    展示汇率来源: () => (read().manual ? '手动设置' : '中行折算价'),
    牌价日期: () => (read().manual ? '' : read().quote.date),
    展示汇率每元人民币兑日元: rate,
  })
  return { rate, converted, text, cell, button, report }
}

// 仅在用户打开日本站且牌价早于北京时间今天时更新，未联网仍可使用本机数据。
export async function rateForVisit(state, api, today, cache) {
  if (state.manual != null || state.quote.date >= today) return state
  const key = 'jp-quote-last-check'
  try {
    if (cache?.getItem(key) === today) return state
  } catch {
    /* 禁用浏览器存储时仍允许获取公开牌价。 */
  }
  let updated
  try {
    updated = await api('exchange-refresh', {})
  } catch {
    return state
  }
  try {
    cache?.setItem(key, today)
  } catch {
    /* 牌价已保存在本机工作库。 */
  }
  return updated
}

export function editExchange({ state, money, api, open, modal, apply, notify }) {
  open(
    '日元与人民币汇率',
    `
    <div class="jp-fx-editor">
      <div class="jp-fx-source">
        <div><a class="textbtn" href="https://www.bankofchina.com/sourcedb/whpj/" target="_blank" rel="noopener noreferrer">中国银行折算价 ↗</a>
          <b data-quote></b><small data-published></small></div>
        <button type="button" class="btn" data-update-rate>更新牌价</button>
      </div>
      <p>展示汇率用于标价、平台费用和参考余额。已保存的单品利润继续使用测算时的汇率。</p>
      <form id="jp-fx-form">
        <label>1 元人民币兑换多少日元
          <span><input name="jpyPerCny" class="j-input" type="number" required step="any" min="0.00000001" max="1000000000000" inputmode="decimal" aria-label="每元人民币兑日元">日元</span>
        </label>
        <div data-fx-preview aria-live="polite"></div>
        <div class="actions"><button class="btn" type="button" data-bank-rate>使用中行牌价</button>
        <button class="btn primary" type="submit">保存自定义汇率</button></div>
      </form>
      <div class="jp-fx-status" role="status"></div>
    </div>`,
  )
  const form = modal.querySelector('#jp-fx-form')
  const input = form.elements.jpyPerCny
  const find = (s) => modal.querySelector(s)
  const status = find('.jp-fx-status')
  const editor = find('.jp-fx-editor')
  // 输入框只展示有限位倒数。用户未编辑时，预览和保存都使用原始中行牌价。
  const chosenRate = () => (input.dataset.edited ? input.valueAsNumber : money.rate())
  const preview = () => {
    const fx = chosenRate()
    find('[data-fx-preview]').textContent = !input.validity.valid
      ? '请输入有效的正数汇率。'
      : '按输入值，100 日元 ≈ ' + rateText(100 / fx) + ' 元人民币，' + money.text(1000, fx)
  }
  const showQuote = () => {
    find('[data-quote]').textContent = '100 日元 ≈ ' + rateText(state.quote.cnyPer100) + ' 元人民币'
    find('[data-published]').textContent =
      '发布日 ' + state.quote.date + ' · 当前使用' + (state.manual ? '自定义汇率' : '中行折算价')
    find('[data-bank-rate]').disabled = !state.manual
  }
  input.value = String(state.manual ?? rateText(money.rate()))
  showQuote()
  preview()
  let busy = false
  async function request(refresh, manual = null) {
    if (busy) return
    busy = true
    const controls = editor.querySelectorAll('button,input')
    controls.forEach((el) => (el.disabled = true))
    status.textContent = refresh ? '正在读取中行牌价…' : '正在保存…'
    try {
      state = await api(refresh ? 'exchange-refresh' : 'exchange', refresh ? {} : { jpyPerCny: manual })
      apply(state)
      if (!modal.open || !editor.isConnected) return
      if (refresh) {
        status.textContent = state.manual ? '已更新参考牌价。当前仍使用自定义汇率。' : '已更新中行牌价。'
        if (!state.manual && !input.dataset.edited) input.value = rateText(money.rate())
        preview()
      } else {
        modal.close()
        notify('已更新日本站展示汇率')
      }
    } catch (error) {
      status.textContent = error.message
    } finally {
      busy = false
      controls.forEach((el) => (el.disabled = false))
      if (editor.isConnected) showQuote()
    }
  }
  input.oninput = () => {
    input.dataset.edited = 'true'
    preview()
  }
  find('[data-update-rate]').onclick = () => request(true)
  find('[data-bank-rate]').onclick = () => request(false)
  form.onsubmit = (e) => {
    e.preventDefault()
    if (form.reportValidity()) request(false, chosenRate())
  }
}
