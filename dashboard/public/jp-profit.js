import { yen, yuan, jpyToCny, rateText } from './jp-money.js'

const units = { JPY: '日元', CNY: '人民币', '%': '%' }
const inputs = [
  ['price', '单件成交总价', 'JPY'],
  ['fba', 'FBA 配送费', 'JPY'],
  ['commissionFee', '佣金金额', 'JPY'],
  ['commission', '或有效佣金率', '%'],
  ['cost', '采购成本', 'CNY'],
  ['freight', '头程运费', 'CNY'],
  ['fx', '1 元人民币兑', 'JPY'],
  ['tax', '净税费预留', 'JPY'],
  ['other', '仓储、售后等', 'JPY'],
  ['cpc', '平均点击费 CPC', 'JPY'],
  ['cvr', '广告转化率', '%'],
]

const outputs = [
  ['beforeAds', '投放前贡献', 'JPY'],
  ['adCost', '每单广告费', 'JPY'],
  ['breakCpc', '保本 CPC', 'JPY'],
  ['profit', '广告后贡献', 'JPY'],
  ['commissionFee', '销售佣金', 'JPY'],
  ['margin', '广告后贡献率', '%'],
]
const number = new Intl.NumberFormat('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

function field([key, label, unit]) {
  const min = key === 'price' || key === 'fx' ? 1e-8 : 0
  return `<label>${label}<span>
    <input name="${key}" type="number" step="any" min="${min}" max="${unit === '%' ? 100 : 1e12}"
      inputmode="decimal" placeholder="待填" aria-label="${label} ${units[unit]}">${units[unit]}
  </span>${unit === '%' ? '' : '<small class="jpf-conversion" data-convert="' + key + '"></small>'}</label>`
}

function guidance(result, margin, price, cvr, fx) {
  const messages = []
  if (Number.isFinite(result.beforeAds) && Number.isFinite(price) && cvr > 0) {
    const cap = ((result.beforeAds - (price * margin) / 100) * cvr) / 100
    messages.push(
      cap > 0
        ? '若要保留 ' +
            margin +
            '% 贡献率，平均 CPC 需控制在 ' +
            number.format(Math.floor(cap * 100) / 100) +
            ' 日元' +
            (fx > 0 ? '（约' + yuan(jpyToCny(Math.floor(cap * 100) / 100, fx)) + ' 元）' : '') +
            '以内。'
        : '按当前成本与成交价，目标贡献率没有留出付费推广空间。',
    )
  }
  if (result.breakCvr > 100) messages.push('即使每次点击都成交也无法保本。')
  else if (result.breakCvr > 0)
    messages.push('按当前点击费，保本转化率约为 ' + number.format(result.breakCvr) + '%。')
  if (result.beforeAds < 0) messages.push('投放前已经亏损，无保本出价空间。先核对售价与履约成本。')
  else if (result.beforeAds === 0) messages.push('投放前刚好保本，无法承担付费点击。')
  else if (result.profit < 0) messages.push('点击费已高于保本线，先降低点击成本或改善转化。')
  else if (result.profit > 0 && result.margin < margin) messages.push('有正贡献，但未达到目标贡献率。')
  else if (result.profit > 0)
    messages.push('可分组小额验证日文精准词和同用途 ASIN，按各组实际点击费与转化率复算。')
  else if (result.profit === 0) messages.push('当前试算刚好保本，尚无缓冲。')
  if (result.missing?.length) messages.push('还需填写' + result.missing.join('、') + '。')
  return messages.join(' ')
}

export function mountProfit(container, product, fields, save, minMargin, money) {
  container.innerHTML = `<section class="jp-profit" aria-label="日本站单件测算">
    <div class="jpf-head">
      <h3>单件收益与试投</h3>
      <a href="https://sell.amazon.co.jp/pricing" target="_blank" rel="noopener noreferrer">核对日本站费表 ↗</a>
    </div>
    <div class="jpf-rate">本款单独测算，修改汇率不会改变其他商品。
      <button type="button" class="textbtn" data-use-display>采用展示汇率 · 1 元兑 ${rateText(money.rate())} 日元</button></div>
    <div class="jpf-fields">${inputs.map(field).join('')}</div>
    <div class="jpf-note">成交总价含买家支付的运费等。佣金金额优先，按类目、价格档和最低佣金核实。净税费只填尚未扣除的部分。无费用请明确填 0。</div>
    <div class="jpf-note jpf-warning"></div>
    <div class="jpf-results">
      ${outputs.map(([key, label, unit]) => `<div><small>${label} · ${units[unit]}</small><strong data-jpf="${key}">—</strong>${unit === 'JPY' ? '<small class="jpf-conversion" data-converted="' + key + '"></small>' : ''}</div>`).join('')}
    </div>
    <div class="jpf-message" aria-live="polite"></div>
    <div class="jpf-note">按每笔广告订单售出一件估算。每单广告费 = CPC ÷ 转化率，保本 CPC = 投放前贡献 × 转化率。实际点击费与广告出价可能不同。</div>
    <div class="jpf-actions">
      <small role="status"></small>
      <button class="btn" type="button" data-jpf-reset>恢复默认</button>
      <button class="btn primary" type="button" data-jpf-save>保存测算</button>
    </div>
  </section>`
  const panel = container.querySelector('.jp-profit')
  const controls = [...panel.querySelectorAll('input')]
  const reset = panel.querySelector('[data-jpf-reset]')
  const submit = panel.querySelector('[data-jpf-save]')
  const status = panel.querySelector('[role="status"]')
  const message = panel.querySelector('.jpf-message')
  const warning = panel.querySelector('.jpf-warning')
  const rateInput = panel.querySelector('[name=fx]')
  const useDisplay = panel.querySelector('[data-use-display]')
  // 表单缩短汇率的小数位数，未修改时保持原始精度。保存才会写入该 ASIN。
  let exactRate
  function setRate(value) {
    exactRate = value
    rateInput.value = value > 0 ? rateText(value) : ''
  }
  const currentRate = () => exactRate ?? rateInput.valueAsNumber
  const base = { price: product.price, fba: product.fba }
  const fill = (overrides) => {
    const values = { ...base, ...overrides }
    for (const el of controls) el.value = values[el.name] ?? ''
    setRate(Object.hasOwn(overrides, 'fx') ? overrides.fx : money.rate())
  }
  const read = () =>
    Object.fromEntries(
      controls
        .map((el) => [el.name, el.value === '' ? null : el === rateInput ? currentRate() : el.valueAsNumber])
        .filter(([key, value]) => key === 'fx' || value !== (base[key] ?? null)),
    )
  function display(result) {
    const fx = currentRate()
    const ready = rateInput.validity.valid && fx > 0
    for (const [key, , unit] of inputs) {
      if (unit === '%') continue
      const field = panel.querySelector('[name=' + key + ']')
      const amount = field.valueAsNumber
      const line = panel.querySelector('[data-convert=' + key + ']')
      line.textContent =
        !ready || !Number.isFinite(amount) || !field.validity.valid
          ? ''
          : key === 'fx'
            ? '100 日元 ≈ ' + rateText(100 / fx) + ' 元人民币'
            : '≈ ' + (unit === 'CNY' ? yen(amount * fx) : yuan(jpyToCny(amount, fx)))
    }
    for (const el of panel.querySelectorAll('[data-jpf]')) {
      const amount = result[el.dataset.jpf]
      el.textContent = Number.isFinite(amount) ? number.format(amount) : '—'
      el.classList.toggle('jpf-loss', amount < 0)
      const line = panel.querySelector('[data-converted="' + el.dataset.jpf + '"]')
      if (line) {
        line.textContent = !ready || !Number.isFinite(amount) ? '' : '≈ ' + yuan(jpyToCny(amount, fx))
        line.classList.toggle('jpf-loss', amount < 0)
      }
    }
    message.textContent = guidance(
      result,
      minMargin,
      panel.querySelector('[name=price]').valueAsNumber,
      panel.querySelector('[name=cvr]').valueAsNumber,
      fx,
    )
  }

  let timer,
    sequence = 0
  function update(delay = 0) {
    clearTimeout(timer)
    const ticket = ++sequence
    display({})
    const edits = read()
    warning.textContent =
      edits.price != null
        ? '已改动售价，请重新核对佣金和 FBA 配送费，尤其注意 ' +
          money.text(1000, currentRate()) +
          ' 上下的配送费分档。'
        : ''
    if (controls.some((el) => !el.validity.valid)) {
      message.textContent = '请检查标红的数值。售价和汇率需大于 0，百分比不超过 100。'
      return
    }
    timer = setTimeout(async () => {
      try {
        const response = await fetch('/api/jp/calculate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asin: product.asin, fields: edits }),
        })
        const result = await response.json()
        if (!response.ok) throw new Error(result.error || '本机测算失败')
        if (ticket === sequence) display(result)
      } catch (error) {
        if (ticket === sequence) message.textContent = error.message || '请检查本机服务'
      }
    }, delay)
  }
  panel.addEventListener('input', (e) => {
    if (e.target === rateInput) exactRate = null
    status.textContent = '尚未保存'
    update(180)
  })
  useDisplay.addEventListener('click', () => {
    setRate(money.rate())
    status.textContent = '已采用展示汇率，尚未保存'
    update()
  })
  reset.addEventListener('click', () => {
    fill({})
    status.textContent = '已恢复默认，保存后生效'
    update()
  })
  submit.addEventListener('click', async () => {
    if (controls.some((el) => !el.reportValidity())) return
    const edits = read()
    const buttons = [reset, submit, useDisplay, ...controls]
    for (const el of buttons) el.disabled = true
    status.textContent = '正在保存…'
    try {
      await save(edits)
      status.textContent = '测算已保存到本机'
    } catch (error) {
      status.textContent = error?.message || '保存失败，请重试'
    } finally {
      for (const el of buttons) el.disabled = false
    }
  })
  fill(fields)
  status.textContent = Object.keys(fields || {}).length ? '已载入本机测算' : '仅保存到本机'
  update()
}
