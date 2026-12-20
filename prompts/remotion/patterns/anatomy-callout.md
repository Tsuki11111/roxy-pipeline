# 构图模式：解剖标注 Anatomy Callout

**模式 id**：`anatomy-callout`
**适合**：拆解一个系统/装置/概念的内部组成、部件命名、结构说明、是什么/由什么构成、技术内部原理。
**核心**：中间一个清晰的主体结构图 + 四周 3–5 条引出线标注部件；逐条讲解，标注与主体对应位置不重叠。

**创意提示**：不要画一个普通方框再拉几条线。把被拆解的对象设计成有想象力的剖面/爆炸图/透明机械/带骨骼的装置/悬浮的解构体，让部件在讲解时分离、旋转、发光、露出内部纹理；主体可以有透视和层次，标注线像机械连杆、光束或手绘引线一样生长到对应部件。主体仍是视觉中心，标注与引出线清晰不交叉，所有内容留在安全区。

## 构图骨架（1920×1080）

- 无角色：主体结构图居中 `x=600..1320, y=200..800`；标注分布左右两侧：左侧 `x=80..520`，右侧 `x=1400..1840`，各 2–3 条；避免压字幕。
- 有角色：优先用 `<SafeContent characterSide="left|right">`，其内为 860×780 局部坐标。角色在左时：主体面板 `x=250..610, y=170..600`（宽 360、高 430），左侧标注 `x=0..215`（2 条，如 `y=210/430`），右侧标注 `x=645..860`（1 条，如 `y=240`）；短引出线连接主体与标注，不穿过文字；角色在右镜像。
- 每条标注：短标签（`Tag` 2–6 字）+ 可选 1 行说明（`BodyText caption`）；引出线用 `Connector`/`Arrow` 或 SVG path，线不能穿过其他文字。
- 底部舞台 `y≥940` 留给字幕（SafeContent 内 y≤780）。

## 元素与母题

- 主体：由 3–8 个 SVG/几何部件组成（不是单个圆/方块），每个部件有可辨认的位置与强调色；可用 `ScenePanel` 作底板 + 内嵌 SVG，全部用 `t.*` tokens 上色；主题可以是机器、大脑、网络节点、应用窗口等与内容准确的结构。
- 部件高亮：讲解到某部件时，该部件填充/描边 `t.accent`，对应标注同步点亮；其他部件保持基础色 `t.surface`/`t.line`。
- 标注文字：全部用 typography 组件与 tokens，按当前风格原生材质小面积承载；禁止统一白卡。
- 母题若指定：把母题作为主体的一部分或核心部件，添加 `data-motif="<id>"`，造型与全片一致。
- 禁止裸 hex、字面量字体与随意字号。

## 动效节奏

- 按 `shot_plan.motion_beats` + `line_timings`：镜头有 ≥2 句时用 `<Sequence from={LINES[i].from}>` 分阶段。
- 第一句：主体从中心放大/从侧面滑入（scale 0.7→1.04→1 或位移 ≥300px），先建立整体；第二句：第一批标注（引出线从 `progress 0→1` 生长，再弹出 `Tag`/说明，stagger 4–6 帧）与部件点亮；第三句：其余标注 + 最后一次整体高亮 + 结论，全部保持完整可见。
- 同一镜头的标注不要同时全部出现；连续阶段轮换转场方式。
- 最后一帧（约 92%）主体、所有标注、引出线与结论完整可见，不要清空。

## 黄金示例（手工版标准）

> 示例假设角色在左，`SafeContent characterSide="left"` 提供 860×780 局部坐标；无角色时省略 `characterSide`（宽 1680）。`LINES` 的帧数必须抄自输入 `line_timings` 的真实值（`from=start_frame`、`to=end_frame`）；`line_timings` 只是输入 JSON 数据，不要在 TSX 里直接引用 `line_timings` 变量。

```tsx
import {Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Character} from '../components/Character';
import {
  SafeContent, ScenePanel, Headline, BodyText, Kicker, Tag,
} from '../components/typography';
import {Connector} from '../components/shapes';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const LINES = [
  {from: 0, to: 64},
  {from: 64, to: 128},
  {from: 128, to: 196},
];

const AnatomyBody = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = sp(frame, fps, 0, 12, 120);
  const pulse = 0.94 + Math.sin(frame / 12) * 0.04;
  return (
    <div
      style={{
        position: 'absolute', left: 250, top: 170, width: 360, height: 430,
        ...enterStyle(enter, 0, 160, 0.68, -3),
      }}
    >
      <ScenePanel x={0} y={0} w={360} h={430} tone="surface">
        <Kicker style={{position: 'absolute', left: 16, top: 12}}>
          INSIDE A LANGUAGE MODEL
        </Kicker>
        <svg
          viewBox="0 0 360 370"
          style={{position: 'absolute', left: 0, top: 44, width: 360, height: 370}}
        >
          {[0, 1, 2].map((index) => (
            <rect
              key={`in-${index}`}
              x={35 + index * 102} y={24} width={80} height={54} rx={t.radius / 2}
              fill={[t.accent, t.accent2, t.accent3][index]}
              opacity={index === 0 ? pulse : 0.8}
            />
          ))}
          {[0, 1, 2, 3].map((index) => (
            <g key={`node-${index}`}>
              <line
                x1={75 + index * 70} y1={82} x2={75 + index * 70} y2={142}
                stroke={t.inkSoft} strokeWidth={2}
              />
              <circle
                cx={75 + index * 70} cy={166} r={30}
                fill={t.surface} stroke={t.line} strokeWidth={t.borderWidth}
              />
              <circle
                cx={75 + index * 70} cy={166} r={12}
                fill={index === 1 ? t.accent : t.accent2}
                opacity={index === 1 ? pulse : 0.85}
              />
            </g>
          ))}
          {[0, 1, 2].map((index) => (
            <line
              key={`wire-${index}`}
              x1={75 + index * 70} y1={202} x2={85 + index * 70} y2={264}
              stroke={t.inkSoft} strokeWidth={2}
            />
          ))}
          {[0, 1, 2].map((index) => (
            <rect
              key={`out-${index}`}
              x={60} y={272 + index * 30} width={[220, 150, 90][index]} height={18}
              fill={[t.accent, t.accent2, t.accent3][index]}
              opacity={0.9}
            />
          ))}
          <rect
            x={20} y={8} width={320} height={340}
            fill="none" stroke={t.line} strokeWidth={1.5} strokeDasharray="6 8"
          />
        </svg>
      </ScenePanel>
    </div>
  );
};

const Callout = ({
  x, y, fromRight, width, title, note, icon, tone, progressFrom,
}: {
  x: number; y: number; fromRight: boolean; width: number;
  title: string; note: string;
  icon: 'chat' | 'network' | 'play';
  tone: 'accent' | 'accent2' | 'accent3';
  progressFrom: {x1: number; y1: number; x2: number; y2: number};
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const p = sp(frame, fps, 2, 13, 115);
  const lineProgress = ip(frame, [0, 16], [0, 1], EASE_OUT);
  return (
    <>
      <Connector
        x1={progressFrom.x1} y1={progressFrom.y1}
        x2={progressFrom.x2} y2={progressFrom.y2}
        color={tone === 'accent' ? t.accent : tone === 'accent2' ? t.accent2 : t.accent3}
        width={4} progress={lineProgress}
      />
      <div
        style={{
          position: 'absolute', left: x, top: y, width,
          ...enterStyle(p, fromRight ? 260 : -260, 0, 0.86, 0),
        }}
      >
        <Tag tone={tone} variant="outline" icon={icon}>{title}</Tag>
        <BodyText size="caption" tone="inkSoft" style={{marginTop: 10}}>
          {note}
        </BodyText>
      </div>
    </>
  );
};

const FirstCallouts = () => (
  <>
    <Callout
      x={0} y={212} fromRight={false} width={215}
      title="输入层" note="把文字变成向量" icon="chat" tone="accent"
      progressFrom={{x1: 250, y1: 238, x2: 218, y2: 238}}
    />
    <Callout
      x={645} y={240} fromRight width={215}
      title="注意力" note="找词与词的关系" icon="network" tone="accent2"
      progressFrom={{x1: 610, y1: 266, x2: 642, y2: 266}}
    />
  </>
);

const SecondCallout = () => (
  <Callout
    x={0} y={432} fromRight={false} width={215}
    title="输出层" note="逐词预测下一个" icon="play" tone="accent3"
    progressFrom={{x1: 250, y1: 458, x2: 218, y2: 458}}
  />
);

const FinaleStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const p = sp(frame, fps, 0, 12, 102);
  return (
    <>
      <div
        style={{
          position: 'absolute', left: 250, top: 170, width: 360, height: 430,
          border: `3px solid ${t.accent2}`, boxSizing: 'border-box',
          opacity: ip(frame, [0, 12], [0, 1]),
        }}
      />
      <div
        style={{
          position: 'absolute', left: 0, top: 690, width: 860,
          ...enterStyle(p, 0, 180, 0.88, 2),
        }}
      >
        <Tag tone="accent" icon="layers">看懂结构，才能看懂它为什么出错</Tag>
      </div>
    </>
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
          ANATOMY · 拆开看看
        </Kicker>
        <Headline
          size="headline"
          style={{position: 'absolute', left: 0, top: 46, width: 860}}
        >
          它由哪几部分组成
        </Headline>
        <Sequence from={LINES[0].from}>
          <AnatomyBody />
        </Sequence>
        <Sequence from={LINES[1].from}>
          <FirstCallouts />
        </Sequence>
        <Sequence from={LINES[2].from}>
          <SecondCallout />
          <FinaleStage />
        </Sequence>
      </SafeContent>
    </Stage>
  );
};
```

## 错误示范

- 主体只有一个圆/方块；标注没有引出线或引出线穿过文字，标签互相重叠。
- 所有标注同时亮起；最后把主体或标注卸载导致画面空掉。
- 标注/主体压到角色或 `y≥940` 字幕区；用通用白卡包住标注。
- 多句镜头不用 `<Sequence>`；裸 hex、字面量字体、随意字号会被静态检查打回。
