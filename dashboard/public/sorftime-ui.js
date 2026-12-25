// Sorftime 的搜索结果统计与方向库的前三页统计不能交叉补值。
export const headers = '站点,关键词,中文翻译,统计月份,查询日期,月搜索量,搜索结果新品数占比,搜索结果新品销量占比,前三商品销量占比,均价,类目,节点ID,页码,风险备注,排除原因'
export const scopeNote = '新版按关键词搜索结果统计，接口未注明页数或新品天数。优先看新品数占比和新品销量占比都高的方向。新品销量占比不设下限，前三商品销量占比仅供参考。'
export const scopeLabel = r => r.scope === 'top3_3m' ? '历史前三页 · 近 3 个月' : '关键词搜索结果'
export const thresholds = p => `月搜索量 > ${p.minSearch.toLocaleString('zh-CN')}　新品数占比 > ${p.minShare}%`
// 占比取值为 0–100，缺项排在有效的 0% 之后。排序只影响雷达摘要。
const lowerShare = r => r.newShare == null || r.newSalesShare == null ? -1 : Math.min(r.newShare, r.newSalesShare)
export function summary(data, { esc, num, pct, icon }) {
  const rows = data.sorftime.filter(r => r.scope === 'results')
  const picks = data.products.filter(r => r.selection.blueOcean)
  const best = rows.filter(r => r.state === '优先复核')
    .sort((a, b) => lowerShare(b) - lowerShare(a)
      || (b.newSalesShare ?? -1) - (a.newSalesShare ?? -1)
      || (b.newShare ?? -1) - (a.newShare ?? -1))
    .slice(0, 4)
  return `<div class="sfStrip card"><div class="sfIntro">
   <h2>新品进入机会</h2><p>达标词中优先看两项占比都高的词。先比两项中的较低值，相同时再比新品销量占比。缺项排后。</p>
   <a href="#products?growth=radarPass"><b>${num(picks.length)}</b> 款蓝海优选 ${icon('arrow-up-right',16)}</a>
   <small>商品达标 · 关键词达标 · 环比和同比均增长</small>
  </div><div class="sfCompare"><div><b>达标词中的新品占比</b><span>数量</span><span>销量</span></div>
  ${best.map(r => `<button data-record="sorftime:${r._index}"><span title="${esc(r.keyword)}">${esc(r.keyword)}</span>
  <i><i style="width:${r.newShare}%"></i></i><strong>${pct(r.newShare)}</strong><span>${pct(r.newSalesShare)}</span></button>`).join('') || '<p>暂无达标词。可在线查词，或导入 Sorftime 数据。</p>'}
  </div></div>`
}

export function ruleForm(data, {dialog}) {
  dialog('调整 Sorftime 门槛', `<p>两项均需严格大于下限。历史查重和排雷优先，缺失值不算通过。${scopeNote}</p>
   <form id="sfRulesForm"><div class="fields">
   <label>月搜索量 &gt;<input name="minSearch" type="number" min="0" required step="1" value="${data.sfRules.minSearch}"></label>
   <label>新品数占比 &gt; (%)<input name="minShare" type="number" min="0" max="100" required step="any" value="${data.sfRules.minShare}"></label></div>
   <div class="submit"><button type="button" class="textbtn" data-do="sfDefaults">恢复默认值</button><button class="btn primary">应用并重新筛选</button></div></form>`)
}

export function liveDialog(keyword, { $, dialog, api, esc, num, button, usd, preview, notify }) {
  dialog('Sorftime 在线选品', `<p>美国站 · 仅点查询按钮时调用 Sorftime 并消耗账户积分。先查关键词，再从商品列表选择相同用途和规格的 ASIN。</p>
   <label class="sfLabel">核心搜索词<input type="search" id="sfWord" maxlength="200" placeholder="输入英文关键词" value="${esc(keyword)}"></label>
   <div class="actions"><button class="btn primary" id="sfWordRun">查新品占比</button>
   <button class="btn" id="sfSearch">查商品</button><button class="textbtn" id="sfTest">测试连接</button></div>
   <div id="sfStatus" aria-live="polite"></div><div class="preview" id="sfHits"></div>
   <details class="sfAdvanced"><summary>指定 ASIN 核验父体</summary><p>请确认商品与上面的核心词相关。将查询商品星级、父体销量、主词自然位与完整月趋势。请结合用途和搜索量确认这是主词。</p>
   <label class="sfLabel"><input id="sfAsin" placeholder="10 位 ASIN" maxlength="10"></label><button class="btn" id="sfVerify">核验并预览</button></details>
   <div class="submit">${button('batchQuery','生成跨类目查询指令','copy')}${button('sfImport','导入关键词','upload')}</div>`)
  const input = $('#sfWord'), status = $('#sfStatus'), hits = $('#sfHits')
  const busy = v => {
    input.disabled = v
    for (const el of document.querySelectorAll('#modal .modalbody button')) el.disabled = v
  }
  async function run(mode, asin) {
    const keyword = input.value.trim()
    if (mode !== 'test' && !keyword) return notify('请先填写核心搜索词')
    if (mode === 'verify' && !/^[A-Z0-9]{10}$/.test(asin)) return notify('请填写有效的 ASIN')
    busy(true)
    status.textContent = '正在查询 Sorftime…'
    try {
      const res = await api('sorftime-live', {mode, keyword, asin})
      if (!status.isConnected || !$('#modal').open) return
      if (mode === 'test') {
        status.textContent = `连接正常 · ${num(res.tools)} 个接口 · 剩余 ${num(res.credits)} 积分 · ${res.time}`
      } else if (mode === 'search') {
        status.textContent = `返回 ${res.hits.length} 款线索。点击一款核实父体、星级、反查词和趋势，会消耗积分。`
        hits.innerHTML = res.hits.map((r,i) => `<button class="result sfHit" data-i="${i}"><span>${esc(r.title || r.asin)}<small>${esc(r.asin)} · 父体 ${esc(r.parent || '待核')}</small></span><b>${usd(r.price)}</b></button>`).join('')
        hits.querySelectorAll('button').forEach(b => b.onclick = () => run('verify', res.hits[b.dataset.i].asin))
      } else {
        await preview(res, keyword)
      }
    } catch(e) {
      status.textContent = e.message
    } finally {
      if (status.isConnected) busy(false)
    }
  }
  $('#sfWordRun').onclick = () => run('keyword')
  $('#sfSearch').onclick = () => run('search')
  $('#sfTest').onclick = () => run('test')
  $('#sfVerify').onclick = () => run('verify', $('#sfAsin').value.trim().toUpperCase())
  input.oninput = () => { hits.innerHTML = ''; status.textContent = '' }
  input.focus()
}
