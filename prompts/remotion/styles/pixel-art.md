# 风格：像素风 Pixel Art / 8-bit

**一句话气质**：大颗粒像素、有限色板、阶梯帧率精灵与抖动渐变，复古游戏机的 8-bit 美学。

**配色**（限定 10 色，不要超出）：
- 深空蓝 `#0B1026`、暗蓝 `#1D2B53`、紫红 `#7E2553`
- 红 `#FF004D`、橙 `#FFA300`、黄 `#FFEC27`、绿 `#00E436`、天蓝 `#29ADFF`
- 灰紫 `#83769C`、米白 `#FFF1E8`

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（深空蓝像素天空 + 抖动星点 + 底部像素地面 + 轻扫描线）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字是像素字：限定色板内的米白/黄/天蓝，等宽像素感粗字（`FONT_MONO`），字号取 8 的倍数、整像素对齐；直接排在深空蓝底，或放进直角像素面板/对话框（4px 像素边、硬偏移阴影 `8px 8px 0 #000`、无圆角无模糊）。
- 关键词用黄色/红色/天蓝像素高亮块；文字逐字阶梯帧出现（`Math.floor(frame / 2)` 量化）；不要抗锯齿圆角、渐变、柔和阴影、通用白卡。
- 长句拆成 2–4 行放在像素对话框里，分时显示；对话框属于本风格的原生 UI，要和角色/像素场景共用同一边框和色板。

**演示图形与动效**：
- 像素精灵用代码数组生成：用 `Array.from` 把矩形色块排成像素格（例如 16×16 或 24×24 网格），每个色块是一个绝对定位的 `<div>` 或 SVG `<rect>`，禁用模糊/圆角/抗锯齿曲线。
- 所有元素 `imageRendering: 'pixelated'`；缩放保持整数倍，边缘硬切，不要用平滑缩放和渐变（抖动用棋盘格或重复条纹图案模拟）。
- 阶梯帧率：动画用 `const q = Math.floor(frame / 2) * 2` 量化为约 10–12fps 的步进；位移只用整像素，不要平滑插值到亚像素。
- 视差卷轴：远、中、近三层不同速度整像素平移（`Math.floor(frame * speed) % period`）；地面/背景循环无缝。
- 角色/物件动作做精灵帧切换（跑动 6–8 帧、呼吸 2–4 帧），可以用少量不同矩形组合做帧变体。
- 配色只用上面的限定色；可以加 CRT 扫描线（低透明度重复条纹），不要破坏文字可读性。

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
