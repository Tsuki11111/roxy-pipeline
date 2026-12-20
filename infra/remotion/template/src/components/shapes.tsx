interface ArrowProps {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  color: string;
  width?: number;
  progress?: number;
  curve?: number;
  dash?: string;
  opacity?: number;
  head?: boolean;
}

export const Arrow = ({
  x1,
  y1,
  x2,
  y2,
  color,
  width = 5,
  progress = 1,
  curve = 0,
  dash,
  opacity = 1,
  head = true,
}: ArrowProps) => {
  const mx = (x1 + x2) / 2 + (y2 - y1) * curve;
  const my = (y1 + y2) / 2 - (x2 - x1) * curve;
  const ang = Math.atan2(y2 - my, x2 - mx);
  const headSize = 16 + width * 1.4;
  const p1 = [
    x2 - Math.cos(ang - 0.48) * headSize,
    y2 - Math.sin(ang - 0.48) * headSize,
  ];
  const p2 = [
    x2 - Math.cos(ang + 0.48) * headSize,
    y2 - Math.sin(ang + 0.48) * headSize,
  ];
  return (
    <svg
      width={1920}
      height={1080}
      viewBox="0 0 1920 1080"
      style={{
        position: 'absolute',
        left: 0,
        top: 0,
        pointerEvents: 'none',
        opacity,
      }}
    >
      <path
        d={`M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}`}
        fill="none"
        stroke={color}
        strokeWidth={width}
        strokeLinecap="round"
        strokeDasharray={dash ?? '1'}
        pathLength={dash ? undefined : 1}
        strokeDashoffset={dash ? undefined : 1 - progress}
        opacity={Math.min(1, progress * 2)}
      />
      {!dash && head ? (
        <>
          <circle
            cx={x2}
            cy={y2}
            r={width * 0.8}
            fill={color}
            opacity={Math.min(1, progress * 4)}
          />
          <polygon
            points={`${x2},${y2} ${p1[0]},${p1[1]} ${p2[0]},${p2[1]}`}
            fill={color}
            opacity={Math.min(1, Math.max(0, (progress - 0.35) * 2))}
          />
        </>
      ) : null}
    </svg>
  );
};

export const Connector = (props: ArrowProps) => <Arrow {...props} head={false} />;

interface RuleProps {
  x: number;
  y: number;
  w: number;
  color: string;
  h?: number;
  p?: number;
  rotate?: number;
}

export const Rule = ({x, y, w, color, h = 3, p = 1, rotate = 0}: RuleProps) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      width: w * Math.min(1, Math.max(0, p)),
      height: h,
      background: color,
      transform: `rotate(${rotate}deg)`,
      transformOrigin: 'left center',
    }}
  />
);
