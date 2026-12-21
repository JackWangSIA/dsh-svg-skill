# dsh-svg-skill

DSH（DeepSeek Harness）可用的 **svg-skill v0.17.30** 技能：完整源码 + 中文化内容 + DSH 自动触发配置。

> 本项目基于上游 **guage-svg-gen** v0.17.30 完成简体中文化，并将技能名称改为 **svg-skill**。

## 演示

![灵感工厂：人与智能体的六道创意工序](demo/inspiration-factory.png)

<p align="center"><sub>用本技能生成的演示图《灵感工厂》 · 1200×675 · 深色点阵主题 · 四重门禁全部通过</sub></p>

## 目录

| 路径 | 内容 |
|---|---|
| `svg-skill/` | 完整发行包（v0.17.30）：技能本体在 `skills/svg-skill/`，含 `docs/`、`integrations/`、`scripts/`、`tests/` 与中文 README |
| `dsh/AGENTS.md.rule.md` | DSH 全局路由规则：提到生成/画/改 SVG 图时先加载 `svg-skill` |
| `dsh/trigger-description.txt` | 189 字符的纯中文触发描述（DSH 技能目录摘要上限 500 字符） |
| `demo/inspiration-factory.png` | 用该技能生成的演示图《灵感工厂》 |
| `docs/CHANGES.md` | 相对上游的改动与验证记录 |

## 安装到 DSH

```powershell
# 1) 技能本体 → 技能根目录
Copy-Item .\svg-skill\skills\svg-skill "$env:USERPROFILE\.agents\skills\svg-skill" -Recurse -Force

# 2) 全局路由规则 → ~/.dsh/AGENTS.md
$rule = Get-Content .\dsh\AGENTS.md.rule.md -Raw -Encoding UTF8
Add-Content "$env:USERPROFILE\.dsh\AGENTS.md" $rule -Encoding UTF8

# 3) 依赖（已有 Python 3.10+ 与 Pillow 可跳过）
pip install -r .\svg-skill\skills\svg-skill\requirements.txt
```

- 无需重启，下一次会话生效。
- 建议在**完全访问**权限会话中运行；受限沙箱下系统临时目录可能不可写，脚本已内置回退（见下方改动说明）。

## 使用

直接说「画一张架构图」「生成一张时序图」「把那张图背景换成纯黑」即可自动加载技能；也可以 `/svg-skill` 显式调用。

产物为 `<slug>.svg` + `<slug>.layout.json`，默认输出到 `~/Documents/workspace/svg-architect`。

## 相对上游的改动（均基于 v0.17.30）

- **中文化并改名（2026-12-21）**：技能名称改为 `svg-skill`。27 个技能文件中的 24 个已中文化，覆盖说明文档、参考手册、资源说明、评测断言，以及脚本注释、docstring、CLI 帮助与提示/报错文案；代码标识符、错误码、枚举值与命令保持原样。包内的 `assets/language-policy.json`、`evals/trigger-queries.json`、`evals/files/gateway-arch.svg` 为规则数据或已中文的内容，保持原样。
- **自动触发**：`SKILL.md` 的 `description` 改为 189 字符的纯中文触发词版。
- **Windows 兼容与编码修正**：starter 模板图例文本框加宽——`legend-async` 132→180、`legend-radius` 270→360、`legend_area` 920→950（深浅两套）；读取布局 JSON 与中文预览报告时统一显式使用 UTF-8，避免 Windows 默认代码页读取中文失败；测试断言随中文提示同步更新；冒烟与发布脚本改用参数传递文件路径，兼容 Windows Git Bash。
- **真实字形预览**：`render_preview.py` 的后端链新增本机 Edge/Chrome 无头截图（`chromium-headless`），没有 Playwright 也能看到真实字体；可用 `SVGA_BROWSER` 指定浏览器路径。
- **受限沙箱回退**：系统临时目录不可写时，`run_pipeline.py` 自动改用输出目录旁的 `.svga-stage-*`，`render_preview.py` 改用普通 mkdir 创建隔离预览目录。
- **运行说明**：`SKILL.md` 包含「DSH / Windows 运行提示」（`python` 命令、`$env:TEMP`、浏览器预览、回退机制）。

## 验证

- 技能自带单测 `scripts/test_skill_scripts.py`：**15 / 15 通过**
- 全部脚本语法检查、JSON 与 SVG 解析检查通过；27 个技能文件中旧技能名零残留
- DSH 技能目录已显示 `svg-skill` 及新的中文描述
- 更早的 DSH 适配（Windows 模板、无头预览与沙箱回退）验证记录见 `docs/CHANGES.md`

## 来源与版权

上游：[guage1029/guage-svg-gen](https://github.com/guage1029/guage-svg-gen) v0.17.30（取自 2026-12-10 的本地完整克隆）。

上游现已改为 **Showcase Only / All Rights Reserved**，本仓库中的上游内容版权归原作者所有，仅作个人使用与备份，不代表官方发布；`guage-svg-gen` 仅作为上游来源名保留在版权/来源说明与上游链接中。
