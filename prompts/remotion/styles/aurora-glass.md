# 风格：弥散渐变 / 玻璃拟态 Gradient Blur (Aurora) & Glassmorphism

**一句话气质**：大面积高斯模糊的彩色极光缓慢漂移，磨砂玻璃承载文字浮在上面，慢、透、高级。

**配色**：
- 背景：深空蓝黑 `#0A0E1A`
- 极光：紫 `#7C6CFF`、蓝 `#4CC9F0`、粉 `#FF6EC7`、青绿 `#2DD4BF`
- 文字：冷白 `#F5F8FF`；次级：`rgba(235,240,255,0.72)`
- 邻近色搭配（紫蓝青或橙粉红），避免撞色脏掉。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（深蓝黑底 + 3–5 个大模糊色斑缓慢漂移 + 轻微噪点）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字是冷白无衬线字（`FONT_FAMILY`）；较长文字用低透明填充 + 1px 白色高光描边 + 大圆角 + `backdropFilter: 'blur(28px)'` 的磨砂玻璃薄板承载（这是本风格的原生材质，可加角落高光弧线）。
- 短标题直接排在极光留白处配柔光；玻璃薄板半透明、与极光色相邻，不要实底白卡或硬黑边；次要文字用 `rgba(235,240,255,0.72)` 但重要文字必须保持高对比。
- 节奏要慢：一切缓动接近线性或正弦呼吸，不要快速弹跳和大幅位移；文字/薄板入场只用 `opacity` 0→1 + 8px 位移。

**演示图形与动效**：
- 极光层：把大色斑放在绝对定位的 `<div>` 里，用 `radial-gradient` + `filter: blur(80–150px)`，各自沿缓慢的 `Math.sin(frame / 80 + phase)` 轨迹漂移（20–40 秒循环感），低透明度叠加出 mesh 渐变。
- 玻璃质感：半透明白/浅色 + `backdropFilter: 'blur(28px)'` + 1px 白色 30% 内描边 + 大圆角；可在角落加一小段高光弧线。
- 图形用柔和半透明几何/光带/气泡表达概念：节点之间用柔光连接，数据用发光柱/环形；不要硬边黑描边。
- 给重要文字保持高对比：深色底上文字用冷白，玻璃内文字用白/浅色；不要用低对比灰字。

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
