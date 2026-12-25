/**
 * 云端工作台登录态栏与 401 自动回跳。
 * 零侵入增强：不修改 app.js / jp.js 原逻辑，并在顶栏右侧显示当前账号与退出按钮。
 */
(() => {
  const origFetch = window.fetch.bind(window)
  let redirecting = false

  function goLogin() {
    if (redirecting || location.pathname === '/login') return
    redirecting = true
    const next = encodeURIComponent(location.pathname + location.search + location.hash)
    location.replace('/login?next=' + next)
  }

  window.fetch = async (input, init) => {
    const res = await origFetch(input, init)
    const url = typeof input === 'string' ? input : input?.url || ''
    if (res.status === 401 && url.includes('/api/') && !url.includes('/api/auth/')) {
      goLogin()
    }
    return res
  }

  function injectStyles() {
    const style = document.createElement('style')
    style.textContent = `
      .cloud-user {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        margin-left: 4px;
        padding: 4px 6px 4px 10px;
        border-radius: 999px;
        background: #f1f5fb;
        border: 1px solid #dbe4f0;
        font-size: 12.5px;
        color: #243857;
        flex: none;
      }
      .cloud-user .dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #16a34a;
      }
      .cloud-user .uname {
        font-weight: 600;
        max-width: 90px;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .cloud-user .logout {
        padding: 3px 9px;
        border-radius: 999px;
        font-size: 12px;
        color: #475569;
        background: #ffffff;
        border: 1px solid #d7e0ec;
      }
      .cloud-user .logout:hover {
        color: #dc2626;
        border-color: #fca5a5;
        background: #fef2f2;
      }
      @media (max-width: 950px) {
        .cloud-user .uname, .bar .crumbs { display: none; }
      }
      @media (max-width: 390px) {
        .bar .markets .flag, .cloud-user .dot { display: none; }
        .cloud-user { margin: 0; padding: 0; border: none; }
      }
    `
    document.head.appendChild(style)
  }

  function mountUserBar(user) {
    const bar = document.querySelector('header .bar')
    if (!bar || document.querySelector('.cloud-user')) return
    injectStyles()
    const box = document.createElement('div')
    box.className = 'cloud-user'
    box.innerHTML =
      '<span class="dot" aria-hidden="true"></span>' +
      '<span class="uname"></span>' +
      '<button type="button" class="logout" title="退出登录">退出</button>'
    box.querySelector('.uname').textContent = user.name || user.username
    box.querySelector('.logout').addEventListener('click', async () => {
      try {
        await origFetch('/api/auth/logout', { method: 'POST', credentials: 'same-origin' })
      } finally {
        location.replace('/login')
      }
    })
    bar.appendChild(box)
  }

  async function init() {
    try {
      const res = await origFetch('/api/auth/me', { credentials: 'same-origin' })
      if (res.status === 401) return goLogin()
      if (!res.ok) return
      const data = await res.json()
      if (!data.authenticated) return goLogin()
      const mount = () => mountUserBar(data.user)
      if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount)
      else mount()
    } catch {
      // 网络波动时不阻断页面加载
    }
  }

  init()
})()
