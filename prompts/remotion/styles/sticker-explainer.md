# 风格：粗描边贴纸人科普 MG Sticker Explainer / PaperClip Style

**一句话气质**：蓝灰米白冷静底、实拍感贴纸剪影配粗白描边、扁平图标与精确图表，大画布平移缩放讲清硬核知识。

**配色**：
- 背景：画布蓝灰 `#E9EEF2`、米白 `#F8FAFC`
- 主体：石板灰 `#334155`、深墨 `#0F172A`、蓝 `#2F6BFF`
- 强调：橙红 `#FF5A36`（只做小面积重点）
- 克制配色：2–3 个主色 + 1 个强调色，保持「严肃科普」感。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（蓝灰底 + 极淡方格网 + 留白）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字像贴在画布上的标签/注释：无衬线字（`FONT_FAMILY`），深墨 `#0F172A` 或白字配粗白描边、1px 灰蓝细边、贴纸投影，可轻微旋转 2–4°；短标签靠近对应图形并用引出线/圆点连接。
- 长段文字用米白贴纸纸片承载（粗白剪贴边、灰蓝细边、硬投影），或直接排在留白区配蓝色强调线；关键词用橙红小面积强调；不要通用圆角卡片、柔光或霓虹。
- 文字随图形一起在大画布上平移/缩放，保持对齐网格。

**演示图形与动效**：
- 贴纸化：用 SVG 形状/图标绘制物件，在主体外侧加 8–12px 白色描边（同形白色底层或 `stroke="#F8FAFC" strokeWidth="10" strokeLinejoin="round"`），让不同元素统一成贴纸质感；再叠一层 1px 灰蓝细边。
- 扁平图标 + 精确图表：柱状图生长（`scaleY` 0→1 + stagger）、数字滚动计数（用 `Math.round(interpolate(...))`，不要随机）、路径描边生长、节点连线；对齐到网格，不画装饰性噪点。
- 大画布镜头感：把一组信息排在一个虚拟大画布上，用外层 `<g transform={translate(...) scale(...)}>` 或容器 transform 做缓慢平移/缩放，一个镜头串起 2–3 个信息点。
- 解说词逐句驱动元素入场：每句台词对应一个新视觉元素，入场要干净利落（短 spring + 轻微 overshoot，不要花哨弹跳）。
- 文字和图表切换配合镜头平移/缩放，动效幅度按通用规则做足；保持画面信息密度高但层次清楚。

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
