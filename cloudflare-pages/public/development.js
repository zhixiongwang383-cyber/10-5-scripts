// 确定开发按在售 ASIN 管理。没有记录表示未加入，空数组表示已加入、待补供应商。
export const supplierLimit = 3

export function supplierUrl(value) {
  if (!/^https?:\/\/[^/?#@]+(?:[/?#]|$)/i.test(value) || /[\s\\\u0000-\u001f\u007f]/.test(value)) return ''
  try {
    const url = new URL(value)
    if (url.username || url.password || !url.hostname) return ''
    return url.href
  } catch {
    return ''
  }
}

export function supplierInput(form) {
  const read = key => String(form.get(key) ?? '').trim()
  const supplier = { name: read('name'), url: read('url'), contact: read('contact') }
  if (!supplier.name && !supplier.url && !supplier.contact) throw new Error('请至少填写一项供应商信息。')
  if (supplier.url && !supplierUrl(supplier.url)) throw new Error('请填写完整的 http:// 或 https:// 供应商链接。')
  return supplier
}

export function createDevelopment({ data, icon, esc, clean, num, usd, productName, profitCell, dialog, detail, notify, save }) {
  const suppliers = r => data.development?.[r.asin] ?? null
  const selected = () => data.products.filter(r => suppliers(r) !== null)
  const count = () => selected().length
  const supplierLabel = (s, i) => s.name || (supplierUrl(s.url) && new URL(s.url).hostname) || '供应商 ' + (i + 1)

  function matches(r, { query, status }) {
    const items = suppliers(r)
    if (items === null || (status === 'missing' && items.length) || (status === 'linked' && !items.length)) return false
    const q = clean(query)
    return !q || r._search.includes(q) || items.some(s => clean([s.name, s.url, s.contact].join(' ')).includes(q))
  }

  function library(filters, panel) {
    return `<section class="card library devLibrary">
      <div class="filters">
        <div id="devTabs" role="group" aria-label="供应商状态"></div>
        <label class="input">${icon('search', 16)}<input type="search" id="query" aria-label="搜索开发产品" placeholder="搜索产品、ASIN、供应商或联系方式" value="${esc(filters.query)}"></label>
        <span id="count"></span>
      </div>${panel}
    </section>`
  }

  function results(rows, filters) {
    const products = selected()
    const linked = products.filter(r => suppliers(r).length).length
    document.getElementById('devTabs').innerHTML = [
      ['', '全部产品', products.length], ['missing', '待添加供应商', products.length - linked], ['linked', '已有供应商', linked],
    ].map(([id, label, n]) => `<button data-state="${id}" aria-pressed="${filters.status === id}">${label} <b>${n}</b></button>`).join('')
    if (!products.length) return `<div class="devEmpty">
      ${icon('boxes', 36)}<h2>还没有确定开发的产品</h2>
      <p>点击「添加产品」从产品库选择，或在产品详情中点击「确定开发」。</p>
      <a class="textbtn" href="#products">前往新品筛选 ${icon('arrow-right', 16)}</a>
    </div>`
    if (!rows.length) return `<div class="devEmpty">没有符合条件的开发产品。
      <button class="textbtn" data-do="reset">清除筛选</button></div>`

    const columns = [
      ['name', '产品信息', productName],
      ['price', '售价', r => usd(r.price)],
      ['familySales', '父体月销', r => num(r.familySales)],
      ['estimatedGross', '预估毛利润', profitCell],
    ]
    const head = columns.map(([field, title]) => {
      const sorted = filters.field === field
      const dir = filters.asc ? 'ascending' : 'descending'
      return `<th${sorted ? ` aria-sort="${dir}"` : ''}><button data-sort="${field}">${title}
        ${icon(sorted ? (filters.asc ? 'arrow-up' : 'arrow-down') : 'chevrons-up-down', 13)}</button></th>`
    }).join('')
    return `<div class="tablewrap"><table class="devTable">
      <thead><tr>${head}<th>供应商</th><th>已添加</th><th>操作</th></tr></thead>
      <tbody>${rows.map(r => {
        const items = suppliers(r)
        const names = items.map(supplierLabel).join('、')
        return `<tr data-record="products:${r._index}" tabindex="0">
          ${columns.map(([, title, render]) => `<td data-label="${title}">${render(r)}</td>`).join('')}
          <td data-label="供应商">${names ? `<div class="devNames" title="${esc(names)}">${esc(names)}</div>` : '<small>待添加</small>'}</td>
          <td data-label="已添加"><span class="devTotal">${items.length} / ${supplierLimit}</span></td>
          <td><button class="textbtn" data-record="products:${r._index}">查看供应链 ${icon('chevron-right', 15)}</button></td>
        </tr>`
      }).join('')}</tbody></table></div>`
  }

  function pick() {
    dialog('添加开发产品', `<label class="input">${icon('search', 16)}
      <input id="devSearch" type="search" placeholder="搜索产品名称、关键词或 ASIN" aria-label="搜索待添加产品" autofocus></label>
      <div id="devChoices"></div>`)
    const search = document.getElementById('devSearch')
    const choices = document.getElementById('devChoices')
    function show() {
      const q = clean(search.value)
      const available = data.products.filter(r => !suppliers(r) && r._search.includes(q))
      choices.innerHTML = available.map(r => `<button class="result" data-add-index="${r._index}">
        ${productName(r)}<span class="textbtn">${icon('plus', 15)} 确定开发</span></button>`).join('') ||
        '<div class="empty">没有匹配的待添加产品</div>'
      choices.scrollTop = 0
    }
    search.oninput = show
    choices.onclick = async e => {
      const button = e.target.closest('button[data-add-index]')
      if (!button || search.disabled) return
      const r = data.products[Number(button.dataset.addIndex)]
      search.disabled = button.disabled = true
      try {
        await save(r, [], null)
        if (choices.isConnected && choices.closest('dialog').open) detail('products:' + r._index)
      } catch (error) {
        notify(error.message)
      } finally {
        search.disabled = button.disabled = false
      }
    }
    show()
    search.focus()
  }

  function card(s, i) {
    const href = supplierUrl(s.url)
    return `<article class="supplierCard">
      <div class="supplierTop">
        <b>${esc(supplierLabel(s, i))}</b>
        <button class="textbtn" data-supply="edit" data-index="${i}">编辑</button>
        <button class="icon" data-supply="delete" data-index="${i}" aria-label="删除第 ${i+1} 家供应商" title="删除供应商">${icon('trash-2', 15)}</button>
      </div>
      <div class="supplierLine"><small>供应链接</small>${href
        ? `<a class="link" href="${esc(href)}" title="${esc(s.url)}" target="_blank" rel="noopener noreferrer"><span>${esc(s.url)}</span> ${icon('external-link', 14)}</a>`
        : '<small>未填写</small>'}</div>
      <div class="supplierLine"><small>联系方式</small>${s.contact
        ? `<span>${esc(s.contact)}</span><button class="icon" data-supply="copy" data-index="${i}" aria-label="复制联系方式" title="复制联系方式">${icon('copy', 15)}</button>`
        : '<small>未填写</small>'}</div>
    </article>`
  }

  function editor(s) {
    return `<form id="supplierForm" autocomplete="off">
      <b>${s ? '编辑供应商' : '添加供应商'}</b>
      <label>供应商名称<input name="name" maxlength="80" placeholder="公司、工厂或店铺名称" value="${esc(s?.name)}"></label>
      <label>供应链接<input name="url" inputmode="url" maxlength="2048" placeholder="https://…" value="${esc(s?.url)}"></label>
      <label for="supplierContact">联系方式</label>
      <textarea id="supplierContact" name="contact" rows="2" maxlength="300" placeholder="联系人、电话、微信或邮箱">${esc(s?.contact)}</textarea>
      <div role="alert"></div>
      <div class="actions"><button type="button" class="btn" data-supply="cancel">取消</button>
        <button class="btn primary" type="submit">保存供应商</button></div>
    </form>`
  }

  function bind(root, r) {
    let current = suppliers(r)
    let editing = -1
    let busy = false
    const indexButton = (action, label, style) => `<button data-supply="${action}" class="${style}">${label}</button>`
    function render() {
      root.innerHTML = `<div class="devActions">
        <a href="${esc(r.url)}" class="link" target="_blank" rel="noopener noreferrer">在 Amazon 查看 ${icon('external-link', 15)}</a>
        ${current === null ? indexButton('join', icon('badge-check', 16) + '确定开发', 'btn primary')
          : `<span class="devSelected">${icon('circle-check', 16)} 已确定开发</span>${indexButton('remove', '移出', 'textbtn devRemove')}`}
      </div>`
      if (current === null) return
      const adding = editing === current.length
      root.insertAdjacentHTML('beforeend', `<section class="supplierPanel" aria-label="供应链">
        <div class="supplierHead">
          <h3>${icon('boxes', 18)} 供应链</h3><span>${current.length} / ${supplierLimit} 家</span>
          ${editing >= 0 ? '' : current.length < supplierLimit
            ? indexButton('add', icon('plus', 15) + '添加供应商', 'textbtn')
            : '<small>已达上限</small>'}
        </div>
        ${adding ? editor(null) : ''}
        ${current.map((s, i) => i === editing ? editor(s) : card(s, i)).join('')}
        ${!current.length && !adding ? '<p>还没有供应商，可添加供应链接和联系方式。</p>' : ''}
      </section>`)
      if (editing >= 0) {
        root.querySelectorAll('button:not(#supplierForm button)').forEach(button => button.disabled = true)
        root.querySelector('input[name="name"]').focus()
      }
    }

    async function commit(next, message) {
      if (busy) return
      busy = true
      root.setAttribute('aria-busy', 'true')
      try {
        await save(r, next, current)
        current = suppliers(r)
        editing = -1
        if (root.isConnected) {
          render()
          root.scrollIntoView({ block: 'nearest' })
        }
        notify(message)
      } catch (error) {
        const alert = root.querySelector('[role="alert"]')
        if (alert) alert.textContent = error.message
        else notify(error.message)
      } finally {
        busy = false
        root.removeAttribute('aria-busy')
      }
    }

    root.onclick = async e => {
      const button = e.target.closest('[data-supply]')
      if (!button || busy) return
      const i = Number(button.dataset.index)
      switch (button.dataset.supply) {
        case 'join':
          return commit([], '已加入确定开发')
        case 'remove':
          if (confirm(`将「${r.name || r.asin}」移出确定开发？${current.length ? '该产品的供应商资料也会删除。' : ''}`))
            return commit(null, '已移出确定开发')
          return
        case 'add':
          if (current.length >= supplierLimit) return
          editing = current.length
          break
        case 'edit':
          editing = i
          break
        case 'cancel':
          editing = -1
          break
        case 'delete':
          if (confirm(`删除「${supplierLabel(current[i], i)}」的供应商资料？`))
            return commit(current.filter((_, j) => j !== i), '供应商已删除')
          return
        case 'copy':
          try {
            await navigator.clipboard.writeText(current[i].contact)
            notify('联系方式已复制')
          } catch {
            notify('无法访问剪贴板，请选中联系方式手动复制。')
          }
          return
      }
      render()
    }
    root.onsubmit = e => {
      e.preventDefault()
      e.stopPropagation()
      if (busy || editing < 0 || editing >= supplierLimit) return
      try {
        const next = current.slice()
        next[editing] = supplierInput(new FormData(e.target))
        commit(next, '供应商已保存')
      } catch (error) {
        e.target.querySelector('[role="alert"]').textContent = error.message
      }
    }
    render()
  }

  return { count, matches, library, results, pick, bind }
}
