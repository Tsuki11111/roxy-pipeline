# 构图模式：对比 / 对照 Comparison

**模式 id**：`comparison`
**适合**：A vs B、新旧方案、错误与正确、前后差异、参数/表格比较、两个相近概念的辨析。
**核心**：左右两极 + 中间关系标记（VS/箭头/天平）；先给全貌，再逐项对照，最后给出结论。

**创意提示**：不要做成两张整齐对称的表格卡片。给 A/B 各自设计鲜明的视觉世界或拟人化主体（冰与火、旧机器与新引擎、龟与火箭、天平两端被压弯的装置），用非对称比重、对角线、撕裂/镜面/窗口分隔、变形或天平倾斜来强化冲突；中间标记可以是天平、断桥、变形轴或光束，而不是一个普通圆点。仍然保持左右对应关系清晰、文字可读、不重叠。

## 构图骨架（1920×1080）

- 无角色：左右两栏占 `x=110..880` 与 `x=1040..1810`，中缝 160px 放 VS/箭头/分隔轴；顶部 `y=100–250` 放标题，主体 `y=280–860`。
- 有角色：优先用 `<SafeContent characterSide="left|right">`，其内为 860×780 局部坐标。角色在左时两栏可并排为局部 `x=0..390` 与 `x=470..860`（中缝 80px 放 64px VS 徽章），或上下对照；角色在右镜像。不要硬塞三列到 600px 里。
- 每栏 3–5 个对应行/维度；行必须对齐（同样的 y 高度），方便观众横向比较；每行用 `IconBadge` 或 `Glyph` + `BodyText`，左右都有内容，禁止空栏。
- 底部舞台 `y≥940` 只留给字幕（SafeContent 内 y≤780）。

## 元素与母题

- 两栏使用同一套几何结构，仅用当前风格的两个强调色（`t.accent` / `t.accent2`）区分，不要彩虹配色。
- 中间元素：`VS` 圆形/斜杠/双向箭头/天平（用 `Tag`、`IconBadge` 或自绘 SVG，颜色来自 tokens），随台词切换突出哪一侧。
- 每行：小图标（优先 `Glyph` / `IconBadge`）+ 短标签/数字/条形图；禁止空单元格。
- 若母题指定，把母题分别放进左右侧并添加 `data-motif="<id>"`，保持造型一致。

## 动效节奏

- 按 `shot_plan.motion_beats` + `line_timings` 分阶段：镜头有 ≥2 句时用 `<Sequence from={LINES[i].from}>`。
- 第一句：左栏先入场（从左/下滑入，位移 ≥300px，scale 0.86→1），标题建立；第二句：右栏入场（从右/上滑入/翻转），形成完整对照；第三句：结论与差异行高亮（错峰 4–6 帧），最后定格保持可见。
- 连续阶段使用不同入场方式（冲入、揭示、翻转、上推、坠落），幅度达标；文字逐行 stagger 4–8 帧。
- 最后一帧（约 92%）两栏与结论必须完整可见，不能只剩一侧或空屏。

## 黄金示例（手工版标准）

> 示例假设角色在左，`SafeContent characterSide="left"` 提供 860×780 局部坐标；无角色时去掉 `Character` 并省略 `characterSide`。`LINES` 的帧数必须抄自输入 `line_timings` 的真实值（`from=start_frame`、`to=end_frame`）；`line_timings` 只是输入 JSON 数据，不要在 TSX 里直接引用 `line_timings` 变量。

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
  {from: 128, to: 190},
];

const ComparePanel = ({
  x, title, subtitle, rows, tone, delay, fromRight,
}: {
  x: number;
  title: string;
  subtitle: string;
  rows: {icon: 'cross' | 'check' | 'warning' | 'flow' | 'brain' | 'target'; label: string}[];
  tone: 'accent2' | 'accent';
  delay: number;
  fromRight: boolean;
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = sp(frame, fps, delay, 13, 112);
  return (
    <div
      style={{
        position: 'absolute', left: x, top: 150, width: 390, height: 470,
        ...enterStyle(enter, fromRight ? 420 : -420, 0, 0.86, fromRight ? 5 : -5),
      }}
    >
      <ScenePanel x={0} y={0} w={390} h={470} accent={tone}>
        <div style={{position: 'absolute', left: 22, top: 22}}>
          <Tag tone={tone} variant="outline">{subtitle}</Tag>
        </div>
        <Headline
          size="subtitle"
          style={{position: 'absolute', left: 22, top: 84, width: 346}}
        >
          {title}
        </Headline>
        {rows.map((row, index) => {
          const rowIn = sp(frame, fps, delay + 10 + index * 5, 14, 120);
          return (
            <div
              key={row.label}
              style={{
                position: 'absolute', left: 22, top: 190 + index * 82,
                width: 346, height: 62, display: 'flex', alignItems: 'center',
                gap: 16, borderBottom: '1px solid rgba(0,0,0,0)',
                ...enterStyle(rowIn, fromRight ? 260 : -260, 0, 0.9, 0),
              }}
            >
              <IconBadge name={row.icon} tone={tone} size={46} iconSize={24} />
              <BodyText size="small" style={{width: 270}}>{row.label}</BodyText>
            </div>
          );
        })}
      </ScenePanel>
    </div>
  );
};

const LeftStage = () => (
  <ComparePanel
    x={0} title="死记硬背" subtitle="旧方式" tone="accent2" delay={0} fromRight={false}
    rows={[
      {icon: 'cross', label: '只会复述原句'},
      {icon: 'warning', label: '换个问法就错'},
      {icon: 'flow', label: '无法解释原因'},
    ]}
  />
);

const RightStage = () => (
  <ComparePanel
    x={470} title="真正理解" subtitle="新方式" tone="accent" delay={0} fromRight
    rows={[
      {icon: 'check', label: '能用自己的话说'},
      {icon: 'brain', label: '会举一反三'},
      {icon: 'target', label: '能迁移到新题'},
    ]}
  />
);

const VsStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const p = sp(frame, fps, 0, 11, 130);
  return (
    <div
      style={{
        position: 'absolute', left: 403, top: 344,
        ...enterStyle(p, 0, -120, 0.5, 8),
      }}
    >
      <IconBadge name="refresh" tone="ink" size={64} iconSize={34} />
      <div style={{position: 'absolute', left: 0, top: 74, width: 64, textAlign: 'center'}}>
        <Kicker tone="inkSoft">VS</Kicker>
      </div>
      <div
        style={{
          position: 'absolute', left: 30, top: -32, width: 2, height: 150,
          background: t.line, opacity: ip(frame, [0, 12], [0, 1], EASE_OUT),
        }}
      />
    </div>
  );
};

const FinaleStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = sp(frame, fps, 0, 12, 105);
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: 694,
        ...enterStyle(p, 0, 180, 0.86, -3),
      }}
    >
      <Tag tone="success" icon="check">理解才能迁移，背答案走不远</Tag>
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
          COMPARE · 两种学习方式
        </Kicker>
        <Headline
          size="headline"
          style={{position: 'absolute', left: 0, top: 46, width: 860}}
        >
          背答案 vs 真理解
        </Headline>
        <Sequence from={LINES[0].from}>
          <LeftStage />
        </Sequence>
        <Sequence from={LINES[1].from}>
          <RightStage />
          <VsStage />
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

- 只有一个栏或一栏空着；行高不对齐，无法横向比较。
- 左栏已入场但右栏没有入场动效，或所有行同时闪；最后只剩一侧或淡出成空屏。
- 用彩虹色区隔左右，或直接裸 hex / 字面量 fontFamily / 随意字号，被静态检查打回。
- 多句镜头未按 `line_timings` 使用 `<Sequence>`；元素压到角色或底部字幕区。
