# 美国站选品项目说明

- 本项目使用 `.codex/skills/` 中的三个 Skill：`direction-selection`、`profit-selection`、`product-database-import`。
- `direction-selection` 不需要用户提供种子关键词；开始 Sorftime 调研前，先读取排雷规则和 `E:\10.5-脚本\shared-direction-database-us-working.xlsx`，跳过所有历史方向，再进行美国站随机市场抽样。新品占比使用 Sorftime `category_keywords` 的前三页近三个月新品数占比及边界新品销量占比；方向选品不设置内部调用预算，按用户要求的合格方向数量或默认首个通过方向结束；保留调用次数统计用于审计。
- 当前实际工作数据库是 `E:\10.5-脚本\shared-direction-database-us-working.xlsx`。需要读取或导入方向、ASIN 时，先使用此文件；Skill 内 `assets/shared-direction-database-us.xlsx` 仅为较早的结构模板，不是当前工作数据库。
- `data/趋势方向雷达轻量脚本_V4.8_自适应P1版_共享查重版.xlsx` 与 `data/Amazon美国站选品脚本_V3.0_单结构毛利优先版_共享查重版.xlsx` 是相应脚本表格。具体执行规则以各 Skill 的 `SKILL.md` 和 `references/` 为准。
- 美国站实时查询依赖另行连接的 Sorftime MCP。没有连接时，不要声称已经调用接口，也不要猜测销量、费用或新品占比。
- 选品数据库导入前按 Skill 的规则预览并查重，保留原工作簿格式、历史数据和产品子表的采购报价状态。
