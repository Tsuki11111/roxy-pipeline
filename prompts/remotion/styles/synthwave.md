# 风格：复古合成波 80s Synthwave / VHS / Y2K

**一句话气质**：霓虹紫底、透视网格地平线、日落渐变球、扫描线与镀铬字，80 年代未来主义的复古光效。

**配色**：
- 背景：深紫 `#15002E`、暗紫红 `#2A0845`
- 霓虹：品红 `#FF2BD6`、青 `#00E5FF`、橙 `#FF7A3D`、黄 `#FFE45C`
- 镀铬/文字：冷银 `#D8E4FF`、白 `#FFFFFF`
- 深色底上使用高亮霓虹色；不要用灰暗低饱和色。

**背景与卡片**：
- 背景由 `Stage` 按本风格自动换肤（深紫渐变 + 透视网格滚动 + 条纹日落 + 扫描线）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 画面文字统一用 `PaperCard`；PaperCard 会按本风格换肤（深紫半透明卡、品红霓虹描边与辉光、圆角）；按 `card_style` 的 `variant`/`tone`/`transition` 使用，不要用 `style` 覆盖配色。

**演示图形与动效**：
- 霓虹辉光双层：`textShadow`/`boxShadow` 用近距高亮 + 远距低透明双层（例如 `0 0 6px #00E5FF, 0 0 26px rgba(0,229,255,0.5)`）；描边图形用 `filter: drop-shadow(...)` 叠加辉光。
- 透视网格：用 CSS `transform: perspective(700px) rotateX(60deg)` 的容器 + `repeating-linear-gradient` 画网格线，随 `frame` 平移 `backgroundPositionY` 或 `translateY` 做滚动循环（取模保证无缝）。
- 日落球：圆形 + 线性渐变（黄→橙→品红），下半部叠几条与背景同色的水平条纹模拟复古切割；可加轻微上下浮动。
- 镀铬字/标题（仅用于 `PaperCard` 内部，不要自绘大段文字）：CSS 渐变 + `background-clip: text`；如用 RGB 色偏，复制两层低透明度文字偏移 1–2px，不要影响可读性。
- 扫描线/RGB split 叠层保持克制（透明度 0.08–0.18），不要遮挡文字；glitch 抖动用离散帧量化 `Math.floor(frame / 3) * 3` 做 1–2px 偏移，不要随机跳。
- 造型元素：网格、星、棕榈剪影、霓虹线框图标、Y2K 窗口/光标；用简单几何/线框拼出，服务台词。

**硬约束**：
- 只用 Remotion 的 `useCurrentFrame`/`interpolate`/`spring`，禁止 `Math.random`、`Date.now`、CSS 动画。
- 保持 Roxy 清晰可辨（有 `character` 时），角色动效按通用规则；卡片与图示避开角色安全区和底部字幕区 y≥940。
- 背景与卡片主题由 `Stage`/`PaperCard` 提供，不要自己重画。
