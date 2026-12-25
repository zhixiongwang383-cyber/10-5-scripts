/**
 * 日本站选品、合规、利润计算、中行汇率与 D1 工作库逻辑
 * （完整移植自 jp_compliance.py / jp_profit.py / jp_selection.py / jp_exchange.py / jp_workspace.py）。
 */

import { parseAsin, parseOffers, parseTrends } from './offers.js'
import { normalize } from './radar.js'
import { JP_PROFILE, jpSince, monthAgo, screen } from './selection.js'
import { combineSf, parseSfBatch, sfRowTuple } from './sorftime.js'

// ==================== jp_compliance ====================
export const JP_CHECKS = [
  {
    id: 'pse',
    label: '电气用品 · PSE',
    hint: '按额定参数分别核对主机、电源适配器和电池是否在指定目录内。适用时核验技术标准、检验记录及 PSE 标识。',
    url: 'https://www.meti.go.jp/policy/consumer/seian/denan/file/PSE_gaiyo.pdf',
  },
  {
    id: 'radio',
    label: '无线设备 · 技適',
    hint: '确认是否发射无线电波。按日本使用频段和实际模块型号核对技適标志、认证编号及适用范围。',
    url: 'https://www8.cao.go.jp/kisei-kaikaku/kisei/meeting/wg/2501_04startup/260319/startup12_01.pdf#page=10',
  },
  {
    id: 'child',
    label: '儿童用品 · 子供 PSC',
    hint: '按设计用途、适龄及制造或进口日期核对。重点查看未满 3 岁用玩具、婴儿床等对应的安全标准、警示和标识要求。',
    url: 'https://www.meti.go.jp/product_safety/kodomo/kodomopsc.html',
  },
  {
    id: 'psc',
    label: '特定消费品 · PSC',
    hint: '核对是否属于指定产品。磁性玩具、吸水膨胀玩具等需按结构、尺寸和性能判断适用范围。',
    url: 'https://www.meti.go.jp/policy/consumer/seian/shouan/contents/psc-kodomopdc-leaflet.pdf',
  },
  {
    id: 'psImport',
    label: '海外直销 · PS',
    hint: '如属 PS 标志对象且境外卖家不经日本进口商直接销售给日本消费者，核对特定进口事业者申报和日本国内管理人。',
    url: 'https://www.meti.go.jp/product_safety/tokuteiyunyu/tokuteiyunyu.html',
  },
  {
    id: 'food',
    label: '食品卫生 · 进口申报',
    hint: '商业进口食品、食品接触器具及包装、指定婴幼儿玩具，先向日本检疫所核对进口申报及检验资料。',
    url: 'https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000144562.html',
  },
  {
    id: 'resin',
    label: '食品接触材料',
    hint: '核实接触食品的各层材质。涉及合成树脂时核对日本正面清单适用范围、使用条件和供应商材料证明。',
    url: 'https://www.caa.go.jp/policies/policy/standards_evaluation/appliance/positive_list_new/',
  },
  {
    id: 'pharma',
    label: '药机法 · 准入',
    hint: '核对配方、预期用途及在日本的产品分类。确认商业进口和上市所需的经营许可、品目批准或备案。',
    url: 'https://www.pmda.go.jp/files/000268365.pdf#page=2',
  },
  {
    id: 'medicalAds',
    label: '药机法 · 宣称',
    hint: '逐项复核商品页、图片及广告中的功效描述，排查夸大宣传和未经批准的医药品、医疗器械广告。',
    url: 'https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/kenkou_iryou/iyakuhin/koukokukisei/index.html',
  },
  {
    id: 'label',
    label: '家庭用品 · 日文标签',
    hint: '查消费者厅指定品目表。按品类核实日文标注的材质、使用或洗护说明、标示责任方及联系方式。',
    url: 'https://www.caa.go.jp/policies/policy/representation/household_goods/list/',
  },
  {
    id: 'claims',
    label: '景品表示法 · 宣传依据',
    hint: '核对排名、比较和功效表述，留存与具体型号、使用条件及宣传内容一致的测试或调查依据。',
    url: 'https://www.caa.go.jp/policies/policy/representation/fair_labeling/faq/representation/',
  },
]

const _ACCESSORY =
  /食器棚|タオルバー|吸管刷|奶瓶刷|哺乳(?:瓶|びん)ブラシ|(?:モバイルバッテリー|充電器|充电器|充电宝|(?:bluetooth|ワイヤレス)イヤホン|蓝牙耳机|wi[-‐]?fiルーター|化粧品|化妆品|コスメ|おもちゃ|玩具|水筒|弁当箱|食器|餐具|タオル|毛巾|ベビーカー|婴儿车|ドライヤー|コンタクトレンズ|隐形眼镜|サングラス|太阳镜|電源タップ|插线板|血圧計|血压计)(?:専用|用|の)?(?:収納|收纳|ケース|カバー|スタンド|ホルダー|ラック|ポーチ|掛け|ハンガー|保护套|支架|挂架|置物架)/g
const _TOY = 'おもちゃ|オモチャ|玩具|知育トイ|積み木|ガラガラ|歯固め|牙胶|摇铃|ぬいぐるみ|毛绒公仔'
const _CONTACT =
  '食器(?!用洗剤)|弁当箱|ランチボックス|水筒|タンブラー|マグカップ|保存容器|調理器具|まな板|製氷皿|哺乳(?:瓶|びん)|餐具|便当盒|饭盒|保鲜盒|保温杯|水杯|食品接触|食品用容器|砧板|奶瓶|フライパン|ストロー|吸管|圧力鍋|压力锅'
const _DRUG =
  '化粧品|化粧水|美容液|スキンケア|日焼け止め|シャンプー|薬用|医薬|医療機器|化妆品|护肤|精华液|防晒霜|洗发水|药用|医疗器械|医药品|血圧計|血压计|体温計|体温计|コンタクトレンズ|隐形眼镜'

const _PATTERNS = {
  pse: /モバイルバッテリー|リチウムイオン電池|充電器|acアダプタ|電源タップ|延長コード|電気ケトル|ドライヤー|電気毛布|led電球|充电宝|移动电源|锂电池|充电器|电源适配器|插线板|电热水壶|吹风机|电热毯|pseマーク/,
  radio:
    /bluetooth|ブルートゥース|wi[-‐−]?fi|ワイヤレス(?:イヤホン|マウス|マイク|キーボード|スピーカー)|無線(?:機|lan|マウス)|トランシーバー|技適|蓝牙|无线(?:耳机|鼠标|麦克风|键盘|音箱|路由)|对讲机/,
  child: new RegExp(_TOY + '|ベビーベッド|ベビーカー|ベッドガード|乳幼児用ベッド|婴儿床|婴儿推车|婴儿车|幼儿床护栏'),
  psc: /マグネットボール|磁石製娯楽用品|吸水性合成樹脂製玩具|磁力球|吸水珠|水精灵|圧力鍋|压力锅|乗車用ヘルメット|摩托车头盔|登山用ロープ|レーザーポインター|激光笔/,
  food: new RegExp(_CONTACT + '|' + _TOY + '|サプリメント|健康食品|食品添加物|婴儿食品|膳食补充剂'),
  resin: new RegExp(_CONTACT),
  pharma: new RegExp(_DRUG),
  medicalAds: new RegExp(_DRUG + '|治療|治疗|治愈|治癒|痛み止め|止痛|消炎|発毛|育毛|生发|血行促進'),
  label:
    /タオル|毛巾|靴下|袜子|シャツ|衬衫|エプロン|围裙|カーテン|窗帘|下着|内衣|毛布|毛毯|手袋|手套|サングラス|太阳镜|合成洗剤|洗衣液|漂白剤|漂白剂|水筒|弁当箱|便当盒|食器|餐具|まな板|砧板/,
  claims:
    /抗菌|殺菌|杀菌|除菌|滅菌|灭菌|完全防水|no\.?1(?!\d)|売上第?1位|销量第一|满意度第一|監修|専門家推薦|掲載|スキミング防止|rfidブロック|磁気遮断|無痛|痛くない|消臭|防臭|防カビ|uvカット/,
}

export function jpFlags(...texts) {
  const terms = texts
    .filter((t) => typeof t === 'string' && t)
    .map((t) => t.normalize('NFKC').toLowerCase().replace(/\s+/g, '').replace(_ACCESSORY, ' '))
  const hits = new Set()
  for (const [k, pat] of Object.entries(_PATTERNS)) {
    if (terms.some((term) => pat.test(term))) hits.add(k)
  }
  if (hits.has('pse') || hits.has('child') || hits.has('psc')) hits.add('psImport')
  return JP_CHECKS.filter((c) => hits.has(c.id)).map((c) => ({ ...c }))
}

// ==================== jp_profit ====================
const PROFIT_LABELS = {
  price: '成交价',
  fba: 'FBA 配送费',
  cost: '采购成本',
  freight: '头程',
  fx: '汇率',
  tax: '税费预留',
  other: '其他费用',
  commissionFee: '佣金金额',
  commission: '有效佣金率',
  cpc: 'CPC',
  cvr: '广告转化率',
}

function validProfitField(key, value) {
  const upper = key === 'commission' || key === 'cvr' ? 100 : 1e12
  const lower = key === 'price' || key === 'fx' ? 1e-8 : 0
  if (typeof value !== 'number' || !Number.isFinite(value) || value < lower || value > upper) return false
  return key !== 'cvr' || value === 0 || value >= 1e-8
}

export function checkedJpScenario(fields) {
  if (!fields || typeof fields !== 'object' || Array.isArray(fields)) throw new Error('日本站测算参数无效')
  for (const [k, v] of Object.entries(fields)) {
    if (!(k in PROFIT_LABELS)) throw new Error('日本站测算参数无效')
    if (v !== null && v !== undefined && !validProfitField(k, v)) {
      throw new Error(`请检查${PROFIT_LABELS[k]}。售价和汇率须为正，费用非负，百分比在 0 到 100 之间。`)
    }
  }
  return { ...fields }
}

export function calcJpProfit(product, fields) {
  const values = checkedJpScenario(fields || {})
  for (const k of ['price', 'fba']) {
    if (!(k in values) && validProfitField(k, product[k])) values[k] = product[k]
  }
  const amounts = {}
  for (const [k, v] of Object.entries(values)) {
    if (v !== null && v !== undefined) amounts[k] = v
  }
  const price = amounts.price ?? null
  const cvr = amounts.cvr ?? null
  const cpc = amounts.cpc ?? null
  const missing = ['price', 'fba', 'cost', 'freight', 'fx', 'tax', 'other']
    .filter((k) => !(k in amounts))
    .map((k) => PROFIT_LABELS[k])
  let fee = amounts.commissionFee ?? null
  if (fee === null) {
    if (!('commission' in amounts)) missing.push('佣金金额或有效佣金率')
    else if (price !== null) fee = (price * amounts.commission) / 100
  }
  let before = null,
    breakCpc = null,
    breakCvr = null,
    adCost = null,
    profit = null,
    margin = null,
    yuan = null
  if (!missing.length) {
    const landed = (amounts.cost + amounts.freight) * amounts.fx
    before = price - landed - fee - amounts.fba - amounts.tax - amounts.other
    if (cvr && before >= 0) breakCpc = (before * cvr) / 100
    if (cpc !== null && before > 0) breakCvr = (cpc * 100) / before
  }
  if (cpc === null) missing.push('CPC')
  if (!cvr) {
    missing.push('大于零的广告转化率')
  } else if (cpc !== null) {
    adCost = (cpc * 100) / cvr
    if (before !== null) {
      profit = before - adCost
      margin = (profit * 100) / price
      yuan = profit / amounts.fx
    }
  }
  return {
    beforeAds: before,
    commissionFee: fee,
    breakCpc,
    breakCvr,
    adCost,
    profit,
    margin,
    profitCny: yuan,
    missing,
  }
}

// ==================== jp_selection ====================
const JP_DEFAULTS = { ...JP_PROFILE }
const JP_RADAR = {
  minSearch: 300,
  minTail: 120,
  minShare: 8,
  minNewSales: 3,
  maxTop3: 60,
  minOrganic: 20,
  minLow100: 25,
  maxTopClicks: 40,
}
const TRIAL_MARGIN = 15
const JP_EXCLUSIONS = [
  ['节庆或年份限定', /クリスマス|ハロウィン|正月飾り|雛祭り|こどもの日|バレンタイン|20\d\d年?.{0,5}(?:手帳|カレンダー)/],
  ['定制款', /名入れ|オーダーメイド|名前入り/],
  ['手机与智能手表周边', /スマホ|スマートフォン|iphone|スマートウォッチ|apple ?watch/],
  ['服装尺码风险', /(?:tシャツ|ワンピース|パジャマ|ジーンズ|下着)(?!用|収納|ケース|ハンガー)/],
]
const JP_STAGES = ['可小批试投', '待复核', '待测算', '待补数据', '继续观察', '利润不足', '未达门槛', '同父规格', '已排除']

export function checkedJpRules(values) {
  if (!values || typeof values !== 'object' || Array.isArray(values)) {
    throw new Error('日本站仅设置父体上架月数及上月销量下限。')
  }
  const keys = Object.keys(values)
  if (keys.length !== 2 || !('months' in values) || !('minSales' in values)) {
    throw new Error('日本站仅设置父体上架月数及上月销量下限。')
  }
  for (const [k, n] of Object.entries(values)) {
    const [low, high] = k === 'months' ? [1, 1200] : [0, 1e9]
    if (typeof n !== 'number' || !Number.isFinite(n) || n < low || n > high || !Number.isInteger(n)) {
      throw new Error('上架月数须为正整数，销量下限须为非负整数。')
    }
  }
  return { months: Math.trunc(values.months), minSales: Math.trunc(values.minSales) }
}

function jpExclusion(row) {
  if (row.excludeNote) return row.excludeNote
  for (const text of [normalize(row.keyword), normalize(row.name)]) {
    for (const [reason, pat] of JP_EXCLUSIONS) {
      const hit = text.match(pat)
      if (hit) return `${reason}（${hit[0]}）`
    }
  }
  return null
}

function median3(arr) {
  const s = [...arr].sort((a, b) => a - b)
  return s[1]
}

function momentum(series, months) {
  const points = months.map((m) => (series && m in series ? series[m] : null))
  const first3 = points.slice(0, 3)
  const med = first3.every((v) => v !== null && v !== undefined) ? median3(first3) : null
  let growth = null
  if (points.every((v) => v !== null && v !== undefined)) {
    const prev3 = points.slice(3).reduce((a, b) => a + b, 0)
    if (prev3) growth = (first3.reduce((a, b) => a + b, 0) / prev3 - 1) * 100
  }
  return [med, growth]
}

function evalDirection(row, series, dayIso, months, rules) {
  const word = normalize(row.keyword)
  const [med, growth] = momentum(series, months)
  const date = row.date || ''
  const fresh = Boolean(date <= dayIso && (row.month ? row.month === months[0] : date.slice(0, 7) === dayIso.slice(0, 7)))
  const checks = jpFlags(row.keyword, row.name)
  const volume = row.searches
  const tail = volume !== null && volume !== undefined && volume < rules.minSearch
  const failed = []
  const missing = []
  if (volume === null || volume === undefined) {
    missing.push('近 30 天搜索量')
  } else if (volume < rules.minTail) {
    failed.push(`搜索量低于 ${rules.minTail}`)
  } else if (tail) {
    if (med === null) missing.push('长尾词近 3 个完整月搜索量')
    else if (med < rules.minTail) failed.push(`近 3 月搜索中位数低于 ${rules.minTail}`)
  }
  const old = [
    ['newShare', 'minShare', '新品数占比'],
    ['newSalesShare', 'minNewSales', '新品销量占比'],
    ['top3SalesShare', 'maxTop3', '前三销量占比'],
  ]
  const first = [
    ['organicCount', 'minOrganic', '首页自然位数'],
    ['low100Share', 'minLow100', '自然位低评分数占比（100 档）'],
    ['top3ClickShare', 'maxTopClicks', '前三点击占比'],
  ]
  let channel, metrics
  if (old.some(([k]) => row[k] !== null && row[k] !== undefined)) {
    channel = 'results'
    metrics = [...old, ...first].every(([k]) => row[k] !== null && row[k] !== undefined) ? [...old, ...first] : old
  } else if (first.some(([k]) => row[k] !== null && row[k] !== undefined)) {
    channel = 'firstPage'
    metrics = first
  } else {
    channel = 'unavailable'
    metrics = first
  }
  for (const [key, param, name] of metrics) {
    if (row[key] === null || row[key] === undefined) {
      missing.push(name)
      continue
    }
    const n = Number(row[key + 'Exact'] ?? row[key])
    const limit = rules[param]
    const upper = key === 'top3SalesShare' || key === 'top3ClickShare'
    if (upper ? n > limit : n < limit) {
      const unit = key === 'organicCount' ? '' : '%'
      failed.push(name + (upper ? '超过' : '低于') + `${limit}${unit}`)
    }
  }
  if (channel === 'firstPage' && growth !== null && growth < -20) {
    failed.push('近三个月同词搜索总量较前三月下降超过 20%，先观察季节性')
  }
  const blocked = jpExclusion(row)
  let state, reason
  if (blocked) {
    ;[state, reason] = ['已排除', blocked]
  } else if (!fresh) {
    ;[state, reason] = ['历史快照', '请补本月查询或上月统计快照']
  } else if (failed.length) {
    ;[state, reason] = ['继续观察', failed.join('、')]
  } else if (missing.length) {
    ;[state, reason] = ['待补数据', '缺少' + missing.join('、')]
  } else if (row.riskNote || checks.length) {
    ;[state, reason] = ['待复核', row.riskNote || '核对' + checks.map((c) => c.label).join('、')]
  } else if (channel === 'firstPage') {
    state = tail ? '长尾机会' : '常规机会'
    reason = '搜索需求、首页自然位样本、低评分数商品占比和前三点击占比达标，需另查父体动销'
  } else if (tail) {
    ;[state, reason] = ['长尾机会', '近 3 月搜索中位数达标，新品有成交，头部集中度在范围内']
  } else {
    ;[state, reason] = ['常规机会', '需求、新品数量和销量份额、头部集中度均达标']
  }
  return {
    ...row,
    word,
    channel,
    current: fresh,
    median: med,
    growth,
    tail,
    checks,
    eligible: Boolean(fresh && !blocked && !failed.length && !missing.length),
    state,
    reason,
  }
}

function reviewContext(p, mark) {
  return [
    p.word,
    p.parent,
    p.name,
    p.dimensions,
    p.riskNote ?? null,
    p.checks.map((c) => c.id),
    mark ? (mark.riskNote ?? null) : null,
  ]
}

function decideJpProduct(p, market) {
  const { selection: base, review, calc } = p
  if (review.status === 'blocked') return ['已排除', review.evidence]
  if (base.state !== '优先复核' && base.state !== '符合条件') return [base.state, base.reason]
  if (calc.margin !== null && (calc.margin < TRIAL_MARGIN || calc.profit <= 0)) {
    return ['利润不足', '广告后贡献需为正且达到目标贡献率']
  }
  const alert = p.riskNote || p.excludeNote || (market && market.riskNote)
  if ((p.checks.length || alert) && review.status !== 'checked') {
    return ['待复核', alert || '核对' + p.checks.map((c) => c.label).join('、')]
  }
  if (calc.margin === null) return ['待测算', '补齐单件成本、汇率、实际费用和广告假设']
  if (review.status !== 'checked') return ['待复核', '记录日文规格、差异点及合规核查依据']
  return ['可小批试投', '新品达标，贡献率和人工复核已通过']
}

export function evaluateJp(rows, offers, trends, reviews, scenarios, rules, dayIso) {
  const months = [1, 2, 3, 4, 5, 6].map((ago) => monthAgo(dayIso, ago))
  const scored = rows.map((r) => evalDirection(r, trends[normalize(r.keyword)] || {}, dayIso, months, JP_RADAR))
  scored.sort((a, b) => {
    if (a.current !== b.current) return a.current ? -1 : 1
    const ka = a.date || a.month || ''
    const kb = b.date || b.month || ''
    return ka === kb ? 0 : kb < ka ? -1 : 1
  })
  const latest = new Map()
  for (const row of scored) {
    row.latest = !latest.has(row.word)
    if (!latest.has(row.word)) latest.set(row.word, row)
  }
  const offerCopies = offers.map((p) => {
    const copy = { ...p, originalRisk: p.riskNote ?? null, originalExclusion: p.excludeNote ?? null }
    const word = normalize(copy.keyword)
    const mark = latest.get(word)
    const excl = jpExclusion(copy) || (mark && jpExclusion(mark))
    if (excl) copy.excludeNote = excl
    copy.word = word
    if (!word) copy.riskNote = copy.riskNote || '需补核心词'
    return copy
  })
  const products = screen(offerCopies, trends, dayIso, rules, { market: 'JP' })
  for (const p of products) {
    const asin = p.asin
    let mark = latest.get(p.word) || null
    if (mark && !mark.current) mark = null
    p.review = reviews[asin] ? { ...reviews[asin] } : {}
    p.fields = scenarios[asin] ? { ...scenarios[asin] } : {}
    p.checks = jpFlags(p.keyword, p.name, mark && mark.name)
    p.calc = calcJpProfit(p, p.fields)
    if (
      p.review.status === 'checked' &&
      'context' in p.review &&
      JSON.stringify(p.review.context) !== JSON.stringify(reviewContext(p, mark))
    ) {
      p.review = { ...p.review, status: 'pending', outdated: true }
    }
    ;[p.state, p.reason] = decideJpProduct(p, mark)
  }
  products.sort((a, b) => {
    const sa = JP_STAGES.indexOf(a.state),
      sb = JP_STAGES.indexOf(b.state)
    if (sa !== sb) return sa - sb
    const ra = a.selection.recent !== true ? 1 : 0,
      rb = b.selection.recent !== true ? 1 : 0
    if (ra !== rb) return ra - rb
    const ma = a.calc.margin !== null ? a.calc.margin : -1e10
    const mb = b.calc.margin !== null ? b.calc.margin : -1e10
    if (ma !== mb) return mb - ma
    const ua = a.sales || 0,
      ub = b.sales || 0
    if (ua !== ub) return ub - ua
    return a.asin < b.asin ? -1 : a.asin > b.asin ? 1 : 0
  })
  const seen = new Map()
  for (const p of products) {
    if (p.selection.state === '符合条件' && p.state !== '已排除') {
      if (!seen.has(p.parent)) seen.set(p.parent, p.asin)
      const other = seen.get(p.parent)
      if (other !== p.asin) {
        p.reason = `同父体优先保留 ${other}。本规格原判断为${p.state}，${p.reason}`
        p.state = '同父规格'
      }
    }
  }
  for (const p of products) {
    p.qualified = p.selection.state === '符合条件' && p.state !== '同父规格' && p.state !== '已排除'
  }
  return {
    rows: scored,
    products,
    months,
    asOf: dayIso,
    rules,
    since: jpSince(dayIso, rules.months),
    trialMargin: TRIAL_MARGIN,
    defaults: JP_DEFAULTS,
    trends,
    checks: JP_CHECKS,
    stages: JP_STAGES,
  }
}

// ==================== jp_exchange ====================
const BOC_URL = 'https://www.bankofchina.com/sourcedb/whpj/'
const INITIAL_FX = { date: '2026-12-21', cnyPer100: 4.1475 }

function parseBocQuote(html, todayIso) {
  const rows = []
  const trRe = /<tr\b[^>]*>([\s\S]*?)<\/tr>/gi
  let tr
  while ((tr = trRe.exec(html))) {
    const cells = []
    const tdRe = /<(?:td|th)\b[^>]*>([\s\S]*?)<\/(?:td|th)>/gi
    let td
    while ((td = tdRe.exec(tr[1]))) {
      cells.push(td[1].replace(/<[^>]+>/g, '').trim())
    }
    if (cells.length) rows.push(cells)
  }
  const names = ['货币名称', '中行折算价', '发布日期']
  let cols = null
  for (const row of rows) {
    if (names.every((k) => row.includes(k))) {
      cols = names.map((k) => row.indexOf(k))
    } else if (cols && row.length > Math.max(...cols) && row[cols[0]] === '日元') {
      const value = row[cols[1]]
      const posted = row[cols[2]]
      const m = posted.match(/^(\d{4}[-/]\d{2}[-/]\d{2})(?:\s+\d{2}:\d{2}:\d{2})?$/)
      if (m && /^[0-9]+(?:\.[0-9]+)?$/.test(value)) {
        const stamp = m[1].replace(/\//g, '-')
        const price = Number(value)
        if (price > 0 && Number.isFinite(price) && stamp <= todayIso) {
          return { date: stamp, cnyPer100: price }
        }
      }
    }
  }
  throw new Error('未找到有效的日元中行折算价。')
}

async function fetchBocQuote(todayIso) {
  try {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 5000)
    try {
      const res = await fetch(BOC_URL, { signal: controller.signal })
      if (!res.ok) throw new Error('HTTP ' + res.status)
      const html = await res.text()
      if (html.length <= 1024 * 1024) return parseBocQuote(html, todayIso)
    } finally {
      clearTimeout(timer)
    }
  } catch {
    // 降级错误提示
  }
  throw new Error('中行牌价暂时不可用，已保留原汇率。可稍后更新或手动设置。')
}

// ==================== jp_workspace (D1) ====================
function nowDayInOffset(hours) {
  const shifted = new Date(Date.now() + hours * 3600 * 1000)
  return shifted.toISOString().slice(0, 10)
}

function textField(body, key, size = 500) {
  const v = key in body ? body[key] : ''
  if (typeof v !== 'string' || v.length > size) throw new Error(`请填写不超过 ${size} 个字符的文本。`)
  return v.trim()
}

function parseJpBatch(body, dayIso) {
  const raw = body.text
  const kind = body.kind
  if (typeof raw !== 'string' || !raw.trim()) throw new Error('请提供日本站数据。')
  let parts = {}
  if (kind === 'sfPack') {
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      throw new Error('组合批次只接受 rows、offers 和 trends。')
    }
    for (const k of Object.keys(parsed)) {
      if (!['rows', 'offers', 'trends'].includes(k)) throw new Error('组合批次只接受 rows、offers 和 trends。')
      if (!Array.isArray(parsed[k]) || parsed[k].length > 0) parts[k] = JSON.stringify(parsed[k])
    }
  } else {
    const map = { sorftime: 'rows', sfOffers: 'offers', sfTrends: 'trends' }
    if (map[kind]) parts[map[kind]] = raw
  }
  if (!Object.keys(parts).length) throw new Error('请选择有效的导入类型并提供记录。')
  const rows = parts.rows ? parseSfBatch(parts.rows, 'JP') : []
  const products = parts.offers ? parseOffers(parts.offers, 'Sorftime', 'JP') : []
  const series = parts.trends ? parseTrends(parts.trends, 'Sorftime', 'JP') : {}
  for (const r of rows) {
    if (!r.month && !r.date) throw new Error('请标明关键词的查询日期或统计月份。')
    if (r.date && r.month && r.month >= r.date.slice(0, 7)) {
      throw new Error('统计月份须在关键词查询当月之前。')
    }
  }
  for (const p of products) {
    if (p.date && [p.salesMonth, ...Object.keys(p.parentSalesHistory || {})].some((m) => m && m >= p.date.slice(0, 7))) {
      throw new Error('父体销量须在核验日期前已结束的完整月份内。')
    }
  }
  for (const r of [...rows, ...products]) {
    if ((r.date || '') > dayIso) throw new Error('查询或核验日期不能晚于东京当天。')
    if ((r.keyword || '').length > 200) throw new Error('核心词最多 200 个字符。')
  }
  const current = dayIso.slice(0, 7)
  const periods = [...rows.map((r) => r.month), ...products.map((p) => p.salesMonth)]
  for (const s of Object.values(series)) periods.push(...Object.keys(s))
  for (const p of products) periods.push(...Object.keys(p.parentSalesHistory || {}))
  if (periods.some((m) => m && m >= current)) {
    throw new Error('统计月份、趋势和父体销量只能填东京时间已结束的完整月份。')
  }
  return [rows, products, series]
}

async function loadJpStore(db) {
  const [dirRes, snapRes, offRes, trendRes, revRes, scenRes, favRes, setRes] = await db.batch([
    db.prepare('SELECT word,keyword,name,category,focus FROM directions ORDER BY rowid'),
    db.prepare('SELECT word,period,payload FROM snapshots ORDER BY rowid DESC'),
    db.prepare('SELECT asin,payload FROM offers'),
    db.prepare('SELECT word,month,searches FROM trends ORDER BY month'),
    db.prepare('SELECT asin,payload FROM reviews'),
    db.prepare('SELECT asin,payload FROM scenarios'),
    db.prepare('SELECT key FROM favorites ORDER BY rowid DESC'),
    db.prepare('SELECT key,payload FROM settings'),
  ])
  const settings = {}
  for (const r of setRes.results || []) settings[r.key] = JSON.parse(r.payload)
  const rawRules = settings.rules && !('maxPrice' in settings.rules) ? settings.rules : {}
  const rules = checkedJpRules({ ...JP_DEFAULTS, ...rawRules })
  const exchange = settings.exchange || { quote: { ...INITIAL_FX }, manual: null }

  const trends = {}
  for (const r of trendRes.results || []) {
    ;(trends[r.word] ||= {})[r.month] = r.searches
  }
  const snapshots = (snapRes.results || []).map((r) => ({
    word: r.word,
    period: r.period,
    data: JSON.parse(r.payload),
  }))
  const offers = (offRes.results || []).map((r) => JSON.parse(r.payload))
  const reviews = {}
  for (const r of revRes.results || []) reviews[r.asin] = JSON.parse(r.payload)
  const scenarios = {}
  for (const r of scenRes.results || []) scenarios[r.asin] = JSON.parse(r.payload)
  const directions = dirRes.results || []
  const favorites = (favRes.results || []).map((r) => r.key)
  return { directions, snapshots, offers, trends, reviews, scenarios, favorites, rules, exchange }
}

function buildSnapshotFromStore(store, dayIso) {
  const data = evaluateJp(
    store.snapshots.map((s) => s.data),
    store.offers,
    store.trends,
    store.reviews,
    store.scenarios,
    store.rules,
    dayIso,
  )
  return {
    ...data,
    market: 'JP',
    directions: store.directions,
    exchange: store.exchange,
    favorites: store.favorites,
  }
}

async function applyJpBatch(db, parts, dayIso, preview) {
  const [rows, products, series] = parts
  const store = await loadJpStore(db)
  const snapMap = new Map(store.snapshots.map((s) => [`${s.word}\0${s.period}`, s.data]))
  const offerMap = new Map(store.offers.map((p) => [p.asin, p]))
  const seen = new Set()
  const changed = new Set()
  let updates = 0
  const stmts = []

  for (const origRow of rows) {
    let row = { ...origRow }
    const [word, period] = sfRowTuple(row)
    seen.add(`${word}\0${period}`)
    if (!row.directionKeyword) {
      let bestPeriod = ''
      let bestDir = null
      for (const s of store.snapshots) {
        if (s.word === word && s.period >= bestPeriod) {
          bestPeriod = s.period
          bestDir = s.data.directionKeyword || null
        }
      }
      if (bestDir) row.directionKeyword = bestDir
    }
    const key = `${word}\0${period}`
    const prev = snapMap.get(key)
    if (prev) {
      updates++
      if ((prev.date || '') > (row.date || '')) {
        throw new Error('已存在更新的同月关键词快照，不能用旧数据覆盖。')
      }
      row = combineSf([prev], [row])[0]
    }
    snapMap.set(key, row)
    if (!preview) {
      stmts.push(
        db.prepare('INSERT OR REPLACE INTO snapshots(word,period,payload) VALUES(?,?,?)').bind(word, period, JSON.stringify(row)),
      )
    }
  }

  for (const origP of products) {
    const p = { ...origP, parentSalesHistory: { ...(origP.parentSalesHistory || {}) } }
    const asin = p.asin
    changed.add(asin)
    const prior = offerMap.get(asin)
    if (prior) {
      updates++
      if ((prior.date || '') > (p.date || '')) {
        throw new Error(`${asin} 已有更新核验，不能用更早或未标日期的记录覆盖。`)
      }
      if (prior.parent && prior.parent === p.parent) {
        p.parentSalesHistory = { ...(prior.parentSalesHistory || {}), ...p.parentSalesHistory }
      }
      if (prior.image && !p.image) p.image = prior.image
      if (prior.name === p.name) {
        for (const k of ['styleName', 'brand', 'pickReason', 'productCategory']) {
          if (prior[k] && !p[k]) p[k] = prior[k]
        }
      }
      if (prior.batch) {
        const incoming = p.batch
        p.batch = prior.batch
        if (incoming && incoming !== prior.batch) p.lastBatch = incoming
        else if (prior.lastBatch) p.lastBatch = prior.lastBatch
      }
      if (prior.excludeNote) p.excludeNote = prior.excludeNote
    }
    offerMap.set(asin, p)
    if (!preview) {
      stmts.push(
        db
          .prepare('INSERT INTO offers(asin,payload) VALUES(?,?) ON CONFLICT(asin) DO UPDATE SET payload=excluded.payload')
          .bind(asin, JSON.stringify(p)),
      )
    }
  }

  for (const [word, values] of Object.entries(series)) {
    const target = (store.trends[word] ||= {})
    for (const [month, n] of Object.entries(values)) {
      if (month in target) updates++
      target[month] = n
      if (!preview) {
        stmts.push(db.prepare('INSERT OR REPLACE INTO trends(word,month,searches) VALUES(?,?,?)').bind(word, month, n))
      }
    }
  }

  if (!preview && stmts.length) {
    // D1 batch 分块执行，避免单批过大
    for (let i = 0; i < stmts.length; i += 80) {
      await db.batch(stmts.slice(i, i + 80))
    }
  }

  const nextStore = {
    ...store,
    snapshots: [...snapMap.entries()].map(([k, data]) => {
      const [word, period] = k.split('\0')
      return { word, period, data }
    }),
    offers: [...offerMap.values()],
  }
  const data = buildSnapshotFromStore(nextStore, dayIso)
  if (!preview) return data

  const items = []
  for (const r of data.rows) {
    const [w, p] = sfRowTuple(r)
    if (seen.has(`${w}\0${p}`)) {
      items.push({
        keyword: r.keyword,
        month: r.month || r.date,
        state: r.state,
        reason: r.reason,
        searches: r.searches,
        name: r.name,
        newShare: r.newShare,
        newSalesShare: r.newSalesShare,
        top3SalesShare: r.top3SalesShare,
        channel: r.channel,
        organicCount: r.organicCount,
        low100Share: r.low100Share,
        adCount: r.adCount,
        top3ClickShare: r.top3ClickShare,
        cpc: r.cpc,
        directionKeyword: r.directionKeyword,
      })
    }
  }
  for (const p of data.products) {
    if (changed.has(p.asin)) {
      items.push({
        keyword: p.asin,
        month: p.salesMonth,
        state: p.state,
        reason: p.reason,
        sales: p.sales,
        price: p.price,
        name: p.name,
      })
    }
  }
  for (const [word, values] of Object.entries(series)) {
    const ms = Object.keys(values).sort()
    items.push({
      keyword: word,
      month: `${ms.length} 个月`,
      state: '搜索趋势',
      reason: `${ms[0]} 至 ${ms[ms.length - 1]}，缺月不补零`,
    })
  }
  return { preview: items, updates }
}

export async function handleJpRequest(action, body, env, dayOverride = null) {
  const dayIso = dayOverride || nowDayInOffset(9)
  if (action === 'sorftime-live') {
    throw new Error('云端工作台未启用 Sorftime 实时查询。请在本地工作台查询后，使用「导入数据」功能将结果同步到云端。')
  }
  if (action !== 'workspace' && (!body || typeof body !== 'object' || Array.isArray(body))) {
    throw new Error('请提交日本站操作参数。')
  }
  if (body && typeof body === 'object' && (body.market ?? 'JP') !== 'JP') {
    throw new Error('日本站操作不能指定其他站点。')
  }
  const db = env.DB
  if (action === 'workspace') {
    const store = await loadJpStore(db)
    return buildSnapshotFromStore(store, dayIso)
  }
  if (action === 'preview' || action === 'import') {
    const parts = parseJpBatch(body, dayIso)
    return applyJpBatch(db, parts, dayIso, action === 'preview')
  }
  if (action === 'exchange-refresh') {
    const quote = await fetchBocQuote(nowDayInOffset(8))
    const row = await db.prepare("SELECT payload FROM settings WHERE key='exchange'").first()
    const state = row ? JSON.parse(row.payload) : { quote: { ...INITIAL_FX }, manual: null }
    if (quote.date < state.quote.date) {
      throw new Error('返回的牌价早于现有记录，已保留较新的汇率。')
    }
    state.quote = quote
    await db
      .prepare("INSERT OR REPLACE INTO settings(key,payload) VALUES('exchange',?)")
      .bind(JSON.stringify(state))
      .run()
    return state
  }
  if (action === 'exchange') {
    if (!('jpyPerCny' in body)) throw new Error('需要指定展示汇率或恢复使用中行折算价。')
    const manual = body.jpyPerCny
    if (manual !== null && (typeof manual !== 'number' || !Number.isFinite(manual) || manual < 1e-8 || manual > 1e12)) {
      throw new Error('请输入 1 元人民币对应的日元数，汇率必须为正。')
    }
    const row = await db.prepare("SELECT payload FROM settings WHERE key='exchange'").first()
    const state = row ? JSON.parse(row.payload) : { quote: { ...INITIAL_FX }, manual: null }
    state.manual = manual
    await db
      .prepare("INSERT OR REPLACE INTO settings(key,payload) VALUES('exchange',?)")
      .bind(JSON.stringify(state))
      .run()
    return state
  }
  if (action === 'rules') {
    const values = checkedJpRules(body.rules)
    await db.prepare("INSERT OR REPLACE INTO settings(key,payload) VALUES('rules',?)").bind(JSON.stringify(values)).run()
    return buildSnapshotFromStore(await loadJpStore(db), dayIso)
  }
  if (action === 'direction') {
    const keyword = textField(body, 'keyword', 200)
    if (!keyword || /[\r\n\t\x00-\x1f]/.test(keyword)) throw new Error('请填写单行日文关键词。')
    const res = await db
      .prepare('INSERT OR IGNORE INTO directions(word,keyword,name,category,focus) VALUES(?,?,?,?,?)')
      .bind(normalize(keyword), keyword, textField(body, 'name'), textField(body, 'category'), textField(body, 'focus'))
      .run()
    if (!res.meta?.changes) throw new Error('日本站方向库已有相同关键词。')
    return buildSnapshotFromStore(await loadJpStore(db), dayIso)
  }
  if (action === 'favorite') {
    const key = textField(body, 'key')
    if ((!key.startsWith('p:') && !key.startsWith('k:')) || typeof body.add !== 'boolean') {
      throw new Error('请指定有效的收藏。')
    }
    if (body.add) await db.prepare('INSERT OR IGNORE INTO favorites(key) VALUES(?)').bind(key).run()
    else await db.prepare('DELETE FROM favorites WHERE key=?').bind(key).run()
    return buildSnapshotFromStore(await loadJpStore(db), dayIso)
  }
  if (action === 'review' || action === 'calculate' || action === 'scenario') {
    const asin = parseAsin(body.asin)
    const row = asin ? await db.prepare('SELECT payload FROM offers WHERE asin=?').bind(asin).first() : null
    if (!row) throw new Error('未找到该日本站商品。')
    if (action === 'calculate') return calcJpProfit(JSON.parse(row.payload), body.fields)
    if (action === 'scenario') {
      const values = checkedJpScenario(body.fields)
      await db
        .prepare('INSERT OR REPLACE INTO scenarios(asin,payload) VALUES(?,?)')
        .bind(asin, JSON.stringify(values))
        .run()
      return buildSnapshotFromStore(await loadJpStore(db), dayIso)
    }
    const review = {
      status: textField(body, 'status', 1200),
      evidence: textField(body, 'evidence', 1200),
      plan: textField(body, 'plan', 1200),
    }
    if (!['pending', 'checked', 'blocked'].includes(review.status)) throw new Error('复核状态无效。')
    if (review.status !== 'pending' && !review.evidence) throw new Error('请填写复核依据或排除原因。')
    if (review.status === 'checked' && !review.plan) throw new Error('请填写适配规格、差异点与日文推广计划。')
    if (review.status === 'checked') {
      const current = buildSnapshotFromStore(await loadJpStore(db), dayIso)
      const item = current.products.find((p) => p.asin === asin)
      const mark = current.rows.find((r) => r.word === item.word && r.current) || null
      review.context = reviewContext(item, mark)
    }
    await db
      .prepare('INSERT OR REPLACE INTO reviews(asin,payload) VALUES(?,?)')
      .bind(asin, JSON.stringify({ ...review, date: dayIso }))
      .run()
    return buildSnapshotFromStore(await loadJpStore(db), dayIso)
  }
  throw new Error('未知的日本站操作。')
}
