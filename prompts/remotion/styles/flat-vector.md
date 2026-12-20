# 风格：扁平矢量动画 Flat / Vector 2D Motion Graphics

**一句话气质**：纯色大色块、几何化角色与场景、无渐变、弹性入退场的现代 MG 解释视频。

**配色**：
- 底色：奶油白 `#FFF6E9`
- 主色：群青 `#2B2BFF`、珊瑚 `#FF5A4E`、向日葵黄 `#FFC62B`、薄荷绿 `#2EE6A8`
- 深色文字/描边：墨色 `#151433`
- 只使用这些高饱和纯色（可调透明度），不要渐变、不要写实纹理。

**背景与文字**：
- 背景由 `Stage` 按本风格自动换肤（奶油白底 + 扁平大色块/圆/几何形）；不要传 `bg`/`floor`，不要自己铺满屏背景。
- 文字作为构图的纯色色块：大号粗无衬线字（`FONT_FAMILY`）用墨色 `#151433` 直接排在奶油底上，或放进群青/珊瑚/向日葵黄/薄荷绿的矩形、胶囊、圆形色块中用米白/墨色字保证对比；关键词配粗墨描边或硬偏移投影（无模糊）。
- 文字块和图形用同一套硬边几何语言：直角或统一圆角、硬投影 `boxShadow: '8px 8px 0 #151433'`、无渐变、无柔光、无毛玻璃；不要通用白底圆角浮卡。
- 长句拆成 2–4 行短句，与几何图形一起排版；不要缩成关键词。

**演示图形与动效**：
- 所有图形用纯色几何形状：圆、矩形、胶囊、三角、圆角块；禁止渐变、柔和阴影、霓虹、发光；阴影只用硬偏移色块（`boxShadow` 无模糊）。
- 图形要像矢量图标：用简单几何拼出物件（太阳、窗口、图表、流程节点、箭头），大色块撞色；同一时刻只让一个主体做大幅动作。
- 弹性动效是灵魂：`spring({frame, fps, config: {damping: 9–12, stiffness: 120–170}})` 制造 overshoot；入场用「预备—冲出—回弹」三段式，可叠加 `scaleX/scaleY` 约 10% 的 squash & stretch。
- 元素错峰入场（stagger 2–4 帧）：循环生成一组图形时，每个延迟 `index * 2–4` 帧；文字逐行 stagger。
- 转场用色块擦除（`clipPath`/SVG 圆形或斜切色块）或元素飞出带动整场切换；不要淡入淡出当唯一转场。
- 图表/流程变化要有「弹出—回弹—定格」，不要只是静态摆放。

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
