# 风格：逐帧手绘 / 线条沸腾 Cel Animation & Line Boil

**一句话气质**：奶油纸上的手绘线条每隔几帧轻微抖动「呼吸」，番茄红与阳光黄点缀的温暖手作感。

**配色**：
- 纸底：奶油纸 `#F4ECD8`；浅纸 `#F8F1E0`
- 墨线：`#1E1A16`
- 点缀：番茄红 `#E6533C`、阳光黄 `#F2C14E`、青绿 `#3C7A89`
- 只用 3–4 种颜色，饱和度克制。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（奶油纸纹 + 手绘感边框 + 极轻微逐帧抖动）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字是手绘字：深墨 `#1E1A16` 手写感衬线/圆体（`FONT_SERIF` 或 `FONT_FAMILY`），直接写在奶油纸面或手撕纸片上；纸片用粗细不均、边角不规则的墨线边框，轻微旋转并带纸纹。
- 关键词用番茄红/阳光黄手绘圈注、下划线或箭头标出；文字和边框每 2 帧做确定性微小抖动（line boil），像逐帧画出来的；不要规整平滑的现代卡片、渐变或玻璃质感。
- 长句拆成 2–4 行直接排在纸面，或用一张手绘纸片分时呈现；不要缩成关键词。

**演示图形与动效**：
- line boil：让 SVG 路径或元素位置基于 `frame` 做离散、确定性的微小抖动，例如 `const jitter = Math.sin(Math.floor(frame / 2) * 1.7 + index * 2.1) * 1.5`；每 2 帧切换一次抖动相位，线条就会「呼吸」。
- 手绘线条：用 `strokeLinecap="round"`，线宽 2–5px，可叠加一条略微错位的第二层轮廓；不要完美几何渐变和玻璃质感。
- 降帧节奏：动画采样按 12fps 的阶梯感——先用 `const q = Math.floor(frame / 2) * 2` 量化帧号，再喂给 `interpolate`/`spring`；快动作可做 smear 拖影（拉长形状 1–2 帧）。
- 逐帧装饰层：用 SVG 画手绘感的速度线、烟团、水花、火花、星星，错峰出现；这些装饰服务内容，不要抢主体。
- 文字/图形切换可用「纸张翻动/手绘箭头/烟火拖尾」的动效，幅度按通用规则做足；文字逐行出现时保持阶梯帧感。
- 颜色平涂或半透明叠色，不要复杂渐变；文字保持清晰。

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
