# 风格：液态流动 Liquid Motion

**一句话气质**：像液体一样流动、拉丝、滴落、融合的有机曲线与波浪转场，解压又有能量。

**配色**：
- 背景：深海蓝 `#07142F`、海蓝 `#102A66`、暗紫 `#1B1240`
- 液体/高光：青色 `#22D3EE`、蓝 `#3B82F6`、粉 `#F472B6`、浅冰蓝 `#E0F2FE`
- 只用邻近色系的蓝紫粉，避免撞色脏掉。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（深海蓝渐变 + 缓慢变形的模糊液团）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字浮在液态画面里：冷白 `#EAF6FF`/浅冰蓝无衬线字（`FONT_FAMILY`）；长句放进深蓝半透明胶质液团或波浪边有机承载块（大圆角/有机 `borderRadius`、冰蓝边缘高光、柔和内阴影），或直接排在水面留白处配青色波浪下划线。
- 承载块边缘可随 `Math.sin(frame / 20)` 轻微变形，但文字本身保持稳定清晰；不要硬直边矩形白卡、细黑描边或玻璃卡片。
- 关键词用青色/粉色小液滴或高光带出，文字随液团融合、拉丝式入场。

**演示图形与动效**：
- 一切边缘都是有机曲线，不要直角和直线：用 SVG `<path>` 的贝塞尔曲线，或 `<div>` 的 `borderRadius` 百分比随 `frame` 连续变化（例如 `48% 52% 60% 40% / 45% 55% 45% 55%` 用 `Math.sin(frame / 20)` 驱动）。
- 液态转场：用 SVG `<clipPath>` 或 `mask` 的波浪路径扫过画面切换场景；路径前沿加 3–5 个不同相位的凸起，不要直线擦除。
- 拉丝与滴落：主液团离开时留一条细颈（较窄的椭圆/路径连接），断裂后用次级液滴延迟 2–3 帧跟随，落地做扁平化 `scaleY` squash。
- 融合感：相近色的大圆叠加、半透明、`filter: blur(12–24px)` 可做柔和水润边缘；不要大面积模糊到看不清内容。
- 缓动前快后慢：`interpolate` 配合 `Easing.out(Easing.cubic)` 或 `Easing.bezier(0.22, 1, 0.36, 1)`；液体是被「甩」出去的，不要匀速。
- 高光：在液团左上角加一小块半透明白/浅冰蓝椭圆高光，增加胶质体积感。
- 图形服务台词：把抽象概念做成汇聚/分流/滴落的液团，不要随机泼墨。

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
