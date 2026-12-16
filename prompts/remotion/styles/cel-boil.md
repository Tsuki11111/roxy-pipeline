# 风格：逐帧手绘 / 线条沸腾 Cel Animation & Line Boil

**一句话气质**：奶油纸上的手绘线条每隔几帧轻微抖动「呼吸」，番茄红与阳光黄点缀的温暖手作感。

**配色**：
- 纸底：奶油纸 `#F4ECD8`；浅纸 `#F8F1E0`
- 墨线：`#1E1A16`
- 点缀：番茄红 `#E6533C`、阳光黄 `#F2C14E`、青绿 `#3C7A89`
- 只用 3–4 种颜色，饱和度克制。

**背景与卡片**：
- 背景由 `Stage` 按本风格自动换肤（奶油纸纹 + 手绘感边框 + 极轻微逐帧抖动）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 画面文字统一用 `PaperCard`；PaperCard 会按本风格换肤（奶油纸底、粗细不均的墨色手绘感边框、轻微倾斜、纸张纹理）；按 `card_style` 的 `variant`/`tone`/`transition` 使用，不要用 `style` 覆盖配色。

**演示图形与动效**：
- line boil：让 SVG 路径或元素位置基于 `frame` 做离散、确定性的微小抖动，例如 `const jitter = Math.sin(Math.floor(frame / 2) * 1.7 + index * 2.1) * 1.5`；每 2 帧切换一次抖动相位，线条就会「呼吸」。
- 手绘线条：用 `strokeLinecap="round"`，线宽 2–5px，可叠加一条略微错位的第二层轮廓；不要完美几何渐变和玻璃质感。
- 降帧节奏：动画采样按 12fps 的阶梯感——先用 `const q = Math.floor(frame / 2) * 2` 量化帧号，再喂给 `interpolate`/`spring`；快动作可做 smear 拖影（拉长形状 1–2 帧）。
- 逐帧装饰层：用 SVG 画手绘感的速度线、烟团、水花、火花、星星，错峰出现；这些装饰服务内容，不要抢主体。
- 卡片/图形切换可用「纸张翻动/手绘箭头/烟火拖尾」的动效，幅度按通用规则做足。
- 颜色平涂或半透明叠色，不要复杂渐变；文字保持清晰。

**硬约束**：
- 只用 Remotion 的 `useCurrentFrame`/`interpolate`/`spring`，禁止 `Math.random`、`Date.now`、CSS 动画。
- 保持 Roxy 清晰可辨（有 `character` 时），角色动效按通用规则；卡片与图示避开角色安全区和底部字幕区 y≥940。
- 背景与卡片主题由 `Stage`/`PaperCard` 提供，不要自己重画。
