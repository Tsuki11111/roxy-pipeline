# 构图模式：分层堆栈 Layered Stack

**模式 id**：`layered-stack`
**适合**：系统架构分层、技术栈、冰山模型、自底向上的依赖、抽象层级、上下层关系。
**核心**：3–6 层垂直堆叠（或等轴层叠），从底层到顶层逐层搭建；用强调色标出当前讨论层，并让上层与下层发生动作。

**创意提示**：不要只是等宽色条上下排列。把分层做成有想象力的实体结构：等轴测的地层/城市剖面、可拆解的机械塔、悬浮的透明板块、爆炸图、分层蛋糕/洋葱/冰山、由底层向上生长的平台；让当前层抬升、发光、展开或露出内部，上下层之间有连接件/支撑/压力/流动。可用透视、错位和纹理增加层次，但仍要保证每层内容明确、可读，且 3–6 层不溢出安全区。

## 构图骨架（1920×1080）

- 无角色：堆栈 `x=200..1160`，每层宽 860–960、高 100–130、层间距 18–30；右侧说明 `x=1240..1800`。
- 有角色：优先用 `<SafeContent characterSide="left|right">`，其内为 860×780 局部坐标。角色在左时堆栈放局部 `x=0..560`（4 层，每层高 116、间距 14，`y=150/280/410/540`），右侧注释列 `x=590..860`；角色在右镜像。层与层不要压到角色。
- 每层必须包含：图标 `IconBadge` + 层名 `Headline` + 层编号/说明 `Kicker`/`BodyText`；不要只画空色条。可用 `ScenePanel` 作为每层底座（tokens 塑形，不是通用白卡）。
- 底部舞台 `y≥940` 留给字幕（SafeContent 内 y≤780）。

## 元素与母题

- 底层→顶层顺序明确（可自下而上搭建，也可自上而下拆解，按台词决定）；顶层层高/宽度可略大形成层级。
- 当前层高亮：`t.accent` 边框/图标/侧条/文字；其他层用 `t.surface` + `t.line`，保持层次但不抢戏。
- 层间关系：向上箭头/连接线/承重块；说明「上层依赖下层」还是「下层支撑上层」。右侧注释列与每层基线对齐，写清每层用途。
- 母题若被指定：把母题放在某一层表面或作为层间支撑元素，添加 `data-motif="<id>"`。
- 所有颜色来自 tokens；禁止裸 hex、字面量字体与随意字号。

## 动效节奏

- 按 `shot_plan.motion_beats` + `line_timings`：镜头有 ≥2 句时用 `<Sequence from={LINES[i].from}>` 分阶段。
- 第一句：底层从下方/屏幕外滑入（位移 ≥300px），建立基座；第二句：上一层接一层从上方落位或侧面推入（每层间隔 6–10 帧），落位时带短促回弹或机械停靠；第三句：高亮当前层并做轻微呼吸/扫光。
- 每层落位时：右侧说明同步/稍后出现（stagger 4–6 帧），不要文字先于层出现；相邻阶段轮换不同转场。
- 最后一帧（约 92%）整个堆栈与注释列完整可见，不要淡出。

## 黄金示例（手工版标准）

> 示例假设角色在左，`SafeContent characterSide="left"` 提供 860×780 局部坐标；无角色时省略 `characterSide`（宽 1680）。`LINES` 的帧数必须抄自输入 `line_timings` 的真实值（`from=start_frame`、`to=end_frame`）；`line_timings` 只是输入 JSON 数据，不要在 TSX 里直接引用 `line_timings` 变量。

```tsx
import {Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Character} from '../components/Character';
import {
  SafeContent, ScenePanel, Headline, BodyText, Kicker, Tag, IconBadge,
} from '../components/typography';
import type {GlyphName} from '../components/Glyph';
import {enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const LINES = [
  {from: 0, to: 70},
  {from: 70, to: 140},
  {from: 140, to: 196},
];

const LAYERS: {
  name: string; icon: GlyphName; tone: 'accent' | 'accent2' | 'accent3';
  role: string; note: string; y: number;
}[] = [
  {name: '应用层', icon: 'target', tone: 'accent3', role: '规划', note: '决定下一步', y: 150},
  {name: '工具层', icon: 'tool', tone: 'accent2', role: '执行', note: '搜索与计算', y: 280},
  {name: '记忆层', icon: 'db', tone: 'accent', role: '检索', note: '带上上下文', y: 410},
  {name: '模型层', icon: 'brain', tone: 'accent2', role: '理解', note: '理解与生成', y: 540},
];

const LayerCard = ({index, delay, fromTop}: {index: number; delay: number; fromTop: boolean}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const layer = LAYERS[index];
  const enter = sp(frame, fps, delay, 13, 118);
  const activeGlow = 0.85 + Math.sin((frame + index * 9) / 12) * 0.06;
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: layer.y, width: 560, height: 116,
        ...enterStyle(enter, fromTop ? 420 : -420, fromTop ? -180 : 180, 0.86, fromTop ? 4 : -4),
      }}
    >
      <ScenePanel
        x={0} y={0} w={560} h={116} accent={layer.tone}
        style={{boxShadow: layer.tone === 'accent' ? t.shadow : 'none'}}
      >
        <div style={{position: 'absolute', left: 20, top: 30}}>
          <IconBadge name={layer.icon} tone={layer.tone} size={56} iconSize={30} />
        </div>
        <Headline
          size="subtitle"
          style={{position: 'absolute', left: 96, top: 8, width: 340}}
        >
          {layer.name}
        </Headline>
        <Kicker
          tone="inkSoft"
          style={{position: 'absolute', left: 96, top: 78, opacity: activeGlow}}
        >
          LAYER 0{4 - index} · {layer.role}
        </Kicker>
        <div
          style={{
            position: 'absolute', right: 20, top: 28, width: 8, height: 60,
            background: layer.tone === 'accent' ? t.accent : layer.tone === 'accent2' ? t.accent2 : t.accent3,
            opacity: ip(frame, [8, 26], [0, 1]),
          }}
        />
      </ScenePanel>
    </div>
  );
};

const BottomLayers = () => (
  <>
    <LayerCard index={3} delay={0} fromTop={false} />
    <LayerCard index={2} delay={8} fromTop={false} />
  </>
);

const TopLayers = () => (
  <>
    <LayerCard index={1} delay={0} fromTop />
    <LayerCard index={0} delay={8} fromTop />
  </>
);

const NotesColumn = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = sp(frame, fps, 8, 14, 110);
  return (
    <div
      style={{
        position: 'absolute', left: 590, top: 150, width: 270, height: 506,
        ...enterStyle(enter, 340, 0, 0.9, 0),
      }}
    >
      <ScenePanel x={0} y={0} w={270} h={506} tone="surface">
        <Kicker style={{position: 'absolute', left: 20, top: 16}}>
          四层如何协作
        </Kicker>
        {LAYERS.map((layer, index) => (
          <div
            key={layer.name}
            style={{position: 'absolute', left: 20, top: 54 + index * 112, width: 230}}
          >
            <Tag tone={layer.tone} variant="outline" icon={layer.icon}>
              {layer.role}
            </Tag>
            <BodyText size="caption" tone="inkSoft" style={{marginTop: 8}}>
              {layer.note}
            </BodyText>
          </div>
        ))}
      </ScenePanel>
    </div>
  );
};

const HighlightStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const p = sp(frame, fps, 0, 12, 115);
  const glow = 1 + Math.sin(frame / 9) * 0.04;
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: 150, width: 560, height: 116,
        border: `4px solid ${t.accent}`,
        boxSizing: 'border-box',
        transform: `scale(${0.92 + p * 0.08 * glow})`,
        opacity: Math.min(1, p * 1.6),
      }}
    />
  );
};

const FinaleStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = sp(frame, fps, 0, 11, 105);
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: 688,
        ...enterStyle(p, -420, 0, 0.86, -4),
      }}
    >
      <Tag tone="accent" icon="layers">底层能力决定上层表现</Tag>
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
          LAYERED STACK · 从下往上搭
        </Kicker>
        <Headline
          size="headline"
          style={{position: 'absolute', left: 0, top: 46, width: 860}}
        >
          Agent 的四层结构
        </Headline>
        <Sequence from={LINES[0].from}>
          <BottomLayers />
          <NotesColumn />
        </Sequence>
        <Sequence from={LINES[1].from}>
          <TopLayers />
        </Sequence>
        <Sequence from={LINES[2].from}>
          <HighlightStage />
          <FinaleStage />
        </Sequence>
      </SafeContent>
    </Stage>
  );
};
```

## 错误示范

- 只画几条空色条，没有图标/层名/说明；每层内容为空或挤在角落。
- 堆栈压到角色或底部字幕区；注释列与层不对齐、互相重叠。
- 所有层同时出现没有逐层搭建节奏；最后只剩高亮框或整体淡出。
- 多句镜头不用 `<Sequence>`；裸 hex、字面量字体、随意字号会被静态检查打回。
