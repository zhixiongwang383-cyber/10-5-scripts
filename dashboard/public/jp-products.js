// 站点数据只用于展示。原始父体证据、人工复核与广告后贡献均由日本站后端判定。
export const unbatched = '~'
export const batchId = (p) => p.batch || unbatched
export const modes = { overview: '选品数据', specs: '规格与费用', photos: '看图选款' }

export function batchInfo(id) {
  if (!id || id === unbatched) return { label: '未标批次', date: '' }
  const jp = /^jp-(\d{8})-(12|extra|h6)$/.exec(id)
  const live = /^sorftime-jp-(\d{8})$/.exec(id)
  const stamp = jp?.[1] || live?.[1]
  const label = jp ? { 12: '初始 12 方向', extra: '扩展选品', h6: '半年新品' }[jp[2]] : live ? '在线核验' : id
  const date = stamp ? stamp.slice(0, 4) + '-' + stamp.slice(4, 6) + '-' + stamp.slice(6) : ''
  return { label, date }
}

export function batches(products) {
  const rows = new Map()
  for (const p of products) {
    const id = batchId(p)
    if (!rows.has(id)) rows.set(id, { id, ...batchInfo(id), count: 0, verified: '' })
    const item = rows.get(id)
    item.count++
    if (p.date > item.verified) item.verified = p.date
  }
  return [...rows.values()].sort(
    (a, b) =>
      Number(a.id === unbatched) - Number(b.id === unbatched) ||
      (b.date || b.verified).localeCompare(a.date || a.verified) ||
      b.id.localeCompare(a.id),
  )
}

export function productRow(p, mark, direction, month) {
  const { beforeAds } = p.calc
  const price = Object.hasOwn(p.fields, 'price') ? p.fields.price : p.price
  const batch = batchInfo(p.batch)
  // 采购未录入时只显示同一在售 ASIN 的已知扣费余额，不将其算入毛利率或试投状态。
  const reference = [p.price, p.fba, p.commissionRef].every(Number.isFinite)
    ? +(p.price - p.fba - p.commissionRef).toFixed(2)
    : null
  const current = mark?.current ? mark : null
  return {
    ...p,
    mark,
    directionName: direction?.name || mark?.name,
    category: p.productCategory || direction?.category || mark?.category,
    displayName: p.styleName || p.name || direction?.name || p.keyword || p.asin,
    batchName: batch.label,
    batchDate: batch.date,
    batchOrder: p.batch ? [batch.date || p.date || '', p.batch].join(' ') : null,
    familySales: p.salesScope === 'family' && p.salesMonth === month ? p.sales : null,
    ageMonths: p.selection.ageMonths,
    mom: p.selection.mom,
    yoy: p.selection.yoy,
    annual: p.selection.annual,
    searches: current?.searches,
    cpc: current?.cpc,
    topClicks: current?.top3ClickShare,
    low100: current?.low100Share,
    newShare: current?.newShare,
    newSalesShare: current?.newSalesShare,
    reference,
    estimatedGross: beforeAds,
    estimatedMargin: beforeAds != null && price > 0 ? (beforeAds * 100) / price : null,
    profit: p.calc.profit,
    margin: p.calc.margin,
    longest: p.dimensions?.[0],
  }
}

// 已测算的投放前贡献先单独排序，其余款式只在未扣采购的余额之间比较。
const pendingBalance = (p) => (p.fields?.cost == null ? p.reference : null)

export function orderProducts(rows, sort) {
  if (!sort?.field) return rows
  const sign = sort.asc ? 1 : -1
  return rows.slice().sort((a, b) => {
    const byBalance = sort.field === 'estimatedGross' && a.estimatedGross == null && b.estimatedGross == null
    const av = byBalance ? pendingBalance(a) : a[sort.field]
    const bv = byBalance ? pendingBalance(b) : b[sort.field]
    if (av == null || bv == null) return Number(av == null) - Number(bv == null)
    return (
      sign *
      (typeof av === 'number' ? av - bv : String(av).localeCompare(String(bv), 'zh-CN', { numeric: true }))
    )
  })
}

export function imageUrl(url, size) {
  if (
    !url ||
    !/^https:\/\/m\.media-amazon\.com\/images\/(?:W\/[a-zA-Z0-9_-]+\/images\/)?I\/[a-zA-Z0-9_+.%~-]+\.(?:jpe?g|png|webp)$/.test(
      url,
    )
  )
    return ''
  // 缩略图使用原图 ID。其它已核验的图片路径原样交给浏览器。
  return size ? url.replace(/(?:\._[A-Za-z0-9_]+_)?\.(jpe?g|png|webp)$/, '._SL' + size + '_.$1') : url
}

export function productViews({ esc, icon, num, money, pct, badge, star }) {
  const iconButton = (action, label, symbol, arg) =>
    `<button type="button" data-do="${action}" data-arg="${esc(arg)}" aria-label="${esc(label)}" title="${esc(label)}" class="icon">${icon(symbol, 17)}</button>`
  const pair = (v, sub, cls = '', title = '') =>
    `<span class="when ${cls}"${title ? ' title="' + esc(title) + '"' : ''}>${esc(v ?? '—')}${sub ? '<small>' + esc(sub) + '</small>' : ''}</span>`
  const growth = (v) =>
    v == null
      ? '<span class="estimateNone">—</span>'
      : `<strong class="delta ${v > 0 ? 'up' : v < 0 ? 'down' : ''}">${v > 0 ? '+' : ''}${v.toFixed(2)}%</strong>`
  const term = (p) => [p.mark?.name || p.directionName, p.keyword].filter(Boolean).join(' · ')
  const hint = (p) => [p.styleName, p.name, p.asin, term(p)].filter(Boolean).join('\n')
  const imageFallback = (label) =>
    `<span class="j-no-image" title="${label}">${icon('package', 20)}<small>${label}</small></span>`
  function photo(p, size = 160, interactive = true) {
    const url = imageUrl(p.image, size)
    const name = p.displayName || p.title || p.asin
    const picture = url
      ? `<img src="${esc(url)}" referrerpolicy="no-referrer" decoding="async" ${size ? 'loading="lazy"' : ''} alt="${esc(name)}" data-original="${esc(imageUrl(p.image))}">`
      : imageFallback('暂无图')
    return interactive && url
      ? `<button type="button" class="jp-photo" data-do="photo" data-arg="${esc(p.asin)}" title="点击放大主图" aria-label="放大主图 · ${esc(name)}">${picture}</button>`
      : `<span class="jp-photo">${picture}</span>`
  }
  function handleImageError(img) {
    if (!img.matches('.jp-photo img')) return
    if (img.dataset.original && img.src !== img.dataset.original) {
      img.src = img.dataset.original
      return
    }
    img.outerHTML = imageFallback('加载失败')
  }
  function batchCell(p, inline = false) {
    const name = p.batchName || '未标批次'
    const text = inline ? esc([name, p.batchDate].filter(Boolean).join(' · ')) : pair(name, p.batchDate)
    return `<button type="button" class="j-batch-link${inline ? ' jp-inline-batch' : ''}" data-do="batch" data-arg="${esc(batchId(p))}" title="${esc(p.batch || name)} · 查看本批商品">${text}</button>`
  }
  function nameCell(p) {
    return `<div class="namecell jp-item-name">${photo(p)}
      <div class="jp-item-text"><button type="button" data-do="product" data-arg="${esc(p.asin)}" title="${esc(hint(p))}"><b>${esc(p.displayName)}</b>
        <small>${esc(p.asin)}${p.keyword ? ' · ' + esc(term(p)) : ''}</small></button>${batchCell(p, true)}</div></div>`
  }
  function profitCell(p) {
    const known = p.estimatedGross != null
    if (!known && pendingBalance(p) == null)
      return `<span class="estimateNone" title="${esc(p.calc.missing.join('、'))}">待补费用</span>`
    const amount = known ? p.estimatedGross : p.reference
    const title = known
      ? '日本站按已保存的投放前贡献展示'
      : '在售价减参考佣金和 FBA 配送费。尚未扣除采购、头程、税费、其他费用和广告。'
    return `<span class="estimateCell ${known ? (amount >= 0 ? 'earned' : 'loss') : 'open'}" title="${title}">
      ${known ? '' : '<em>未扣采购</em>'}${money.cell(amount, known ? p.fields.fx : null)}</span>`
  }
  function stateCell(p) {
    if (p.qualified) {
      return `<span title="${esc(p.pickReason || p.selection.reason)}">${badge(p.pickReason ? '重点看款' : '符合条件')}</span><small class="marketStatus" title="${esc(p.reason)}">${esc(p.state)}</small>`
    }
    return (
      `<span title="${esc(p.reason)}">${badge(p.state)}</span>` +
      (p.mark
        ? `<small class="marketStatus ${p.mark.eligible ? 'marketPass' : ''}" title="${esc(p.mark.reason)}"><span class="jp-provider">Sorftime · </span>${esc(p.mark.state)}</small>`
        : '')
    )
  }
  const label = (key, title, render, help = '') => ({ key, title, render, help })
  const basic = [
    label('displayName', '产品信息', nameCell),
    label('batchOrder', '选品批次', batchCell, '点击批次查看同批商品'),
  ]
  const compactValue = (label, value) => `<small class="jp-combined">${esc(label)} ${esc(value)}</small>`
  const offerPrice = (p) =>
    p.price == null ? '<span class="estimateNone">暂无报价</span>' : money.cell(p.price)
  const price = label(
    'price',
    '售价',
    (p) => offerPrice(p) + compactValue('月搜', num(p.searches)),
    '日元原价与折合人民币，按日元原价排序',
  )
  const sales = label('familySales', '父体月销', (p) =>
    pair(num(p.familySales), p.familySales == null ? '待补数据' : p.salesMonth),
  )
  const decision = label('state', '新品筛选', stateCell)
  const market = [
    label('parentListed', '父体上架日期', (p) =>
      pair(p.parentListed, p.ageMonths == null ? '时长待核实' : num(p.ageMonths) + ' 个月'),
    ),
    price,
    label(
      'searches',
      '月搜索量',
      (p) => pair(num(p.searches)) + (p.cpc == null ? '' : money.cell(p.cpc, null, 'CPC ')),
      '近 30 天搜索量与同词精准参考竞价',
    ),
    label(
      'low100',
      '低评数占比',
      (p) =>
        pair(
          pct(p.low100),
          p.topClicks == null ? '' : '前三 ' + pct(p.topClicks),
          'j-competition',
          '首页自然位低评分数占比（100 档）与前三点击占比',
        ),
      '首页自然位按累计评分条数统计的 100 档占比，下排为前三商品点击占比',
    ),
    label(
      'newShare',
      '新品数占比',
      (p) => pair(pct(p.newShare), '销量 ' + pct(p.newSalesShare), 'j-competition'),
      '搜索结果新品数量份额与新品销量份额',
    ),
    sales,
    label('variations', '变体数', (p) => num(p.variations)),
    label(
      'parentReviewCount',
      '父体评分数',
      (p) => pair(num(p.parentReviewCount), 'Ratings') + compactValue('变体', num(p.variations)),
    ),
    label(
      'estimatedGross',
      '预估毛利润',
      (p) =>
        profitCell(p) + compactValue('毛利率', p.estimatedMargin == null ? '待核价' : pct(p.estimatedMargin)),
      '先按投放前贡献排序。未扣采购的商品单独按扣除参考佣金和 FBA 后的余额排序',
    ),
    label('estimatedMargin', '毛利率', (p) =>
      p.estimatedMargin == null ? '<span class="estimateNone">待核价</span>' : growth(p.estimatedMargin),
    ),
    ...[
      ['mom', '月环比'],
      ['yoy', '同月同比'],
      ['annual', '全年同比'],
    ].map(([k, t]) => label(k, t, (p) => growth(p[k]), '同词搜索量' + t + ' · 完整自然月，缺月留空')),
  ]
  const rating = (p) => (p.starRating == null ? '—' : p.starRating.toFixed(1) + ' / 5')
  const weight = (p) => (p.weight > 0 ? num(p.weight * 1000) + ' g' : '—')
  const specs = [
    label('parent', '父 ASIN', (p) =>
      pair(p.parent, p.variations == null ? '' : num(p.variations) + ' 个变体'),
    ),
    label(
      'brand',
      '品牌',
      (p) =>
        `<span class="jp-brand" title="${esc(p.brand)}">${esc(p.brand || '—')}</span>${compactValue('星级', rating(p))}`,
    ),
    label('starRating', '商品星级', rating),
    label(
      'longest',
      '包装尺寸 (cm)',
      (p) =>
        (p.dimensions?.length === 3 ? p.dimensions.map(num).join(' × ') : '—') +
        compactValue('实重', weight(p)),
      '按包装最长边排序',
    ),
    label('weight', '实重', weight),
    price,
    label('fba', 'FBA 费', (p) => money.cell(p.fba)),
    label(
      'commissionRef',
      '参考佣金',
      (p) => money.cell(p.commissionRef),
      '在售规格的 Sorftime 参考佣金，非手工成交数据',
    ),
    label('cpc', '参考 CPC', (p) => money.cell(p.cpc)),
    label('profit', '广告后贡献', (p) =>
      p.profit == null
        ? '<span class="estimateNone">待测算</span>'
        : money.cell(p.profit, p.fields.fx) +
          '<small class="jp-profit-percent">' +
          pct(p.margin) +
          '</small>',
    ),
  ]
  function columns(mode, rows) {
    const results = rows.some((p) => p.mark?.channel === 'results')
    const first = !results || rows.some((p) => p.mark?.channel === 'firstPage')
    return [
      ...basic,
      ...(mode === 'specs'
        ? specs
        : market.filter((c) => (c.key !== 'newShare' || results) && (c.key !== 'low100' || first))),
      decision,
    ]
  }
  function table(rows, mode, sort, compact = false) {
    const cols = columns(mode, rows)
    const head = cols
      .map(({ key, title, help }) => {
        const picked = sort.field === key
        const order = picked ? (sort.asc ? 'ascending' : 'descending') : 'none'
        const cue = picked
          ? icon(sort.asc ? 'arrow-up' : 'arrow-down', 13)
          : compact
            ? ''
            : icon('chevrons-up-down', 12)
        return `<th scope="col" data-field="${key}" aria-sort="${order}"><button type="button" data-do="sort" data-arg="${key}" title="${esc(help || '按' + title + '排序')}">${title}${cue}</button></th>`
      })
      .join('')
    return `<div class="jp-table-scroll" role="region" aria-label="日本站选品表" tabindex="0"><table class="products jp-products ${mode === 'specs' ? 'jp-specs' : ''}">
      <thead><tr>${head}<th scope="col">操作</th></tr></thead><tbody>${rows
        .map(
          (p) =>
            `<tr data-do="product" data-arg="${esc(p.asin)}">${cols.map((c) => `<td data-field="${c.key}" data-label="${c.title}">${c.render(p)}</td>`).join('')}
          <td><div class="cell-actions">${star(p)}${iconButton('product', '查看详情', 'chevron-right', p.asin)}</div></td></tr>`,
        )
        .join('')}</tbody></table></div>`
  }
  function gallery(rows) {
    return `<div class="jp-gallery">${rows
      .map(
        (p) => `<article class="jp-tile" data-do="product" data-arg="${esc(p.asin)}">
      ${photo(p, 500)}${star(p)}
      <button class="jp-tile-title" type="button" data-do="product" data-arg="${esc(p.asin)}" title="${esc(hint(p))}">${esc(p.displayName)}</button>
      <small title="${esc(term(p))}">${esc(p.asin)} · ${esc(term(p))}</small>
      <div class="jp-tile-stats"><b>${offerPrice(p)}</b><span>父体月销 <b>${num(p.familySales)}</b></span></div>
      <small>父体上架　${esc(p.parentListed || '待核实')}</small>
      ${p.qualified && p.pickReason ? `<p class="jp-pick-note">${esc(p.pickReason)}</p>` : ''}
      <div class="jp-tile-bottom">${batchCell(p)}${badge(p.qualified ? (p.pickReason ? '重点看款' : '符合条件') : p.state)}</div></article>`,
      )
      .join('')}</div>`
  }
  function picker(products, selected) {
    const list = batches(products)
    if (!list.length && !selected) return ''
    if (selected && !list.some((r) => r.id === selected))
      list.push({ id: selected, date: '', label: '未找到此批次', count: 0 })
    const opts = [{ id: '', label: '全部批次', count: products.length }, ...list]
    return `<span class="batchPicker"><label class="select">${icon('layers', 15)}
      <select id="batchFilter" aria-label="选择选品批次" title="${esc(selected || '全部批次')}">${opts
        .map(
          (b) =>
            `<option value="${esc(b.id)}" ${selected === b.id ? 'selected' : ''}>${esc([b.date, b.label, b.count + ' 款'].filter(Boolean).join(' · '))}</option>`,
        )
        .join('')}</select>${icon('chevron-down', 14)}</label></span>`
  }
  function preview(sequence, asin, openDetail, fromDetail) {
    const dialog = document.createElement('dialog')
    dialog.className = 'jp-lightbox'
    dialog.setAttribute('aria-label', '商品大图')
    let index = sequence.findIndex((p) => p.asin === asin)
    if (index < 0) return
    document.body.append(dialog)
    dialog.innerHTML = `<div class="jp-photo-bar"><strong>商品主图</strong><span id="jp-index"></span>
        <button class="icon" data-pic="close" aria-label="关闭大图" autofocus>${icon('x', 23)}</button></div>
      <div class="jp-photo-stage">
        <button type="button" data-pic="prev" aria-label="上一款" title="上一款 (←)">${icon('chevron-left', 24)}</button>
        <div id="jp-full"></div>
        <button type="button" data-pic="next" aria-label="下一款" title="下一款 (→)">${icon('chevron-right', 24)}</button>
      </div>
      <div class="jp-photo-note" aria-live="polite"><div id="jp-caption"></div>
        <button class="btn primary" data-pic="detail">${fromDetail ? '返回详情' : '查看详情'}</button></div>`
    const show = (next) => {
      index = (next + sequence.length) % sequence.length
      const p = sequence[index]
      dialog.querySelector('#jp-full').innerHTML = photo(p, 0, false)
      dialog.querySelector('#jp-index').textContent = index + 1 + ' / ' + sequence.length
      dialog.querySelector('#jp-caption').innerHTML =
        `<b>${esc(p.displayName)}</b><small>${esc([p.asin, p.batchName, p.batchDate, p.price == null ? '暂无报价' : money.text(p.price), '父体月销 ' + num(p.familySales)].filter(Boolean).join(' · '))}</small>`
    }
    if (sequence.length < 2)
      dialog.querySelectorAll('.jp-photo-stage button').forEach((b) => {
        b.hidden = true
      })
    dialog.addEventListener('click', (e) => {
      const control = e.target.closest('[data-pic]')?.dataset.pic
      if (control === 'prev') show(index - 1)
      if (control === 'next') show(index + 1)
      if (control === 'close' || control === 'detail' || e.target === dialog) dialog.close()
      if (control === 'detail' && !fromDetail) openDetail(sequence[index].asin)
    })
    dialog.addEventListener('keydown', (e) => {
      if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
        e.preventDefault()
        if (sequence.length > 1) show(index + (e.key === 'ArrowLeft' ? -1 : 1))
      }
    })
    dialog.addEventListener('close', () => dialog.remove(), { once: true })
    show(index)
    dialog.showModal()
  }
  return {
    photo,
    handleImageError,
    nameCell,
    profitCell,
    batchCell,
    growth,
    table,
    gallery,
    picker,
    preview,
    columns,
  }
}
