/**
 * 美国站选品工作台后端（完整移植自 dashboard/server.py）。
 * - 只读工作簿基线数据 (us:base.gz) 与历史词库 (us:history.gz) 存放在 KV，部署期间不可变，可在隔离体内只读缓存。
 * - 可写状态 (us_state) 持久化在 D1，每次请求独立读取，绝不跨请求共享可变状态。
 */

import { parseOffers, parseTrends } from './offers.js'
import { DEFAULTS as RADAR_DEFAULTS, evaluate as evaluateRadar, normalize, parseBatch as parseRadarBatch } from './radar.js'
import { DEFAULT_PROFILE, US_MIN_PRICE, monthAgo, screen, trendMetrics, validateProfile } from './selection.js'
import { SF_DEFAULTS, checkedSfRules, combineSf, evaluateSf, parseSfBatch, sfRowKey } from './sorftime.js'

const SCENARIO_RATES = new Set(['commission', 'ads', 'promo', 'offsite', 'returns'])
const SCENARIO_FIELDS = new Set([
  ...SCENARIO_RATES,
  'price',
  'shipping',
  'cost',
  'freight',
  'other',
  'fba',
  'storage',
  'qty',
])

// 只读不可变快照的进程级缓存（绝不存任何可写用户状态）
let _baseCachePromise = null
let _historyCachePromise = null

function nowCnIso() {
  const d = new Date(Date.now() + 8 * 3600 * 1000)
  return d.toISOString().slice(0, 19) + '+08:00'
}

async function gunzipJson(buf) {
  const ds = new DecompressionStream('gzip')
  const stream = new Blob([buf]).stream().pipeThrough(ds)
  const text = await new Response(stream).text()
  return JSON.parse(text)
}

async function loadBase(env) {
  if (!_baseCachePromise) {
    _baseCachePromise = (async () => {
      const buf = await env.KV.get('us:base.gz', 'arrayBuffer')
      if (!buf) throw new Error('云端美国站基础数据尚未初始化。')
      const base = await gunzipJson(buf)
      base.avoidsSet = new Set(base.avoids || [])
      base.imageSet = new Set(base.imageAsins || [])
      return base
    })().catch((err) => {
      _baseCachePromise = null
      throw err
    })
  }
  return _baseCachePromise
}

async function loadHistory(env) {
  if (!_historyCachePromise) {
    _historyCachePromise = (async () => {
      const buf = await env.KV.get('us:history.gz', 'arrayBuffer')
      if (!buf) throw new Error('云端历史查重索引尚未初始化。')
      const arr = await gunzipJson(buf)
      return new Set(arr)
    })().catch((err) => {
      _historyCachePromise = null
      throw err
    })
  }
  return _historyCachePromise
}

function defaultState() {
  return {
    favorites: [],
    rows: [],
    rules: { ...RADAR_DEFAULTS },
    importedAt: null,
    sfRows: [],
    sfOffers: [],
    sfRules: { ...SF_DEFAULTS },
    sfTrends: {},
    offers: [],
    trends: {},
    profile: { ...DEFAULT_PROFILE },
    scenarios: {},
  }
}

function checkedRules(fields) {
  if (!fields || typeof fields !== 'object' || Array.isArray(fields)) throw new Error('请填写全部筛选参数')
  const clean = {}
  for (const [k, v] of Object.entries(fields)) {
    if (k !== 'minPurchase') clean[k] = v
  }
  const defKeys = Object.keys(RADAR_DEFAULTS)
  if (Object.keys(clean).length !== defKeys.length || !defKeys.every((k) => k in clean)) {
    throw new Error('请填写全部筛选参数')
  }
  for (const [k, v] of Object.entries(clean)) {
    const upper = k === 'maxClick' ? 100 : 1e9
    if (typeof v !== 'number' || !Number.isFinite(v) || v < 0 || v > upper) {
      throw new Error('参数须为非负数，百分比不能超过 100')
    }
  }
  if (clean.maxPrice < clean.minPrice) throw new Error('最高均价不能低于最低均价')
  return clean
}

function checkedOverrides(fields) {
  if (!fields || typeof fields !== 'object' || Array.isArray(fields)) throw new Error('毛利测算参数无效')
  for (const k of Object.keys(fields)) {
    if (!SCENARIO_FIELDS.has(k)) throw new Error('毛利测算参数无效')
  }
  const result = {}
  for (const [key, rawVal] of Object.entries(fields)) {
    let value = rawVal
    if (typeof value === 'string') {
      value = value.trim() || null
      if (value !== null) {
        if (!/^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?$/.test(value)) {
          throw new Error('毛利测算参数须为数字')
        }
        value = Number(value)
      }
    }
    if ((value === null || value === undefined) && key !== 'price' && key !== 'qty') {
      result[key] = null
      continue
    }
    if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) {
      throw new Error('毛利测算参数须为非负有限数字')
    }
    if (SCENARIO_RATES.has(key) && value > 100) throw new Error('百分比应在 0 至 100 之间')
    if (key === 'price' && !value) throw new Error('商品售价须大于零')
    if (key === 'qty') {
      if (value < 1 || !Number.isInteger(value)) throw new Error('测算数量须为正整数')
      value = Math.trunc(value)
    }
    result[key] = value
  }
  return result
}

const SUPPLIER_LIMITS = { name: 80, url: 2048, contact: 300 }

function validSupplierUrl(url) {
  if (!/^https?:\/\/[^/?#@]+(?:[/?#]|$)/i.test(url) || /[\s\\\u0000-\u001f\u007f]/u.test(url)) return false
  try {
    const parsed = new URL(url)
    return !!parsed.hostname && !parsed.username && !parsed.password
  } catch {
    return false
  }
}

function checkedSuppliers(value) {
  if (value === null) return null
  if (!Array.isArray(value) || value.length > 3) throw new Error('每个产品最多可添加 3 家供应商')
  return value.map((entry, index) => {
    const label = '第 ' + (index + 1) + ' 家供应商'
    if (!entry || typeof entry !== 'object' || Array.isArray(entry) ||
        Object.keys(entry).some(field => !Object.hasOwn(SUPPLIER_LIMITS, field))) {
      throw new Error(label + '的信息格式无效')
    }
    const supplier = {}
    // 统一字段顺序，便于原子比对编辑前的数据。
    for (const [key, limit] of Object.entries(SUPPLIER_LIMITS)) {
      const raw = Object.hasOwn(entry, key) ? entry[key] : ''
      if (typeof raw !== 'string') throw new Error(label + '的信息须为文本')
      const text = raw.trim()
      if (text.length > limit * 2 || [...text].length > limit) throw new Error(label + '的字段超出长度限制')
      supplier[key] = text
    }
    if (!supplier.name && !supplier.url && !supplier.contact) throw new Error(label + '的信息不能为空')
    if (supplier.url && !validSupplierUrl(supplier.url)) throw new Error(label + '的链接须为有效的 HTTP 或 HTTPS 网址，且不能包含登录凭据')
    return supplier
  })
}

function radarKey(item) {
  return `${normalize(item.keyword)}\0${item.month || ''}`
}

function combineRadar(oldRows, newRows) {
  const map = new Map()
  for (const r of oldRows) map.set(radarKey(r), r)
  for (const r of newRows) {
    const key = radarKey(r)
    const prev = map.get(key) || {}
    const notes = {}
    if (prev.riskNote) notes.riskNote = prev.riskNote
    if (prev.excludeNote) notes.excludeNote = prev.excludeNote
    map.set(key, { ...r, ...notes })
  }
  return [...map.values()]
}

function mergeOffers(...batches) {
  const unique = new Map()
  for (const batch of batches) {
    for (const row of batch || []) {
      const prev = unique.get(row.asin) || {}
      const saved = {}
      for (const k of ['image', 'riskNote', 'excludeNote']) {
        if (prev[k]) saved[k] = prev[k]
      }
      if (prev.historyStatus) saved.historyStatus = prev.historyStatus
      unique.set(row.asin, { ...row, ...saved })
    }
  }
  return [...unique.values()]
}

function mergeTrends(...batches) {
  const result = {}
  for (const batch of batches) {
    for (const [term, series] of Object.entries(batch || {})) {
      const k = normalize(term)
      result[k] = { ...(result[k] || {}), ...series }
    }
  }
  return result
}

const STATE_CHUNK_SIZE = 40000

async function loadUsState(db) {
  const res = await db.prepare(
    "SELECT key, payload, updated_at FROM us_state WHERE key IN ('main','meta') OR key GLOB 'chunk:*' ORDER BY key",
  ).all()
  const rows = res.results || []
  const base = defaultState()
  if (!rows.length) return { state: base, rev: 'init' }
  const chunks = rows.filter((r) => r.key.startsWith('chunk:'))
  let rawPayload = null
  let rev = 'v0'
  if (chunks.length) {
    rawPayload = chunks.map((r) => r.payload).join('')
    const meta = rows.find((r) => r.key === 'meta')
    rev = meta?.updated_at || chunks[0].updated_at || 'v0'
  } else {
    const main = rows.find((r) => r.key === 'main')
    if (!main) return { state: base, rev: 'init' }
    rawPayload = main.payload
    rev = main.updated_at || 'v0'
  }
  const saved = JSON.parse(rawPayload)
  // 开发信息单独按 ASIN 存储，不随工作库快照或其他操作写回。
  delete saved.development
  const merged = { ...base, ...saved }
  merged.rules = checkedRules({ ...RADAR_DEFAULTS, ...merged.rules })
  merged.sfRules = checkedSfRules(merged.sfRules)
  merged.profile = validateProfile({ ...DEFAULT_PROFILE, ...merged.profile })
  return { state: merged, rev }
}

async function saveUsState(db, currentState, changes) {
  const updated = { ...currentState, ...changes }
  const stamp = nowCnIso()
  const serialized = JSON.stringify(updated)
  const stmts = [db.prepare("DELETE FROM us_state WHERE key='main' OR key LIKE 'chunk:%'")]
  let idx = 0
  for (let i = 0; i < serialized.length; i += STATE_CHUNK_SIZE) {
    const key = `chunk:${String(idx).padStart(4, '0')}`
    stmts.push(
      db.prepare('INSERT INTO us_state(key, payload, updated_at) VALUES(?, ?, ?)').bind(key, serialized.slice(i, i + STATE_CHUNK_SIZE), stamp),
    )
    idx++
  }
  stmts.push(
    db
      .prepare("INSERT OR REPLACE INTO us_state(key, payload, updated_at) VALUES('meta', ?, ?)")
      .bind(JSON.stringify({ chunks: idx }), stamp),
  )
  await db.batch(stmts)
  return { state: updated, rev: stamp }
}

const DEVELOPMENT_PREFIX = 'development:'
const DEVELOPMENT_CONFLICT = '该产品的开发状态或供应商信息已更新，请刷新后再编辑。'

function developmentQuery(db) {
  return db.prepare("SELECT key, payload FROM us_state WHERE key GLOB 'development:*' ORDER BY updated_at DESC, key")
}

function developmentFromRows({ results }) {
  return Object.fromEntries(results.map(row => [row.key.slice(DEVELOPMENT_PREFIX.length), JSON.parse(row.payload)]))
}

async function saveDevelopment(body, env) {
  if (typeof body.asin !== 'string' || !/^[A-Za-z0-9]{10}$/.test(body.asin) ||
      !Object.hasOwn(body, 'suppliers') || Object.keys(body).some(k => !['asin', 'suppliers', 'expectedSuppliers'].includes(k))) {
    throw new Error('请提交有效的 ASIN 和供应商信息')
  }
  const asin = body.asin.toUpperCase()
  const suppliers = checkedSuppliers(body.suppliers)
  const expected = Object.hasOwn(body, 'expectedSuppliers') ? checkedSuppliers(body.expectedSuppliers) : undefined
  const db = env.DB
  const base = await loadBase(env)
  if (!base.offers.some(r => r.asin === asin)) {
    const { state } = await loadUsState(db)
    if (![state.offers, state.sfOffers].some(rows => rows.some(r => r.asin === asin))) {
      throw new Error('工作台中没有该 ASIN')
    }
  }

  // 一次只改一款。带原值时由数据库比对，避免两个成员同时编辑时互相覆盖。
  const key = DEVELOPMENT_PREFIX + asin
  const read = developmentQuery(db)
  let write
  if (suppliers === null) {
    if (expected === null) {
      const development = developmentFromRows(await read.all())
      if (Object.hasOwn(development, asin)) throw new Error(DEVELOPMENT_CONFLICT)
      return { development }
    }
    write = expected === undefined
      ? db.prepare('DELETE FROM us_state WHERE key=?').bind(key)
      : db.prepare('DELETE FROM us_state WHERE key=? AND payload=?').bind(key, JSON.stringify(expected))
  } else {
    const payload = JSON.stringify(suppliers)
    const stamp = nowCnIso()
    if (expected === null) {
      write = db.prepare('INSERT OR IGNORE INTO us_state(key,payload,updated_at) VALUES(?,?,?)').bind(key, payload, stamp)
    } else if (expected === undefined) {
      write = db.prepare('INSERT OR REPLACE INTO us_state(key,payload,updated_at) VALUES(?,?,?)').bind(key, payload, stamp)
    } else {
      write = db.prepare('UPDATE us_state SET payload=?, updated_at=? WHERE key=? AND payload=?')
        .bind(payload, stamp, key, JSON.stringify(expected))
    }
  }
  const [mutation, rows] = await db.batch([write, read])
  if (expected !== undefined && !mutation.meta.changes) throw new Error(DEVELOPMENT_CONFLICT)
  return { development: developmentFromRows(rows) }
}

export function computeUsCandidates(base, history, state, dayIso) {
  const series = mergeTrends(base.trends, state.trends)
  const offers = mergeOffers(base.offers, state.offers, state.sfOffers)
  const sfSeries = state.sfTrends || {}
  const previous = new Map(mergeOffers(base.offers, state.offers).map((r) => [r.asin, r]))
  const month = monthAgo(dayIso, 1)
  const markets = new Map()
  for (const mark of evaluateSf(state.sfRows || [], history, state.sfRules)) {
    const date = mark.date || ''
    if (mark.scope !== 'results' || date > dayIso) continue
    const matches = mark.month ? mark.month === month : date.slice(0, 7) === dayIso.slice(0, 7)
    if (!matches) continue
    const word = normalize(mark.keyword)
    const cur = markets.get(word)
    if (!cur || date >= (cur.date || '')) markets.set(word, mark)
  }
  for (const row of offers) {
    const word = normalize(row.keyword)
    if (row.source === 'Sorftime') {
      row.sfMarket = markets.get(word) || null
      const old = previous.get(row.asin)
      if (old && old.source !== 'Sorftime') {
        row.previous = {
          batch: old.batch ?? null,
          source: old.source ?? null,
          salesMonth: old.salesMonth ?? null,
          sales: old.sales ?? null,
          salesScope: old.salesScope ?? null,
          parent: old.parent ?? null,
          parentReviewCount: old.parentReviewCount ?? null,
          date: old.date ?? null,
        }
      }
    }
    if (word && base.avoidsSet.has(word)) row.excludeNote = '核心词命中工作库避雷记录'
    row.searchHistory = (row.source === 'Sorftime' ? sfSeries : series)[word] || {}
  }
  const products = screen(offers, series, dayIso, state.profile, { sorftimeTrends: sfSeries, market: 'US' })
  const seen = new Map()
  const marketPasses = (item) => (item.sfMarket || {}).state === '优先复核'
  const ordered = [...products].sort((a, b) => {
    const mp = (marketPasses(a) ? 0 : 1) - (marketPasses(b) ? 0 : 1)
    if (mp !== 0) return mp
    return a.selection.rank - b.selection.rank
  })
  for (const item of ordered) {
    const decision = item.selection
    if (decision.state === '优先复核' || decision.state === '符合条件') {
      const family = String(item.parent || '').trim().toUpperCase()
      if (seen.has(family)) {
        decision.state = '已排除'
        decision.reason = '与 ' + seen.get(family) + ' 同父体，已留优先规格'
      } else {
        seen.set(family, item.asin)
      }
    }
    decision.blueOcean = Boolean(
      (decision.state === '优先复核' || decision.state === '符合条件') &&
        marketPasses(item) &&
        (decision.mom || 0) > 0 &&
        (decision.yoy || 0) > 0,
    )
  }
  const trendTerms = new Set([...Object.keys(series), ...Object.keys(sfSeries)]).size
  return {
    products,
    profile: state.profile,
    scenarios: state.scenarios,
    asOf: dayIso,
    salesPeriod: month,
    trendTerms,
  }
}

export function computeUsDynamic(base, history, state, dayIso) {
  return {
    ...computeUsCandidates(base, history, state, dayIso),
    radar: evaluateRadar(combineRadar(base.seed, state.rows), history, state.rules),
    sorftime: evaluateSf(state.sfRows, history, state.sfRules),
    sfRules: state.sfRules,
    rules: state.rules,
    favorites: state.favorites,
    importedAt: state.importedAt,
    importCount: state.rows.length,
  }
}

export async function getUsWorkspace(env, dayOverride = null) {
  const [base, history, { state }, rows] = await Promise.all([
    loadBase(env), loadHistory(env), loadUsState(env.DB), developmentQuery(env.DB).all(),
  ])
  const dayIso = dayOverride || nowCnIso().slice(0, 10)
  return { ...base.data, ...computeUsDynamic(base, history, state, dayIso), development: developmentFromRows(rows) }
}

export async function hasUsImage(env, asin) {
  const base = await loadBase(env)
  return base.imageSet.has(asin)
}

async function handleSorftimeBatch(base, history, state, body, save, env, dayIso) {
  const { kind, text: raw } = body
  if (typeof raw !== 'string' || !raw.trim()) throw new Error('请提供 Sorftime 美国站数据')
  let parts = {}
  if (kind === 'sfPack') {
    const pack = JSON.parse(raw)
    if (!pack || typeof pack !== 'object' || Array.isArray(pack)) {
      throw new Error('Sorftime 批次仅接受 rows、offers 和 trends')
    }
    for (const k of Object.keys(pack)) {
      if (!['rows', 'offers', 'trends'].includes(k)) throw new Error('Sorftime 批次仅接受 rows、offers 和 trends')
      if (!Array.isArray(pack[k]) || pack[k].length > 0) parts[k] = JSON.stringify(pack[k])
    }
  } else {
    const map = { sorftime: 'rows', sfOffers: 'offers', sfTrends: 'trends' }
    parts[map[kind]] = raw
  }
  if (!Object.keys(parts).length) throw new Error('没有可用的 Sorftime 记录')
  const changes = {}
  const preview = []
  let updates = 0
  const stamp = nowCnIso()
  if ('rows' in parts) {
    const rows = parseSfBatch(parts.rows, 'US')
    const keys = new Set(rows.map((r) => sfRowKey(r)))
    const merged = combineSf(state.sfRows, rows)
    updates += state.sfRows.length + rows.length - merged.length
    changes.sfRows = merged
    preview.push(...evaluateSf(merged.filter((r) => keys.has(sfRowKey(r))), history, state.sfRules))
  }
  if ('trends' in parts) {
    const batch = parseTrends(parts.trends, 'Sorftime', 'US')
    const old = state.sfTrends || {}
    for (const [k, v] of Object.entries(batch)) {
      const oldMonths = old[k] || {}
      for (const m of Object.keys(v)) {
        if (m in oldMonths) updates++
      }
    }
    changes.sfTrends = mergeTrends(old, batch)
    for (const [word, months] of Object.entries(batch)) {
      const vals = trendMetrics(changes.sfTrends[word], dayIso)
      const labels = ['月环比', '同月同比', '全年同比']
      const valsArr = [vals.mom, vals.yoy, vals.annual]
      const summary = labels
        .map((l, i) => l + (valsArr[i] === null ? '待补' : `${valsArr[i] >= 0 ? '+' : ''}${valsArr[i].toFixed(2)}%`))
        .join('　')
      preview.push({ keyword: word, month: `${Object.keys(months).length} 个月`, state: '趋势', reason: summary })
    }
  }
  if ('offers' in parts) {
    const offers = parseOffers(parts.offers, 'Sorftime', 'US').map((r) => ({
      ...r,
      origin: '本地导入',
      importedAt: stamp,
    }))
    changes.sfOffers = mergeOffers(state.sfOffers, offers)
    const keys = new Set(offers.map((r) => r.asin))
    const existing = new Set([...base.offers, ...state.offers, ...state.sfOffers].map((r) => r.asin))
    for (const k of keys) {
      if (existing.has(k)) updates++
    }
    if (!save) {
      const result = computeUsCandidates(base, history, { ...state, ...changes }, dayIso)
      for (const r of result.products) {
        if (keys.has(r.asin)) {
          preview.push({
            keyword: r.asin,
            month: r.salesMonth,
            name: r.name,
            sales: r.sales,
            reviews: r.parentReviewCount,
            ...r.selection,
          })
        }
      }
    }
  }
  if (!save) return { preview, updates }
  const { state: saved } = await saveUsState(env.DB, state, changes)
  return computeUsDynamic(base, history, saved, dayIso)
}

export async function handleUsChange(route, body, env, dayOverride = null) {
  if (!body || typeof body !== 'object' || Array.isArray(body)) throw new Error('需要 JSON 对象')
  if (route === '/api/development') return saveDevelopment(body, env)
  const [base, history, { state }] = await Promise.all([loadBase(env), loadHistory(env), loadUsState(env.DB)])
  const dayIso = dayOverride || nowCnIso().slice(0, 10)

  if (route === '/api/scenario') {
    const asinRaw = body.asin
    const keys = Object.keys(body)
    if (
      keys.length !== 2 ||
      !('asin' in body) ||
      !('overrides' in body) ||
      typeof asinRaw !== 'string' ||
      !/^[A-Za-z0-9]{10}$/.test(asinRaw)
    ) {
      throw new Error('请提交有效的 ASIN 和毛利测算参数')
    }
    const asin = asinRaw.toUpperCase()
    const exists = [...base.offers, ...state.offers, ...state.sfOffers].some((r) => r.asin === asin)
    if (!exists) throw new Error('工作台中没有该 ASIN')
    const overrides = checkedOverrides(body.overrides)
    const scenarios = { ...state.scenarios }
    if (Object.keys(overrides).length) scenarios[asin] = overrides
    else delete scenarios[asin]
    await saveUsState(env.DB, state, { scenarios })
    return { scenarios }
  }

  if (route === '/api/profile') {
    let submitted = body.profile
    if (submitted && typeof submitted === 'object' && !Array.isArray(submitted)) {
      submitted = { ...submitted }
      if (!('maxParentReviews' in submitted)) submitted.maxParentReviews = state.profile.maxParentReviews
      if ('maxKg' in submitted && !('maxVariations' in submitted)) submitted.maxVariations = state.profile.maxVariations
    }
    const profile = validateProfile(submitted)
    if (profile.maxPrice < US_MIN_PRICE) throw new Error(`美国站售价上限不能低于 ${US_MIN_PRICE} 美元`)
    const result = computeUsCandidates(base, history, { ...state, profile }, dayIso)
    await saveUsState(env.DB, state, { profile })
    return result
  }

  if (route === '/api/sorftime-rules') {
    const sfRules = checkedSfRules(body.rules)
    const { state: saved } = await saveUsState(env.DB, state, { sfRules })
    return computeUsDynamic(base, history, saved, dayIso)
  }

  if (
    (route === '/api/preview' || route === '/api/import') &&
    ['sorftime', 'sfOffers', 'sfTrends', 'sfPack'].includes(body.kind)
  ) {
    return handleSorftimeBatch(base, history, state, body, route === '/api/import', env, dayIso)
  }

  if ((route === '/api/preview' || route === '/api/import') && (body.kind === 'offers' || body.kind === 'trends')) {
    const kind = body.kind
    const existing = state[kind]
    let merged,
      updates = 0,
      changed = new Set(),
      batch,
      combined
    if (kind === 'offers') {
      const stamp = nowCnIso()
      batch = parseOffers(body.text, 'MJJL', 'US').map((r) => ({ ...r, origin: '本地导入', importedAt: stamp }))
      merged = mergeOffers(existing, batch)
      changed = new Set(batch.map((r) => r.asin))
      const oldSet = new Set([...base.offers, ...existing].map((r) => r.asin))
      for (const a of changed) if (oldSet.has(a)) updates++
    } else {
      batch = parseTrends(body.text, 'MJJL', 'US')
      combined = mergeTrends(base.trends, existing)
      for (const [w, vals] of Object.entries(batch)) {
        const prev = combined[w] || {}
        for (const m of Object.keys(vals)) if (m in prev) updates++
      }
      merged = mergeTrends(existing, batch)
    }
    const result = computeUsCandidates(base, history, { ...state, [kind]: merged }, dayIso)
    if (route === '/api/preview') {
      if (kind === 'offers') {
        const preview = result.products
          .filter((r) => changed.has(r.asin))
          .map((r) => ({ keyword: r.asin, month: r.salesMonth, ...r.selection }))
        return { preview, updates }
      }
      const preview = []
      for (const [word, vals] of Object.entries(batch)) {
        const metrics = trendMetrics({ ...(combined[word] || {}), ...vals }, dayIso)
        const labels = ['环比', '同比', '全年']
        const arr = [metrics.mom, metrics.yoy, metrics.annual]
        preview.push({
          keyword: word,
          month: `${Object.keys(vals).length} 个月`,
          state: '趋势',
          reason: labels
            .map((l, i) => l + (arr[i] === null ? '待补' : `${arr[i] >= 0 ? '+' : ''}${arr[i].toFixed(2)}%`))
            .join('　'),
        })
      }
      return { preview, updates }
    }
    await saveUsState(env.DB, state, { [kind]: merged })
    return result
  }

  if (route === '/api/favorite') {
    const key = body.key
    if (typeof key !== 'string' || key.length < 1 || key.length > 600 || typeof body.add !== 'boolean') {
      throw new Error('无效的收藏项')
    }
    const favorites = state.favorites.filter((k) => k !== key)
    if (body.add) favorites.unshift(key)
    await saveUsState(env.DB, state, { favorites })
    return { favorites }
  }

  if (route === '/api/rules') {
    const rules = checkedRules(body.rules)
    const { state: saved } = await saveUsState(env.DB, state, { rules })
    return computeUsDynamic(base, history, saved, dayIso)
  }

  if (route === '/api/preview' || route === '/api/import') {
    const raw = body.text
    if (typeof raw !== 'string' || !raw.trim()) throw new Error('请导入 MJJL 的 US 关键词数据')
    const stamp = nowCnIso()
    const rows = parseRadarBatch(raw).map((r) => ({ ...r, sample: '本地导入', importedAt: stamp }))
    const existing = combineRadar(base.seed, state.rows)
    const merged = combineRadar(existing, rows)
    const changedKeys = new Set(rows.map((r) => radarKey(r)))
    if (route === '/api/preview') {
      return {
        preview: evaluateRadar(merged.filter((r) => changedKeys.has(radarKey(r))), history, state.rules),
        updates: rows.length + existing.length - merged.length,
      }
    }
    const { state: saved } = await saveUsState(env.DB, state, {
      rows: combineRadar(state.rows, rows),
      importedAt: stamp,
    })
    return computeUsDynamic(base, history, saved, dayIso)
  }

  throw new Error('未知操作')
}
