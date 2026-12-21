# 改动与验证

基准：上游 `guage1029/guage-svg-gen` v0.17.30（commit `477c695`，完整克隆，2026-12-10）。

## 相对上游的改动

| 文件 | 改动 | 原因 |
|---|---|---|
| `skills/guage-svg-gen/SKILL.md` | `description` 替换为 445 字符中文优先触发词版；新增「DSH / Windows 运行提示」小节 | DSH 技能目录摘要上限 500 字符；补充 `python` 命令、`$env:TEMP`、浏览器预览与回退说明 |
| `skills/guage-svg-gen/assets/layout-plan-template.json`、`layout-plan-light-template.json` | `legend-async` 132→180、`legend-radius` 270→360、`legend_area` 920→950 | Windows 字体度量下模板图例文本溢出 |
| `skills/guage-svg-gen/scripts/render_preview.py` | 后端链新增 `chromium-headless`（本机 Edge/Chrome 无头截图，位于 resvg 之后、pillow-svg 之前）；预览目录创建增加 mkdtemp 失败回退；可用 `SVGA_BROWSER` 指定浏览器 | 没有 Playwright/cairosvg 时预览只能把文字画成色块；受限沙箱下 mkdtemp 会失败 |
| `skills/guage-svg-gen/scripts/run_pipeline.py` | 暂存目录增加失败回退：系统临时目录不可写时改用输出目录旁 `.svga-stage-*`（用完即删） | 受限沙箱下 `tempfile.TemporaryDirectory` 会抛 PermissionError |

其余文件与上游 v0.17.30 逐字节一致（含 README、evals、测试、文档、模板）。

DSH 侧新增（本仓库顶层的 `dsh/`）：

- `AGENTS.md.rule.md`：追加到 `~/.dsh/AGENTS.md` 的全局硬规则
- `trigger-description.txt`：上述触发描述本体，便于手动替换

## 验证（2026-12-21）

- `python scripts/test_skill_scripts.py` → `Ran 15 tests ... OK`
- 演示图《灵感工厂》用安装版重跑官方流程：
  - `run_pipeline.py --strict` → `status: SUCCESS`（language / color / geometry 全 PASS）
  - `render_preview.py --strict` → `status: PASS`（backend `chromium-headless`，预览文字为真实字形）
- 模拟系统临时目录不可写（monkeypatch `tempfile` 抛 PermissionError）：
  - 管线打印 `Staging fallback…` 后仍 SUCCESS
  - 预览仍 PASS（backend `chromium-headless`），预览目录回退创建成功
- 技能目录摘要实时显示新的触发描述（未重启）

## 说明

- 中途曾做过一次精简，随后已从 2026-12-10 的本地完整克隆恢复为上游原样，只保留下方这些改动。
- 上游已转为 Showcase Only / All Rights Reserved，源码版权归原作者。
