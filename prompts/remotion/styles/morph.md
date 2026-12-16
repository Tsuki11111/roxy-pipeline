# 风格：形变动画 Morphing / Shape Morph

**一句话气质**：一个图形丝滑连续地变成另一个图形，用形状叙事，干净利落又见功力。

**配色**：
- 底色：暖灰白 `#F4F1EA`
- 主色：珊瑚 `#FF6B4A`、钴蓝 `#2F6BFF`、明黄 `#FFC93C`、绿 `#3BB273`
- 深色轮廓/文字：`#181A2A`
- 平涂大色块，少量同色系深浅变化；不要复杂纹理。

**背景与卡片**：
- 背景由 `Stage` 按本风格自动换肤（暖灰白底 + 缓慢变形的几何色块）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 画面文字统一用 `PaperCard`；PaperCard 会按本风格换肤（干净纸白卡、深墨粗边、圆角、珊瑚强调）；按 `card_style` 的 `variant`/`tone`/`transition` 使用，不要用 `style` 覆盖配色。

**演示图形与动效**：
- 形变实现：优先用 SVG `<path>`，让前后两个形状顶点数一致、首顶点方位对应，再逐顶点 `interpolate`；复杂形状先收敛为中介简单形状（圆/胶囊）再展开，采用 `A → 圆 → B` 两段，每段 8–12 帧。
- 也可以对 CSS `borderRadius` / `clipPath` 做插值，或在 SVG polygon 点数组之间做线性插值；保持形状轮廓连续，不要跳变。
- 形变全程叠加约 10–15% 的 squash & stretch 与轻微旋转，掩盖插值的机械感。
- 缓动中段最快：`Easing.bezier(0.7, 0, 0.3, 1)` 或 `Easing.inOut(Easing.cubic)`；起止各留 3 帧缓冲。
- 用「形变 + 位移 + 旋转」叙事：圆变太阳、方块变手机、箭头变水滴；颜色场可用遮罩 `clipPath` 做硬边 wipe。
- 形变目标要对应台词里的概念，不要无意义地炫技；同一时刻一个主动变形体 + 少量静态陪衬。

**硬约束**：
- 只用 Remotion 的 `useCurrentFrame`/`interpolate`/`spring`，禁止 `Math.random`、`Date.now`、CSS 动画。
- 保持 Roxy 清晰可辨（有 `character` 时），角色动效按通用规则；卡片与图示避开角色安全区和底部字幕区 y≥940。
- 背景与卡片主题由 `Stage`/`PaperCard` 提供，不要自己重画。
