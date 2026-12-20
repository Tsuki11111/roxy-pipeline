# 构图模式：时间线 / 旅程 Timeline Journey

**模式 id**：`timeline-journey`
**适合**：发展历史、版本演进、阶段流程、故事情节推进、学习/使用旅程、从过去到未来。
**核心**：一条明确的时间轴/路径 + 3–5 个里程碑节点 + 移动标记/角色沿轴推进；每个节点对应台词的一段。

**创意提示**：不要画一条直线加几个等距圆点。让时间线成为一条有故事的道路/河流/丝带/轨道/航线，在画面中蜿蜒或穿过不同地貌；镜头沿路径推进，里程碑化作具体地标（沿途建筑、路牌、岛屿、车站、生长的植物），用透视、远近大小、视差和阶段性的色彩/形态变化表现演进。移动标记可以是有性格的小车/光球/纸飞机，逐个点亮节点并保持关键节点清晰可读。

## 构图骨架（1920×1080）

- 无角色：横向时间轴 `x=140..1780, y=520–580`；里程碑交替放上方 `y=170–460` / 下方 `y=630–890`，每个节点含阶段标签 + 图标 + 短说明。
- 有角色：优先用 `<SafeContent characterSide="left|right">`，其内为 860×780 局部坐标。角色在左时常用**纵向时间轴**：轴线 `x=84, y=170..660`，4 个里程碑纵向排列 `y=170/300/430/560`，左侧 `IconBadge` 压在轴上，右侧 `Tag`（年份/阶段）+ `Headline` + `BodyText`；角色在右镜像。横向轴也可用 `x=0..860, y=330`。
- 时间轴：主线 `t.line` + 进度高亮线 `t.accent` + 节点圆/方块；节点间可用短刻度增强节奏。
- 里程碑：每个节点必须有 `Glyph` 图标 + 年份/阶段 + 一行关键词；不要空节点。底部舞台 `y≥940` 留给字幕（SafeContent 内 y≤780）。

## 元素与母题

- 时间轴主线 + 进度高亮线 + 节点；高亮进度随台词阶段推进。
- 里程碑：图标（`IconBadge`/`Glyph`）+ `Tag` 年份/阶段 + `Headline` 关键词 + `BodyText` 一行说明；全部用 tokens 与 typography 组件。
- 移动标记：一个发光圆点/角色小图标沿轴移动，位置由 `frame` 与台词进度计算；必须确定性。
- 母题若指定：把母题作为旅程中的旅人或节点插图，添加 `data-motif="<id>"`，保持造型一致。
- 禁止裸 hex、字面量字体与随意字号。

## 动效节奏

- 按 `shot_plan.motion_beats` + `line_timings`：镜头有 ≥2 句时用 `<Sequence from={LINES[i].from}>` 分阶段。
- 第一句：时间轴从左/上端生长出来（宽度/高度由 0 到 100%，或用 `Rule` 的 `p` 属性），前 1–2 个节点从侧面冲入；第二句：后续节点逐个到达（位移 ≥300px 或 scale 0.7→1.05→1），标签 stagger 4 帧；第三句：终点节点高亮/定格并给结论，保持到镜头结束。
- 节点切换：当前节点用 `t.accent` 高亮，前一个回到常规；不要同时亮所有节点。
- 最后一帧（约 92%）轴线、全部里程碑和结论完整可见。

## 黄金示例（手工版标准）

> 示例假设角色在左，`SafeContent characterSide="left"` 提供 860×780 局部坐标；无角色时省略 `characterSide`（宽 1680）。`LINES` 的帧数必须抄自输入 `line_timings` 的真实值（`from=start_frame`、`to=end_frame`）；`line_timings` 只是输入 JSON 数据，不要在 TSX 里直接引用 `line_timings` 变量。

```tsx
import {Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Character} from '../components/Character';
import {
  SafeContent, Headline, BodyText, Kicker, Tag, IconBadge,
} from '../components/typography';
import type {GlyphName} from '../components/Glyph';
import {enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const LINES = [
  {from: 0, to: 66},
  {from: 66, to: 132},
  {from: 132, to: 196},
];

const STEPS: {
  year: string; title: string; note: string; icon: GlyphName;
  tone: 'accent' | 'accent2' | 'accent3'; y: number;
}[] = [
  {year: '2022', title: '规则系统', note: '人工写死所有规则', icon: 'gear', tone: 'accent2', y: 170},
  {year: '2023', title: '检索增强', note: '先查资料再回答', icon: 'search', tone: 'accent', y: 300},
  {year: '2024', title: '工具调用', note: '会搜索也会计算', icon: 'tool', tone: 'accent3', y: 430},
  {year: '2025', title: '智能体', note: '自己规划并执行', icon: 'target', tone: 'accent', y: 560},
];

const AxisAndFirst = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const grow = ip(frame, [0, 28], [0, 1]);
  const dotY = 198 + ip(frame, [10, 46], [0, 130]);
  return (
    <>
      <div
        style={{
          position: 'absolute', left: 82, top: 170, width: 4, height: 492 * grow,
          background: t.line,
        }}
      />
      <div
        style={{
          position: 'absolute', left: 76, top: dotY - 8, width: 16, height: 16,
          background: t.accent, borderRadius: 8,
          boxShadow: t.shadow,
        }}
      />
      {[0, 1].map((index) => {
        const step = STEPS[index];
        const p = sp(frame, fps, 4 + index * 9, 13, 115);
        return (
          <div key={step.year} style={{position: 'absolute', inset: 0}}>
            <div
              style={{
                position: 'absolute', left: 56, top: step.y + 8,
                ...enterStyle(p, index % 2 === 0 ? -320 : 320, 0, 0.8, index % 2 === 0 ? -4 : 4),
              }}
            >
              <IconBadge name={step.icon} tone={step.tone} size={56} iconSize={30} />
            </div>
            <div
              style={{
                position: 'absolute', left: 140, top: step.y + 8,
                ...enterStyle(p, index % 2 === 0 ? -320 : 320, 0, 0.86, 0),
              }}
            >
              <Tag tone={step.tone} variant="outline">{step.year}</Tag>
            </div>
            <div
              style={{
                position: 'absolute', left: 280, top: step.y - 6, width: 560,
                ...enterStyle(p, 300, 0, 0.9, 0),
              }}
            >
              <Headline size="subtitle">{step.title}</Headline>
              <BodyText size="caption" tone="inkSoft" style={{marginTop: 6}}>
                {step.note}
              </BodyText>
            </div>
          </div>
        );
      })}
    </>
  );
};

const NextSteps = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <>
      {[2, 3].map((index) => {
        const step = STEPS[index];
        const p = sp(frame, fps, (index - 2) * 8, 13, 115);
        return (
          <div key={step.year} style={{position: 'absolute', inset: 0}}>
            <div
              style={{
                position: 'absolute', left: 56, top: step.y + 8,
                ...enterStyle(p, 0, 220, 0.7, 3),
              }}
            >
              <IconBadge name={step.icon} tone={step.tone} size={56} iconSize={30} />
            </div>
            <div
              style={{
                position: 'absolute', left: 140, top: step.y + 8,
                ...enterStyle(p, 0, 220, 0.82, 0),
              }}
            >
              <Tag tone={step.tone} variant="outline">{step.year}</Tag>
            </div>
            <div
              style={{
                position: 'absolute', left: 280, top: step.y - 6, width: 560,
                ...enterStyle(p, 0, 240, 0.9, 0),
              }}
            >
              <Headline size="subtitle">{step.title}</Headline>
              <BodyText size="caption" tone="inkSoft" style={{marginTop: 6}}>
                {step.note}
              </BodyText>
            </div>
          </div>
        );
      })}
    </>
  );
};

const FinaleStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const p = sp(frame, fps, 0, 12, 105);
  return (
    <>
      <div
        style={{
          position: 'absolute', left: 46, top: 558, width: 814, height: 102,
          border: `3px solid ${t.accent}`, boxSizing: 'border-box',
          opacity: ip(frame, [0, 10], [0, 1]),
        }}
      />
      <div
        style={{
          position: 'absolute', left: 140, top: 690,
          ...enterStyle(p, -400, 0, 0.86, -4),
        }}
      >
        <Tag tone="accent" icon="flag">每一步都建立在前一步之上</Tag>
      </div>
    </>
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
          TIMELINE · 一条演进路线
        </Kicker>
        <Headline
          size="headline"
          style={{position: 'absolute', left: 0, top: 46, width: 860}}
        >
          能力是怎么长出来的
        </Headline>
        <Sequence from={LINES[0].from}>
          <AxisAndFirst />
        </Sequence>
        <Sequence from={LINES[1].from}>
          <NextSteps />
        </Sequence>
        <Sequence from={LINES[2].from}>
          <FinaleStage />
        </Sequence>
      </SafeContent>
    </Stage>
  );
};
```

## 错误示范

- 只有一条线和空节点，没有图标/年份/关键词；或节点全部同时亮起没有沿轴推进。
- 时间轴穿过角色身体，或里程碑压到 `y≥940` 字幕区；文字与图标重叠。
- 最后只剩终点点亮，其他节点被卸载导致画面元素少于 4 个或大片留白。
- 多句镜头不用 `<Sequence>`；裸 hex、字面量字体、随意字号会被静态检查打回。
