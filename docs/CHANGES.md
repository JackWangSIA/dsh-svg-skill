# 改动与验证

基准：上游 `guage1029/guage-svg-gen` v0.17.30（commit `477c695`，完整克隆，2026-12-10）。

## 相对上游的改动

| 文件 | 改动 | 原因 |
|---|---|---|
| `skills/guage-svg-gen/SKILL.md` | 仅替换 `description` 为 445 字符中文优先触发词版 | DSH 技能目录摘要上限 500 字符；原描述 766 字符会被截断在中文触发词中途 |
| `skills/guage-svg-gen/assets/layout-plan-template.json` | `legend-async` 132→180、`legend-radius` 270→360、`legend_area` 920→950 | Windows 字体度量下模板图例文本溢出，starter 模板无法通过几何门禁 |
| `skills/guage-svg-gen/assets/layout-plan-light-template.json` | 同上 | 同上 |

其余文件与上游 v0.17.30 逐字节一致（含 README、evals、测试、文档、模板）。

DSH 侧新增（本仓库顶层的 `dsh/`）：

- `AGENTS.md.rule.md`：追加到 `~/.dsh/AGENTS.md` 的全局硬规则
- `trigger-description.txt`：上述触发描述本体，便于手动替换

## 验证（2026-12-21）

- `python scripts/test_skill_scripts.py` → `Ran 15 tests ... OK`（修复模板后全绿）
- 演示图《灵感工厂》用安装版重跑官方流程：
  - `run_pipeline.py --strict` → `status: SUCCESS`（language / color / geometry 全 PASS）
  - `render_preview.py --strict` → `status: PASS`（backend `pillow-svg`）
- 技能目录摘要实时显示新的触发描述（未重启）

## 说明

- 中途曾做过一次精简（重写 SKILL.md、删除 README/测试/evals），随后已从 2026-12-10 的本地完整克隆恢复为上游原样，只保留上表三处改动。
- 模板修复与触发描述是本仓库自己加的；上游已转为 Showcase Only / All Rights Reserved，源码版权归原作者。
