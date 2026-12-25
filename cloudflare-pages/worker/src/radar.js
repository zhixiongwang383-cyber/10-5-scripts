/**
 * 卖家精灵 US 关键词快照与通用文本/CSV/排雷工具（完整移植自 dashboard/radar.py）。
 */

export const DEFAULTS = { minSearch: 1000, minRatio: 3, maxClick: 35, minPrice: 0, maxPrice: 20 }

const _COLUMNS = {
  keyword: 'keywords keyword 关键词 搜索词 关键词原词 关键词英文',
  name: 'keywordCn name 关键词翻译 关键词中文 中文翻译 翻译 中文名',
  month: 'month 月份 数据月份 统计月份 年月',
  market: 'market site amz_site keyword_support_site marketplace marketplaceCode 站点 市场 国家 国家站点',
  searches: 'searches searchVolume 月搜索量 搜索量 月搜',
  purchases: 'purchases 月购买量 购买量',
  purchaseRate: 'purchaseRate 购买率 月购买率',
  products: 'products 商品数 商品数量 产品数 产品数量',
  supplyDemandRatio: 'supplyDemandRatio 供需比',
  avgPrice: 'avgPrice 均价 平均价 平均价格 平均售价',
  avgRatings: 'avgRatings avgReviews 平均评分数 平均评论数 平均评价数',
  bid: 'bid PPC竞价 PPC广告竞价 PPC 建议竞价',
  araClickRate: 'araClickRate monopolyClickRate 点击集中度',
  growth: 'searchNearlyCr 近3个月增长率 近3个月搜索增长率 月搜索量近3个月增长率',
  category: 'category 类目 所属类目 主要类目',
  brand: 'hasBrandWord brand 是否品牌词 品牌词',
  riskNote: 'riskNote 风险备注',
  excludeNote: 'excludeNote 排除原因',
}

const _FIELDS = {}
for (const [k, aliases] of Object.entries(_COLUMNS)) {
  for (const a of aliases.split(' ')) _FIELDS[a.toLowerCase()] = k
}

export function normalize(s) {
  if (s === null || s === undefined) return ''
  return String(s).normalize('NFKC').toLowerCase().trim().split(/\s+/).filter(Boolean).join(' ')
}

export function textOf(value) {
  return typeof value === 'string' ? value.trim() : ''
}

export function checkMarket(market, target = 'US') {
  const m = normalize(market)
  if (target === 'JP') {
    if (!['jp', '日本', '日本站', 'amazon.co.jp', 'amazon jp', 'japan'].includes(m)) {
      throw new Error('日本站导入须明确标注 JP，请勿混入其他站点。')
    }
    return
  }
  if (!['', 'us', 'usa', '美国', '美国站', 'amazon.com', 'amazon us', 'united states'].includes(m)) {
    throw new Error('含有非美国站或无法识别的站点，请仅导入 Amazon US 数据。')
  }
}

export function parseCsv(text, delimiter) {
  const rows = []
  let row = []
  let field = ''
  let inQuotes = false
  let i = 0
  const n = text.length
  while (i < n) {
    const ch = text[i]
    if (inQuotes) {
      if (ch === '"') {
        if (i + 1 < n && text[i + 1] === '"') {
          field += '"'
          i += 2
        } else {
          inQuotes = false
          i++
        }
      } else {
        field += ch
        i++
      }
    } else if (ch === '"' && field === '') {
      inQuotes = true
      i++
    } else if (ch === delimiter) {
      row.push(field)
      field = ''
      i++
    } else if (ch === '\r' || ch === '\n') {
      row.push(field)
      field = ''
      if (row.some((c) => c !== '')) rows.push(row)
      row = []
      if (ch === '\r' && i + 1 < n && text[i + 1] === '\n') i += 2
      else i++
    } else {
      field += ch
      i++
    }
  }
  if (inQuotes) throw new Error('CSV 引号未闭合')
  if (field !== '' || row.length > 0) {
    row.push(field)
    if (row.some((c) => c !== '')) rows.push(row)
  }
  if (!rows.length) return { headers: [], records: [] }
  const headers = rows[0]
  const records = []
  for (let r = 1; r < rows.length; r++) {
    const line = rows[r]
    if (line.length > headers.length) throw new Error('CSV 列数超出表头')
    const obj = {}
    for (let c = 0; c < headers.length; c++) {
      obj[headers[c]] = c < line.length ? line[c] : ''
    }
    records.push(obj)
  }
  return { headers, records }
}

export function parseNumber(value, key, fraction = false) {
  let text = normalize(value)
  if (text.startsWith('$')) text = text.slice(1).trim()
  if (text.endsWith('%') && ['purchaseRate', 'araClickRate', 'growth'].includes(key)) {
    fraction = false
    text = text.slice(0, -1).trim()
  }
  if (!text) return null
  if (text.includes(',') && !/^\d{1,3}(,\d{3})+(\.\d+)?$/.test(text)) return null
  const cleaned = text.replace(/,/g, '')
  if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(cleaned)) return null
  let num = Number(cleaned)
  if (!Number.isFinite(num) || Math.abs(num) > 1e15 || (num < 0 && key !== 'growth')) return null
  if (fraction) num = Math.round(num * 100 * 1e9) / 1e9
  if (['purchaseRate', 'araClickRate'].includes(key) && num > 100) return null
  if (['searches', 'products', 'purchases'].includes(key) && !Number.isInteger(num)) return null
  if (key === 'avgPrice' && !num) return null
  return Number.isInteger(num) ? Math.trunc(num) : num
}

function* jsonRows(value, month = null, depth = 0) {
  if (depth > 6) throw new Error('JSON 层级过深，请直接导入关键词数组。')
  if (Array.isArray(value)) {
    for (const item of value) {
      if (item && typeof item === 'object' && !Array.isArray(item) && item.type === 'text') {
        const t = textOf(item.text)
        if (t.startsWith('{') || t.startsWith('[')) {
          yield* jsonRows(JSON.parse(t), month, depth + 1)
        }
      } else if (
        item &&
        typeof item === 'object' &&
        !Array.isArray(item) &&
        ['data', 'items', 'content', 'result'].some((k) => item[k] && typeof item[k] === 'object')
      ) {
        yield* jsonRows(item, month, depth + 1)
      } else {
        yield [item, month]
      }
    }
  } else if (value && typeof value === 'object') {
    for (const key of ['market', 'site', 'amz_site', 'keyword_support_site', 'marketplace', 'marketplaceCode', '站点']) {
      checkMarket(value[key])
    }
    for (const field of ['data', 'items', 'content', 'result', 'list', 'records']) {
      if (field in value) {
        yield* jsonRows(value[field], value.month ?? month, depth + 1)
        break
      }
    }
  }
}

function buildRecord(raw, month) {
  const fields = {}
  for (const [label, value] of Object.entries(raw)) {
    const header = normalize(label).replace(/\s+|[(](?:%|\$|usd)[)]/g, '')
    const key = _FIELDS[header]
    if (!key) continue
    if (['keyword', 'name', 'category', 'excludeNote', 'riskNote'].includes(key)) {
      fields[key] = textOf(value) || null
    } else if (key === 'market') {
      checkMarket(value)
    } else if (key === 'month') {
      month = value || month
    } else if (key === 'brand') {
      const bmap = { true: true, y: true, 是: true, 1: true, false: false, n: false, 否: false, 0: false }
      const s = String(value ?? '').toLowerCase().trim()
      fields[key] = s in bmap ? bmap[s] : null
    } else {
      fields[key] = parseNumber(value, key, ['purchaserate', 'araclickrate', 'monopolyclickrate'].includes(header))
    }
  }
  const m = normalize(month).match(/^(\d{4})[-./年]?(0?[1-9]|1[0-2])月?$/)
  fields.month = m ? `${m[1]}-${String(Number(m[2])).padStart(2, '0')}` : null
  const categories = raw.searchDepartments
  if (!fields.category && Array.isArray(categories)) {
    let best = null
    let bestRatio = -1
    for (const c of categories) {
      if (c && typeof c === 'object' && textOf(c.label)) {
        const r = parseNumber(c.ratio, 'ratio') || 0
        if (r > bestRatio) {
          bestRatio = r
          best = c
        }
      }
    }
    if (best) fields.category = textOf(best.label) || null
  }
  const out = {}
  for (const k of Object.keys(_COLUMNS)) {
    if (k !== 'market') out[k] = k in fields ? fields[k] : null
  }
  return out
}

export function parseBatch(text) {
  const raw = textOf(text).replace(/^\ufeff/, '').trim()
  if (!raw) throw new Error('请先选择文件或粘贴关键词数据。')
  const result = new Map()
  try {
    let rows
    if (raw.startsWith('{') || raw.startsWith('[')) {
      rows = jsonRows(JSON.parse(raw))
    } else {
      const firstLine = raw.split('\n', 1)[0]
      const sep = firstLine.includes('\t') ? '\t' : ','
      const { records } = parseCsv(raw, sep)
      rows = records.map((r) => [r, null])
    }
    let i = 0
    for (const [entry, month] of rows) {
      i++
      if (i > 2000) throw new Error('每批最多 2,000 条关键词，请分批导入。')
      if (!entry || typeof entry !== 'object' || Array.isArray(entry)) {
        throw new Error(`第 ${i} 条记录结构有误，请检查 JSON 对象或 CSV 列数。`)
      }
      if (normalize(entry.resultStatus) === 'no_data') continue
      const row = buildRecord(entry, month)
      if (!row.keyword) throw new Error(`第 ${i} 条缺少关键词，请检查 keywords 或「关键词」列。`)
      const key = `${normalize(row.keyword)}\0${row.month || ''}`
      if (!result.has(key)) result.set(key, row)
    }
  } catch (err) {
    if (err instanceof SyntaxError || String(err.message).startsWith('CSV')) {
      throw new Error('数据格式有误，请检查 JSON 或 CSV。')
    }
    throw err
  }
  if (!result.size) throw new Error('没有可读的关键词记录，请检查 data.items 或 CSV 表头和数据行。')
  return [...result.values()]
}

export const EXCLUSIONS = [
  [
    '手机、智能手表及配件',
    /\b(?:smart ?phones?|(?:cell )?phones?|iphones?\d*|cellphones?|(?:smart|apple|galaxy|pixel) ?watch(?:es)?|galaxy [sa]\d+|pixel \d+|oneplus \d+)\b|手机|智能手表/,
  ],
  [
    '节日或季节限定',
    /\b(?:christmas|xmas|halloween|thanksgiving|easter|yule|valentine'?s day|advent calendar|tree toppers?|summer|winter(?! white))\b|圣诞|万圣节|感恩节|复活节|夏季|冬季/,
  ],
  [
    '指定年份',
    /\b20\d\d\b.*\b(?:planner|calendar)s?\b|\b(?:planner|calendar)s?\b.*\b20\d\d\b|20\d\d年.*(?:日历|台历|挂历)/,
  ],
  [
    '私人定制',
    /\b(?:customi[sz]ed|personali[sz]ed|monogrammed|custom (?:name|photo|text|size|signs?|necklaces?)|made to (?:order|measure))\b|定制|订制/,
  ],
  [
    '传统服装',
    /\b(?:t-?shirts?|shirts?|pants|jeans|dress(?:es)?|jackets?|coats?|pajamas?|underwear|sweaters?|hoodies?|sneakers?|shoes?|boots?)\b(?! (?:rack|hanger|bag|organizer|cover|hook|stand|storage|box|tree|polish|brush|lace|repair|clip|holder|dryer|cleaner|mat))|(?:睡衣|衬衫|夹克|连衣裙|内衣)(?!架|袋|盒|收纳)/,
  ],
  [
    '儿童用品或玩具，需核实适龄和资质',
    /\b(?:kids?|babies|baby(?! (?:blue|shower))|toddlers?|children|toys?|dolls?)\b|儿童|婴儿|幼儿|玩具/,
  ],
  [
    '带电、危险品或特殊用途',
    /\b(?:battery powered|wireless|bluetooth|aerosol|pesticide|fire starter|disinfectant|insecticide|supplements?)\b|无线充电|杀虫剂|喷雾剂|消毒剂/,
  ],
]

const RISK = [
  ['需确认是否为按单定制产品', /\bcustom\b/],
  [
    '品牌、角色或专有词，需核对授权和兼容性',
    /\b(?:disney|mickey mouse|snoopy|grinch|spongebob|jeep|ryobi|milwaukee|winix|nike|lego|apple|samsung|xiaomi|merch)\b/,
  ],
  [
    '用途或规格涉及安全、运输或适配问题',
    /\b(?:electric|battery|detector|humidifier|liquid|spray|powder|cream|gel|medical|knife|replacement filter)\b/,
  ],
  [
    '用途较宽，需明确产品形态和差异点',
    /^(?:gifts?(?: for .+)?|storage bins?|organizers?|rugs?|yoga mats?|charging cables?|decor|toys?)$/,
  ],
]

export function precheck(row, history) {
  const keyword = normalize(row.keyword)
  const name = normalize(row.name)
  for (const term of [keyword, name]) {
    if (term && history.has(term)) return ['历史重复', `命中工作库或历史检索词「${term}」`]
  }
  if (row.excludeNote) return ['已排除', row.excludeNote]
  for (const [reason, pattern] of EXCLUSIONS) {
    const hit = keyword.match(pattern) || name.match(pattern)
    if (hit) return ['已排除', `${reason}（${hit[0]}）`]
  }
  if (row.riskNote || row.brand) {
    return ['风险待核', row.riskNote || '接口标注品牌词，需核对授权和兼容性']
  }
  for (const [reason, pattern] of RISK) {
    if (pattern.test(keyword)) return ['风险待核', reason]
  }
  return null
}

function decision(row, history, rules) {
  const prelim = precheck(row, history)
  if (prelim) return prelim
  const checks = [
    ['searches', '月搜索量', '>', 'minSearch'],
    ['supplyDemandRatio', '供需比', '≥', 'minRatio'],
    ['araClickRate', '点击集中度', '≤', 'maxClick'],
    ['avgPrice', '均价', '≥', 'minPrice'],
    ['avgPrice', '均价', '≤', 'maxPrice'],
  ]
  const missing = []
  if (!row.keyword) missing.push('关键词')
  if (!row.month) missing.push('统计月')
  const failed = []
  for (const [key, title, op, param] of checks) {
    const value = row[key]
    const limit = rules[param]
    if (value === null || value === undefined) {
      if (!missing.includes(title)) missing.push(title)
    } else {
      const ok = op === '>' ? value > limit : op === '≥' ? value >= limit : value <= limit
      if (!ok) {
        const suffix = key === 'araClickRate' ? '%' : key === 'avgPrice' ? ' USD' : ''
        failed.push(`${title} ${value}${suffix}，要求 ${op} ${limit}${suffix}`)
      }
    }
  }
  if (failed.length) return ['未达门槛', failed.join('；')]
  if (missing.length) return ['数据待补', '缺少' + missing.join('、')]
  return ['优先复核', '月搜索量、供需比、点击集中度和关键词均价达标，需核对产品形态、合规和采购空间']
}

export function evaluate(rows, history, rules = null) {
  if (rules !== null && (typeof rules !== 'object' || Array.isArray(rules))) {
    throw new Error('无法识别筛选条件，请检查参数。')
  }
  if (rules) {
    for (const k of Object.keys(rules)) {
      if (!(k in DEFAULTS)) throw new Error('无法识别筛选条件，请检查参数。')
    }
  }
  const limits = { ...DEFAULTS, ...(rules || {}) }
  for (const [k, v] of Object.entries(limits)) {
    if (typeof v !== 'number' || !Number.isFinite(v) || v < 0 || v > 1e15) {
      throw new Error('筛选条件需填写非负数字。')
    }
  }
  if (limits.maxClick > 100) throw new Error('百分比应为 0 至 100。')
  if (limits.minPrice > limits.maxPrice) throw new Error('最低均价不能高于最高均价。')
  return rows.map((row) => {
    const [state, reason] = decision(row, history, limits)
    return { ...row, state, reason }
  })
}
