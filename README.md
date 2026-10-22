# 美国站选品资料与脚本

## 核心文件

- 当前选品数据库：`Amazon_US_Selection_Migration_2026-10-05/data/共享查重数据库-美国站_人工待复核补录.xlsx`
- 方向、利润选品脚本表格：同目录 `data/` 下的另外两份工作簿
- 三个项目级 Skill：`Amazon_US_Selection_Migration_2026-10-05/.codex/skills/`
- 根目录的 `shared-direction-database-us-working.xlsx` 和 `_rebuilt.xlsx` 是旧脚本使用的独立工作簿，仍予保留。

使用前请阅读 `Amazon_US_Selection_Migration_2026-10-05/AGENTS.md` 和 `安装与使用.md`。

## 仓库体积

依赖目录 `node_modules/`、临时工作区、检查图和导出中间文件不纳入 Git。`node_modules/` 在本机是指向共用运行环境的目录链接，克隆仓库后需使用自己的运行环境。历史研究记录保存在 `research-20261019/`。

本次整理只精简当前版本。旧提交中的大文件仍属于 Git 历史；如需缩小远端仓库的完整克隆体积，应另行规划历史重写和远端同步。
