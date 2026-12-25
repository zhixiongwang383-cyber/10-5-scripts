const blue = '#3173f7',
  green = '#11bda4'
const num = (v) => v.toLocaleString('zh-CN')

export function daysOf(rows) {
  const days = new Map()
  for (const { firstDate: date, status } of rows) {
    if (!date) continue
    if (!days.has(date)) days.set(date, { date, total: 0, review: 0, pass: 0, avoid: 0 })
    const d = days.get(date)
    d.total++
    if (status.startsWith('待复核')) d.review++
    if (status === '通过') d.pass++
    if (status === '避雷') d.avoid++
  }
  return [...days.values()].sort((a, b) => a.date.localeCompare(b.date))
}

// 横坐标是有调研记录的日期，每段曲线限制在两个端点的数值范围内。
function curve(points) {
  return points
    .map(([x, y], i) => {
      if (i === 0) return `M${x},${y}`
      const [a, b] = points[i - 1],
        dx = (x - a) * 0.42
      return `C${a + dx},${b} ${x - dx},${y} ${x},${y}`
    })
    .join(' ')
}

function fill(id, color, opacity = 0.22) {
  return `<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="${color}" stop-opacity="${opacity}"/>
    <stop offset="100%" stop-color="${color}" stop-opacity=".015"/>
  </linearGradient></defs>`
}

export function spark(data, id, color, label) {
  const peak = Math.max(1, ...data)
  const line = curve(data.map((v, i) => [2 + (i * 102) / Math.max(1, data.length - 1), 39 - (34 * v) / peak]))
  return `<svg class="spark" viewBox="0 0 106 44" preserveAspectRatio="none" aria-label="${label}">
    <title>${label}</title>${fill(id, color, 0.27)}
    <path d="${line}V44H2Z" fill="url(#${id})"/>
    <path d="${line}" stroke="${color}" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linecap="round" fill="none"/>
  </svg>`
}

export function trend(target, days) {
  if (!days.length) {
    target.textContent = '暂无含首次查询日期的数据'
    return
  }
  const w = target.clientWidth,
    h = target.clientHeight
  const l = 34,
    r = w - 18,
    t = 14,
    b = h - 28,
    dx = (r - l) / Math.max(days.length - 1, 1)
  const step = Math.ceil(Math.max(1, ...days.map((d) => d.total)) / 100) * 25
  const x = (i) => l + dx * i,
    y = (v) => b - ((b - t) * v) / (4 * step)
  let body = ''
  for (let j = 0; j <= 4; j++) {
    const v = step * j
    body += `<path d="M${l} ${y(v)}H${r}" stroke="#e3eaf3" stroke-dasharray="4 4"/>
      <text x="${l - 10}" y="${y(v) + 4}" text-anchor="end">${num(v)}</text>`
  }
  const stride = Math.max(1, Math.ceil(39 / dx))
  for (let j = days.length - 1; j >= 0; j -= stride) {
    body += `<text x="${x(j)}" y="${h - 4}" text-anchor="middle">${days[j].date.slice(5).replace('-', '/')}</text>`
  }
  for (const [field, color] of [
    ['total', blue],
    ['review', green],
  ]) {
    const d = curve(days.map((a, i) => [x(i), y(a[field])]))
    body += `${fill(field, color, 0.21)}
      <path fill="url(#${field})" d="${d}V${b}H${l}Z"/>
      <path fill="none" stroke="${color}" stroke-width="2.7" stroke-linecap="round" d="${d}"/>`
    if (days.length <= 15)
      body += days
        .map(
          (a, i) =>
            `<circle cx="${x(i)}" cy="${y(a[field])}" r="3.1" fill="white" stroke="${color}" stroke-width="1.9"/>`,
        )
        .join('')
  }
  target.innerHTML = `<svg viewBox="0 0 ${w} ${h}" aria-label="按首次查询日统计调研方向和其中当前待复核的方向">${body}<g id="hover"></g></svg><div class="charttip" hidden></div>`
  const tip = target.lastElementChild,
    marker = target.querySelector('#hover')
  target.onpointermove = (e) => {
    const px = e.clientX - target.getBoundingClientRect().left
    const i = Math.min(days.length - 1, Math.max(0, Math.round((px - l) / dx)))
    const d = days[i]
    tip.innerHTML = `<b>${d.date}</b><br>新增方向　${num(d.total)}<br>待复核　　${num(d.review)}`
    tip.style.left = Math.max(0, Math.min(w - 136, x(i) + (x(i) > w / 2 ? -136 : 12))) + 'px'
    tip.hidden = false
    marker.innerHTML = `<path d="M${x(i)} ${t}V${b}" stroke="#aab8d0" stroke-dasharray="4"/>
      <circle cx="${x(i)}" cy="${y(d.total)}" r="5" fill="${blue}" stroke="white" stroke-width="2"/>
      <circle cx="${x(i)}" cy="${y(d.review)}" r="5" fill="${green}" stroke="white" stroke-width="2"/>`
  }
  target.onpointerleave = () => {
    tip.hidden = true
    marker.innerHTML = ''
  }
}

export function ring(counts) {
  const total = counts.reduce((acc, c) => acc + c[1], 0)
  let offset = 0,
    arcs = '',
    legend = ''
  for (const [label, value, color] of counts) {
    const pct = total ? (100 * value) / total : 0
    const gap = Math.min(0.55, pct * 0.33)
    if (value)
      arcs += `<circle data-filter="${label}" cx="92" cy="92" r="76" pathLength="100" stroke-width="26" stroke="${color}" fill="none" transform="rotate(-90 92 92)" stroke-dasharray="${pct - gap} ${100 - pct + gap}" stroke-dashoffset="${-offset}"><title>${label} · ${num(value)}</title></circle>`
    offset += pct
    legend += `<button data-filter="${label}" title="查看${label}方向"><i style="background:${color}"></i>${label} <strong>${num(value)}</strong><span>${pct.toFixed(1)}%</span></button>`
  }
  return `<div class="ring"><svg viewBox="0 0 184 184">${arcs}</svg><div><b>${num(total)}</b>方向总数</div></div><div class="legend">${legend}</div>`
}

export function ocean() {
  return `<svg viewBox="0 0 240 185" preserveAspectRatio="none" fill="none">${Array.from(
    { length: 38 },
    (_, k) =>
      `<path d="M-10 ${96 - k * 0.85} C76 ${36 + k * 1.2} 124 ${177 - k * 3.8} 255 ${32 + k * 1.9}" stroke="${k > 19 ? '#55c6ff' : '#487eff'}" stroke-width=".7" opacity="${0.13 + k * 0.003}"/>`,
  ).join('')}</svg>`
}

// 纵轴用平方根标度，保留供需比极高的点，同时避免普通线索挤在底部。
export function opportunityPlot(el, rows, rules, describe) {
  const items = rows.filter((r) => r.araClickRate != null && r.supplyDemandRatio != null)
  if (!items.length) {
    el.innerHTML = '<p>当前条件下没有同时含供需比与点击集中度的记录。</p>'
    return
  }
  const w = el.clientWidth,
    h = el.clientHeight,
    l = 40,
    b = h - 26,
    r = w - 21,
    t = 14
  const max = (field, initial) => items.reduce((v, row) => Math.max(row[field] || 0, v), initial)
  const end = Math.ceil(max('araClickRate', Math.max(10, rules.maxClick)) / 10) * 10
  const rootMax = Math.ceil(Math.sqrt(max('supplyDemandRatio', Math.max(4, rules.minRatio))) / 4) * 4
  const volume = max('searches', 1)
  const x = (v) => l + ((r - l) * v) / end,
    y = (v) => b - ((b - t) * Math.sqrt(v)) / rootMax
  let contents = `<path d="M${l} ${t} H${x(rules.maxClick)}V${y(rules.minRatio)}H${l}Z" fill="#f2fbf9"/>`
  for (let j = 0; j <= 4; j++) {
    const v = ((rootMax * j) / 4) ** 2,
      k = (j * end) / 4
    contents += `<path d="M${l} ${y(v)}H${r}M${x(k)} ${t}V${b}" stroke="#dce6ef" stroke-dasharray="3 4"/>
      <text x="${l - 9}" y="${y(v) + 4}" text-anchor="end">${num(v)}</text>
      <text x="${x(k)}" y="${h - 5}" text-anchor="middle">${k}%</text>`
  }
  contents += `<path d="M${l} ${y(rules.minRatio)}H${r}M${x(rules.maxClick)} ${t}V${b}" stroke="#5bb9b2" stroke-dasharray="4 4"/>`
  const palette = { 优先复核: '#1e72f2', 风险待核: '#f4a12d' }
  contents += items
    .slice()
    .reverse()
    .map((row) => {
      const radius = row.searches == null ? 3 : 3 + 8 * Math.sqrt(row.searches / volume)
      const color = palette[row.state] || '#9aacc5'
      return `<circle data-record="radar:${row._index}" fill="${color}" stroke="${color}" fill-opacity=".55" cx="${x(row.araClickRate)}" cy="${y(row.supplyDemandRatio)}" r="${radius}"/>`
    })
    .join('')
  el.innerHTML = `<svg viewBox="0 0 ${w} ${h}" aria-label="横轴为点击集中度，纵轴为供需比">${contents}</svg>`
  el.onpointerover = (e) => {
    if (e.target.dataset.record) describe(e.target.dataset.record)
  }
  describe('radar:' + items[0]._index)
}
