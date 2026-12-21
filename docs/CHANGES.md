# 改动与验证

基准：上游 `guage1029/guage-svg-gen` v0.17.30（commit `477c695`，完整克隆，2026-12-10）。

## 2026-12-21：中文化与改名（svg-skill）

| 范围 | 改动 |
|---|---|
| 名称与目录 | 技能名与目录 `guage-svg-gen` → `svg-skill`；`skills/` 下目录同步改名；根 README、`dsh/AGENTS.md.rule.md`、Gemini 扩展清单、安装/打包/发布脚本与冒烟测试的路径引用同步更新 |
| 技能内容 | 27 个文件中 24 个改写为简体中文：`SKILL.md`、`README.md`、`references/`、资源说明、评测断言、脚本注释/docstring、CLI 帮助与提示/报错文案 |
| 保留原样 | `assets/language-policy.json`（语言策略规则数据）、`evals/trigger-queries.json`（查询已是中文，分类标识为程序匹配用）、`evals/files/gateway-arch.svg`（可见文案已是中文） |
| 行为相关修正 | 同步测试中的消息断言（如 `已声明的角色：`、`无效的 metadata.background_style`）；`validate_svg.py`、`validate_geometry.py`、`fix_svg.py` 读取布局 JSON 及 `tests/run_smoke_tests.sh` 读取中文预览报告时显式使用 UTF-8，避免 Windows 默认代码页读取中文失败；冒烟与发布脚本以参数传递文件路径，兼容 Windows Git Bash |
| 文档与发布辅助 | 根 README、`svg-skill/README.md`、本文档更新新名称与路径；移除上游英文 `README.en.md`；`dsh/trigger-description.txt` 改为 189 字符纯中文版 |

仍保留的英文：技术专名、命令、字段与数据标识符、错误码、枚举值及上游来源 URL。`guage-svg-gen` 仅作为上游来源名出现在版权/来源说明中。

验证（2026-12-21）：

- 安装版与仓库内嵌版执行 `python scripts/test_skill_scripts.py -q` → `Ran 15 tests ... OK`
- 全部 `.py` 语法、`.json`/`.svg` 解析通过；27 个技能文件中旧技能名零残留
- DSH 技能目录已显示 `svg-skill` 及新的中文描述

## DSH 适配改动（中文化之前已合入）

| 文件 | 改动 | 原因 |
|---|---|---|
| `skills/svg-skill/SKILL.md` | `description` 改为中文纯文本触发词版；新增「DSH / Windows 运行提示」小节 | DSH 技能目录摘要上限 500 字符；补充 `python` 命令、`$env:TEMP`、浏览器预览与回退说明 |
| `skills/svg-skill/assets/layout-plan-template.json`、`layout-plan-light-template.json` | `legend-async` 132→180、`legend-radius` 270→360、`legend_area` 920→950 | Windows 字体度量下模板图例文本溢出 |
| `skills/svg-skill/scripts/render_preview.py` | 后端链新增 `chromium-headless`（本机 Edge/Chrome 无头截图，位于 resvg 之后、pillow-svg 之前）；预览目录创建增加 mkdtemp 失败回退；可用 `SVGA_BROWSER` 指定浏览器 | 没有 Playwright/cairosvg 时预览只能把文字画成色块；受限沙箱下 mkdtemp 会失败 |
| `skills/svg-skill/scripts/run_pipeline.py` | 暂存目录增加失败回退：系统临时目录不可写时改用输出目录旁 `.svga-stage-*`（用完即删） | 受限沙箱下 `tempfile.TemporaryDirectory` 会抛 PermissionError |

DSH 侧新增（仓库顶层的 `dsh/`）：

- `AGENTS.md.rule.md`：追加到 `~/.dsh/AGENTS.md` 的全局路由规则（技能名已更新为 `svg-skill`）
- `trigger-description.txt`：上述中文触发描述本体，便于手动替换

此前的验证记录（2026-12-21，中文化之前）：

- `python scripts/test_skill_scripts.py` → `Ran 15 tests ... OK`
- 演示图《灵感工厂》用安装版重跑官方流程：`run_pipeline.py --strict` → `status: SUCCESS`；`render_preview.py --strict` → `status: PASS`（backend `chromium-headless`）
- 模拟系统临时目录不可写：管线与预览均自动回退并成功

## 说明

- 上游已转为 Showcase Only / All Rights Reserved，源码版权归原作者。
- 本仓库是个人 DSH 使用与备份用途的衍生版本，不代表上游官方发布。
