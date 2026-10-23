# 美国站选品项目（双平台共用说明）

本工作区同时供 **Codex** 与 **WorkBuddy** 使用。以下内容两个平台都适用；平台差异只在 Skill 的扫描目录，已在下面统一处理，不要为两个平台各改一份规则。

## 一、Skill 位置（单一源 + 镜像）

- 项目级唯一源文件：`Amazon_US_Selection_Migration_2026-10-05/.codex/skills/`
- 用户级标准源：`C:\Users\27310\.codex\skills\`（仅本项目三个同名 Skill 为规则基准，不复制其他全局 Skill）
- WorkBuddy 项目级发现目录：`E:\10.5-脚本\.workbuddy\skills\`，三个 Skill 目录应以 Junction 指向项目级 Codex 源目录，确保两平台运行同一份项目文件；用户级目录不作为 WorkBuddy 的运行时路径。

三个 Skill：`direction-selection`（方向选品）、`profit-selection`（利润选品）、`product-database-import`（选品数据库导入）。

**用户级目录是更新规则时的基准，项目级 Codex 目录是两平台共用的运行源。** 更新时先同步用户级三个同名 Skill 的全部配套规则至项目级 `.codex/skills/`，再核验或重建 WorkBuddy Junction。不要将其他用户级 Skill 引入本项目。

若 WorkBuddy Junction 丢失（例如克隆到新机器），在工作区根目录执行：

```powershell
$src="E:\10.5-脚本\Amazon_US_Selection_Migration_2026-10-05\.codex\skills"; $dst="E:\10.5-脚本\.workbuddy\skills"
New-Item -ItemType Directory -Path $dst -Force | Out-Null
foreach($n in @("direction-selection","profit-selection","product-database-import")){ New-Item -ItemType Junction -Path (Join-Path $dst $n) -Target (Join-Path $src $n) | Out-Null }
```

`agents/openai.yaml` 只被 Codex 读取，WorkBuddy 会忽略它，属于正常现象，不要删除。

## 二、当前工作数据

| 用途 | 路径 |
| --- | --- |
| 选品数据库（当前实际工作库） | `Amazon_US_Selection_Migration_2026-10-05/data/共享查重数据库-美国站_人工待复核补录.xlsx` |
| 方向选品脚本表 | `Amazon_US_Selection_Migration_2026-10-05/data/趋势方向雷达轻量脚本_V4.8_自适应P1版_共享查重版.xlsx` |
| 利润选品脚本表 | `Amazon_US_Selection_Migration_2026-10-05/data/Amazon美国站选品脚本_V3.0_单结构毛利优先版_共享查重版.xlsx` |

Skill 内 `assets/shared-direction-database-us.xlsx` 只是早期结构模板，**不是**当前工作数据库。导入前先用只读方式检查工作库的 `共享查重数据库`、`产品库_ASIN模板` 两张表。

根目录的 `shared-direction-database-us-working.xlsx`、`_rebuilt.xlsx` 是旧脚本用的独立工作簿，仍予保留，不要当作当前库。

## 三、实时数据规则

- 仅使用 Sorftime MCP 做美国站市场与商品数据查询；不要改用 MJJL、1688 或网页搜索来替代 Sorftime 的结果。
- Sorftime 未连接或某个必需字段没有返回时，**保留缺失状态并明确说明**，不要猜测销量、费用、新品占比或客单价。
- 方向选品不需要用户提供种子关键词：先读排雷规则和历史方向库，跳过所有历史方向，再做美国站随机市场抽样。
- 新品占比以 Sorftime `category_keywords` 前三页近三个月新品数占比为准，边界带用对应的新品销量占比；客单价用返回商品的平均价与中位价。

## 四、脚本运行环境

- `.mjs` 脚本依赖 `@oai/artifact-tool`（OpenAI 私有包，npm 装不到），`node_modules` 是指向 Codex 运行时缓存的链接。该包随 Codex 运行时存在，卸载 Codex 后这些脚本会失效；新写的表格处理请用 openpyxl 或 WorkBuddy 的表格能力。
- Python 统一用托管虚拟环境：`C:\Users\27310\.workbuddy\binaries\python\envs\default\Scripts\python.exe`（已装 openpyxl、Pillow、python-docx、reportlab）。
- 字体脚本硬编码 `C:\Windows\Fonts` 下的中文字体，换机器需要改 `render_mindmap_png.py`、`render_sop_pdf.py` 里的字体路径。

## 五、安全

仓库内不写账号、密钥、Token。Sorftime 等凭据只放在各自平台的本机配置里（Codex：`~/.codex/config.toml`；WorkBuddy：`~/.workbuddy/mcp.json`），这两份配置必须各自维护一份，无法共享。

## 六、其他目录

`SOP流程/`（图片 SOP 文档）、`research-20261019/`（历史调研记录）、`output/`、`tmp/`（中间产物，已被 Git 忽略）。
