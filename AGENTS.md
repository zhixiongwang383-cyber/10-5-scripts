# 美国站选品项目（双平台共用说明）

本工作区同时供 **Codex** 与 **WorkBuddy** 使用。以下内容两个平台都适用；平台差异只在 Skill 的扫描目录，已在下面统一处理，不要为两个平台各改一份规则。

## 新品选品优先规则

后续美国站跨类目选品使用本机启用的 **Sorftime MCP**，从 [Sorftime 雷达](http://127.0.0.1:18765/#sorftime) 开始。用户当轮明确指定的参数优先，其次执行[新品选品规则](dashboard/新品选品规则.md)。这套规则覆盖原 Skill、历史脚本和迁移说明中的冲突项。卖家精灵（MJJL）仅供回看历史。

- 先查重、排雷，再用同一核心词的 `keyword_detail` 核对近 30 天搜索量严格大于 1,000、搜索结果新品数占比严格大于 15%。这两个下限可在雷达调整。优先调研新品数占比和新品销量占比都高的达标词。取同次响应的两项原值，数据齐全的优先，按较低值降序，再按新品销量占比降序。新品销量占比不设硬门槛，前三商品销量占比仅供参考。
- 用 `product_search` 找在售规格，再用 `product_detail` 取 `parent_asin` 并单独核对父体详情。父体查询跳回代表子体时，父体证据留空待补。用父 ASIN 查询 `product_trend`（`SalesVolume`、`Monthly`），上个完整自然月销量须严格大于 500 件。同一父体总变体数不得超过 5 个（上限 `maxVariations` 可调）。已核实的 0 个变体有效，缺失不推定为 0。按父体去重，子体销量不得代替父体销量。
- 父体链接首次上架日期（`parentListed`）须在近 12 个月内，优先近 6 个月。禁止用某一子体上架日期代替。父体评论数（`parentReviewCount`）按页面父体累计评分数（Ratings，含仅打分）保守判断，不能用文字评论条数代替。超过 1,000 排除，恰好 1,000 可通过该项（`profile.maxParentReviews`）。缺少父体证据时标记待补。其他选品规则不变。
- 售价与包装尺寸按同一在售 ASIN 核验。售价下限固定为 6 美元，上限默认 20 美元，含上下限。美国站 `product_search` 使用 `price_range_min=6` 和当前售价上限，按实际在售规格复核。单件销售包装三边降序后分别 ≤ 30、20、10 cm，可调整。新品查询和筛选不限制重量，缺少实重也不标待补。已有实重仅用于详情页头程和利润试算。
- 在售 ASIN 星级至少 3.5 星，缺失待核。优先 7 美元及以上。用 `product_traffic_terms` 反查主词，取同词 `keyword_trend(type=2)` 完整月搜索量。按新品选品规则比较近半年走势、近 3 月与前 3 月及去年同期、全年同比。单月环比只供参考。新词至少观察连续 3 个完整月。不得用滚动搜索量或 MJJL 历史序列补月。购买率不参与查询、筛选、排序或缺失判断。
- 本地工作台固定按 1 美元兑 6.5 元人民币试算，双币显示预估毛利润，毛利率按收入计算。采购价缺失时仅显示未扣采购的余额，毛利润和毛利率留空。V4.1 采购前剩余率 > 40% 单独用于利润复核。
- 保留原查重、排雷、合规和入库规则。商品条件与关键词条件分别判断。[主词增长且通过新雷达](http://127.0.0.1:18765/#products?growth=radarPass) 只收录商品达标、同源 Sorftime 主引流词持续增长或为增长新词且新版雷达通过的候选。

## 一、Skill 位置（单一源 + 镜像）

- 项目级唯一源文件：`Amazon_US_Selection_Migration_2026-10-05/.codex/skills/`
- 用户级配套文件可从当前用户的 `~/.codex/skills/` 核对，仅限本项目三个同名 Skill。
- WorkBuddy 项目级发现目录为 `.workbuddy/skills/`，三个 Skill 目录应以 Junction 指向项目级 Codex 源目录，确保两平台运行同一份项目文件。用户级目录不作为 WorkBuddy 的运行时路径。

三个 Skill：`direction-selection`（方向选品）、`profit-selection`（利润选品）、`product-database-import`（选品数据库导入）。

项目级 Codex 目录是两平台共用的运行源。更新 Skill 时，如本机有对应用户级文件，先核对差异再同步配套规则，避免将旧版数值或接口覆盖到现行工作台。核验或重建 WorkBuddy Junction 时不要引入其他用户级 Skill。

若 WorkBuddy Junction 丢失（例如克隆到新机器），在工作区根目录执行：

```powershell
$src = Join-Path $PWD "Amazon_US_Selection_Migration_2026-10-05\.codex\skills"
$dst = Join-Path $PWD ".workbuddy\skills"
New-Item -ItemType Directory -Path $dst -Force | Out-Null
foreach($n in @("direction-selection","profit-selection","product-database-import")){ New-Item -ItemType Junction -Path (Join-Path $dst $n) -Target (Join-Path $src $n) | Out-Null }
```

`agents/openai.yaml` 只被 Codex 读取，WorkBuddy 会忽略它，属于正常现象，不要删除。

## 二、当前工作数据

| 用途 | 路径 |
| --- | --- |
| 选品数据库（当前实际工作库） | 项目根目录的 `shared-direction-database-us-working.xlsx` |
| 方向选品脚本表 | `Amazon_US_Selection_Migration_2026-10-05/data/趋势方向雷达轻量脚本_V4.8_自适应P1版_共享查重版.xlsx` |
| 利润选品脚本表 | `Amazon_US_Selection_Migration_2026-10-05/data/Amazon美国站选品脚本_V3.0_单结构毛利优先版_共享查重版.xlsx` |

Skill 内 `assets/shared-direction-database-us.xlsx` 只是早期结构模板，**不是**当前工作数据库。导入前先用只读方式检查工作库的 `共享查重数据库`、`产品库_ASIN模板` 两张表。

根目录的 `shared-direction-database-us-working.xlsx` 是当前共用工作库；迁移目录下原工作库及 `_rebuilt.xlsx` 保留为历史文件，不作为默认读写目标。

## 三、实时数据规则

- 仅使用 Sorftime MCP 做美国站市场与商品数据查询；不要改用 MJJL、1688 或网页搜索来替代 Sorftime 的结果。
- Sorftime 未连接或某个必需字段没有返回时，**保留缺失状态并明确说明**，不要猜测销量、费用、新品占比或客单价。
- 方向选品无需用户提供种子关键词。先读排雷规则和历史方向库，跳过历史方向，再做美国站跨类目抽样。仅在明确复查时回看历史方向，记录实际抽样范围。
- 新版 `category_keywords.search_volume` 和类目 Top 100 近 3 个月新品销售占比只用于发现线索。方向核验取同一 `keyword_detail` 的 `monthly_search_volume` 和 `search_result_product_stats.new_product_quantity_share`。百分比按 0–100 读取，用原值严格比较。接口未注明搜索结果页数和新品天数，禁止标成前三页或近 3 个月。
- 历史 V5.0 的前三页近 3 个月新品数占比、旧版边界带和 MJJL 指标保留原口径，均不得代替新版占比或弥补未达标项。市场均价不能替代在售规格的售价。

## 四、脚本运行环境

- `.mjs` 脚本依赖 `@oai/artifact-tool`（OpenAI 私有包，npm 装不到），`node_modules` 是指向 Codex 运行时缓存的链接。该包随 Codex 运行时存在，卸载 Codex 后这些脚本会失效；新写的表格处理请用 openpyxl 或 WorkBuddy 的表格能力。
- 工作台优先使用项目启动器和 `dashboard/.venv` 或本机可用的 Python。Sorftime 实时查询需要 Python 3.11 及以上。其他脚本按需使用含 openpyxl、Pillow、python-docx、reportlab 的环境。
- 字体脚本硬编码 `C:\Windows\Fonts` 下的中文字体，换机器需要改 `render_mindmap_png.py`、`render_sop_pdf.py` 里的字体路径。

## 五、安全

仓库内不写账号、密钥、Token 或含凭据的链接。Sorftime 等凭据只放在各自平台的本机配置里。工作台后端直接读取 Codex 的 `~/.codex/config.toml` 中已启用的 Sorftime HTTPS 连接。WorkBuddy 自身的 MCP 连接另由 `~/.workbuddy/mcp.json` 维护。不要把链接回传给浏览器或写入日志、导出文件及历史记录。

## 六、其他目录

`SOP流程/`（图片 SOP 文档）、`research-20261019/`（历史调研记录）、`output/`、`tmp/`（中间产物，已被 Git 忽略）。
