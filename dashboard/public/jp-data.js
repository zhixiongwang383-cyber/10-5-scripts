// 模板和导出共用市场证据列。复核与测算只作导出记录，不能靠导入表直接通过人工复核。
const market = { 站点: () => 'JP' }
const origin = { 来源: () => 'Sorftime', 币种: () => 'JPY' }
const risk = { 风险备注: 'riskNote', 排除原因: 'excludeNote' }
const columns = {
  directions: {
    ...market,
    原始方向: 'keyword',
    实际查询词: (d) => d.mark?.keyword,
    当前符合条件款数: 'qualifiedCount',
    入库商品数: 'productCount',
    中文名: 'name',
    品类: 'category',
    规格与差异点: 'focus',
    最新判断: 'state',
    判断依据: (d) => d.mark?.reason,
    查询日: (d) => d.mark?.date,
    统计月: (d) => d.mark?.month,
  },
  rows: {
    ...market,
    关键词: 'keyword',
    原始方向: 'directionKeyword',
    中文翻译: 'name',
    统计月份: 'month',
    查询日期: 'date',
    月搜索量: 'searches',
    首页自然位数: 'organicCount',
    自然位低评分数占比100档: (r) => r.low100ShareExact ?? r.low100Share,
    首页广告位数: 'adCount',
    前三点击占比: (r) => r.top3ClickShareExact ?? r.top3ClickShare,
    参考CPC日元: 'cpc',
    搜索结果新品数占比: (r) => r.newShareExact ?? r.newShare,
    搜索结果新品销量占比: (r) => r.newSalesShareExact ?? r.newSalesShare,
    前三商品销量占比: (r) => r.top3SalesShareExact ?? r.top3SalesShare,
    均价: 'avgPrice',
    类目: 'category',
    节点ID: 'nodeId',
    页码: 'page',
    ...risk,
    ...origin,
    统计口径: 'scope',
  },
  products: {
    ...market,
    ASIN: 'asin',
    中文款式名: 'styleName',
    商品品类: 'productCategory',
    品牌: 'brand',
    商品星级: 'starRating',
    父ASIN: 'parent',
    父体上架日期: 'parentListed',
    父体评分数: 'parentReviewCount',
    变体数: 'variations',
    标题: 'name',
    核心词: 'keyword',
    售价JPY: 'price',
    父体月销量: (r) => (r.salesScope === 'family' ? r.sales : null),
    销量月份: 'salesMonth',
    父体销量序列: (r) => JSON.stringify(r.parentSalesHistory),
    上架日期: 'listed',
    包装长cm: (r) => r.dimensions?.[0],
    包装宽cm: (r) => r.dimensions?.[1],
    包装高cm: (r) => r.dimensions?.[2],
    包装重量kg: 'weight',
    FBA费用JPY: 'fba',
    参考佣金JPY: 'commissionRef',
    核验日期: 'date',
    导入批次: 'batch',
    核验记录: 'evidence',
    备注: 'note',
    看款理由: 'pickReason',
    商品图链接: 'image',
    ...origin,
    风险备注: (r) => ('originalRisk' in r ? r.originalRisk : r.riskNote),
    排除原因: (r) => ('originalExclusion' in r ? r.originalExclusion : r.excludeNote),
    其他口径月销量: (r) => (r.salesScope !== 'family' ? r.sales : null),
    销量归属: 'salesScope',
  },
  trends: { ...market, 核心词: 'keyword', 月份: 'month', 搜索量: 'searches' },
}
const stage = { 阶段: 'state', 判断依据: 'reason', 核对项目: (r) => r.checks?.map((c) => c.label).join('、') }
const report = {
  rows: {
    ...stage,
    竞争口径: (r) => ({ firstPage: '首页竞争', results: '搜索结果', unavailable: '暂无数据' })[r.channel],
    近3月搜索中位数: 'median',
    '近3月较前3月增长率(%)': 'growth',
  },
  products: {
    ...stage,
    选品批次名: 'batchName',
    最近复核批次: 'lastBatch',
    中文方向名: 'directionName',
    '父体上架时长(月)': 'ageMonths',
    核心词近30天搜索量: 'searches',
    参考CPC日元: 'cpc',
    '自然位低评分数占比100档(%)': 'low100',
    '前三点击占比(%)': 'topClicks',
    '新品数占比(%)': 'newShare',
    '新品销量占比(%)': 'newSalesShare',
    '核心词月环比(%)': 'mom',
    '核心词同月同比(%)': 'yoy',
    '核心词全年同比(%)': 'annual',
    扣参考佣金和FBA后余额JPY: 'reference',
    商品筛选: (r) => r.selection?.state,
    本次入选: (r) => (r.qualified ? '是' : '否'),
    筛选依据: (r) => r.selection?.reason,
    人工复核: (r) => ({ checked: '已复核', blocked: '已排除' })[r.review?.status] || '待复核',
    复核依据: (r) => r.review?.evidence,
    复核日期: (r) => r.review?.date,
    推广计划: (r) => r.review?.plan,
    测算参数: (r) => JSON.stringify(r.fields),
    投放前贡献JPY: (r) => r.calc?.beforeAds,
    '投放前贡献率(%)': 'estimatedMargin',
    每单广告费JPY: (r) => r.calc?.adCost,
    保本CPC日元: (r) => r.calc?.breakCpc,
    '保本转化率(%)': (r) => r.calc?.breakCvr,
    广告后贡献JPY: (r) => r.calc?.profit,
    广告后贡献CNY: (r) => r.calc?.profitCny,
    '广告后贡献率(%)': (r) => r.calc?.margin,
  },
}

const formats = {
  sorftime: [
    '关键词',
    'rows',
    '用同一次关键词详情的搜索量和占比，25 表示 25%。首页点击和搜索结果销量分别填报，缺项留空。替代词填「关键词」，原词填「原始方向」。实时查询只填查询日期。',
  ],
  sfOffers: [
    '商品',
    'products',
    '按在售 ASIN 填日元售价和配送费。核实父体上架日、累计评分数和完整月销量。父体销量序列填 JSON 对象，键为 YYYY-MM，值为件数。',
  ],
  sfTrends: [
    '搜索趋势',
    'trends',
    '每个核心词每月一行，月份用 YYYY-MM。建议提供最近 6 个完整月的搜索量，缺月不要填 0。',
  ],
  sfPack: [
    '组合批次',
    null,
    '上传 JSON 对象，按需提供 rows（关键词）、offers（商品）、trends（逐月搜索量）数组，各数组沿用对应模板的列名。',
  ],
}
const names = { directions: '日本站调研方向', rows: '关键词', products: '商品', trends: '搜索趋势' }

function download(name, content, mime) {
  const url = URL.createObjectURL(new Blob([content], { type: mime + ';charset=utf-8' }))
  const a = document.createElement('a')
  a.href = url
  a.download = '蓝海选品-日本站-' + name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function cell(value) {
  let s = String(value ?? '')
  // 包括全角符号与前置控制字符。数值类型的负贡献保持为可计算的数字。
  if (typeof value === 'string' && /^[\s\p{Cc}\p{Cf}]*[=+@-]/u.test(s.normalize('NFKC'))) s = "'" + s
  return '"' + s.replaceAll('"', '""') + '"'
}

// 原始日元列可直接回导，人民币列只用于查看，单品测算优先采用该商品已保存的汇率。
export function exportColumns(type, money) {
  const source = { ...columns[type], ...report[type] }
  if (!money || !['products', 'rows'].includes(type)) return source
  const fields =
    type === 'rows'
      ? {
          均价: '均价CNY',
          参考CPC日元: '参考点击费折算人民币',
        }
      : {
          售价JPY: '售价CNY',
          FBA费用JPY: 'FBA费用CNY',
          参考佣金JPY: '参考佣金CNY',
          参考CPC日元: '参考点击费折算人民币',
          扣参考佣金和FBA后余额JPY: '扣参考佣金和FBA后余额CNY',
        }
  const saved =
    type === 'products'
      ? {
          投放前贡献JPY: '投放前贡献CNY',
          每单广告费JPY: '每单广告费CNY',
          保本CPC日元: '保本点击费折算人民币',
        }
      : {}
  const result = {}
  for (const [label, read] of Object.entries(source)) {
    result[label] = read
    const name = fields[label] || saved[label]
    if (name)
      result[name] = (r) => {
        const value = typeof read === 'function' ? read(r) : r[read]
        if (saved[label] && !(r.fields?.fx > 0)) return null
        return money.converted(value, saved[label] ? r.fields.fx : null)
      }
  }
  if (type === 'products') {
    result.单品测算每元人民币兑日元 = (r) => r.fields?.fx
    result.广告后贡献CNY = (r) =>
      r.calc?.profit != null && r.fields?.fx > 0
        ? money.converted(r.calc.profit, r.fields.fx)
        : r.calc?.profitCny
  }
  return { ...result, ...money.report() }
}

export function exportCsv(type, rows, money) {
  const template = rows == null
  if (type === 'trends' && !template) {
    rows = Object.entries(rows).flatMap(([keyword, series]) =>
      Object.entries(series).map(([month, searches]) => ({ keyword, month, searches })),
    )
  }
  const schema = template ? columns[type] : exportColumns(type, money)
  const header = Object.keys(schema).map(cell).join(',')
  const getters = Object.values(schema)
  const lines = (rows ?? []).map((r) =>
    getters.map((get) => cell(typeof get === 'function' ? get(r) : r[get])).join(','),
  )
  const label = template ? '导入模板' : lines.length + '条'
  download(
    names[type] + '-' + label + '.csv',
    '\ufeff' + [header, ...lines].join('\r\n') + '\r\n',
    'text/csv',
  )
}

function renderPreview(list, rows, money) {
  const frag = document.createDocumentFragment()
  for (const r of rows) {
    const row = document.createElement('div')
    const title = document.createElement('b')
    title.textContent = [r.keyword, r.month || r.date].filter(Boolean).join(' · ')
    const tag = document.createElement('span')
    tag.textContent = r.state
    row.append(title, tag)
    const facts = [
      r.name,
      r.directionKeyword && r.directionKeyword !== r.keyword ? '原始方向 ' + r.directionKeyword : '',
      { firstPage: '首页竞争', results: '搜索结果', unavailable: '暂无数据' }[r.channel],
      ...[
        ['searches', '搜索量'],
        ['organicCount', '首页自然位'],
        ['low100Share', '低评分数占比（100 档）', '%'],
        ['adCount', '首页广告位'],
        ['top3ClickShare', '前三点击', '%'],
        ['cpc', '参考 CPC', 'JPY'],
        ['newShare', '新品数', '%'],
        ['newSalesShare', '新品销量', '%'],
        ['top3SalesShare', '前三销量', '%'],
        ['sales', '月销量'],
        ['price', '售价', 'JPY'],
      ].map(([key, label, suffix = '']) =>
        r[key] == null ? '' : label + ' ' + (suffix === 'JPY' ? money.text(r[key]) : r[key] + suffix),
      ),
    ]
    for (const line of [facts.filter(Boolean).join(' · '), r.reason]) {
      if (!line) continue
      const text = document.createElement('small')
      text.textContent = line
      row.append(text)
    }
    frag.append(row)
  }
  list.replaceChildren(frag)
}

export function openImport({ modal, api, onSaved, pack, money }) {
  modal.className = 'jp-import'
  modal.innerHTML = `<div class="modalhead">
    <h2>导入日本站数据</h2>
    <button type="button" class="icon" aria-label="关闭"><svg width="18" height="18"><use href="/icons.svg#x"/></svg></button>
  </div>
  <div class="modalbody">
    <section data-inputs>
      <div class="tabs"><div>${Object.entries(formats)
        .map(([kind, [name]]) => `<button type="button" data-kind="${kind}">${name}</button>`)
        .join('')}</div></div>
      <p data-hint></p>
      <input type="file" aria-label="读取本地文件" accept=".json,.csv,.tsv,.txt">
      <textarea aria-label="粘贴日本站数据" spellcheck="false"></textarea>
      <small>每条记录须注明站点 JP。仅导入 Sorftime 的 UTF-8 文件，每类每批最多 2,000 条。复核结论和测算只供导出查看。</small>
      <div class="submit">
        <button type="button" class="btn" data-template></button>
        <button type="button" class="btn primary" data-preview>预览并查重</button>
      </div>
    </section>
    <section data-confirm hidden>
      <p></p>
      <div class="preview"></div>
      <div class="submit">
        <button type="button" class="btn" data-back>返回编辑</button>
        <button type="button" class="btn primary" data-save>确认导入</button>
      </div>
    </section>
    <div role="status"></div>
  </div>`
  const body = modal.querySelector('.modalbody')
  const find = (s) => body.querySelector(s)
  const editor = find('[data-inputs]')
  const confirm = find('[data-confirm]')
  const file = find('input')
  const raw = find('textarea')
  const status = find('[role="status"]')
  const template = find('[data-template]')
  const drafts = {}
  let kind, batch
  const current = () => modal.open && modal.contains(body)

  function select(next) {
    if (kind) drafts[kind] = raw.value
    kind = next
    for (const btn of body.querySelectorAll('[data-kind]')) {
      const active = btn.dataset.kind === kind
      btn.classList.toggle('chosen', active)
      btn.setAttribute('aria-pressed', String(active))
    }
    const [, type, hint] = formats[kind]
    find('[data-hint]').textContent = hint
    template.textContent = type ? '下载 CSV 模板' : '下载 JSON 模板'
    raw.placeholder = type
      ? '粘贴 JSON 或带表头的 CSV / TSV\n' + Object.keys(columns[type]).join(',')
      : '{"rows":[],"offers":[],"trends":[]}'
    raw.value = drafts[kind] || ''
    status.textContent = ''
    file.value = ''
  }

  async function run(label, task) {
    const controls = body.querySelectorAll('button, input, textarea')
    for (const el of controls) el.disabled = true
    status.textContent = label
    try {
      await task()
      status.textContent = ''
    } catch (error) {
      status.textContent = error?.message || '处理失败，请检查数据和本机服务。'
    } finally {
      for (const el of controls) el.disabled = false
    }
  }

  function preview() {
    return run('正在核对日本站记录…', async () => {
      if (!raw.value.trim()) throw new Error('请先选择文件或粘贴数据。')
      const payload = { kind, text: raw.value }
      const result = await api('preview', payload)
      if (!current()) return
      if (!result.preview.length) throw new Error('没有可导入的记录。')
      renderPreview(find('.preview'), result.preview, money)
      find('[data-confirm] p').textContent =
        `预览 ${result.preview.length} 项，将更新 ${result.updates} 条已有记录。确认后写入本机日本站数据库。`
      batch = payload
      editor.hidden = true
      confirm.hidden = false
      modal.scrollTop = 0
      find('.preview').scrollTop = 0
    })
  }

  modal.querySelector('.modalhead button').onclick = () => modal.close()
  for (const btn of body.querySelectorAll('[data-kind]')) btn.onclick = () => select(btn.dataset.kind)
  template.onclick = () => {
    const type = formats[kind][1]
    if (type) exportCsv(type)
    else download('组合批次-导入模板.json', raw.placeholder, 'application/json')
  }
  file.onchange = () => {
    const selected = file.files[0]
    if (!selected) return
    run('正在读取文件…', async () => {
      file.value = ''
      if (selected.size > 8 * 1024 * 1024) throw new Error('文件超过 8 MB，请分批导入。')
      try {
        raw.value = new TextDecoder('utf-8', { fatal: true }).decode(await selected.arrayBuffer())
      } catch {
        throw new Error('读取失败，请使用 UTF-8 编码的文件。')
      }
    })
  }
  find('[data-preview]').onclick = preview
  find('[data-back]').onclick = () => {
    confirm.hidden = true
    editor.hidden = false
    batch = null
    status.textContent = ''
    raw.focus()
  }
  find('[data-save]').onclick = () =>
    run('正在写入日本站数据库…', async () => {
      const workspace = await api('import', batch)
      if (current()) modal.close()
      onSaved(workspace)
    })
  select(pack ? 'sfPack' : 'sorftime')
  if (!modal.open) modal.showModal()
  modal.scrollTop = 0
  if (pack) {
    raw.value = JSON.stringify(pack)
    return preview()
  }
}
