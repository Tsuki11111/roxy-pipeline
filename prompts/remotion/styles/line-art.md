# 风格：线条动画 Line Art / Line Animation

**一句话气质**：深色底上一条香槟金细线自我描绘、延伸、转折并连成整幅画面，极简高级。

**配色**：
- 底色：午夜蓝黑 `#0B1320`
- 线条/强调：香槟金 `#E9D7A5`
- 文字：暖白 `#F4EFE2`
- 只使用这三种颜色（可调透明度），不要多彩色块。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（午夜蓝黑 + 极淡金色光晕/细框线）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字直接排在留白处：暖白 `#F4EFE2` 细衬线字（`FONT_SERIF`）、字距略宽，标题可用香槟金；用香槟金细线做下划线、引线、生长线框或逐笔描出关键词，文字和线条共享同一种极简笔触。
- 不用实底大面板、多彩色块或粗黑描边；长句分散在图形旁的留白里，保持负空间，不要把小字塞满画面。
- 文字入场用 opacity + 轻微上移/字距展开，配细线描边生长；不要快速弹跳或大幅旋转。

**演示图形与动效**：
- 核心技法是 SVG 描边生长：用 `<path>` + `strokeDasharray`/`strokeDashoffset`，让 `strokeDashoffset` 随 `frame` 从路径总长降到 0；线宽全片恒定 2–4px，`strokeLinecap="round"`，只画必要轮廓。
- 「一笔画」叙事：上一图形的尾线就是下一图形的起线；用一条连续路径串起多个概念，或用同一路径描完后过渡到填充（线转面：描边完成后提高填充透明度）。
- 负空间和留白是风格的一部分：画面元素少而准，不要堆满装饰；给关键图形和文字足够的呼吸空间。
- 虚拟镜头：用 `<g transform={translate(...) scale(...)}>` 缓慢推近/平移跟随正在画的部位；旧线段可降到约 35% 透明度。
- 缓动：转角处略微减速，用 `interpolate(frame, [...], [...], {easing: Easing.inOut(Easing.cubic)})`；不要弹跳过冲。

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
