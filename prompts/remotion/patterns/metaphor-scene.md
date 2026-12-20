# 构图模式：隐喻场景 Metaphor Scene

**模式 id**：`metaphor-scene`
**适合**：把抽象概念演成一个可看懂的小场景、角色演示、开场引入、需要情绪和记忆点的解释镜头。
**核心**：一个主体物件/场景 + 2–4 个辅助元素 + 角色或视角动作，让观众先「看见」再「听懂」。

**创意提示**：骨架和黄金示例是质量下限，不是照抄模板。把抽象概念真正变成一个有想象力的微缩世界或物理装置（会吞数据的怪兽、会折叠的纸桥、漏沙的时钟机器等），用一个占主导的 hero 主体配合夸张尺度、倾斜视角、前后景层次和清晰的动作变化来演台词；不要只是「图标 + 几个标签 + 一条箭头」。主体造型用 SVG path/渐变/纹理/数组自绘，细节围绕概念，同时守住安全区与探针规则。

## 构图骨架（1920×1080）

- 有角色时：角色占屏幕一侧（默认 320–620px 宽），所有图形/文字放在另一侧安全区；优先用 `<SafeContent characterSide="left|right">`，其内部是 860×780 局部坐标（舞台 x=900..1760 或 x=120..980，y=120..900）。
- 无角色时：`<SafeContent>` 默认 x=120..1800 宽 1680；主体放左侧/中部（局部 x=80..760），右侧留给 2–4 行短文字或图例。
- 底部舞台 y≥940 留给 Python 字幕，不放任何内容；SafeContent 内 y≤780。
- 场景由 3 层组成：① 主体装置/角色动作（主区 45–65%）② 场景道具/辅助元素（次区）③ 注释文字与指示线（注释区）。层次清楚，不要所有东西同一大小。

## 元素与母题

- 主体：1 个大物件/装置（占内容区 45%–65%），用 SVG 路径、几何形、`Glyph` 或 `ScenePanel` 表达；不要伪造照片级细节。
- 辅助：2–4 个小元素（箭头、齿轮、云、节点、符号），服务台词的因果或动作。
- 文字：优先 `Kicker`（眉题）+ `Headline`（主标题）+ `BodyText`（注释）/`Tag`（短标签）；用 tokens 字体与颜色，按当前风格指南加原生材质（纸面下划线、贴纸边、手绘描边等）。不得扩写原文。
- 母题：若 `visual_plan.motifs` 或 `shot_plan.motif_ids` 出现，把母题当作场景中的固定角色；关键节点加 `data-motif="<id>"`，造型按 full plan 的 `appearance` 复用。
- 颜色：所有颜色来自 `useEpisodeStyle().tokens`（`t.accent`/`t.accent2`/`t.surface`/`t.ink` 等），禁止裸 hex（特殊对比只允许 #fff/#000）。

## 动效节奏

- 按 `shot_plan.layout` 落位、按 `shot_plan.motion_beats` + `line_timings` 逐句推进：镜头有 ≥2 句时用 `<Sequence from={LINES[i].from}>` 分阶段；第一句建立主体，后续每句在句子起点触发辅助元素/高亮/注释。
- 0–14 帧：主体从画外/下方/侧面入场（位移 ≥300px 或 scale 0.5→1.05→1），角色同时在 Stage 下入场。
- 各句阶段：辅助元素错峰出现（每 3–5 帧一个），入场方式按 `motion_beats.transition` 轮换（冲入、揭示、翻转、上推、坠落），连续阶段不要重复同一种。
- 最后一句：主体保持呼吸/轻摆，关键动作做一次夸张定格；镜头末尾保持完整构图（探针会在 92% 处检查），不要淡出成空屏。
- 角色：若输入有 `character`，按系统规则做入场、呼吸、至少一次手势/让位。

## 黄金示例（手工版标准）

> 示例假设角色在左，`SafeContent characterSide="left"` 提供 860×780 局部坐标；无角色时去掉 `Character` 并省略 `characterSide`（宽 1680）。`LINES` 的帧数必须抄自输入 `line_timings` 的真实 `start_frame`/`end_frame`（`from=start_frame`、`to=end_frame`）；`LINES[0].from` 恒为 0；`line_timings` 只是输入 JSON 数据，不要在 TSX 里直接引用 `line_timings` 变量。

```tsx
import {Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Character} from '../components/Character';
import {
  SafeContent, ScenePanel, Headline, BodyText, Kicker, Tag, IconBadge,
} from '../components/typography';
import {Arrow} from '../components/shapes';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

const LINES = [
  {from: 0, to: 70},
  {from: 70, to: 140},
  {from: 140, to: 196},
];

const ChainStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = sp(frame, fps, 0, 13, 115);
  const words: {text: string; tone: 'accent' | 'accent2' | 'accent3'}[] = [
    {text: '头头是道', tone: 'accent'},
    {text: '逻辑通顺', tone: 'accent2'},
    {text: '其实是猜', tone: 'accent3'},
  ];
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: 150, width: 860, height: 380,
        ...enterStyle(enter, 440, 0, 0.88, 4),
      }}
    >
      <ScenePanel x={0} y={0} w={860} h={380} accent="accent">
        <div style={{position: 'absolute', left: 28, top: 24}}>
          <IconBadge name="robot" tone="accent" size={72} />
        </div>
        <div style={{position: 'absolute', left: 120, top: 24, width: 712}}>
          <Kicker tone="accent">MODEL OUTPUT</Kicker>
          <Headline size="headline" style={{marginTop: 20}}>
            一本正经的答案
          </Headline>
        </div>
        {words.map((word, index) => {
          const p = sp(frame, fps, 10 + index * 6, 13, 120);
          const x = 44 + index * 270;
          return (
            <div
              key={word.text}
              style={{
                position: 'absolute', left: x, top: 234,
                ...enterStyle(p, 300, 0, 0.82, 4),
              }}
            >
              <Tag tone={word.tone} icon={index === 2 ? 'warning' : 'check'}>
                {word.text}
              </Tag>
            </div>
          );
        })}
        <Arrow
          x1={218} y1={262} x2={300} y2={262} color={t.ink}
          progress={ip(frame, [18, 32], [0, 1], EASE_OUT)}
        />
        <Arrow
          x1={488} y1={262} x2={570} y2={262} color={t.ink}
          progress={ip(frame, [26, 40], [0, 1], EASE_OUT)}
        />
        <BodyText
          size="small" tone="inkSoft"
          style={{position: 'absolute', left: 28, top: 312, width: 804}}
        >
          模型不是查数据库，而是在按概率接下一个词
        </BodyText>
      </ScenePanel>
    </div>
  );
};

const EvidenceStage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const items = [
    {icon: 'search' as const, label: '没查资料', tone: 'accent2' as const},
    {icon: 'warning' as const, label: '照样很自信', tone: 'warning' as const},
    {icon: 'cross' as const, label: '细节全错', tone: 'danger' as const},
  ];
  return (
    <div style={{position: 'absolute', left: 0, top: 552, width: 860, height: 160}}>
      {items.map((item, index) => {
        const p = sp(frame, fps, index * 5, 13, 125);
        return (
          <div
            key={item.label}
            style={{
              position: 'absolute', left: index * 290, top: 0,
              ...enterStyle(p, 360, -60, 0.8, -4),
            }}
          >
            <Tag tone={item.tone} icon={item.icon}>
              {item.label}
            </Tag>
          </div>
        );
      })}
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
        position: 'absolute', left: 0, top: 704,
        ...enterStyle(p, -420, 0, 0.84, -5),
      }}
    >
      <Tag tone="danger" variant="solid" icon="warning">
        这种现象叫「幻觉」
      </Tag>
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
        offsetX={(1 - enter) * -460 + idle + gesture * 30}
        opacity={Math.min(1, enter * 1.6)}
        scale={0.94 + enter * 0.06 + gesture * 0.025}
        rotate={(1 - enter) * -2}
      />
      <SafeContent characterSide="left">
        <Kicker style={{position: 'absolute', left: 0, top: 0}}>
          AI 基础课 · 01
        </Kicker>
        <Headline
          size="headline"
          style={{position: 'absolute', left: 0, top: 46, width: 860}}
        >
          一本正经地胡说
        </Headline>
        <Sequence from={LINES[0].from}>
          <ChainStage />
        </Sequence>
        <Sequence from={LINES[1].from}>
          <EvidenceStage />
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

- 只放几行大字和一个大色块，没有真正的场景动作；画面可见元素少于 4 个。
- 角色在左却把内容放到 `x=600`，或文字压到 `y≥940`；不用 SafeContent 导致压住角色。
- 直接写字体名字面量、裸 hex 颜色或随手写非层级字号，会被静态检查打回。
- 多句镜头不用 `<Sequence>` 对齐 `line_timings`，或所有元素一起淡出留空屏。
- 换镜头后母题造型、颜色、标记全变，观众认不出是同一个东西。
