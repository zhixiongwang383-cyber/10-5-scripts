const jp = new URLSearchParams(location.search).get('market') === 'JP'
if (jp) {
  document.title = '蓝海选品 · 日本站工作台'
  document.documentElement.lang = 'zh-CN'
  document.body.classList.add('jp')
  document.querySelector('[data-site="US"]').removeAttribute('aria-current')
  document.querySelector('[data-site="JP"]').setAttribute('aria-current', 'page')
  document.querySelector('.db small').textContent = '日本站 · 本地 SQLite'
  document.querySelector('main').textContent = '正在读取日本站工作库…'
  for (const href of ['/jp.css', '/jp-profit.css', '/jp-data.css', '/jp-products.css', '/jp-money.css']) {
    const link = document.createElement('link')
    link.rel = 'stylesheet'
    link.href = href
    document.head.append(link)
  }
  await import('./jp.js')
} else {
  await import(document.querySelector('script[data-us]').dataset.us)
}
