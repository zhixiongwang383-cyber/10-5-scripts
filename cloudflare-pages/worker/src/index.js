/**
 * Cloudflare Pages Advanced Mode `_worker.js` 入口。
 * - 全站登录鉴权守卫（除 /login, /login-bg.webp, /logo.svg, /api/auth/*, /api/health 外均需有效会话）
 * - 美国站与日本站全功能 API（D1 + KV）
 * - 鉴权保护的商品图片代理（/api/image/<asin> -> ASSETS /_img/<asin>.webp）
 */

import { getSession, handleAuthRoute } from './auth.js'
import { handleJpRequest } from './jp.js'
import { getUsWorkspace, handleUsChange, hasUsImage } from './us.js'

const MAX_BODY_BYTES = 8 * 1024 * 1024
const PUBLIC_ASSETS = new Set(['/login-bg.webp', '/logo.svg'])

const SECURITY_HEADERS = {
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'same-origin',
  'Content-Security-Policy':
    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; " +
    "img-src 'self' data: https://m.media-amazon.com; object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
}

function jsonReply(status, data, extraHeaders = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      ...SECURITY_HEADERS,
      ...extraHeaders,
    },
  })
}

async function serveAsset(request, env, overridePath = null, cacheControl = 'private, max-age=300') {
  const targetUrl = new URL(request.url)
  if (overridePath) {
    targetUrl.pathname = overridePath
    targetUrl.search = ''
  }
  const res = await env.ASSETS.fetch(new Request(targetUrl.toString(), { method: 'GET' }))
  const headers = new Headers(res.headers)
  headers.set('Cache-Control', cacheControl)
  for (const [k, v] of Object.entries(SECURITY_HEADERS)) headers.set(k, v)
  return new Response(res.body, { status: res.status, statusText: res.statusText, headers })
}

async function parseJsonBody(request) {
  const ct = (request.headers.get('Content-Type') || '').toLowerCase()
  if (!ct.includes('application/json')) throw new Error('请提交 JSON，请求上限 8 MB')
  const len = Number(request.headers.get('Content-Length') || '0')
  if (len > MAX_BODY_BYTES) throw new Error('请提交 JSON，请求上限 8 MB')
  const raw = await request.text()
  if (!raw || raw.length > MAX_BODY_BYTES) throw new Error('请提交 JSON，请求上限 8 MB')
  try {
    return JSON.parse(raw)
  } catch {
    throw new Error('JSON 格式无效')
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url)
    const { pathname } = url
    const method = request.method.toUpperCase()

    // 1. 健康检查（公开）
    if (pathname === '/api/health' && method === 'GET') {
      return jsonReply(200, { app: 'blueocean', cloud: true, ready: true, markets: ['US', 'JP'] })
    }

    // 2. 登录认证接口（公开）
    if (pathname.startsWith('/api/auth/')) {
      return handleAuthRoute(pathname, request, env, jsonReply)
    }

    // 3. 登录页面与公开视觉素材
    if ((pathname === '/login' || pathname === '/login.html') && (method === 'GET' || method === 'HEAD')) {
      return serveAsset(request, env, '/login.html', 'no-store')
    }
    if (PUBLIC_ASSETS.has(pathname) && (method === 'GET' || method === 'HEAD')) {
      return serveAsset(request, env, null, 'public, max-age=86400')
    }

    // 4. 全站强制会话校验
    const session = await getSession(request, env)
    if (!session) {
      if (pathname.startsWith('/api/')) {
        return jsonReply(401, { error: '请先登录蓝海选品工作台' })
      }
      const next = encodeURIComponent(pathname + url.search)
      return new Response(null, {
        status: 302,
        headers: { Location: `/login?next=${next}`, 'Cache-Control': 'no-store' },
      })
    }

    // 5. 阻止直接遍历内部图片目录，统一走 /api/image/<asin>
    if (pathname.startsWith('/_img/')) {
      return jsonReply(404, { error: '未找到资源' })
    }

    // 6. API 路由
    if (pathname.startsWith('/api/')) {
      try {
        if (pathname === '/api/sorftime-live') {
          if (method !== 'POST') return jsonReply(405, { error: '请求方法不适用' })
          return jsonReply(400, {
            error: '云端工作台未启用 Sorftime 实时查询。请在本地工作台查询后，使用「导入数据」功能将结果同步到云端。',
          })
        }

        if (pathname.startsWith('/api/image/') && method === 'GET') {
          const asin = pathname.slice('/api/image/'.length).toUpperCase()
          if (!/^[A-Z0-9]{10}$/.test(asin) || !(await hasUsImage(env, asin))) {
            return jsonReply(404, { error: '未找到商品图片' })
          }
          return serveAsset(request, env, `/_img/${asin}.webp`, 'private, max-age=86400')
        }

        if (pathname.startsWith('/api/jp/')) {
          const action = pathname.slice('/api/jp/'.length)
          const isPost = method === 'POST'
          if ((isPost && action === 'workspace') || (!isPost && action !== 'workspace')) {
            return jsonReply(405, { error: '请求方法不适用' })
          }
          const body = isPost ? await parseJsonBody(request) : null
          const result = await handleJpRequest(action, body, env)
          return jsonReply(200, result)
        }

        if ((pathname === '/api/workspace' && method === 'GET') || (pathname === '/api/refresh' && method === 'POST')) {
          const payload = await getUsWorkspace(env)
          return jsonReply(200, payload)
        }

        if (method === 'POST') {
          const body = await parseJsonBody(request)
          const result = await handleUsChange(pathname, body, env)
          return jsonReply(200, result)
        }

        return jsonReply(404, { error: '未找到资源' })
      } catch (err) {
        const msg = err instanceof Error ? err.message : '处理失败'
        // 业务校验错误返回 400，数据库或系统异常返回 500
        const isInternal = /D1_|SQLITE_|TypeError|ReferenceError/.test(String(err?.stack || msg))
        if (isInternal) {
          console.error('[Worker Error]', pathname, err)
          return jsonReply(500, { error: '云端服务处理异常，请稍后重试。' })
        }
        return jsonReply(400, { error: msg.slice(0, 200) })
      }
    }

    // 7. 已登录静态页面与前端脚本资源
    if (pathname === '/' || pathname === '/index.html') {
      return serveAsset(request, env, '/index.html', 'no-store')
    }
    return serveAsset(request, env, null, 'private, max-age=3600')
  },
}
