/**
 * JS Worker 与原 Python 后端交叉一致性验证 + 认证流程全链路单测。
 */

import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { DatabaseSync } from 'node:sqlite'

import worker from '../build/_worker.js'
import { computeUsDynamic } from '../worker/src/us.js'
import { evaluateJp } from '../worker/src/jp.js'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const BUILD = path.resolve(__dirname, '..', 'build')

function readJson(name) {
  return JSON.parse(fs.readFileSync(path.join(BUILD, name), 'utf8'))
}

// 1. 美国站一致性验证
const base = readJson('kv_us_base.json')
base.avoidsSet = new Set(base.avoids)
base.imageSet = new Set(base.imageAsins)
const history = new Set(readJson('kv_us_history.json'))
const state = readJson('us_state.json')
const refUs = readJson('ref_us_workspace.json')

const jsUs = computeUsDynamic(base, history, state, refUs.asOf)

assert.equal(jsUs.products.length, refUs.products.length, 'US products count mismatch')
assert.equal(jsUs.radar.length, refUs.radar.length, 'US radar count mismatch')
assert.equal(jsUs.sorftime.length, refUs.sorftime.length, 'US sorftime count mismatch')

let usDiffs = 0
for (let i = 0; i < refUs.products.length; i++) {
  const a = jsUs.products[i]
  const b = refUs.products[i]
  if (
    a.asin !== b.asin ||
    a.selection.state !== b.selection.state ||
    a.selection.rank !== b.selection.rank ||
    a.selection.blueOcean !== b.selection.blueOcean ||
    a.selection.reason !== b.selection.reason
  ) {
    usDiffs++
    if (usDiffs <= 5) console.error('US product diff:', a.asin, a.selection, 'vs', b.selection)
  }
}
const normReason = (s) => String(s || '').replace(/(\d+)\.0%/g, '$1%')
for (let i = 0; i < refUs.sorftime.length; i++) {
  const a = jsUs.sorftime[i]
  const b = refUs.sorftime[i]
  if (a.state !== b.state || normReason(a.reason) !== normReason(b.reason)) {
    usDiffs++
    if (usDiffs <= 5) console.error('US sorftime diff:', a.keyword, a.state, a.reason, 'vs', b.state, b.reason)
  }
}
for (let i = 0; i < refUs.radar.length; i++) {
  const a = jsUs.radar[i]
  const b = refUs.radar[i]
  if (a.state !== b.state || a.reason !== b.reason) {
    usDiffs++
    if (usDiffs <= 5) console.error('US radar diff:', a.keyword, a.state, a.reason, 'vs', b.state, b.reason)
  }
}
assert.equal(usDiffs, 0, `Found ${usDiffs} US parity diffs!`)
console.log(
  `[Parity US] 100% MATCH! products=${jsUs.products.length}, sorftime=${jsUs.sorftime.length}, radar=${jsUs.radar.length}`,
)

// 2. 日本站一致性验证
const jpDump = readJson('d1_jp_dump.json')
const refJp = readJson('ref_jp_workspace.json')

const jpRows = [...jpDump.snapshots.rows].reverse().map((r) => JSON.parse(r[2]))
const jpOffers = jpDump.offers.rows.map((r) => JSON.parse(r[1]))
const jpTrends = {}
for (const [w, m, s] of jpDump.trends.rows) {
  ;(jpTrends[w] ||= {})[m] = s
}
const jpReviews = Object.fromEntries(jpDump.reviews.rows.map((r) => [r[0], JSON.parse(r[1])]))
const jpScenarios = Object.fromEntries(jpDump.scenarios.rows.map((r) => [r[0], JSON.parse(r[1])]))

const jsJp = evaluateJp(jpRows, jpOffers, jpTrends, jpReviews, jpScenarios, refJp.rules, refJp.asOf)
assert.equal(jsJp.rows.length, refJp.rows.length, 'JP rows count mismatch')
assert.equal(jsJp.products.length, refJp.products.length, 'JP products count mismatch')

let jpDiffs = 0
for (let i = 0; i < refJp.rows.length; i++) {
  const a = jsJp.rows[i]
  const b = refJp.rows[i]
  if (a.keyword !== b.keyword || a.state !== b.state || a.reason !== b.reason || a.eligible !== b.eligible) {
    jpDiffs++
    if (jpDiffs <= 5) console.error('JP row diff:', a.keyword, a.state, a.reason, 'vs', b.keyword, b.state, b.reason)
  }
}
for (let i = 0; i < refJp.products.length; i++) {
  const a = jsJp.products[i]
  const b = refJp.products[i]
  if (
    a.asin !== b.asin ||
    a.state !== b.state ||
    a.qualified !== b.qualified ||
    a.reason !== b.reason ||
    a.selection.state !== b.selection.state
  ) {
    jpDiffs++
    if (jpDiffs <= 5) console.error('JP product diff:', a.asin, a.state, a.reason, 'vs', b.asin, b.state, b.reason)
  }
}
assert.equal(jpDiffs, 0, `Found ${jpDiffs} JP parity diffs!`)
console.log(`[Parity JP] 100% MATCH! rows=${jsJp.rows.length}, products=${jsJp.products.length}`)

// 3. 完整 Worker 登录鉴权流程端到端测试
// 使用独立内存库执行真实 SQL，覆盖旧版 main、分片写回和按 ASIN 的并发原值检查。
const db = new DatabaseSync(':memory:')
db.exec('CREATE TABLE us_state(key TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at TEXT NOT NULL)')
db.prepare("INSERT INTO us_state VALUES('main', ?, '2026-12-22')").run(JSON.stringify(state))
const salt = crypto.randomBytes(16).toString('hex')
const hash = crypto.pbkdf2Sync('demo-test-pass', Buffer.from(salt, 'hex'), 100000, 32, 'sha256').toString('hex')
const mockEnv = {
  SESSION_SECRET: crypto.randomBytes(32).toString('hex'),
  AUTH_USERS_JSON: JSON.stringify([{ username: 'admin', name: '管理员', role: 'admin', salt, hash, iterations: 100000 }]),
  ASSETS: {
    async fetch(req) {
      return new Response('ASSET:' + new URL(req.url).pathname, { status: 200 })
    },
  },
  KV: {
    async get(key, type) {
      if (key === 'us:base.gz' && type === 'arrayBuffer') {
        const b = fs.readFileSync(path.join(BUILD, 'kv_us_base.json.gz'))
        return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)
      }
      if (key === 'us:history.gz' && type === 'arrayBuffer') {
        const b = fs.readFileSync(path.join(BUILD, 'kv_us_history.json.gz'))
        return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)
      }
      return null
    },
  },
  DB: {
    prepare(sql) {
      const stmt = db.prepare(sql)
      let args = []
      return {
        bind(...values) {
          args = values
          return this
        },
        all() {
          return stmt.columns().length ? { results: stmt.all(...args) } : { meta: stmt.run(...args) }
        },
      }
    },
    async batch(statements) {
      db.exec('BEGIN')
      try {
        const results = statements.map(stmt => stmt.all())
        db.exec('COMMIT')
        return results
      } catch (e) {
        db.exec('ROLLBACK')
        throw e
      }
    },
  },
}

// 未登录访问首页 -> 302 /login
const r1 = await worker.fetch(new Request('https://example.pages.dev/?market=JP'), mockEnv)
assert.equal(r1.status, 302)
assert.equal(r1.headers.get('Location'), '/login?next=%2F%3Fmarket%3DJP')

// 未登录访问 API -> 401
const r2 = await worker.fetch(new Request('https://example.pages.dev/api/workspace'), mockEnv)
assert.equal(r2.status, 401)

// 未登录访问公开登录页与背景图 -> 200
const r3 = await worker.fetch(new Request('https://example.pages.dev/login'), mockEnv)
assert.equal(r3.status, 200)
const r4 = await worker.fetch(new Request('https://example.pages.dev/login-bg.webp'), mockEnv)
assert.equal(r4.status, 200)

// 错误密码 -> 401
const r5 = await worker.fetch(
  new Request('https://example.pages.dev/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'admin', password: 'wrong' }),
  }),
  mockEnv,
)
assert.equal(r5.status, 401)

// 正确密码 -> 200 + Set-Cookie
const r6 = await worker.fetch(
  new Request('https://example.pages.dev/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'admin', password: 'demo-test-pass', remember: true }),
  }),
  mockEnv,
)
assert.equal(r6.status, 200)
const setCookie = r6.headers.get('Set-Cookie')
assert.ok(setCookie && setCookie.startsWith('bo_session='))
const cookiePair = setCookie.split(';')[0]

// 带 Cookie 访问 /api/workspace -> 200 且数据完整
const r7 = await worker.fetch(
  new Request('https://example.pages.dev/api/workspace', { headers: { Cookie: cookiePair } }),
  mockEnv,
)
assert.equal(r7.status, 200)
const wsJson = await r7.json()
assert.equal(wsJson.products.length, refUs.products.length)
assert.deepEqual(wsJson.development, {})

// 带 Cookie 访问 /api/sorftime-live -> 400 友好提示
const r8 = await worker.fetch(
  new Request('https://example.pages.dev/api/sorftime-live', {
    method: 'POST',
    headers: { Cookie: cookiePair, 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'ping' }),
  }),
  mockEnv,
)
assert.equal(r8.status, 400)
const liveJson = await r8.json()
assert.ok(liveJson.error.includes('未启用'))

// 篡改 Cookie -> 401
const r9 = await worker.fetch(
  new Request('https://example.pages.dev/api/workspace', { headers: { Cookie: cookiePair + 'x' } }),
  mockEnv,
)
assert.equal(r9.status, 401)

console.log('[Auth & Worker E2E] ALL PASSED!')

// 4. 开发记录与收藏、工作台数据分开持久化。
async function post(pathname, body, status = 200) {
  const response = await worker.fetch(
    new Request('https://example.pages.dev/api/' + pathname, {
      method: 'POST',
      headers: { Cookie: cookiePair, 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
    mockEnv,
  )
  assert.equal(response.status, status)
  return response.json()
}

const asin = base.offers[0].asin
const other = wsJson.products.find(r => !base.offers.some(b => b.asin === r.asin))?.asin || base.offers[1].asin
const update = (suppliers, expectedSuppliers, status) =>
  post('development', { asin, suppliers, expectedSuppliers }, status)
const before = db.prepare("SELECT * FROM us_state WHERE key='main'").get()
assert.deepEqual(await update([], null), { development: { [asin]: [] } })
const fields = [
  { name: '  测试供应商  ', url: 'https://example.test/p?id=1&n=2', contact: '  测试联系人  ' },
  { contact: 'test@example.test' },
  { url: 'http://example.test/商品' },
]
const normalized = [
  { name: '测试供应商', url: fields[0].url, contact: '测试联系人' },
  { name: '', url: '', contact: fields[1].contact },
  { name: '', url: fields[2].url, contact: '' },
]
assert.deepEqual(await update(fields, []), { development: { [asin]: normalized } })
for (const invalid of [
  undefined, {}, [null], [[]], [{ extra: '' }], [{ name: ' ' }], [{ contact: 123 }], [{ name: null }],
  [...fields, { name: '第四家' }], [{ name: '名'.repeat(81) }], [{ contact: 'a'.repeat(301) }],
  ...['https://example.test/' + 'u'.repeat(2048), 'javascript:bad()', 'ftp://example.test', 'https:///bad',
      'https://bad host', 'https://example.test:65536', 'https://user@example.test', 'http://@example.test',
      'https://example.test\\bad', 'https://a.test/\npath'].map(url => [{ url }]),
]) {
  await update(invalid, undefined, 400)
}
for (const invalid of [
  { asin: 'BAD' }, { asin: 'Z000000000' }, { asin: 1234567890 }, { asin, extra: true }, { asin, expectedSuppliers: {} },
]) {
  await post('development', { ...invalid, suppliers: [] }, 400)
}
for (const [suppliers, stale] of [[[], null], [[], []], [null, []], [null, null]]) {
  assert.match((await update(suppliers, stale, 400)).error, /刷新/)
}
const both = { [asin]: normalized, [other]: [] }
assert.deepEqual(await post('development', { asin: other.toLowerCase(), suppliers: [] }), { development: both })
assert.deepEqual(db.prepare("SELECT * FROM us_state WHERE key='main'").get(), before)
await post('favorite', { key: 'products:' + asin, add: true })
const reloaded = await post('refresh', {})
assert.ok(reloaded.favorites.includes('products:' + asin))
assert.deepEqual(reloaded.development, both)
const chunks = db.prepare("SELECT payload FROM us_state WHERE key GLOB 'chunk:*' ORDER BY key").all()
assert.ok(chunks.length)
assert.equal(Object.hasOwn(JSON.parse(chunks.map(r => r.payload).join('')), 'development'), false)
assert.deepEqual(await update(null, fields), { development: { [other]: [] } })
assert.match((await update(fields, fields, 400)).error, /刷新/)
assert.deepEqual(await post('development', { asin: other, suppliers: null }), { development: {} })
assert.deepEqual((await post('refresh', {})).development, {})
db.close()
console.log('[US development] ALL PASSED!')
