# 构图模式：隐喻场景 Metaphor Scene

**模式 id**：`metaphor-scene`
**适合**：把抽象概念演成一个可看懂的小场景、角色演示、开场引入、需要情绪和记忆点的解释镜头。
**核心**：一个主体物件/场景 + 2–4 个辅助元素 + 角色或视角动作，让观众先「看见」再「听懂」。

## 构图骨架（1920×1080）

- 有角色时：角色占屏幕一侧（默认 320–620px 宽），所有图形/文字放在另一侧安全区，内容 `x` 从 840 起（角色在左）或右边界 ≤1080（角色在右）；绝不能伸进角色区域。
- 无角色时：主体放在画面中部偏左/偏右（`x=160–1180` 或镜像），右侧/左侧留给 2–4 行短文字或图例；整体构图重心在 `y=140–860`。
- 底部 `y≥940` 留给 Python 字幕，不放任何内容。
- 场景由 3 层组成：① 主体装置/角色动作 ② 场景道具/环境线 ③ 文字与指示线。层次清楚，不要所有东西同一大小。

## 元素与母题

- 主体：1 个大物件/装置（占内容区 45%–65%），用 SVG 路径、几何形、`Glyph` 或角色姿态表达；不要伪造照片级细节。
- 辅助：2–4 个小元素（箭头、齿轮、云、节点、符号），服务台词的因果或动作。
- 文字：按当前风格原生材质写 0–3 行短句；如果 `card.text` 是长段，只取其中可读的短句或半句，千万不要扩写。
- 母题：若 `visual_plan.motifs` 或 `shot_plan.motif_ids` 出现，把母题当作场景中的固定角色；关键节点加 `data-motif="<id>"`，造型按 full plan 的 `appearance` 复用。

## 动效节奏

- 0–14 帧：主体从画外/下方/侧面入场（位移 ≥300px 或 scale 0.5→1.05→1），同时角色入场。
- 14–60%：辅助元素错峰出现（每 3–5 帧一个），每条台词推进一个动作；用 `<Sequence>` 分阶段，不要一次全出现。
- 60%–结尾：主体保持呼吸/轻摆，关键动作做一次夸张定格；镜头末尾保持画面完整，不要淡出成空屏。
- 角色：若输入有 `character`，按系统规则做入场、呼吸、至少一次手势/让位。

## 关键片段（示例，按台词与风格改写）

```tsx
import {Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import {Character} from '../components/Character';
import {Stage} from '../components/Stage';
import {Glyph} from '../components/Glyph';
import {Arrow} from '../components/shapes';
import {EASE_OUT, enterStyle, ip, sp} from '../components/motion';
import {useEpisodeStyle} from '../components/StyleTheme';

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = sp(frame, fps, 0, 14, 110);
  const swing = Math.sin(frame / 18) * 6;
  const labelIn = ip(frame, [14, 30], [0, 1], EASE_OUT);

  return (
    <Stage>
      <Character
        src="assets/character.png"
        side="left"
        offsetX={(1 - enter) * -460 + swing}
        opacity={Math.min(1, enter * 1.6)}
        scale={0.94 + enter * 0.06}
        rotate={(1 - enter) * -2}
      />
      <div
        data-motif="core-object"
        style={{
          position: 'absolute',
          left: 980,
          top: 190,
          width: 640,
          height: 480,
          ...enterStyle(enter, 320, 0, 0.94, 0),
        }}
      >
        <svg viewBox="0 0 640 480" style={{width: '100%', height: '100%'}}>
          <circle cx={320} cy={230} r={150} fill={t.accent} opacity={0.16} />
          <circle cx={320} cy={230} r={96} fill="none" stroke={t.accent} strokeWidth={t.borderWidth} />
        </svg>
        <Glyph
          name="spark"
          size={110}
          color={t.accent}
          style={{position: 'absolute', left: 265, top: 175}}
        />
      </div>
      <Arrow x1={920} y1={430} x2={900} y2={430} color={t.accent} progress={labelIn} />
      <div
        style={{
          position: 'absolute',
          left: 1000,
          top: 710,
          width: 620,
          color: t.ink,
          fontFamily: t.fontBody,
          fontSize: 52,
          fontWeight: 700,
          lineHeight: 1.45,
          ...enterStyle(labelIn, 0, 60, 0.96, 0),
        }}
      >
        概念不是孤立物件，而是一套关系
      </div>
    </Stage>
  );
};
```

## 错误示范

- 只放几行大字和一个大色块，没有真正的场景动作。
- 角色在左却把内容放到 `x=600`，或文字压到 `y≥940`。
- 换镜头后母题造型、颜色、标记全变，观众认不出是同一个东西。
