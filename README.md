# dsh-svg-skill

DSH（DeepSeek Harness）可用的完整 **guage-svg-gen v0.17.30** 技能：完整上游源码 + DSH 自动触发配置。

## 演示

![灵感工厂：人与智能体的六道创意工序](demo/inspiration-factory.png)

<p align="center"><sub>用本技能生成的演示图《灵感工厂》 · 1200×675 · 深色点阵主题 · 四重门禁全部通过</sub></p>

## 目录

| 路径 | 内容 |
|---|---|
| `guage-svg-gen/` | 完整上游仓库 v0.17.30（commit `477c695`）：技能本体在 `skills/guage-svg-gen/`，含 `docs/`、`integrations/`、`scripts/`、`tests/`、双语 README |
| `dsh/AGENTS.md.rule.md` | DSH 全局路由规则：提到生成/画/改 SVG 图时先加载技能 |
| `dsh/trigger-description.txt` | 445 字符触发描述（DSH 技能目录摘要上限 500） |
| `demo/inspiration-factory.png` | 用该技能生成的演示图《灵感工厂》 |
| `docs/CHANGES.md` | 相对上游的改动与验证记录 |

## 安装到 DSH

```powershell
# 1) 技能本体 → DSH 用户技能根
Copy-Item .\guage-svg-gen\skills\guage-svg-gen "$env:USERPROFILE\.dsh\skills\guage-svg-gen" -Recurse -Force

# 2) 全局路由规则 → ~/.dsh/AGENTS.md
$rule = Get-Content .\dsh\AGENTS.md.rule.md -Raw -Encoding UTF8
Add-Content "$env:USERPROFILE\.dsh\AGENTS.md" $rule -Encoding UTF8

# 3) 依赖（已有 Python 3.10+ 与 Pillow 可跳过）
pip install -r .\guage-svg-gen\skills\guage-svg-gen\requirements.txt
```

- 无需重启，下一次会话生效。
- 建议在**完全访问**权限会话中运行；受限沙箱下系统临时目录可能不可写，脚本已内置回退（见下方改动说明）。

## 使用

直接说「画一张架构图」「生成一张时序图」「把那张图背景换成纯黑」即可自动加载技能；也可以 `/guage-svg-gen` 显式调用。

产物为 `<slug>.svg` + `<slug>.layout.json`，默认输出到 `~/Documents/workspace/svg-architect`。

## 相对上游的改动（均基于 v0.17.30）

- **自动触发**：`SKILL.md` 的 `description` 换成 445 字符的中文优先触发词版本；正文保留上游全文
- **Windows 模板修复**：starter 模板图例文本框过窄导致溢出——`legend-async` 132→180、`legend-radius` 270→360、`legend_area` 920→950（深浅两套）
- **真实字形预览**：`render_preview.py` 的后端链新增本机 Edge/Chrome headless 截图（`chromium-headless`），没有 Playwright 也能看到真实字体；可用 `SVGA_BROWSER` 指定浏览器路径
- **受限沙箱回退**：系统临时目录不可写时，`run_pipeline.py` 自动改用输出目录旁的 `.svga-stage-*`，`render_preview.py` 改用普通 mkdir 创建隔离预览目录
- **运行说明**：`SKILL.md` 新增「DSH / Windows 运行提示」（`python` 命令、`$env:TEMP`、浏览器预览、回退机制）

其余文件（README、evals、测试、文档、模板资源）与上游 v0.17.30 一致。

## 验证

- 技能自带单测 `scripts/test_skill_scripts.py`：**15 / 15 通过**
- 演示图走官方管线：`run_pipeline.py --strict` → `SUCCESS`；`render_preview.py --strict` → `PASS`（backend: `chromium-headless`）
- 模拟系统临时目录失败：管线与预览均自动回退并成功

## 来源与版权

上游：[guage1029/guage-svg-gen](https://github.com/guage1029/guage-svg-gen) v0.17.30（取自 2026-12-10 的本地完整克隆）。

上游现已改为 **Showcase Only / All Rights Reserved**，本仓库中的上游内容版权归原作者所有，仅作个人使用与备份，不代表官方发布。
