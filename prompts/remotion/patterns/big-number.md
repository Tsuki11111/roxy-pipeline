# 构图模式：大数字 Big Number

**模式 id**：`big-number`
**适合**：关键统计、倍数、百分比、成本/延迟/规模、一个反直觉数字、量化结论。
**核心**：一个占画面主体的巨大数字/单位 + 2–3 个解释性图形（柱、环、对比条、阵列、人物/图标），让数字有上下文而不是孤零零。

**创意提示**：不要只放大一个数字再配一根普通柱子。把数字变成有冲击力的物理存在：巨大的雕刻/充气/霓虹/印刷数字压在画面里，或作为一个不断膨胀的装置/容器/计量表，配合尺度对比（数字脚下密密麻麻的小图标阵列、被数字压弯或照亮的空间、由小变大的进程）；让解释图形用动态变化（柱子生长、环旋转、阵列点亮、数量级飞跃）把数字的含义「演」出来。撑满内容区、不对称构图、保持安全区与文字层级。

## 构图骨架（1920×1080）

- 无角色：巨数字 `x=140..960, y=200..620`（字号 `hero 216px` 或 `display 132px`），解释图 `x=1080..1780, y=200..850`，语境注释在数字下方 `y=650..880`。
- 有角色：优先用 `<SafeContent characterSide="left|right">`，其内为 860×780 局部坐标。角色在左时：数字面板 `x=0..420, y=140..450`，解释图面板 `x=450..860, y=140..450`，下方整行放读数/结论 `y=480..720`；角色在右镜像。
- 巨数字最多 1 个主数字 + 1 个小注释；不要把 4 个同等大小的数字堆一起。
- 底部舞台 `y≥940` 清空（SafeContent 内 y≤780）。

## 元素与母题

- 主数字：用 `Headline size="display"`（132px）或 `size="hero"`（216px），颜色 `t.accent` 或 `t.ink`；单位用 `BodyText`/`Tag` 略小但清晰。数字滚动必须用 `ip()` 对 0→目标值做确定性插值，最终停在真实值。
- 解释图：至少 3 个元素——10×10 阵列填充、3 根不同高度柱子、进度环、对比条；用真实数值比例，不要随机高度。可用 `ScenePanel` 作为图表底板并填满内容。
- 注释：把数字放回台词语境（「每 100 次」「相比之前」），只使用台词已有事实，不新增数字。
- 母题若指定：把母题放到数字旁或作为统计对象，添加 `data-motif="<id>"`。
- 颜色来自 tokens；禁止裸 hex、字面量字体、随意字号。

## 动效节奏

- 按 `shot_plan.motion_beats` + `line_timings`：镜头有 ≥2 句时用 `<Sequence from={LINES[i].from}>` 分阶段。
- 第一句：主数字从画外冲入/砸落（scale 0.5→1.08→1，位移 ≥300px）并开始 12–24 帧滚动落定；解释图阵列/柱子随进度同步填充。
- 第二句：读数与语境注释从下方/侧面揭示（位移 ≥300px 或 clipPath wipe），强调最关键的对比；第三句：结论标签定格 + 轻微回弹/呼吸。
- 最后一帧（约 92%）主数字、图表、注释完整可见，不要淡出成空屏。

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
  {from: 0, to: 74},
  {from: 74, to: 142},
  {from: 142, to: 196},
];

const MetricStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enterNumber = sp(frame, fps, 0, 12, 130);
  const enterGrid = sp(frame, fps, 6, 14, 115);
  const count = Math.round(ip(frame, [10, 42], [0, 87], EASE_OUT));
  const filled = Math.round(ip(frame, [18, 56], [0, 87], EASE_OUT));
  return (
    <>
      <div
        style={{
          position: 'absolute', left: 0, top: 140, width: 420, height: 310,
          ...enterStyle(enterNumber, -420, 0, 0.55, -5),
        }}
      >
        <ScenePanel x={0} y={0} w={420} h={310} accent="accent">
          <Kicker style={{position: 'absolute', left: 22, top: 14}}>
            SUCCESS RATE
          </Kicker>
          <Headline
            size="display" tone="accent"
            style={{position: 'absolute', left: 18, top: 78, width: 384}}
          >
            {count}%
          </Headline>
          <BodyText
            size="caption" tone="inkSoft"
            style={{position: 'absolute', left: 22, top: 258, width: 376}}
          >
            每 100 次任务，答对 87 次
          </BodyText>
        </ScenePanel>
      </div>
      <div
        style={{
          position: 'absolute', left: 450, top: 140, width: 410, height: 310,
          ...enterStyle(enterGrid, 420, 0, 0.84, 4),
        }}
      >
        <ScenePanel x={0} y={0} w={410} h={310} tone="surface">
          <Kicker style={{position: 'absolute', left: 22, top: 18}}>
            100 次任务
          </Kicker>
          <div
            style={{
              position: 'absolute', left: 88, top: 58, width: 235, height: 235,
              display: 'grid', gridTemplateColumns: 'repeat(10, 19px)',
              gap: 5,
            }}
          >
            {Array.from({length: 100}).map((_, index) => (
              <div
                key={index}
                style={{
                  width: 19, height: 19,
                  background: index < filled ? t.accent : t.line,
                }}
              />
            ))}
          </div>
        </ScenePanel>
      </div>
    </>
  );
};

const ReadoutStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const p = sp(frame, fps, 0, 13, 112);
  const q = sp(frame, fps, 6, 14, 115);
  return (
    <>
      <div
        style={{
          position: 'absolute', left: 0, top: 486,
          ...enterStyle(p, -380, 0, 0.86, -3),
        }}
      >
        <Tag tone="success" icon="check">87 / 100 答对</Tag>
      </div>
      <div
        style={{
          position: 'absolute', left: 0, top: 548, width: 860,
          ...enterStyle(q, 0, 180, 0.9, 0),
        }}
      >
        <BodyText size="lead">
          每 100 次任务，约 87 次答对
        </BodyText>
        <div style={{position: 'absolute', left: 0, top: 68, height: 6, width: 860, background: t.line}}>
          <div
            style={{
              height: 6, width: 860 * ip(frame, [8, 38], [0, 0.87], EASE_OUT),
              background: t.accent,
            }}
          />
        </div>
      </div>
    </>
  );
};

const FinaleStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = sp(frame, fps, 0, 11, 105);
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: 674, width: 860,
        ...enterStyle(p, 0, 160, 0.88, 3),
      }}
    >
      <Tag tone="accent" icon="chart">核心指标：87%</Tag>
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
          KEY METRIC · 一个关键数字
        </Kicker>
        <Headline
          size="headline"
          style={{position: 'absolute', left: 0, top: 46, width: 860}}
        >
          任务成功率
        </Headline>
        <Sequence from={LINES[0].from}>
          <MetricStage />
        </Sequence>
        <Sequence from={LINES[1].from}>
          <ReadoutStage />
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

- 只有一个巨大数字和空白背景，没有解释性图形；或放 4 个同等大小的数字。
- 数字用随机抖动/随机值；必须确定性插值并停在真实值。
- 数字占满全屏压住角色或底部字幕区；注释行与数字重叠。
- 多句镜头不用 `<Sequence>`；裸 hex、字面量字体、随意字号会被静态检查打回。
