/**
 * 美日两站选品筛选规则（完整移植自 dashboard/selection.py）。
 */

import { EXCLUSIONS, normalize } from './radar.js'

export const US_MIN_PRICE = 6
export const JP_PROFILE = { months: 6, minSales: 300 }
export const DEFAULT_PROFILE = {
  months: 12,
  preferred: 6,
  minSales: 500,
  maxVariations: 5,
  maxParentReviews: 1000,
  maxPrice: 20,
  maxLong: 30,
  maxMiddle: 20,
  maxShort: 10,
}
const STATES = ['优先复核', '符合条件', '待补数据', '未达门槛', '已排除']

const PRODUCT_EXCLUSIONS = [
  ...EXCLUSIONS,
  [
    '春秋季主题',
    /春季|秋季|\b(?:spring|fall|autumn)\s+(?:bulletin board |porch |home |yard )?(?:decorations?|decor|wreaths?|needlepoint|garlands?|ornaments?|banners?)\b/,
  ],
  ['指定年份', /20\d\d年?.{0,6}(?:日历|台历|挂历|墙历|计划本)/],
]

function isNumeric(v) {
  return typeof v === 'number' && Number.isFinite(v)
}

function isCount(v) {
  return isNumeric(v) && v >= 0 && Number.isInteger(v)
}

export function validateProfile(profile) {
  if (!profile || typeof profile !== 'object' || Array.isArray(profile)) {
    throw new Error('请完整填写产品筛选参数')
  }
  const copy = {}
  for (const [k, v] of Object.entries(profile)) {
    if (k !== 'maxKg') copy[k] = v
  }
  if (!('maxParentReviews' in copy)) copy.maxParentReviews = DEFAULT_PROFILE.maxParentReviews
  const defKeys = Object.keys(DEFAULT_PROFILE)
  const keys = Object.keys(copy)
  if (keys.length !== defKeys.length || !defKeys.every((k) => k in copy)) {
    throw new Error('请完整填写产品筛选参数')
  }
  for (const [key, value] of Object.entries(copy)) {
    if (!isNumeric(value) || value < 0 || (value === 0 && !['minSales', 'maxVariations', 'maxParentReviews'].includes(key))) {
      throw new Error('父体月销量下限、变体数上限和父体评论数上限可为零，其余参数必须为正数')
    }
    if (['months', 'preferred', 'minSales', 'maxVariations', 'maxParentReviews'].includes(key) && !Number.isInteger(value)) {
      throw new Error('上架月数、父体月销量下限、变体数上限和父体评论数上限必须为整数')
    }
  }
  if (copy.preferred > copy.months) throw new Error('偏好月数不能超过上架月数上限')
  if (!(copy.maxLong >= copy.maxMiddle && copy.maxMiddle >= copy.maxShort)) {
    throw new Error('包装尺寸上限请按最长边、中间边、最短边依次填写')
  }
  return copy
}

export function parseIsoDate(iso) {
  const m = String(iso || '').match(/^(\d{4})-(\d{2})-(\d{2})$/)
  if (!m) return null
  const y = Number(m[1]),
    mo = Number(m[2]),
    d = Number(m[3])
  const dt = new Date(Date.UTC(y, mo - 1, d))
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== mo - 1 || dt.getUTCDate() !== d) return null
  return { y, m: mo, d, iso }
}

function daysInMonth(year, month) {
  return new Date(Date.UTC(year, month, 0)).getUTCDate()
}

export function monthAgo(asofIso, ago) {
  const { y, m } = parseIsoDate(asofIso)
  const total = y * 12 + (m - 1) - ago
  const ny = Math.floor(total / 12)
  const nm = ((total % 12) + 12) % 12
  return `${String(ny).padStart(4, '0')}-${String(nm + 1).padStart(2, '0')}`
}

export function jpSince(asofIso, months) {
  const { d } = parseIsoDate(asofIso)
  const [y, m] = monthAgo(asofIso, months).split('-').map(Number)
  const clamped = Math.min(d, daysInMonth(y, m))
  return `${String(y).padStart(4, '0')}-${String(m).padStart(2, '0')}-${String(clamped).padStart(2, '0')}`
}

function growth(current, baseline) {
  if (current === null || current === undefined || !baseline) return null
  return ((current - baseline) * 100) / baseline
}

export function trendMetrics(series, asofIso) {
  const counts = []
  for (let ago = 1; ago <= 24; ago++) {
    const n = series ? series[monthAgo(asofIso, ago)] : undefined
    counts.push(isNumeric(n) && n >= 0 ? n : null)
  }
  const hasNull = counts.some((c) => c === null)
  let annual = null
  if (!hasNull) {
    const recent12 = counts.slice(0, 12).reduce((a, b) => a + b, 0)
    const prev12 = counts.slice(12).reduce((a, b) => a + b, 0)
    annual = growth(recent12, prev12)
  }
  return {
    mom: growth(counts[0], counts[1]),
    yoy: growth(counts[0], counts[12]),
    annual,
  }
}

function calcAge(listed, asofIso) {
  if (typeof listed !== 'string') return null
  const start = parseIsoDate(listed)
  const asof = parseIsoDate(asofIso)
  if (!start || !asof || start.iso !== listed || start.iso > asof.iso) return null
  const months = (asof.y - start.y) * 12 + (asof.m - start.m)
  const days = daysInMonth(start.y, start.m)
  return Math.round((months + (Math.min(asof.d, days) - start.d) / days) * 100) / 100
}

function exclusionReason(row) {
  for (const key of ['historyStatus', 'status']) {
    const st = row[key] || ''
    if (['不通过', '避雷', '已排除', '禁用'].some((s) => st.includes(s))) return `原记录标记为${st}`
  }
  if (row.excludeNote) return row.excludeNote
  for (const term of [normalize(row.keyword), normalize(row.name)]) {
    for (const [reason, pattern] of PRODUCT_EXCLUSIONS) {
      const hit = term.match(pattern)
      if (hit) return `${reason}（${hit[0]}）`
    }
  }
  return null
}

function parentOf(row) {
  const v = row.parent
  if (typeof v === 'string' && /^[a-zA-Z0-9]{10}$/.test(v.trim())) return v.trim().toUpperCase()
  return null
}

function findConflicts(rows, previousMonth, jp = false) {
  const observed = new Map()
  const siblings = new Map()
  for (const row of rows) {
    const parent = parentOf(row)
    if (!parent) continue
    if (!observed.has(parent)) {
      observed.set(parent, {
        sales: new Set(),
        variations: new Set(),
        parentListed: new Set(),
        parentReviewCount: new Set(),
      })
    }
    const vals = observed.get(parent)
    if (typeof row.parentListed === 'string' && row.parentListed) vals.parentListed.add(row.parentListed)
    if (isCount(row.parentReviewCount)) vals.parentReviewCount.add(row.parentReviewCount)
    if (jp) {
      const hs = row.parentSalesHistory ? row.parentSalesHistory[previousMonth] : undefined
      if (isCount(hs)) vals.sales.add(hs)
    }
    if (row.salesMonth !== previousMonth) continue
    const child = String(row.asin || '').trim().toUpperCase()
    if (child && child !== parent) {
      if (!siblings.has(parent)) siblings.set(parent, new Set())
      siblings.get(parent).add(child)
    }
    if (normalize(row.salesScope) === 'family' && isCount(row.sales)) vals.sales.add(row.sales)
    if (isCount(row.variations)) vals.variations.add(row.variations)
  }
  const conflicts = new Map()
  for (const [parent, vals] of observed.entries()) {
    const set = new Set()
    for (const [field, counts] of Object.entries(vals)) {
      if (counts.size > 1) set.add(field)
    }
    conflicts.set(parent, set)
  }
  for (const [parent, children] of siblings.entries()) {
    const vals = observed.get(parent)
    for (const count of vals.variations) {
      if (children.size > Math.max(1, count)) {
        conflicts.get(parent).add('variations')
        break
      }
    }
  }
  return conflicts
}

function checkSales(row, previousMonth, conflicts) {
  const value = row.sales
  if (!parentOf(row)) return [null, '需有效的 10 位父 ASIN 及对应父体销量']
  if (normalize(row.salesScope) !== 'family') return [null, '需父 ASIN 月销量，不能用子体或未知口径']
  if (row.salesMonth !== previousMonth) return [null, `需 ${previousMonth} 完整月父体销量`]
  if (conflicts.has('sales')) return [null, `同父 ASIN 的 ${previousMonth} 父体销量有冲突`]
  if (!isCount(value)) return [null, '需有效的父 ASIN 月销量']
  return [value, null]
}

function jpDecision(row, since, minimum, previousMonth, age, conflicts) {
  const failed = []
  const missing = []
  const listed = row.parentListed
  if (age === null || listed === '1970-01-01') {
    missing.push('需核实父体上架日期')
  } else if (conflicts.has('parentListed')) {
    missing.push('同父 ASIN 的父体上架日期有冲突')
  } else if (listed < since) {
    failed.push(`父体上架早于 ${since}`)
  } else {
    const hist = row.parentSalesHistory || {}
    if (Object.entries(hist).some(([m, v]) => isCount(v) && v > 0 && m < listed.slice(0, 7))) {
      missing.push('上架月份前已有父体销量，需核实上架日期')
    }
  }
  const [sales, warning] = checkSales(row, previousMonth, conflicts)
  if (conflicts.has('sales')) {
    missing.push(`同父 ASIN 的 ${previousMonth} 父体销量有冲突`)
  } else if (warning) {
    missing.push(warning)
  } else if (sales <= minimum) {
    failed.push(`${previousMonth} 父体销量 ${sales} 件，须大于 ${minimum} 件`)
  }
  if (failed.length) return ['未达门槛', [...failed, ...missing].join('；')]
  if (missing.length) return ['待补数据', missing.join('；')]
  return ['符合条件', `父体 ${listed} 上架，${previousMonth} 售出 ${sales.toLocaleString('en-US')} 件，超过 ${minimum} 件`]
}

function usDecision(row, limits, previousMonth, age, recent, positive, conflicts) {
  const excl = exclusionReason(row)
  if (excl) return ['已排除', excl]
  const failed = []
  const missing = []
  const historical = 'age' in row && !row.parentListed
  if (age === null) {
    missing.push(historical ? '历史上架月数需补父体上架日期' : '需核实父体上架日期')
  } else if (age > limits.months) {
    failed.push(`父体上架超过 ${limits.months} 个月`)
  } else if (conflicts.has('parentListed')) {
    missing.push('同父 ASIN 的父体上架日期有冲突')
  }

  const reviews = row.parentReviewCount
  if (!parentOf(row) || !isCount(reviews)) {
    missing.push('需核实父体评论数')
  } else if (reviews > limits.maxParentReviews) {
    failed.push(`父体评论数 ${reviews} 超过上限 ${limits.maxParentReviews}`)
  } else if (conflicts.has('parentReviewCount')) {
    missing.push('同父 ASIN 的父体评论数有冲突')
  }

  const [sales, warning] = checkSales(row, previousMonth, conflicts)
  if (warning) missing.push(warning)
  else if (sales <= limits.minSales) failed.push(`父 ASIN 月销量须大于 ${limits.minSales} 件`)

  const variations = row.variations
  if (!isCount(variations)) {
    missing.push('需同父 ASIN 的变体总数')
  } else if (variations > limits.maxVariations) {
    failed.push(`变体数 ${variations} 超过上限 ${limits.maxVariations}`)
  } else if (conflicts.has('variations') && row.salesMonth === previousMonth) {
    missing.push(`同父 ASIN 的 ${previousMonth} 变体数有冲突`)
  }

  const price = row.price
  if (!isNumeric(price)) {
    missing.push('缺少售价')
  } else if (!(price >= US_MIN_PRICE && price <= limits.maxPrice)) {
    failed.push(`售价须在 ${US_MIN_PRICE} 至 ${limits.maxPrice} 美元之间（含边界）`)
  }

  const sides = row.dimensions
  if (!Array.isArray(sides) || sides.length !== 3 || sides.some((n) => !isNumeric(n) || n <= 0)) {
    missing.push('需完整包装三边尺寸')
  } else {
    const bounds = [limits.maxLong, limits.maxMiddle, limits.maxShort]
    const desc = [...sides].sort((a, b) => b - a)
    if (desc.some((n, idx) => n > bounds[idx])) {
      failed.push('包装尺寸超过 ' + bounds.join(' × ') + ' cm')
    }
  }

  if (row.riskNote) missing.push(row.riskNote)
  if (failed.length) return ['未达门槛', (historical ? '历史快照中' : '') + failed.join('；')]
  if (missing.length) return ['待补数据', missing.join('；')]
  if (recent && positive >= 2) {
    return ['优先复核', `父体销量、评论数和变体数等均达标，父体近 ${limits.preferred} 个月上架，核心词有 ${positive} 项正增长`]
  }
  return ['符合条件', `${previousMonth} 父体销量、变体数、父体上架时间和评论数、售价及包装尺寸均达标`]
}

export function screen(products, trends, asofIso, profile = null, { sorftimeTrends = null, market = 'US' } = {}) {
  if (profile !== null && (typeof profile !== 'object' || Array.isArray(profile))) {
    throw new Error('产品筛选参数格式错误')
  }
  const jp = market === 'JP'
  const limits = jp ? { ...JP_PROFILE, ...(profile || {}) } : validateProfile({ ...DEFAULT_PROFILE, ...(profile || {}) })
  const since = jp ? jpSince(asofIso, limits.months) : null
  const previousMonth = monthAgo(asofIso, 1)
  const list = [...products]
  const conflicts = findConflicts(list, previousMonth, jp)
  const cache = new Map()
  const result = []

  for (const row of list) {
    const keyword = normalize(row.keyword)
    const isSf = row.source === 'Sorftime' && sorftimeTrends !== null
    const src = isSf ? sorftimeTrends : trends
    const key = `${isSf ? 1 : 0}:${keyword}`
    if (!cache.has(key)) {
      cache.set(key, trendMetrics(keyword && src ? src[keyword] || {} : {}, asofIso))
    }
    const metrics = cache.get(key)
    const positive = Object.values(metrics).filter((v) => v !== null && v > 0).length
    const parent = parentOf(row)
    const age = parent ? calcAge(row.parentListed, asofIso) : null
    const issues = conflicts.get(parent) || new Set()
    let recent, state, reason
    if (jp) {
      recent = age !== null ? row.parentListed >= since : null
      ;[state, reason] = jpDecision(row, since, limits.minSales, previousMonth, age, issues)
    } else {
      recent = age !== null ? age <= limits.preferred : null
      ;[state, reason] = usDecision(row, limits, previousMonth, age, recent, positive, issues)
    }
    result.push({
      ...row,
      selection: { state, reason, ageMonths: age, recent, trendCount: positive, ...metrics },
    })
  }

  const withKey = result.map((item, idx) => {
    const s = item.selection
    const [sales] = checkSales(item, previousMonth, conflicts.get(parentOf(item)) || new Set())
    const stateIdx = STATES.indexOf(s.state)
    const salesRank = sales !== null ? -sales : 1
    return {
      item,
      idx,
      stateIdx,
      notRecent: s.recent !== true ? 1 : 0,
      negTrend: -s.trendCount,
      salesRank,
      asin: item.asin || '',
    }
  })

  withKey.sort((a, b) => {
    if (a.stateIdx !== b.stateIdx) return a.stateIdx - b.stateIdx
    if (jp) {
      if (a.salesRank !== b.salesRank) return a.salesRank - b.salesRank
      if (a.asin !== b.asin) return a.asin < b.asin ? -1 : 1
      return a.idx - b.idx
    }
    if (a.notRecent !== b.notRecent) return a.notRecent - b.notRecent
    if (a.negTrend !== b.negTrend) return a.negTrend - b.negTrend
    if (a.salesRank !== b.salesRank) return a.salesRank - b.salesRank
    return a.idx - b.idx
  })

  withKey.forEach((entry, i) => {
    entry.item.selection.rank = i + 1
  })
  return result
}
