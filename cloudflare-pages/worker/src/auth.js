/**
 * 云端账号登录验证与 HMAC-SHA256 会话管理。
 * 账号密码哈希通过 Cloudflare Pages 加密环境变量 AUTH_USERS_JSON 注入，源码中不含明文密码。
 */

const COOKIE_NAME = 'bo_session'
const SHORT_TTL = 24 * 3600
const LONG_TTL = 7 * 24 * 3600
const enc = new TextEncoder()
const dec = new TextDecoder()

function toBase64Url(bytes) {
  let bin = ''
  const arr = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes)
  for (let i = 0; i < arr.length; i++) bin += String.fromCharCode(arr[i])
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
}

function fromBase64Url(str) {
  const pad = '='.repeat((4 - (str.length % 4)) % 4)
  const bin = atob(str.replace(/-/g, '+').replace(/_/g, '/') + pad)
  const out = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i)
  return out
}

function hexToBytes(hex) {
  const out = new Uint8Array(hex.length / 2)
  for (let i = 0; i < out.length; i++) out[i] = parseInt(hex.slice(i * 2, i * 2 + 2), 16)
  return out
}

function timingSafeEqualBytes(a, b) {
  if (a.length !== b.length) return false
  let diff = 0
  for (let i = 0; i < a.length; i++) diff |= a[i] ^ b[i]
  return diff === 0
}

async function verifyPassword(password, user) {
  const salt = hexToBytes(user.salt)
  const expected = hexToBytes(user.hash)
  const iterations = Number(user.iterations) || 100000
  const keyMaterial = await crypto.subtle.importKey('raw', enc.encode(password), 'PBKDF2', false, ['deriveBits'])
  const derived = await crypto.subtle.deriveBits(
    { name: 'PBKDF2', salt, iterations, hash: 'SHA-256' },
    keyMaterial,
    expected.length * 8,
  )
  return timingSafeEqualBytes(new Uint8Array(derived), expected)
}

async function hmacSign(secret, message) {
  const key = await crypto.subtle.importKey(
    'raw',
    enc.encode(secret),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  )
  const sig = await crypto.subtle.sign('HMAC', key, enc.encode(message))
  return new Uint8Array(sig)
}

function parseCookies(header) {
  const map = Object.create(null)
  if (!header) return map
  for (const part of header.split(';')) {
    const idx = part.indexOf('=')
    if (idx <= 0) continue
    const k = part.slice(0, idx).trim()
    const v = part.slice(idx + 1).trim()
    if (k) map[k] = v
  }
  return map
}

function loadUsers(env) {
  const raw = env?.AUTH_USERS_JSON
  if (!raw) return []
  try {
    const list = JSON.parse(raw)
    return Array.isArray(list) ? list : []
  } catch {
    return []
  }
}

export async function createSessionCookie(user, remember, env, request) {
  const secret = env?.SESSION_SECRET
  if (!secret) throw new Error('服务端未配置 SESSION_SECRET')
  const ttl = remember ? LONG_TTL : SHORT_TTL
  const now = Math.floor(Date.now() / 1000)
  const payload = {
    u: user.username,
    n: user.name || user.username,
    r: user.role || 'member',
    iat: now,
    exp: now + ttl,
  }
  const encoded = toBase64Url(enc.encode(JSON.stringify(payload)))
  const sig = toBase64Url(await hmacSign(secret, encoded))
  const isHttps = new URL(request.url).protocol === 'https:'
  const attrs = [
    `${COOKIE_NAME}=${encoded}.${sig}`,
    'Path=/',
    'HttpOnly',
    'SameSite=Lax',
    `Max-Age=${ttl}`,
  ]
  if (isHttps) attrs.push('Secure')
  return attrs.join('; ')
}

export function clearSessionCookie(request) {
  const isHttps = new URL(request.url).protocol === 'https:'
  const attrs = [`${COOKIE_NAME}=`, 'Path=/', 'HttpOnly', 'SameSite=Lax', 'Max-Age=0']
  if (isHttps) attrs.push('Secure')
  return attrs.join('; ')
}

export async function getSession(request, env) {
  const secret = env?.SESSION_SECRET
  if (!secret) return null
  const token = parseCookies(request.headers.get('Cookie'))[COOKIE_NAME]
  if (!token) return null
  const parts = token.split('.')
  if (parts.length !== 2) return null
  const [encoded, sigB64] = parts
  try {
    const expectedSig = await hmacSign(secret, encoded)
    const providedSig = fromBase64Url(sigB64)
    if (!timingSafeEqualBytes(expectedSig, providedSig)) return null
    const payload = JSON.parse(dec.decode(fromBase64Url(encoded)))
    if (!payload || typeof payload.u !== 'string' || typeof payload.exp !== 'number') return null
    if (payload.exp <= Math.floor(Date.now() / 1000)) return null
    return { username: payload.u, name: payload.n || payload.u, role: payload.r || 'member' }
  } catch {
    return null
  }
}

export async function handleAuthRoute(pathname, request, env, jsonReply) {
  if (pathname === '/api/auth/me' && request.method === 'GET') {
    const user = await getSession(request, env)
    return jsonReply(200, user ? { authenticated: true, user } : { authenticated: false })
  }
  if (pathname === '/api/auth/logout' && request.method === 'POST') {
    return jsonReply(200, { ok: true }, { 'Set-Cookie': clearSessionCookie(request) })
  }
  if (pathname === '/api/auth/login' && request.method === 'POST') {
    let body
    try {
      body = await request.json()
    } catch {
      return jsonReply(400, { error: '请求格式无效' })
    }
    const username = typeof body?.username === 'string' ? body.username.trim().toLowerCase() : ''
    const password = typeof body?.password === 'string' ? body.password : ''
    const remember = body?.remember !== false
    if (!username || !password) {
      return jsonReply(400, { error: '请输入账号和密码' })
    }
    const users = loadUsers(env)
    const matched = users.find((u) => String(u.username || '').toLowerCase() === username)
    if (!matched) {
      // 模拟一次 PBKDF2 延时，避免通过耗时枚举账号是否存在
      await verifyPassword(password, {
        salt: '00112233445566778899aabbccddeeff',
        hash: '0000000000000000000000000000000000000000000000000000000000000000',
        iterations: 100000,
      })
      return jsonReply(401, { error: '账号或密码错误，请重新输入' })
    }
    const ok = await verifyPassword(password, matched)
    if (!ok) {
      return jsonReply(401, { error: '账号或密码错误，请重新输入' })
    }
    const cookie = await createSessionCookie(matched, remember, env, request)
    return jsonReply(
      200,
      {
        ok: true,
        user: { username: matched.username, name: matched.name || matched.username, role: matched.role || 'member' },
      },
      { 'Set-Cookie': cookie },
    )
  }
  return jsonReply(405, { error: '请求方法不适用' })
}
