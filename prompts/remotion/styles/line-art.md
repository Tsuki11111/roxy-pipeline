# 风格：线条动画 Line Art / Line Animation

**一句话气质**：深色底上一条香槟金细线自我描绘、延伸、转折并连成整幅画面，极简高级。

**配色**：
- 底色：午夜蓝黑 `#0B1320`
- 线条/强调：香槟金 `#E9D7A5`
- 文字：暖白 `#F4EFE2`
- 只使用这三种颜色（可调透明度），不要多彩色块。

**背景与卡片**：
- 背景由 `Stage` 按本风格自动换肤（午夜蓝黑 + 极淡金色光晕/细框线）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 画面文字统一用 `PaperCard`；PaperCard 会按本风格换肤（深色底、细金线边框、金色衬线标题）；按 `card_style` 的 `variant`/`tone`/`transition` 使用，不要用 `style` 覆盖配色。

**演示图形与动效**：
- 核心技法是 SVG 描边生长：用 `<path>` + `strokeDasharray`/`strokeDashoffset`，让 `strokeDashoffset` 随 `frame` 从路径总长降到 0；线宽全片恒定 2–4px，`strokeLinecap="round"`，只画必要轮廓。
- 「一笔画」叙事：上一图形的尾线就是下一图形的起线；用一条连续路径串起多个概念，或用同一路径描完后过渡到填充（线转面：描边完成后提高填充透明度）。
- 负空间和留白是风格的一部分：画面元素少而准，不要堆满装饰；给关键图形足够的呼吸空间。
- 虚拟镜头：用 `<g transform={translate(...) scale(...)}>` 缓慢推近/平移跟随正在画的部位；旧线段可降到约 35% 透明度。
- 缓动：转角处略微减速，用 `interpolate(frame, [...], [...], {easing: Easing.inOut(Easing.cubic)})`；不要弹跳过冲。
- 文字内容仍放在 `PaperCard`，不要用大段自绘文字。

**硬约束**：
- 只用 Remotion 的 `useCurrentFrame`/`interpolate`/`spring`，禁止 `Math.random`、`Date.now`、CSS 动画。
- 保持 Roxy 清晰可辨（有 `character` 时），角色动效按通用规则；卡片与图示避开角色安全区和底部字幕区 y≥940。
- 背景与卡片主题由 `Stage`/`PaperCard` 提供，不要自己重画。
