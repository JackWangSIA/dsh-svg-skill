# svg-skill 错误码与退出码

## 1. 错误码（`E_*`）

| 代码 | 含义 | 修复责任方 |
| :--- | :--- | :--- |
| `E_VIEWBOX_MISSING` | 缺少 `viewBox` 属性 | `fix_svg.py`（自动） |
| `E_VIEWBOX_INVALID` | `viewBox` 格式不正确 | `fix_svg.py`（自动） |
| `E_GEOMETRY_OUT_OF_BOUNDS` | 安全区域或槽位超出 viewBox | `repair-cmd` / 手动 |
| `E_GEOMETRY_CONTRACT_MISSING` | 布局方案缺少非空的 `nodes` 或 `text_boxes`，或 `edges` 不是列表（无边图允许使用 `[]`） | 手动 |
| `E_NODE_OVERLAP` | 声明的节点矩形相互重叠 | 手动 |
| `E_NODE_MISSING` | 计划中的节点没有匹配的 `data-svga-node` 组 | 手动 |
| `E_ZONE_MISSING` | 计划中的区域没有匹配的 `data-svga-zone` 元素 | 手动 |
| `E_ZONE_PARENT_MISSING` | 某个区域引用了未定义的 `parent_zone` | 手动 |
| `E_ZONE_OVERLAP` | 同级区域相互重叠，或无归属节点与边界区域重叠 | 手动 |
| `E_ZONE_CONTAINMENT` | 某个区域的子节点、标签或子区域超出其边界 | 手动 |
| `E_LEGEND_INSIDE_ZONE` | 图例框与边界区域重叠；请将图例移到所有区域之外 | 手动 |
| `E_NODE_SIDE_RAIL` | 节点内部存在贴左/右边缘的全高装饰竖条；默认仅保留外边框 | 手动 |
| `E_TEXT_MISSING` | 计划中的文本框没有匹配的 `data-svga-text` 元素 | 手动 |
| `E_TEXT_OVERFLOW` | 实测文本宽度超出其规划框 | 手动 |
| `E_TEXT_OUT_OF_BOX` | 实测文本溢出其规划框 | 手动 |
| `E_TEXT_PADDING` | 文本框违反所在节点的内边距要求 | 手动 |
| `E_TEXT_RESERVED_OVERLAP` | 文本与预留的图标或控件区域重叠 | 手动 |
| `E_TEXT_TSPAN_ANCHOR_UNSAFE` | `text-anchor="middle"`/`"end"` 与多个 `<tspan>` 分段组合时在 `cairosvg` 中会重叠；请拆分 `<text>` 或改用 `text-anchor="start"` | 手动 |
| `E_PLAN_SCHEMA_INVALID` | 布局方案 JSON 不符合 `assets/layout-plan.schema.json` 的约定 | 手动 |
| `E_EDGE_MISSING` | 计划中的连线没有匹配的 `data-svga-edge` 路径 | 手动 |
| `E_EDGE_GRADIENT_STROKE` | 连线使用渐变描边，零宽/零高包围盒可能令线段消失 | 手动 |
| `E_EDGE_OCCLUDED` | 后绘制的不透明矩形遮挡连线 | 手动 |
| `E_ARROW_MISSING` | 有向连线缺少 `marker-end` 箭头 | 手动 |
| `E_ARROW_MARKER_MISSING` | 连线引用了未定义的标记 | 手动 |
| `E_ARROW_MARKER_UNITS` | 箭头标记必须使用固定的 `userSpaceOnUse` 单位 | 手动 |
| `E_ARROW_MARKER_INVALID` | 箭头标记的几何参数不是数值 | 手动 |
| `E_ARROW_OVERSIZE` | 箭头标记超过最大视觉尺寸 | 手动 |
| `E_ARROW_REF_MISMATCH` | 箭头尖端未与标记末端对齐 | 手动 |
| `E_PORT_MISSING` | 连线引用了不存在的节点端口 | 手动 |
| `E_EDGE_PATH_INVALID` | 连线路径无法解析 | 手动 |
| `E_EDGE_START_MISMATCH` | 连线起点未落在声明的源端口上 | 手动 |
| `E_EDGE_END_MISMATCH` | 连线终点未落在声明的目标端口上 | 手动 |
| `E_EDGE_ROUTE_UNDECLARED` | 连线未声明路由策略 | 手动 |
| `E_EDGE_WAYPOINTS_MISSING` | 连线的规划途经点少于两个 | 手动 |
| `E_EDGE_ROUTE_MISMATCH` | SVG 路径与规划的途经点不匹配 | 手动 |
| `E_EDGE_CROSSES_NODE` | 连线穿过不相关的节点矩形 | 手动 |
| `E_EDGE_CROSSES_TEXT` | 连线穿过规划中的文本框 | 手动 |
| `E_EDGE_TOO_CLOSE` | 两条不相关的连线间距低于最小净距 | 手动 |
| `E_PATH_UNTAGGED` | 可见路径缺少明确的连线、图标或装饰角色 | 手动 |
| `E_CONTRAST_LOW` | 对比度 < 4.5:1 | `repair-cmd` / 手动 |
| `E_CONTRAST_UNRESOLVED` | 无法解析文本颜色（严格模式） | `repair-cmd` / 手动 |
| `E_SECURITY_TAG` | 危险标签（`script`、`iframe` 等） | `repair-cmd` / 手动 |
| `E_SECURITY_STYLE_CONTENT` | 不安全的 CSS（`@import`、外部 `url()`） | `fix_svg.py`（自动） |
| `E_SECURITY_EXTERNAL` | 检测到外部 `href` 或 `src` | `repair-cmd` / 手动 |
| `E_A11Y_MISSING` | 缺少 `<title>` 或 `<desc>` | `fix_svg.py`（自动） |
| `E_ID_PREFIX_MISSING` | 有 `id` 属性但未使用允许前缀（默认 `svga-`）；修复：重命名 id 并同步所有 `url(#id)`、`href="#id"`、`xlink:href="#id"` 引用 | 手动 |
| `E_FONT_FAMILY_MISSING` | 文本元素缺少 `font-family`，且祖先也未提供可继承字体栈 | 手动 |
| `E_FONT_FALLBACK_MISSING` | `font-family` 缺少最终的字体回退：`sans-serif` 或 `monospace` | 手动 |
| `E_FONT_FAMILY_QUOTED` | `font-family` 包含单引号或双引号（`cairosvg` 下易导致字体匹配失败） | 手动 |
| `E_FONT_SYSTEM_UI` | `font-family` 包含 `system-ui`/`-apple-system`（跨系统字体漂移，请改用明确字体栈） | 手动 |
| `E_FONT_EXTERNAL` | 检测到 `@font-face` 或外部字体 `url(...)` | 手动 |
| `E_FONT_SIZE_TOO_SMALL` | 文本字号低于当前平台 Caption 下限（`wechat_cover` < 18px，`wechat_article` < 16px，`custom` 按画布等比缩放下限 8–16px） | 手动 |
| `E_CONTRAST_GRADIENT_TEXT` | 严格模式下关键文字使用 `url(#...)` 渐变/图案填充，对比度无法计算；需改为纯色填充或人工确认 | 手动 |
| `E_XML_PARSE_FAIL` | SVG 不是有效的 XML | 手动 |
| `E_VALIDATOR_CRASH` | 校验器内部逻辑错误 | 开发者 |
| `E_PIPELINE_STALLED` | 重试后仍无进展 | 手动 |
| `E_PIPELINE_REPORT_PARSE_FAIL` | 解析 JSON 报告失败 | 开发者 |
| `E_COLOR_THEME_UNKNOWN` | 颜色主题未在 token 注册表中定义 | 手动 |
| `E_COLOR_TOKEN_UNKNOWN` | 某个角色引用了不存在的颜色 token | 手动 |
| `E_COLOR_ROLE_UNMAPPED` | 布局方案中未声明该 SVG 颜色角色 | 手动 |
| `E_COLOR_RAW_UNAPPROVED` | SVG 包含所选主题之外的原始十六进制色值 | 手动 |
| `E_DIAGRAM_TYPE_UNKNOWN` | 图表类型不在颜色映射注册表的覆盖范围内 | 手动 |
| `E_LANGUAGE_INVALID` | 不支持 `metadata.language` | 手动 |
| `E_LANGUAGE_DEFAULT_NOT_ZH` | zh 模式中出现不允许的普通英文文本 | 手动 |
| `E_LANGUAGE_KIND_INVALID` | 未定义英文文本的保留类型 | 手动 |
| `E_LAYOUT_CONSTRAINT_NODE_MISSING` | 布局约束引用了不存在的节点 | 手动 |
| `E_NODE_ALIGNMENT_INCONSISTENT` | 同组节点未保持统一的 y 基线 | 手动 |
| `E_NODE_HEIGHT_INCONSISTENT` | 同组节点高度不一致 | 手动 |
| `E_EDGE_NON_ORTHOGONAL` | 开启正交连线时发现曲线或斜线段 | 手动 |

---

## 2. 流水线退出码

| 代码 | 含义 | 处理动作 |
| :--- | :--- | :--- |
| **0** | **成功** | 流水线已完成，产物就绪。 |
| **1** | **失败（逻辑/停滞）** | 达到最大重试次数，或出现 `E_PIPELINE_STALLED`。 |
| **2** | **失败（基础设施）** | `E_PIPELINE_REPORT_PARSE_FAIL` 或校验器崩溃。 |
| **3** | **需要修复** | 检测到无法自动修复的错误（未提供 `--repair-cmd` 时）。 |
| **4** | **后处理警告** | SVG 已就绪，但 PNG 导出失败。 |
