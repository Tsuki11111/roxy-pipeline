# 构图模式：流程管线 Pipeline

**模式 id**：`pipeline`
**适合**：输入→处理→输出、请求链路、Agent 循环、工具调用、步骤拆解、系统内部数据流。
**核心**：3–6 个节点沿一条清晰路径排列，用连线/箭头建立方向；逐个点亮节点，而不是一次全亮。

**创意提示**：不要把画面做成「几个方框 + 箭头」的 PPT 流程图。把流程变成一条有性格的物理生产线或世界：传送带、工厂机器、炼金管道、轨道列车、河流与闸门、数据穿过透明管道时变色/变形；让节点成为有造型的站点/装置，物料或光点沿路径真实移动并触发变化。可用斜向/透视/S 形路径、剖面视角、前后景遮挡创造电影感，但仍要保证节点清晰、3–6 个、可读且不重叠。

## 构图骨架（1920×1080）

- 无角色：横向主链 `x=140..1780, y=350–700`，节点宽 220–300、间距 80–120；标题/结论放上方 `y=120–250` 或下方 `y=770–890`。
- 有角色：优先用 `<SafeContent characterSide="left|right">`，其内为 860×780 局部坐标。角色在左时用 3–4 个节点横排（如 3 个 236px 节点 + 76px 连接间距，`x=0/312/624`，`y=170`，高约 230），或改纵向链 `y=160..860`；角色在右镜像。角色居中时只放左侧 x≤600 或右侧 x≥1320。
- 节点之间用 `Arrow`/`Connector`（`../components/shapes`）连接，连线和节点用同一强调色/线宽；不要用 CSS 画随机线。
- 节点内部必须填满：图标 `IconBadge`/`Glyph` + 标题 `Headline` + 小状态/说明 `BodyText`；禁止空框。主链下方可放一条概率/数据解释面板作为次区。
- 底部舞台 `y≥940` 留给字幕（SafeContent 内 y≤780）。

## 元素与母题

- 3–6 个节点，每个节点对应台词里的一个动作/角色/部件；节点数不要超过 6，超出的用子步骤（节点内脉冲/小徽章）表达。
- 当前激活节点：用 `t.accent` 边框/图标/强调色，其他节点保持 `t.surface` + `t.line`；同一时刻只强调 1–2 个。
- 数据流：沿连接线移动的小圆点/短条，位置由 `frame` 计算，配合节点激活时间；必须确定性，不能用 `Math.random`。
- 母题：若 `shot_plan.motif_ids` 指定，把母题作为某个节点/数据点，添加 `data-motif="<id>"`，造型按 `visual_plan.motifs` 复用。
- 所有颜色来自 tokens，字体现用 typography 组件；禁止裸 hex 与随意字号。

## 动效节奏

- 按 `shot_plan.motion_beats` + `line_timings`：镜头有 ≥2 句时用 `<Sequence from={LINES[i].from}>` 分阶段。
- 第一句：标题 + 前 1–2 个节点从左侧冲入（位移 ≥300px），连接线 `progress` 生长；第二句：后续节点从右侧/上方落入（错峰 6–10 帧），激活高亮切换；第三句：输出/概率面板揭示 + 结论保持。
- 节点点亮时做一次缩放冲击（0.7→1.06→1）或翻转；同一镜头至少两种不同缓动节奏。
- 最后一帧（约 92%）所有节点、连线和结论完整可见，不要淡出成空屏。

## 黄金示例（手工版标准）

> 示例假设角色在左，`SafeContent characterSide="left"` 提供 860×780 局部坐标；无角色时省略 `characterSide`（宽 1680）。`LINES` 的帧数必须抄自输入 `line_timings` 的真实值（`from=start_frame`、`to=end_frame`）；`line_timings` 只是输入 JSON 数据，不要在 TSX 里直接引用 `line_timings` 变量。

```tsx
import {Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Character} from '../components/Character';
import {
  SafeContent, ScenePanel, Headline, BodyText, Kicker, Tag, IconBadge,
} from '../components/typography';
import {Glyph, type GlyphName} from '../components/Glyph';
import {Arrow} from '../components/shapes';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const LINES = [
  {from: 0, to: 64},
  {from: 64, to: 128},
  {from: 128, to: 191},
];

const NODES: {title: string; note: string; icon: GlyphName; tone: 'accent' | 'accent2' | 'accent3'}[] = [
  {title: '输入', note: '一句提问', icon: 'chat', tone: 'accent'},
  {title: '生成', note: '逐个猜词', icon: 'brain', tone: 'accent2'},
  {title: '输出', note: '拼成答案', icon: 'flag', tone: 'accent3'},
];

const FlowNode = ({
  index, delay, enterX,
}: {
  index: number;
  delay: number;
  enterX: number;
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const node = NODES[index];
  const enter = sp(frame, fps, delay, 13, 115);
  const pulse = 1 + Math.sin((frame + index * 14) / 10) * 0.015;
  const x = index * 312;
  return (
    <div
      style={{
        position: 'absolute', left: x, top: 170, width: 236, height: 230,
        ...enterStyle(enter, enterX, 0, 0.82, enterX > 0 ? 5 : -5),
      }}
    >
      <ScenePanel
        x={0} y={0} w={236} h={230} accent={node.tone}
        style={{transform: `scale(${pulse})`}}
      >
        <div style={{position: 'absolute', left: 18, top: 16}}>
          <Kicker tone="inkSoft">STEP 0{index + 1}</Kicker>
        </div>
        <div style={{position: 'absolute', left: 90, top: 46}}>
          <IconBadge name={node.icon} tone={node.tone} size={56} iconSize={30} />
        </div>
        <Headline
          size="subtitle"
          style={{position: 'absolute', left: 0, top: 112, width: 236, textAlign: 'center'}}
        >
          {node.title}
        </Headline>
        <BodyText
          size="caption" tone="inkSoft"
          style={{position: 'absolute', left: 12, top: 182, width: 212, textAlign: 'center'}}
        >
          {node.note}
        </BodyText>
        <div
          style={{
            position: 'absolute', left: 18, top: 28, width: 46, height: 4,
            background: node.tone === 'accent' ? t.accent : node.tone === 'accent2' ? t.accent2 : t.accent3,
          }}
        />
      </ScenePanel>
    </div>
  );
};

const FlowArrow = ({index, delay}: {index: number; delay: number}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const p = sp(frame, fps, delay, 14, 110);
  const progress = ip(frame, [6, 22], [0, 1], EASE_OUT);
  const dotX = 242 + progress * 62;
  return (
    <>
      <Arrow
        x1={242} y1={286} x2={306} y2={286}
        color={index === 0 ? t.accent : t.accent2}
        width={5} progress={progress}
      />
      <div
        style={{
          position: 'absolute', left: dotX - 6, top: 280, width: 12, height: 12,
          background: t.ink, opacity: Math.min(1, p * 1.5),
        }}
      />
    </>
  );
};

const DataPanel = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = sp(frame, fps, 0, 14, 110);
  const rows = [
    {label: '苹果', pct: 62, tone: t.accent},
    {label: '香蕉', pct: 23, tone: t.accent2},
    {label: '汽车', pct: 9, tone: t.accent3},
  ];
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: 436, width: 860, height: 214,
        ...enterStyle(enter, 380, 0, 0.9, 0),
      }}
    >
      <ScenePanel x={0} y={0} w={860} h={214} tone="surface">
        <Kicker style={{position: 'absolute', left: 24, top: 16}}>
          NEXT-TOKEN PROBABILITY
        </Kicker>
        {rows.map((row, index) => {
          const grow = sp(frame, fps, 8 + index * 5, 14, 115);
          return (
            <div
              key={row.label}
              style={{
                position: 'absolute', left: 24, top: 62 + index * 46,
                width: 812, height: 28, display: 'flex', alignItems: 'center', gap: 16,
              }}
            >
              <BodyText size="caption" style={{width: 84}}>{row.label}</BodyText>
              <div style={{width: 520, height: 20, background: t.line, position: 'relative'}}>
                <div
                  style={{
                    position: 'absolute', left: 0, top: 0, height: 20,
                    width: (520 * row.pct) / 62 * grow, background: row.tone,
                  }}
                />
              </div>
              <BodyText size="caption" tone="inkSoft" style={{width: 80}}>
                {Math.round(row.pct * grow)}%
              </BodyText>
            </div>
          );
        })}
      </ScenePanel>
    </div>
  );
};

const FinaleStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = sp(frame, fps, 0, 12, 100);
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: 682, width: 860,
        ...enterStyle(p, 0, 160, 0.88, 3),
      }}
    >
      <Tag tone="accent" icon="spark">答案不是查出来的，是逐词生成的</Tag>
    </div>
  );
};

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = sp(frame, fps, 0, 14, 110);
  const idle = Math.sin(frame / 18) * 7;
  const gesture = sp(frame, fps, LINES[1].from, 12, 90);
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
          PIPELINE · 一次回答的旅程
        </Kicker>
        <Headline
          size="headline"
          style={{position: 'absolute', left: 0, top: 46, width: 860}}
        >
          答案是怎么被猜出来的
        </Headline>
        <Sequence from={LINES[0].from}>
          <FlowNode index={0} delay={0} enterX={-420} />
          <FlowArrow index={0} delay={10} />
          <FlowNode index={1} delay={14} enterX={420} />
        </Sequence>
        <Sequence from={LINES[1].from}>
          <FlowArrow index={1} delay={4} />
          <FlowNode index={2} delay={8} enterX={420} />
        </Sequence>
        <Sequence from={LINES[2].from}>
          <DataPanel />
          <FinaleStage />
        </Sequence>
      </SafeContent>
    </Stage>
  );
};
```

## 错误示范

- 只画一个箭头和两个空框；节点没有图标/标题/说明，或超过 6 个节点堆在一起。
- 所有节点同时出现、没有沿路径激活的顺序；最后只剩一个节点或整体淡出。
- 连线穿过文字/角色；节点压到 `y≥940` 字幕区或角色区。
- 多句镜头不用 `<Sequence>`；直接写裸 hex / 字面量字体 / 随意字号。
