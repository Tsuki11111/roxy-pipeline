# 构图模式：分栏 / 分屏 Split Panel

**模式 id**：`split-panel`
**适合**：多个并列要点、三类原因、四步清单、维度拆解、产品或方案的多面展示。
**核心**：把画面按清晰网格分成 2–4 个不等/等宽区域，每区一个独立信息单元（图标 + 标题 + 图形/短句），用分隔线/留白/材质区隔而不是通用卡片。

**创意提示**：不要做成整齐的宫格卡片。让每个分区成为一个小世界或舞台切片：用撕裂、拉开的空间、窗框、镜面、幕布、光束边界或不规则拼块分隔，大小与形状可不对称；每个分区里设计一个 mini hero 视觉（立体小装置、场景、动态图形、拟人角色），跨区元素可以呼应或流动（一根线/光带/物件穿过分区）。分隔仍要清楚、每区内容填满、文字可读且不重叠。

## 构图骨架（1920×1080）

- 无角色：可用「1 大 + 2 小」非对称布局：左大区 `x=100..900, y=150..880`，右两点上下分布 `x=980..1820, y=150..500` / `y=540..890`；或 3 等宽列 `x=100..620/700..1220/1300..1820, y=180..860`。
- 有角色：优先用 `<SafeContent characterSide="left|right">`，其内为 860×780 局部坐标。角色在左时：大区 `x=0..420, y=150..690`（420×540），右侧两块 `x=445..860, y=150..410` 与 `y=430..690`；角色在右镜像。放不下就改 2 栏/纵向。
- 分栏之间用 `t.line` 细线、留白或风格原生材质分隔；用 `ScenePanel` 作为分栏底板时必须保持 tokens 塑形，不要把每栏做成通用白底圆角卡片。
- 每栏必须填满：图标（`IconBadge`/`Glyph`）+ 标题（`Headline`）+ 短说明（`BodyText`）+ 一个小图形（迷你柱/环/词块/流程）；禁止空栏。底部舞台 `y≥940` 留给字幕（SafeContent 内 y≤780）。

## 元素与母题

- 2–4 栏，每栏对应台词里的一个并列要点；优先用 `t.accent` / `t.accent2` / `t.accent3` 做小面积区分，主色保持统一。
- 栏内图形要有变化：不要每栏都画同一个圆图标；可用不同 `Glyph`/`IconBadge`、不同迷你图（柱/进度/连线/词块）。
- 若母题指定：放在某栏的主体位置或作为连接多栏的线索，添加 `data-motif="<id>"`。
- 全部文字用 typography 组件与 tokens；禁止裸 hex、字面量字体与随意字号。

## 动效节奏

- 按 `shot_plan.motion_beats` + `line_timings`：镜头有 ≥2 句时用 `<Sequence from={LINES[i].from}>` 分阶段。
- 第一句：大区（或第一栏）从下方/侧面入场（位移 ≥300px，scale 0.86→1），标题先出现；第二句：右上/第二栏从右侧/上方推入（错峰 6–10 帧），栏内图形延迟 4–6 帧跟进；第三句：剩余栏揭示 + 当前讲解栏点亮/结论，最后所有栏保持可见。
- 当前讲解栏用 `t.accent` 边框/图标点亮，其他栏稍降对比但保持可读；连续阶段轮换入场方式。
- 最后一帧（约 92%）所有分栏与结论完整可见，不要只剩一栏或空屏。

## 黄金示例（手工版标准）

> 示例假设角色在左，`SafeContent characterSide="left"` 提供 860×780 局部坐标；无角色时省略 `characterSide`（宽 1680）。`LINES` 的帧数必须抄自输入 `line_timings` 的真实值（`from=start_frame`、`to=end_frame`）；`line_timings` 只是输入 JSON 数据，不要在 TSX 里直接引用 `line_timings` 变量。

```tsx
import {Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Character} from '../components/Character';
import {
  SafeContent, ScenePanel, Headline, BodyText, Kicker, Tag, IconBadge,
} from '../components/typography';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const LINES = [
  {from: 0, to: 64},
  {from: 64, to: 128},
  {from: 128, to: 196},
];

const BigPanel = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = sp(frame, fps, 0, 13, 112);
  const bars = [
    {label: '北京', share: 0.62, tone: t.accent},
    {label: '上海', share: 0.24, tone: t.accent2},
    {label: '巴黎', share: 0.14, tone: t.accent3},
  ];
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: 150, width: 420, height: 540,
        ...enterStyle(enter, -440, 0, 0.86, -4),
      }}
    >
      <ScenePanel x={0} y={0} w={420} h={540} accent="accent">
        <Kicker style={{position: 'absolute', left: 24, top: 20}}>
          01 · 训练目标
        </Kicker>
        <Headline
          size="headline"
          style={{position: 'absolute', left: 24, top: 54, width: 372}}
        >
          只学接话
        </Headline>
        <BodyText
          size="body" tone="inkSoft"
          style={{position: 'absolute', left: 24, top: 152, width: 372}}
        >
          训练时只让模型猜下一个词，不检查真假
        </BodyText>
        <Kicker style={{position: 'absolute', left: 24, top: 286}}>
          下一步预测
        </Kicker>
        {bars.map((bar, index) => {
          const grow = sp(frame, fps, 14 + index * 6, 14, 115);
          return (
            <div
              key={bar.label}
              style={{
                position: 'absolute', left: 24, top: 326 + index * 36,
                display: 'flex', alignItems: 'center', gap: 12,
              }}
            >
              <BodyText size="caption" style={{width: 84}}>{bar.label}</BodyText>
              <div style={{width: 180, height: 18, background: t.line}}>
                <div
                  style={{
                    width: 180 * bar.share * grow, height: 18, background: bar.tone,
                  }}
                />
              </div>
              <BodyText size="caption" tone="inkSoft" style={{width: 56}}>
                {Math.round(bar.share * 100 * grow)}%
              </BodyText>
            </div>
          );
        })}
        <Tag
          tone="accent" variant="outline" icon="warning"
          style={{position: 'absolute', left: 24, top: 462}}
        >
          看起来合理 ≠ 真的正确
        </Tag>
      </ScenePanel>
    </div>
  );
};

const TopRightPanel = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = sp(frame, fps, 0, 13, 112);
  return (
    <div
      style={{
        position: 'absolute', left: 445, top: 150, width: 415, height: 260,
        ...enterStyle(enter, 440, 0, 0.84, 4),
      }}
    >
      <ScenePanel x={0} y={0} w={415} h={260} accent="accent2">
        <Kicker style={{position: 'absolute', left: 24, top: 18}}>
          02 · 训练数据
        </Kicker>
        <div style={{position: 'absolute', left: 24, top: 60}}>
          <IconBadge name="book" tone="accent2" size={56} iconSize={30} />
        </div>
        <Headline
          size="subtitle"
          style={{position: 'absolute', left: 96, top: 56, width: 296}}
        >
          模仿语气
        </Headline>
        <BodyText
          size="small" tone="inkSoft"
          style={{position: 'absolute', left: 24, top: 134, width: 367}}
        >
          学到的是表达套路，不是事实核查
        </BodyText>
        <div
          style={{
            position: 'absolute', left: 24, top: 222, width: 367, height: 6,
            background: t.line, opacity: ip(frame, [4, 20], [0, 1], EASE_OUT),
          }}
        />
      </ScenePanel>
    </div>
  );
};

const BottomRightPanel = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = sp(frame, fps, 0, 13, 112);
  const p = sp(frame, fps, 6, 13, 115);
  const t = useEpisodeStyle().tokens;
  return (
    <div
      style={{
        position: 'absolute', left: 445, top: 430, width: 415, height: 260,
        ...enterStyle(enter, 0, 220, 0.84, 3),
      }}
    >
      <ScenePanel x={0} y={0} w={415} h={260} accent="accent3">
        <Kicker style={{position: 'absolute', left: 24, top: 18}}>
          03 · 概率采样
        </Kicker>
        <div style={{position: 'absolute', left: 24, top: 60}}>
          <IconBadge name="chart" tone="accent3" size={56} iconSize={30} />
        </div>
        <Headline
          size="subtitle"
          style={{position: 'absolute', left: 96, top: 56, width: 296}}
        >
          顺口就输出
        </Headline>
        <BodyText
          size="small" tone="inkSoft"
          style={{position: 'absolute', left: 24, top: 134, width: 367}}
        >
          概率高的词被选中，答案自然听起来流畅
        </BodyText>
        <div
          style={{
            position: 'absolute', left: 24, top: 224, display: 'flex', gap: 8,
            ...enterStyle(p, 0, 80, 0.8, 0),
          }}
        >
          {[0, 1, 2, 3, 4].map((index) => (
            <div
              key={index}
              style={{
                width: 42, height: 14,
                background: t.accent3, opacity: index === 2 ? 1 : 0.35,
              }}
            />
          ))}
        </div>
      </ScenePanel>
    </div>
  );
};

const FinaleStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = sp(frame, fps, 0, 11, 105);
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: 706,
        ...enterStyle(p, 0, 160, 0.88, 2),
      }}
    >
      <Tag tone="accent" icon="warning">三个原因叠在一起，就会一本正经地胡说</Tag>
    </div>
  );
};

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = sp(frame, fps, 0, 14, 110);
  const idle = Math.sin(frame / 18) * 7;
  const gesture = sp(frame, fps, LINES[2].from, 12, 90);
  return (
    <Stage>
      <Character
        src="assets/character.png"
        side="left"
        height={1000}
        offsetX={(1 - enter) * -460 + idle + gesture * 28}
        opacity={Math.min(1, enter * 1.6)}
        scale={0.94 + enter * 0.06 + gesture * 0.02}
        rotate={(1 - enter) * -2}
      />
      <SafeContent characterSide="left">
        <Kicker style={{position: 'absolute', left: 0, top: 0}}>
          SPLIT PANEL · 三个原因
        </Kicker>
        <Headline
          size="headline"
          style={{position: 'absolute', left: 0, top: 46, width: 860}}
        >
          为什么会一本正经胡说
        </Headline>
        <Sequence from={LINES[0].from}>
          <BigPanel />
        </Sequence>
        <Sequence from={LINES[1].from}>
          <TopRightPanel />
        </Sequence>
        <Sequence from={LINES[2].from}>
          <BottomRightPanel />
          <FinaleStage />
        </Sequence>
      </SafeContent>
    </Stage>
  );
};
```

## 错误示范

- 一栏空着或只有图标没有内容；各栏做成同一张通用白色圆角卡片。
- 所有栏同时出现，没有按台词点亮；最后只剩一栏或整体淡出。
- 栏间没有留白/对齐，文字互相重叠或压到角色、底部字幕区。
- 多句镜头不用 `<Sequence>`；裸 hex、字面量字体、随意字号会被静态检查打回。
