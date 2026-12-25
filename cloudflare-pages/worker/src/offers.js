/**
 * 美日两站商品与关键词月搜索量导入解析（完整移植自 dashboard/offers.py）。
 */

import { checkMarket, normalize, parseCsv, parseNumber } from './radar.js'

const _COLUMNS = {
  market: 'market marketplace marketplacecode site amzsite keywordsupportsite 站点 市场 国家 国家站点',
  source: 'source datasource 来源 数据来源 来源平台',
  currency: 'currency currencycode 币种 货币',
  keyword: 'keyword keywrod keywords corekeyword 核心词 核心关键词 关键词 精准词 搜索词',
  month: 'month salesmonth 销量月份 月份 统计月 统计月份 年月',
  verified: 'verifiedat verifieddate verificationdate 核验日期 核验时间 核验日 实际核验日',
  asin: 'asin 子asin 商品asin',
  parent: 'parent parentasin 父asin 父体asin',
  parentListed: 'parentlisted 父体上架日期 父体上架日 父体上架时间 父asin上架日期',
  parentReviewCount: 'parentreviewcount 父体评论数 父体评分数 父asin评论数 父asin评分数',
  variations: 'variations variationcount variationscount 变体数 变体数量 变体个数 变体总数',
  title: 'title name 标题 商品标题 产品标题 商品名称 产品名称',
  price: 'price priceusd 售价 售价usd 价格 价格usd 售价美元 竞品参考售价',
  sales: 'units sales 月销量 月销量件 月销 其他口径月销量',
  childSales: 'monthlysales',
  familySales:
    'parentsales parentmonthlysales parentasinsales parentasinmonthlysales parentunits parentunitsales familysales familyunits 父体月销量 父体月销量件 父asin月销量 父asin月销量件 父体asin月销量 父体月销 父asin月销',
  scope: 'salesscope unitsscope 销量归属 销量口径',
  listed: 'availabledate listed 上架时间 上架日 上架日期 子体上架日期',
  fba: 'fba fbausd fbafee fbafeeusd fba费用 fba费用usd fba配送费 fba配送费usd',
  dimensions: 'pkgdimensions packagedimensions 包装尺寸',
  dims_cm: 'pkgdimensionscm packagedimensionscm 包装尺寸cm 包装尺寸厘米',
  length: 'pkglengthcm packagelengthcm 包装长cm 包装长度cm 包装长厘米',
  width: 'pkgwidthcm packagewidthcm 包装宽cm 包装宽度cm 包装宽厘米',
  height: 'pkgheightcm packageheightcm 包装高cm 包装高度cm 包装高厘米',
  weight: 'pkgweight packageweight 包装重量 包装实重',
  kg: 'pkgweightkg packageweightkg 包装重量kg 包装实重kg 包装重量千克',
  g: 'pkgweightg packageweightg 包装重量g 包装实重g 包装重量克',
  riskNote: 'risknote 风险备注',
  excludeNote: 'excludenote 排除原因',
  searches: 'search searches searchvolume monthlysearchvolume 搜索量 月搜索量 月搜',
}

const _KEYS = {}
for (const [k, aliases] of Object.entries(_COLUMNS)) {
  for (const a of aliases.split(' ')) _KEYS[a] = k
}
const _TREND_KEYS = { ..._KEYS, time: 'month', date: 'month', value: 'searches' }
const _OFFER_KEYS = {
  ..._KEYS,
  batch: 'batch',
  批次: 'batch',
  导入批次: 'batch',
  evidence: 'evidence',
  核验记录: 'evidence',
  核验证据: 'evidence',
  note: 'note',
  备注: 'note',
  开发备注: 'note',
  imageurl: 'imageUrl',
  商品图链接: 'imageUrl',
}
const _LENGTH = {
  cm: 1,
  厘米: 1,
  centimeters: 1,
  mm: 0.1,
  毫米: 0.1,
  in: 2.54,
  inches: 2.54,
  inch: 2.54,
  英寸: 2.54,
  '"': 2.54,
  '′′': 2.54,
}
const _WEIGHT = {
  kg: 1,
  千克: 1,
  公斤: 1,
  kilogram: 1,
  kilograms: 1,
  g: 0.001,
  克: 0.001,
  gram: 0.001,
  grams: 0.001,
  lb: 0.45359237,
  lbs: 0.45359237,
  pound: 0.45359237,
  pounds: 0.45359237,
  磅: 0.45359237,
  oz: 0.028349523125,
  ounce: 0.028349523125,
  ounces: 0.028349523125,
  盎司: 0.028349523125,
}

export function offerLabel(value) {
  return normalize(value).replace(/[\s_$()（）-]/g, '')
}

function checkSource(value, source) {
  const label = offerLabel(value)
  if (!label) return
  const aliases = { Sorftime: ['sorftime'], MJJL: ['mjjl', '卖家精灵', 'sellersprite'] }
  const declared = new Set()
  for (const [k, names] of Object.entries(aliases)) {
    if (names.some((n) => label.includes(n))) declared.add(k)
  }
  if (declared.size !== 1 || !declared.has(source)) {
    throw new Error(`数据来源与 ${source} 导入入口不一致，请按来源分别导入。`)
  }
}

export function jpMeta(name, value) {
  if (value === null || value === undefined || value === '') return null
  const key = _KEYS[name]
  if (key === 'market') {
    checkMarket(value, 'JP')
    return ['market', 'JP']
  }
  if (key === 'source') {
    if (!['sorftime', 'sorftimejp', 'sorftime日本站', 'sorftimemcp', 'sorftimemcpjp'].includes(offerLabel(value))) {
      throw new Error('日本站数据来源须为 Sorftime，请勿混入其他平台或站点。')
    }
    return ['source', 'Sorftime']
  }
  if (key === 'currency') {
    if (!['jpy', '円', '日元', '日圆'].includes(normalize(value))) {
      throw new Error('日本站仅接受 JPY 日元金额。')
    }
    return ['currency', 'JPY']
  }
  return null
}

function unescapeHtml(str) {
  return str
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;|&apos;/g, "'")
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Number(n)))
    .replace(/&#x([0-9a-fA-F]+);/g, (_, h) => String.fromCodePoint(parseInt(h, 16)))
}

export function parseMonth(value) {
  const m = normalize(value).match(/^([12]\d{3})[-./年]?(0?[1-9]|1[0-2])月?$/)
  return m ? `${m[1]}-${String(Number(m[2])).padStart(2, '0')}` : null
}

export function parseDate(value) {
  const raw = normalize(value)
  if (/^\d{12,13}(?:\.0+)?$/.test(raw)) {
    const d = new Date(Number(raw))
    if (!Number.isNaN(d.getTime())) return d.toISOString().slice(0, 10)
  }
  const m = raw.match(/^(\d{4})[-./年](\d{1,2})[-./月](\d{1,2})日?(?:[t ]\d{2}:\d{2}.*)?$/)
  if (m) {
    const y = Number(m[1]),
      mo = Number(m[2]),
      day = Number(m[3])
    const dt = new Date(Date.UTC(y, mo - 1, day))
    if (dt.getUTCFullYear() === y && dt.getUTCMonth() === mo - 1 && dt.getUTCDate() === day) {
      return `${String(y).padStart(4, '0')}-${String(mo).padStart(2, '0')}-${String(day).padStart(2, '0')}`
    }
  }
  return null
}

function parseMeasure(raw, units, def = '') {
  const m = normalize(raw).match(/^(\d+(?:\.\d+)?|\.\d+)\s*([^\d\s]*)$/)
  if (m) {
    const v = parseNumber(m[1], 'measure')
    const factor = units[m[2] || def]
    if (v && factor) return v * factor
  }
  return null
}

function parseDimensions(row) {
  const combined = row.dimensions !== undefined ? row.dimensions : row.dims_cm
  if (combined === undefined || combined === null) {
    return ['length', 'width', 'height'].map((k) => parseMeasure(row[k], _LENGTH, 'cm'))
  }
  const text = normalize(combined)
  const parts = text.split(/[x×*]/)
  if (parts.length !== 3) return [null, null, null]
  const unit = text.match(/([a-z]+|英寸|厘米|毫米|"|′′)$/)
  const def = unit ? unit[1] : 'dims_cm' in row ? 'cm' : ''
  return parts.map((p) => parseMeasure(p, _LENGTH, def))
}

function parseScope(value) {
  const t = offerLabel(value)
  if (['asin', 'child', 'childasin', 'singleasin', '单品', '单品asin', '子asin', '子体', '子体asin'].includes(t)) {
    return 'asin'
  }
  if (['family', 'parent', 'parentasin', '父体', '父asin', '父体asin', '家族', '父体合计'].includes(t)) {
    return 'family'
  }
  return null
}

function parseCount(value) {
  const raw = normalize(value)
  if (/^(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.0+)?$/.test(raw)) {
    return parseNumber(raw.replace(/\.0+$/, ''), 'searches')
  }
  return null
}

function parseSales(row, asin) {
  const scope = parseScope(row.scope)
  const units = parseCount(row.sales)
  if (!('familySales' in row)) {
    if ('childSales' in row && !('sales' in row)) return [parseCount(row.childSales), 'asin']
    return [units, scope]
  }
  if (scope === 'asin') throw new Error(`${asin} 的父体月销量与单品销量归属冲突，请核实后导入。`)
  const parentUnits = parseCount(row.familySales)
  if (scope === 'family' && units !== null && parentUnits !== null && units !== parentUnits) {
    throw new Error(`${asin} 的两列父体月销量冲突，请核实后导入。`)
  }
  return [parentUnits, 'family']
}

function strOrNull(v) {
  if (typeof v !== 'string') return null
  const t = v.trim()
  return t || null
}

export function parseAsin(value) {
  const t = normalize(value).toUpperCase()
  return /^[A-Z0-9]{10}$/.test(t) ? t : null
}

function amazonImage(value) {
  const picture = strOrNull(value)
  if (!picture) return null
  const jp = picture.match(
    /^https:\/\/(?:images-fe\.ssl-images-amazon\.com|m\.media-amazon\.com)\/images\/I\/((?:[a-zA-Z0-9_+~-]|%2[Bb])+)(?:\._AC_UL\d{1,4}_SR\d{1,4},\d{1,4}_)?\.(jpg|jpeg|png|webp)$/,
  )
  if (jp) return `https://m.media-amazon.com/images/I/${jp[1]}.${jp[2]}`
  const legacy = picture.match(
    /^https:\/\/images-na\.ssl-images-amazon\.com\/images\/I\/((?:[a-zA-Z0-9_+.~-]|%2[Bb])+\.(?:jpg|jpeg|png|webp))$/,
  )
  if (legacy) return 'https://m.media-amazon.com/images/I/' + legacy[1]
  if (
    /^https:\/\/m\.media-amazon\.com\/images\/(?:W\/[a-zA-Z0-9_-]+\/images\/)?I\/[a-zA-Z0-9_+.%~-]+\.(?:jpg|jpeg|png|webp)$/.test(
      picture,
    )
  ) {
    return picture
  }
  return null
}

function* unpack(value, inherited, trends, source, depth = 0, market = 'US') {
  if (depth > 10) throw new Error('JSON 嵌套过深，请直接导入记录数组。')
  if (Array.isArray(value)) {
    for (const item of value) yield* unpack(item, inherited, trends, source, depth + 1, market)
    return
  }
  if (!value || typeof value !== 'object') throw new Error('记录结构有误，请检查 JSON 对象或 CSV 列数。')
  if (market === 'JP' && (value.isError || value.error_code)) {
    throw new Error('Sorftime 请求未成功，不能导入错误响应。')
  }
  if (normalize(value.resultStatus) === 'no_data') return
  const fields = {}
  const labels = trends ? _TREND_KEYS : _OFFER_KEYS
  const jpMap = {
    pricejpy: 'price',
    售价jpy: 'price',
    售价日元: 'price',
    fbajpy: 'fba',
    fba费用jpy: 'fba',
    fba费用日元: 'fba',
    parentsaleshistory: 'history',
    父体销量序列: 'history',
    stylename: 'styleName',
    中文款式名: 'styleName',
    productcategory: 'productCategory',
    商品品类: 'productCategory',
    pickreason: 'pickReason',
    看款理由: 'pickReason',
    brand: 'brand',
    品牌: 'brand',
    starrating: 'starRating',
    商品星级: 'starRating',
    commissionref: 'commissionRef',
    参考佣金jpy: 'commissionRef',
  }
  for (const [label, rawItem] of Object.entries(value)) {
    let item = rawItem
    const name = offerLabel(label)
    let key = labels[name]
    if (market === 'JP') {
      if (['usd', '美元', '$'].some((s) => normalize(label).includes(s))) {
        throw new Error('日本站不接受美元列，请使用日元。')
      }
      const meta = jpMeta(name, item)
      if (meta) {
        fields[meta[0]] = meta[1]
        continue
      }
      if (
        trends &&
        item !== null &&
        item !== undefined &&
        item !== '' &&
        ((['scope', '统计口径', 'channel'].includes(name) &&
          ['results', 'firstpage', 'top33m', '搜索结果', '首页竞争'].includes(offerLabel(item))) ||
          [
            'firstpagecompetitionstats',
            'searchresultproductstats',
            'organiccount',
            'low100share',
            'top3clickshare',
            '首页自然位数',
            '自然位低评分数占比100档',
            '前三点击占比',
            '前三商品点击占比',
          ].includes(name))
      ) {
        throw new Error('关键词竞争快照不能作为完整月趋势导入，请使用按月搜索量。')
      }
      if (trends && name === 'monthlysearchvolume' && item !== null && item !== undefined && item !== '') {
        throw new Error('不能将近 30 天滚动搜索量作为完整月趋势导入。')
      }
      key = jpMap[name] || key
      if ((key === 'price' || key === 'fba') && item !== null && item !== undefined && item !== '') {
        let s = normalize(item)
        if (s.startsWith('¥')) s = s.slice(1)
        if (s.endsWith('円')) s = s.slice(0, -1)
        s = s.trim()
        if (s.includes('$') || parseNumber(s, 'measure') === null) {
          throw new Error('日本站售价和 FBA 费用请填日元数字。')
        }
        item = s
      }
    } else if (['pricejpy', '售价jpy', '售价日元', 'fbajpy', 'fba费用jpy', 'fba费用日元'].includes(name)) {
      throw new Error('美国站不接受日元列。')
    }
    if (!key || item === null || item === undefined || item === '') continue
    if (trends && name === 'date' && /^[0-9]{4}-[0-9]{2}-01$/.test(normalize(item))) {
      item = normalize(item).slice(0, 7)
    }
    if (key === 'batch' && typeof item === 'string' && !item.trim()) continue
    if (key === 'market') {
      checkMarket(item, market)
      fields[key] = market
    } else if (key === 'source') {
      checkSource(item, source)
    } else if (key === 'currency') {
      if (!['$', 'usd', 'us$', '美元'].includes(normalize(item))) {
        throw new Error('仅支持美国站美元数据，请检查货币单位。')
      }
    } else if (key in fields && fields[key] !== item) {
      throw new Error(`同一条记录的「${label}」存在冲突，请保留一个取值。`)
    } else {
      fields[key] = item
    }
  }
  if (value.type === 'text' && typeof value.text === 'string') {
    const t = value.text.trim()
    if (t.startsWith('[') || t.startsWith('{')) {
      yield* unpack(JSON.parse(t), { ...inherited, ...fields }, trends, source, depth + 1, market)
    }
    return
  }
  if (!trends && 'scope' in fields && 'scope' in inherited) {
    const outer = parseScope(inherited.scope)
    const inner = parseScope(fields.scope)
    if (outer && inner && outer !== inner) {
      throw new Error('商品销量归属与批次声明冲突，请核实单品和父体口径。')
    }
  }
  const context = { ...inherited, ...fields }
  if (trends && value.series && typeof value.series === 'object' && !Array.isArray(value.series)) {
    for (const [label, item] of Object.entries(value.series)) {
      if (market === 'JP') {
        const name = offerLabel(label)
        jpMeta(name, item)
        if (labels[name] === 'keyword' && item && normalize(item) !== normalize(context.keyword)) {
          throw new Error('趋势序列与外层关键词不一致。')
        }
      } else if (labels[offerLabel(label)] === 'source') {
        checkSource(item, source)
      }
    }
    const points = value.series.searchVolume
    if (!Array.isArray(points)) throw new Error('关键词趋势缺少月搜索量序列 series.searchVolume。')
    for (const point of points) {
      if (!point || typeof point !== 'object' || !('value' in point)) {
        throw new Error('月搜索量序列格式有误，请检查 date 和 value。')
      }
      if (market === 'JP' || (point.value !== null && point.value !== undefined && point.value !== '')) {
        const shared = { keyword: context.keyword, market: context.market }
        for (const row of unpack(point, shared, true, source, depth + 1, market)) {
          if (market === 'JP' && normalize(row.keyword) !== normalize(shared.keyword)) {
            throw new Error('趋势数据与外层关键词不一致。')
          }
          if (point.value !== null && point.value !== undefined && point.value !== '') yield row
        }
      }
    }
    return
  }
  if (!((trends ? 'searches' : 'asin') in fields)) {
    for (const key of ['content', 'result', 'data', 'items', 'list', 'records', 'rows', 'trends']) {
      if (value[key] && typeof value[key] === 'object') {
        const carry = {}
        for (const k of ['market', 'keyword', 'month', 'scope', 'verified', 'batch', 'evidence', 'note']) {
          if (k in context) carry[k] = context[k]
        }
        yield* unpack(value[key], carry, trends, source, depth + 1, market)
        return
      }
    }
    if ('notice' in value && Object.keys(fields).length === 0) return
  }
  yield context
}

function* readRows(text, source, trends = false, market = 'US') {
  if (market === 'JP' && source !== 'Sorftime') throw new Error('日本站数据来源须为 Sorftime。')
  if (!['MJJL', 'Sorftime'].includes(source)) throw new Error('无法识别数据来源。')
  const raw = typeof text === 'string' ? text.trim().replace(/^\ufeff/, '').trim() : ''
  if (!raw) throw new Error('请粘贴数据或选择非空文件。')
  try {
    let iter
    if (raw.startsWith('{') || raw.startsWith('[')) {
      iter = unpack(JSON.parse(raw), {}, trends, source, 0, market)
    } else {
      const sep = raw.split('\n', 1)[0].includes('\t') ? '\t' : ','
      const { headers, records } = parseCsv(raw, sep)
      const normHeaders = headers.map((h) => offerLabel(h))
      if (new Set(normHeaders).size !== normHeaders.length) {
        throw new Error('CSV 含有重复表头，请核实后重试。')
      }
      iter = (function* () {
        for (const rec of records) yield* unpack(rec, {}, trends, source, 0, market)
      })()
    }
    let count = 0
    for (const row of iter) {
      count++
      if (count > 2000) throw new Error('每批最多 2,000 条，请拆分成多个文件。')
      if (market === 'JP') checkMarket(row.market, 'JP')
      yield [count, row]
    }
    if (!count) throw new Error('未找到可读记录，请检查数据数组或 CSV 表头和数据行。')
  } catch (err) {
    if (err instanceof SyntaxError || String(err.message).startsWith('CSV')) {
      throw new Error('无法解析数据，请检查 JSON 或 UTF-8 CSV 格式。')
    }
    throw err
  }
}

function deepEqual(a, b) {
  return JSON.stringify(a) === JSON.stringify(b)
}

export function parseOffers(text, source = 'MJJL', market = 'US') {
  const result = new Map()
  for (const [i, row] of readRows(text, source, false, market)) {
    const asin = parseAsin(row.asin)
    if (!asin) throw new Error(`第 ${i} 条缺少有效的 10 位 ASIN。`)
    const weightKey = ['weight', 'kg', 'g'].find((k) => k in row) || 'weight'
    const title = strOrNull(row.title)
    const [sales, scope] = parseSales(row, asin)
    const offer = {
      asin,
      parent: parseAsin(row.parent),
      name: title ? unescapeHtml(title) : null,
      parentListed: parseDate(row.parentListed),
      parentReviewCount: parseCount(row.parentReviewCount),
      variations: parseCount(row.variations),
      keyword: strOrNull(row.keyword),
      price: parseNumber(row.price, 'avgPrice'),
      sales,
      salesMonth: parseMonth(row.month),
      salesScope: scope,
      listed: parseDate(row.listed),
      dimensions: parseDimensions(row),
      weight: parseMeasure(row[weightKey], _WEIGHT, weightKey),
      fba: parseNumber(row.fba, 'avgPrice'),
      date: parseDate(row.verified),
      source,
      url: `https://www.amazon.com/dp/${asin}`,
      status: '待复核',
    }
    if (market === 'JP') {
      let series = row.history ?? {}
      if (typeof series === 'string') series = JSON.parse(series)
      if (!series || typeof series !== 'object' || Array.isArray(series)) {
        throw new Error('父体销量序列须为月份到件数的 JSON 对象。')
      }
      const history = {}
      for (const [period, count] of Object.entries(series)) {
        const m = parseMonth(period)
        const v = parseCount(count)
        if (!m || v === null || (m in history && history[m] !== v)) {
          throw new Error(`${asin} 父体销量序列无效或有冲突。`)
        }
        history[m] = v
      }
      if (scope === 'family' && sales !== null && offer.salesMonth) {
        if (offer.salesMonth in history && history[offer.salesMonth] !== sales) {
          throw new Error(`${asin} 父体销量与序列有冲突。`)
        }
        history[offer.salesMonth] = sales
      }
      offer.market = 'JP'
      offer.currency = 'JPY'
      offer.url = `https://www.amazon.co.jp/dp/${asin}`
      offer.parentSalesHistory = history
      offer.fba = parseNumber(row.fba, 'measure')
      for (const k of ['styleName', 'brand', 'pickReason', 'productCategory']) {
        const t = strOrNull(row[k])
        if (t) offer[k] = t
      }
      const stars = parseNumber(row.starRating, 'measure')
      if (stars !== null && stars > 0 && stars <= 5) offer.starRating = stars
      const fee = parseNumber(row.commissionRef, 'measure')
      if (fee !== null && fee > 0) offer.commissionRef = fee
    }
    if ('batch' in row) {
      const batch = row.batch
      if (typeof batch !== 'string' || !/^[a-zA-Z0-9_-]{1,48}$/.test(batch)) {
        throw new Error(`第 ${i} 条批次标识仅限 1 至 48 位英文字母、数字、连字符或下划线。`)
      }
      offer.batch = batch
    }
    const picture = amazonImage(row.imageUrl)
    if (picture) offer.image = picture
    for (const f of ['riskNote', 'excludeNote', 'evidence', 'note']) {
      if (strOrNull(row[f])) offer[f] = row[f]
    }
    if (result.has(asin) && !deepEqual(result.get(asin), offer)) {
      throw new Error(`同批 ASIN ${asin} 存在不同记录，请先核对月份、规格和数据来源。`)
    }
    result.set(asin, offer)
  }
  return [...result.values()]
}

export function parseTrends(text, source = 'MJJL', market = 'US') {
  const result = {}
  for (const [i, row] of readRows(text, source, true, market)) {
    const keyword = normalize(strOrNull(row.keyword))
    const month = parseMonth(row.month)
    const volume = parseNumber(row.searches, 'searches')
    if (!keyword || !month || volume === null) {
      throw new Error(`第 ${i} 条需提供核心词、有效月份和非负整数搜索量。`)
    }
    const series = (result[keyword] ||= {})
    if (month in series && series[month] !== volume) {
      throw new Error(`关键词「${keyword}」在 ${month} 的搜索量冲突，请核实后导入。`)
    }
    series[month] = volume
  }
  const sorted = {}
  for (const [w, s] of Object.entries(result)) {
    const ordered = {}
    for (const k of Object.keys(s).sort()) ordered[k] = s[k]
    sorted[w] = ordered
  }
  return sorted
}
