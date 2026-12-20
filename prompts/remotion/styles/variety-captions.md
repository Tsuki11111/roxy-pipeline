# 风格：综艺花字 Variety Show Kinetic Captions

**一句话气质**：高饱和撞色、粗描边圆体、弹性 pop 入场，配手绘爆炸框/汗滴/闪光的综艺后期包装感。

**配色**：
- 亮色：明黄 `#FFE14D`、玫红 `#FF4D8D`、天蓝 `#35D0FF`、橙 `#FF8A3D`
- 白 `#FFFFFF`、墨黑 `#151515`
- 高饱和撞色，但每段文字必须保持高对比（亮底深字或深字粗白边）。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（明亮渐变 + 彩纸屑/星爆装饰）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字就是综艺花字：粗圆体/黑体（`FONT_FAMILY`），高饱和撞色，粗白/粗墨描边 + 硬投影 + 轻微倾斜或弧形排列；关键词和短句做成弹性 pop 的花字，或放在手绘爆炸框/贴纸标签里，逐字/逐词出现。
- 较长说明拆成 2–3 个短花字块分时出现，不要一整段小字；每屏主色不超过 3 种，保证亮底深字或深字粗白边；不要灰暗低饱和、通用白卡。
- 花字内容和图形配合（箭头、圈注、爆炸框跟随关键词），随时间保持轻微 wiggle。
- 花字随装饰元素一起 pop；切换幅度按通用规则做足。

**演示图形与动效**：
- 弹性 pop 入场：`scale 0 → 1.15 → 1.0` 用 `spring` overshoot 约 8 帧；多个装饰元素逐字/逐个错峰 2 帧出现。
- 情绪化装饰：用 SVG 画放射线爆炸框、汗滴、闪光星、弹簧线、感叹号形装饰；按台词情绪换颜色和形状，但不要遮挡字幕和角色。
- 长时间驻留的元素加轻微 wiggle：`rotate` 用 `Math.sin(frame / 5 + phase) * 2–4°`，保持活性。
- 颜色可随情绪切换（惊讶用玫红/黄、尴尬用天蓝/白、强调用橙色），但同一镜头内主色不超过 3 种；不要用灰暗低饱和色。
- 切换动效幅度要大、节奏欢快：位移/旋转/弹性缩放组合；装饰元素跟随文字一起 pop。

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
