import type {CSSProperties} from 'react';
import {Easing, interpolate, spring} from 'remotion';

export const EASE_OUT = Easing.bezier(0.16, 1, 0.3, 1);
export const EASE_INOUT = Easing.bezier(0.65, 0, 0.35, 1);

export const ip = (
  frame: number,
  input: [number, number],
  output: [number, number],
  easing: (n: number) => number = Easing.out(Easing.cubic),
) =>
  interpolate(frame, input, output, {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing,
  });

export const sp = (
  frame: number,
  fps: number,
  delay = 0,
  damping = 15,
  stiffness = 120,
  mass = 0.8,
) =>
  spring({
    frame: frame - delay,
    fps,
    config: {damping, stiffness, mass},
  });

export const enterStyle = (
  p: number,
  dx = 0,
  dy = 26,
  scale = 0.96,
  rot = 0,
): CSSProperties => {
  const progress = Math.min(1, Math.max(0, p));
  return {
    opacity: Math.min(1, progress * 1.7),
    transform: `translate(${(1 - progress) * dx}px, ${
      (1 - progress) * dy
    }px) scale(${scale + (1 - scale) * progress}) rotate(${
      (1 - progress) * rot
    }deg)`,
  };
};
