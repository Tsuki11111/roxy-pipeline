# 风格：几何构成 / 包豪斯 Geometric / Bauhaus Motion

**一句话气质**：圆、三角、矩形在严格网格上精确运动，三原色加黑白、机械理性的秩序美。

**配色**：
- 底色：奶油纸 `#F1E9DA`
- 三原色：红 `#E03C31`、黄 `#F2B705`、蓝 `#1E4FA3`
- 黑白：`#111111`、`#FFFFFF`
- 严格限定这五种颜色，不要渐变、不要多余色彩。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（奶油纸底 + 模块化网格线 + 边角基础几何色块）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字按严格网格排：大号无衬线/几何黑体（`FONT_FAMILY`），标题占整格，关键词放进红/黄/蓝纯色直角块或圆形里（用黑白保证对比），用粗黑分隔线、编号、色条组织信息。
- 所有文字块直角、无圆角、无渐变、无阴影；长句拆成 2–4 个对齐的短行放在大片留白旁；文字是网格构图的一部分，不要通用卡片或悬浮文字。
- 文字入场跟节拍瞬时出现/翻转/换位，不做弹跳；可配粗色条擦除。

**演示图形与动效**：
- 严格网格：把画布按 120px/240px 模数划分，位移距离取模数的整数倍，元素落点对齐网格线；用 `Math.floor`/固定网格常量计算位置，不要随手放浮点坐标。
- 只用基础几何形：圆、半圆、三角、矩形、粗线条；用它们拼出图表、流程、概念符号，拒绝拟物细节。
- 节拍驱动：按固定节拍帧（如每 15 帧一拍）让元素瞬时出现/翻转/换位；旋转轴心在自身中心、边缘顶点、画面中心之间交替。
- 缓动克制：`Easing.inOut(Easing.quad)` 或线性；禁用 overshoot / 弹跳——机械感是特征。
- 生成式变体：用 `Array.from` 生成几何阵列，用 `Math.sin(frame / 20 + index * 0.6)` 驱动相位差，制造整齐的波浪节奏。
- 构图保持理性：大片留白、对齐、对比；每次只强调一个几何动作。

**硬约束**：
- 只用 Remotion 的 `useCurrentFrame`/`interpolate`/`spring`，禁止 `Math.random`、`Date.now`、CSS 动画。
- 保持 Roxy 清晰可辨（有 `character` 时），角色动效按通用规则；文字与图示避开角色安全区和底部字幕区 y≥940。
- 背景由 `Stage` 提供，不要自己重画；文字与图示直接用 JSX/SVG 按本风格绘制，不套统一卡片组件。
**模板语义 tokens 与基础件**：
- 从 `../components/StyleTheme` 的 `useEpisodeStyle().tokens` 读取本风格语义 tokens（`bg/surface/ink/inkSoft/line/accent/accent2/accent3/success/warning/danger/radius/borderWidth/shadow/fontDisplay/fontBody/fontMono`），它们与上方配色一致；按需使用，不要引入 tokens/本指南之外的跨风格配色或材质。
- 图标优先用 `../components/Glyph`，箭头/连线用 `../components/shapes` 的 `Arrow/Connector/Rule`，入场/呼吸用 `../components/motion` 的 `enterStyle/ip/sp/EASE_OUT/EASE_INOUT`；这些只是辅助基础件，文字与图形仍必须按本风格的原生材质与构图绘制，禁止套统一卡片组件。

**设计系统与排版硬约束（静态检查会拦截）**：
- 上方配色 hex 只是本风格的语义参考，生成代码不得直接写 hex（仅 `#fff`/`#000` 用于高对比文字或遮罩）；所有颜色通过 `useEpisodeStyle().tokens` 读取（`t.bg/t.surface/t.ink/t.inkSoft/t.line/t.accent/t.accent2/t.accent3/t.success/t.warning/t.danger` 等）。
- 画面文字统一用 `../components/typography` 的 `Headline/BodyText/Kicker/Tag`（以及需要时 `IconBadge/ScenePanel/SafeContent`）；字体、字号、字重由组件与 `tokens.fontDisplay/fontBody/fontMono` 决定，禁止在生成代码里写 `fontFamily` 字面量或非层级 `fontSize`。
- 探针会检查文字重叠、进入角色/底部字幕区、字号过小与元素过少；按 `line_timings` 逐句用 `<Sequence>` 分阶段，最后一句结束后保持完整构图。
