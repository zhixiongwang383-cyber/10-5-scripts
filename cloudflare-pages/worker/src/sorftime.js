/**
 * Sorftime 美日两站关键词解析与评估（完整移植自 dashboard/sorftime.py）。
 */

import { jpMeta, parseDate, parseMonth } from './offers.js'
import { checkMarket, normalize, parseCsv, parseNumber as metricNumber, precheck, textOf } from './radar.js'

export const SF_DEFAULTS = { minSearch: 1000, minShare: 15 }

const _COLUMNS = {
  market: 'market amz_site keyword_support_site site marketplace marketplaceCode 站点 市场',
  source: 'source 来源 数据来源',
  keyword: 'keyword keywords 关键词 搜索词 核心词 方向原词',
  name: 'chinese keyword_cn keyword_cn_name name 中文翻译 中文名 关键词翻译',
  month: 'month data_month 统计月份 统计月 月份 数据月份',
  date: 'query_date query_time call_date date 查询日 查询日期 查询时间 采集日期',
  searches: 'monthly_search_volume search_volume searches 月搜索量',
  stats: 'search_result_product_stats',
  newShare: '搜索结果新品数占比 搜索结果新品数量占比',
  newSalesShare: '搜索结果新品销量占比',
  top3SalesShare: '前三商品销量占比',
  avgPrice: '均价',
  oldCount:
    'search_result_top3_pages_new_product_3m_count_share 前三页近3个月新品数占比 搜索结果前三页近3个月新品数占比 前三页近3个月新品数量占比',
  oldSales:
    'search_result_top3_pages_new_product_3m_sales_share 前三页近3个月新品销售占比 搜索结果前三页近3个月新品销售占比',
  category: 'source_category category path 类目 类目路径',
  nodeId: 'node_id 节点ID 类目ID',
  page: 'category_keywords_page page 页码',
  riskNote: 'risk_note 风险备注',
  excludeNote: 'exclude_note 排除原因',
  brand: 'has_brand_word is_brand_keyword 是否品牌词',
  keywordCategory: 'keyword_category 关键词分类',
  scope: 'metric_scope scope 统计口径',
  pages: 'page_range',
}

const _STATS = {
  newShare: 'new_product_quantity_share',
  newSalesShare: 'new_product_sales_volume_share',
  top3SalesShare: 'top3_listing_sales_volume_share',
  avgPrice: 'avg_price',
}
const _SHORT = { new_product_count_share: 'shortCount', new_product_sales_share: 'shortSales' }
const _EXPORT = {
  新品数占比: 'newShare',
  新品销量占比: 'newSalesShare',
  新品销售占比: 'newSalesShare',
  前三商品销量占比: 'top3SalesShare',
  均价: 'avgPrice',
}
const _CONTAINERS = [
  'structuredcontent',
  'data',
  'items',
  'result',
  'results',
  'records',
  'list',
  'rows',
  'categorykeywords',
  'keywords',
  'content',
]
const _CONTEXT = [
  'market',
  'date',
  'month',
  'category',
  'nodeId',
  'page',
  'scope',
  'pages',
  'keywordCategory',
  'source',
  'directionKeyword',
]
const _JP_FIRST_PAGE = {
  organicCount: 'organic_count',
  low100Share: 'organic_low_review_100_share',
  adCount: 'ad_count',
}
const _JP_COLUMNS = {
  firstpagecompetitionstats: 'firstPage',
  shareclickrate: 'top3ClickShare',
  首页自然位数: 'organicCount',
  自然位低评分数占比100档: 'low100Share',
  首页广告位数: 'adCount',
  前三点击占比: 'top3ClickShare',
  cpc: 'cpc',
  参考cpc日元: 'cpc',
  directionkeyword: 'directionKeyword',
  原始方向: 'directionKeyword',
}

function sfLabel(label) {
  return normalize(label).replace(/[\s_-]|\(%\)/g, '')
}

const _FIELDS = {}
for (const [k, names] of Object.entries(_COLUMNS)) {
  for (const a of names.split(' ')) _FIELDS[sfLabel(a)] = k
}

export function checkedSfRules(fields) {
  if (!fields || typeof fields !== 'object' || Array.isArray(fields)) {
    throw new Error('请填写 Sorftime 月搜索量和新品数占比下限')
  }
  const keys = Object.keys(fields)
  if (keys.length !== 2 || !('minSearch' in fields) || !('minShare' in fields)) {
    throw new Error('请填写 Sorftime 月搜索量和新品数占比下限')
  }
  for (const [k, v] of Object.entries(fields)) {
    const upper = k === 'minShare' ? 100 : 1e15
    if (typeof v !== 'number' || !Number.isFinite(v) || v < 0 || v > upper) {
      throw new Error('月搜索量下限须为非负整数，新品数占比下限须在 0 到 100 之间')
    }
  }
  if (!Number.isInteger(fields.minSearch)) throw new Error('月搜索量下限须为整数')
  return { minSearch: fields.minSearch, minShare: fields.minShare }
}

function sfNumber(value, percent = false) {
  let raw = normalize(value)
  if (percent && raw.endsWith('%')) raw = raw.slice(0, -1).trim()
  if (!/^(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?$/.test(raw)) return null
  const num = Number(raw.replace(/,/g, ''))
  if (!Number.isFinite(num)) return null
  if (percent) return num <= 100 ? num : null
  if (num <= 1e15 && Number.isInteger(num)) return Math.trunc(num)
  return null
}

function jpField(name, item) {
  if (item === null || item === undefined || item === '') return null
  const key = _FIELDS[name]
  if (name === 'searchvolume') throw new Error('请提供同词 keyword_detail，不能使用类目搜索量。')
  if (key === 'pages' || (key === 'scope' && normalize(item) !== 'results')) {
    throw new Error('日本站仅接受新版搜索结果口径。')
  }
  if (key === 'oldCount' || key === 'oldSales') throw new Error('日本站不接受历史前三页占比。')
  if ((name === 'avgprice' || name === '均价') && /\$|usd|美元/.test(normalize(item))) {
    throw new Error('日本站不接受美元均价。')
  }
  if (name.includes('cpc') && /\$|usd|美元|cny|rmb|人民币/.test(name)) {
    throw new Error('日本站参考 CPC 须为日元。')
  }
  return jpMeta(name, item)
}

function jpCpc(value) {
  let raw = normalize(value)
  if (/\$|usd|美元|cny|rmb|人民币|€|eur|£|gbp/.test(raw)) throw new Error('日本站参考 CPC 须为日元。')
  raw = raw.replace(/^(?:jpy|¥)\s*|\s*(?:円|日元|jpy)$/g, '')
  return metricNumber(raw, 'avgPrice')
}

function jpStats(group, keyword) {
  if (group === null || group === undefined) return {}
  if (typeof group !== 'object' || Array.isArray(group)) {
    throw new Error('首页及搜索结果统计须为同词 keyword_detail 中的对象。')
  }
  for (const [label, item] of Object.entries(group)) {
    const name = sfLabel(label)
    jpField(name, item)
    if (_FIELDS[name] === 'keyword' && item && normalize(item) !== normalize(keyword)) {
      throw new Error('统计对象与外层关键词不一致。')
    }
  }
  return group
}

function setShare(result, key, raw) {
  const n = sfNumber(raw, true)
  result[key] = n
}

function jpMetrics(raw) {
  const first = raw.firstPage
  const metrics =
    first !== null && first !== undefined
      ? Object.fromEntries(Object.entries(_JP_FIRST_PAGE).map(([k, f]) => [k, first[f]]))
      : raw
  const direction = textOf(raw.directionKeyword)
  if (direction.length > 200 || (direction && /[\r\n\t\x00-\x1f]/.test(direction))) {
    throw new Error('原始方向须为 200 个字符以内的单行文本。')
  }
  const result = {
    directionKeyword: direction || null,
    cpc: jpCpc(raw.cpc),
    organicCount: sfNumber(metrics.organicCount),
    adCount: sfNumber(metrics.adCount),
  }
  setShare(result, 'low100Share', metrics.low100Share)
  setShare(result, 'top3ClickShare', raw.top3ClickShare)
  return result
}

function* unpack(value, inherited = null, depth = 0, market = 'US') {
  if (depth > 10) throw new Error('JSON 嵌套过深，请直接导入 Sorftime 关键词数组。')
  if (Array.isArray(value)) {
    for (const entry of value) yield* unpack(entry, inherited, depth + 1, market)
    return
  }
  if (!value || typeof value !== 'object') throw new Error('记录结构有误，请检查 JSON 对象或 CSV 列数。')
  if (value.isError || value.error_code) throw new Error('Sorftime 请求未成功，不能导入错误响应。')
  if (value.type === 'text') {
    let nextInh = inherited
    if (market === 'JP') {
      nextInh = { ...(inherited || {}) }
      for (const [label, item] of Object.entries(value)) {
        const meta = jpField(sfLabel(label), item)
        if (meta) nextInh[meta[0]] = meta[1]
      }
    }
    const t = textOf(value.text)
    if (t.startsWith('{') || t.startsWith('[')) {
      yield* unpack(JSON.parse(t), nextInh, depth + 1, market)
    }
    return
  }
  const fields = {}
  const nested = {}
  for (const [label, item] of Object.entries(value)) {
    const name = sfLabel(label)
    if (market === 'JP') {
      const meta = jpField(name, item)
      if (meta) {
        fields[meta[0]] = meta[1]
        continue
      }
    } else if (['currency', 'currencycode', '币种', '货币'].includes(name) && item) {
      if (!['usd', '$', 'us$', '美元'].includes(normalize(item))) {
        throw new Error('关键词币种与所选站点不符。')
      }
    }
    if (_CONTAINERS.includes(name) && item && typeof item === 'object') {
      nested[name] = item
      continue
    }
    let key = _SHORT[normalize(label)] || _FIELDS[name]
    if (market === 'JP' && !key) key = _JP_COLUMNS[name]
    if (!key || item === null || item === undefined || item === '') continue
    if (key === 'market') {
      checkMarket(item, market)
      fields[key] = market
    } else if (key === 'source' && /mjjl|卖家精灵/.test(normalize(item))) {
      throw new Error('请勿将卖家精灵数据作为 Sorftime 关键词导入。')
    } else if (key in fields && fields[key] !== item) {
      throw new Error(`同条记录的「${label}」有冲突。`)
    } else {
      fields[key] = item
    }
  }
  const row = { ...(inherited || {}), ...fields }
  if ('keyword' in fields) {
    const scope = normalize(row.scope)
    if (scope === 'results' || scope === 'top3_3m') {
      for (const [label, key] of Object.entries(_EXPORT)) {
        if (value[label] !== null && value[label] !== undefined && value[label] !== '' && !(key in row)) {
          row[key] = value[label]
        }
      }
      if (normalize(row.source) === 'sorftime') {
        const keys =
          market === 'JP'
            ? [...Object.keys(_STATS), ...Object.keys(_JP_FIRST_PAGE), 'top3ClickShare']
            : Object.keys(_STATS)
        for (const k of keys) {
          if (k in value && !(k in row)) row[k] = value[k + 'Exact'] ?? value[k]
        }
      }
    }
    if (market === 'JP') {
      checkMarket(row.market, 'JP')
      for (const f of ['stats', 'firstPage']) {
        if (f in row) jpStats(row[f], row.keyword)
      }
    }
    yield row
  } else if (Object.keys(nested).length > 0) {
    const shared = {}
    for (const k of _CONTEXT) {
      if (k in row) shared[k] = row[k]
    }
    const container = _CONTAINERS.find((k) => k in nested)
    if (market === 'JP' && container === 'categorykeywords') {
      throw new Error('请提供同词 keyword_detail，不能使用类目关键词列表。')
    }
    yield* unpack(nested[container], shared, depth + 1, market)
  } else if (!('notice' in value)) {
    throw new Error('缺少 Sorftime 关键词，请检查 keyword 或「关键词」列。')
  }
}

function buildRecord(raw) {
  const keyword = textOf(raw.keyword)
  if (!keyword) throw new Error('关键词不能为空。')
  const node = normalize(raw.nodeId)
  const page = sfNumber(raw.page)
  const result = {
    keyword,
    name: textOf(raw.name) || null,
    source: 'Sorftime',
    month: parseMonth(raw.month),
    date: parseDate(raw.date),
    searches: sfNumber(raw.searches),
    nodeId: /^[0-9]+$/.test(node) ? node : null,
    page: page || null,
    category: textOf(raw.category) || null,
    riskNote: textOf(raw.riskNote) || null,
    excludeNote: textOf(raw.excludeNote) || null,
  }
  const branded =
    normalize(raw.keywordCategory).includes('品牌词') ||
    ['true', 'y', '1', '是'].includes(normalize(raw.brand))
  if (!result.riskNote && branded) result.riskNote = '接口标注品牌词，需核对授权和兼容性'

  const scope = normalize(raw.scope)
  const scoped =
    scope === 'same_keyword_search_result_top3_pages_within_3_months' ||
    scope === 'top3_3m' ||
    (!scope && /^1\s*[-–—~至]\s*3$/.test(normalize(raw.pages)))
  let metrics
  if ('stats' in raw) {
    if (scope === 'top3_3m') throw new Error('新版搜索结果统计不可标为历史前三页口径。')
    const stats = raw.stats && typeof raw.stats === 'object' ? raw.stats : {}
    metrics = {}
    for (const [k, f] of Object.entries(_STATS)) metrics[k] = stats[f]
    result.scope = 'results'
  } else if ('oldCount' in raw || 'oldSales' in raw || (scoped && ('shortCount' in raw || 'shortSales' in raw))) {
    if (scope === 'results') throw new Error('历史前三页数据不可标为新版搜索结果口径。')
    metrics = {
      newShare: 'oldCount' in raw ? raw.oldCount : scoped ? raw.shortCount : null,
      newSalesShare: 'oldSales' in raw ? raw.oldSales : scoped ? raw.shortSales : null,
    }
    result.scope = 'top3_3m'
  } else {
    metrics = raw
    result.scope = scope === 'top3_3m' ? 'top3_3m' : 'results'
  }
  result.avgPrice = metricNumber(metrics.avgPrice, 'avgPrice')
  for (const k of ['newShare', 'newSalesShare', 'top3SalesShare']) setShare(result, k, metrics[k])
  return result
}

export function sfRowKey(row) {
  return `${normalize(row.keyword)}\0${row.month || row.date || ''}\0${row.scope || 'results'}`
}

export function sfRowTuple(row) {
  return [normalize(row.keyword), row.month || row.date || '', row.scope || 'results']
}

export function combineSf(oldRows, newRows) {
  const map = new Map()
  for (const r of oldRows) map.set(sfRowKey(r), r)
  for (const r of newRows) {
    const key = sfRowKey(r)
    const prev = map.get(key) || {}
    const saved = {}
    if (prev.riskNote) saved.riskNote = prev.riskNote
    if (prev.excludeNote) saved.excludeNote = prev.excludeNote
    map.set(key, { ...r, ...saved })
  }
  return [...map.values()]
}

export function parseSfBatch(text, market = 'US') {
  const raw = textOf(text).replace(/^\ufeff/, '').trim()
  if (!raw) throw new Error('请提供 Sorftime 关键词数据。')
  const result = new Map()
  try {
    let iter
    if (raw.startsWith('[') || raw.startsWith('{')) {
      iter = unpack(JSON.parse(raw), null, 0, market)
    } else {
      const sep = raw.split('\n', 1)[0].includes('\t') ? '\t' : ','
      const { headers, records } = parseCsv(raw, sep)
      const labels = headers.map((h) => sfLabel(h))
      if (new Set(labels).size !== labels.length) throw new Error('关键词 CSV 含有重复表头。')
      iter = (function* () {
        for (const rec of records) yield* unpack(rec, null, 0, market)
      })()
    }
    let idx = 0
    for (const entry of iter) {
      idx++
      if (idx > 2000) throw new Error('每批最多 2,000 条关键词，请分批导入。')
      const row = buildRecord(entry)
      if (market === 'JP') {
        if (row.scope !== 'results') throw new Error('日本站仅接受新版搜索结果口径。')
        Object.assign(row, { market: 'JP', currency: 'JPY' }, jpMetrics(entry))
      }
      const key = sfRowKey(row)
      if (!result.has(key)) {
        result.set(key, row)
      } else {
        const sel = result.get(key)
        for (const k of ['riskNote', 'excludeNote']) {
          if (!sel[k] && row[k]) sel[k] = row[k]
        }
      }
    }
  } catch (err) {
    if (err instanceof SyntaxError || String(err.message).startsWith('CSV')) {
      throw new Error('数据格式有误，请检查 Sorftime JSON 或 CSV。')
    }
    throw err
  }
  if (!result.size) throw new Error('未找到 Sorftime 关键词记录。')
  return [...result.values()]
}

function decision(row, history, rules) {
  const prelim = precheck(row, history)
  if (prelim) return prelim
  const missing = []
  const failed = []
  const searches = sfNumber(row.searches)
  const share = sfNumber(row.newShareExact ?? row.newShare, true)
  const label = row.scope === 'top3_3m' ? '前三页近3个月新品数占比' : '搜索结果新品数占比'
  if (!normalize(row.keyword)) missing.push('关键词')
  for (const [title, val, key, suffix] of [
    ['月搜索量', searches, 'minSearch', ''],
    [label, share, 'minShare', '%'],
  ]) {
    if (val === null) missing.push(title)
    else if (val <= rules[key]) failed.push(`${title} ${val}${suffix}，要求 > ${rules[key]}${suffix}`)
  }
  if (failed.length) return ['未达门槛', failed.join('；')]
  if (missing.length) return ['数据待补', '缺少' + missing.join('、')]
  return ['优先复核', `月搜索量和${label}达标，需核实父体、商品形态与合规风险`]
}

export function evaluateSf(rows, history, rules = null) {
  if (rules !== null && (typeof rules !== 'object' || Array.isArray(rules))) {
    throw new Error('请检查 Sorftime 筛选条件。')
  }
  const limits = checkedSfRules({ ...SF_DEFAULTS, ...(rules || {}) })
  return rows.map((row) => {
    const [state, reason] = decision(row, history, limits)
    return { ...row, state, reason }
  })
}
