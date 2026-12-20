import type {SVGProps} from 'react';

export type GlyphName =
  | 'plane'
  | 'ticket'
  | 'chat'
  | 'robot'
  | 'warning'
  | 'gear'
  | 'db'
  | 'tool'
  | 'lock'
  | 'shield'
  | 'eye'
  | 'chart'
  | 'brake'
  | 'car'
  | 'gas'
  | 'map'
  | 'check'
  | 'cross'
  | 'clock'
  | 'code'
  | 'box'
  | 'network'
  | 'brain'
  | 'book'
  | 'plug'
  | 'layers'
  | 'search'
  | 'flag'
  | 'users'
  | 'user'
  | 'flow'
  | 'refresh'
  | 'spark'
  | 'key'
  | 'door'
  | 'building'
  | 'target'
  | 'play';

interface Props extends Omit<SVGProps<SVGSVGElement>, 'color' | 'stroke'> {
  name: GlyphName;
  size?: number;
  color?: string;
  stroke?: number;
}

export const Glyph = ({
  name,
  size = 48,
  color = 'currentColor',
  stroke = 2.4,
  ...rest
}: Props) => {
  const common = {
    fill: 'none' as const,
    stroke: color,
    strokeWidth: stroke,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
  };
  let body: React.ReactNode = null;
  switch (name) {
    case 'plane':
      body = (
        <>
          <path d="M6 24 L42 8 L32 40 L24 28 Z" />
          <path d="M24 28 L42 8" />
        </>
      );
      break;
    case 'ticket':
      body = (
        <>
          <path d="M8 13 H40 V20 A4 4 0 0 0 40 28 V35 H8 V28 A4 4 0 0 0 8 20 Z" />
          <path d="M28 14 V34" strokeDasharray="3 4" />
          <path d="M15 21 H21 M15 27 H21" />
        </>
      );
      break;
    case 'chat':
      body = (
        <>
          <path d="M9 11 H39 A3 3 0 0 1 42 14 V30 A3 3 0 0 1 39 33 H23 L13 41 V33 H9 A3 3 0 0 1 6 30 V14 A3 3 0 0 1 9 11 Z" />
          <path d="M15 20 H33 M15 26 H27" />
        </>
      );
      break;
    case 'robot':
      body = (
        <>
          <rect x={11} y={15} width={26} height={22} rx={6} />
          <path d="M24 15 V9 M24 9 H31" />
          <circle cx={19} cy={25} r={2.4} fill={color} stroke="none" />
          <circle cx={29} cy={25} r={2.4} fill={color} stroke="none" />
          <path d="M19 32 H29 M7 23 V29 M41 23 V29" />
        </>
      );
      break;
    case 'warning':
      body = (
        <>
          <path d="M24 7 L43 39 H5 Z" />
          <path d="M24 19 V28" />
          <circle cx={24} cy={33.5} r={1.8} fill={color} stroke="none" />
        </>
      );
      break;
    case 'gear':
      body = (
        <>
          <circle cx={24} cy={24} r={7} />
          <path
            d="M24 6 V12 M24 36 V42 M6 24 H12 M36 24 H42 M11.3 11.3 L15.5 15.5 M32.5 32.5 L36.7 36.7 M36.7 11.3 L32.5 15.5 M15.5 32.5 L11.3 36.7"
            strokeWidth={stroke + 2}
          />
        </>
      );
      break;
    case 'db':
      body = (
        <>
          <ellipse cx={24} cy={12} rx={15} ry={6} />
          <path d="M9 12 V36 C9 40 16 42 24 42 C32 42 39 40 39 36 V12" />
          <path d="M9 24 C9 28 16 30 24 30 C32 30 39 28 39 24" />
        </>
      );
      break;
    case 'tool':
      body = (
        <path d="M29 9 A10 10 0 0 0 19 22 L8 33 A4 4 0 0 0 14 39 L25 28 A10 10 0 0 0 38 18 L32 24 L27 19 Z" />
      );
      break;
    case 'lock':
      body = (
        <>
          <rect x={10} y={22} width={28} height={19} rx={4} />
          <path d="M16 22 V16 A8 8 0 0 1 32 16 V22" />
          <circle cx={24} cy={31} r={2.4} fill={color} stroke="none" />
        </>
      );
      break;
    case 'shield':
      body = (
        <>
          <path d="M24 6 L40 12 V24 C40 34 33 40 24 43 C15 40 8 34 8 24 V12 Z" />
          <path d="M17 24 L22 29 L32 18" />
        </>
      );
      break;
    case 'eye':
      body = (
        <>
          <path d="M5 24 C11 14 17 10 24 10 C31 10 37 14 43 24 C37 34 31 38 24 38 C17 38 11 34 5 24 Z" />
          <circle cx={24} cy={24} r={6} />
        </>
      );
      break;
    case 'chart':
      body = (
        <>
          <path d="M7 41 H42" />
          <path
            d="M12 41 V28 M21 41 V18 M30 41 V24 M39 41 V10"
            strokeWidth={stroke + 2}
          />
        </>
      );
      break;
    case 'brake':
      body = (
        <>
          <circle cx={24} cy={24} r={16} />
          <circle cx={24} cy={24} r={6} />
          <path d="M24 8 A16 16 0 0 1 40 24" strokeWidth={stroke + 5} />
        </>
      );
      break;
    case 'car':
      body = (
        <>
          <path d="M6 29 L10 20 C11 17 14 16 17 16 H31 C34 16 37 17 38 20 L42 29 V36 H6 Z" />
          <path d="M10 29 H38 M14 16 L12 24 M34 16 L36 24" />
          <circle cx={15} cy={36} r={4} />
          <circle cx={34} cy={36} r={4} />
        </>
      );
      break;
    case 'gas':
      body = (
        <>
          <rect x={9} y={12} width={20} height={30} rx={3} />
          <path d="M13 18 H25 V26 H13 Z" />
          <path d="M29 20 H36 V38 A3 3 0 0 1 30 38 V26" />
        </>
      );
      break;
    case 'map':
      body = (
        <>
          <path d="M7 12 L18 8 L30 13 L41 9 V36 L30 40 L18 35 L7 39 Z" />
          <path d="M18 8 V35 M30 13 V40" />
          <circle cx={24} cy={22} r={3.4} />
        </>
      );
      break;
    case 'check':
      body = <path d="M8 25 L19 36 L40 12" strokeWidth={stroke + 2} />;
      break;
    case 'cross':
      body = <path d="M10 10 L38 38 M38 10 L10 38" strokeWidth={stroke + 2} />;
      break;
    case 'clock':
      body = (
        <>
          <circle cx={24} cy={24} r={17} />
          <path d="M24 13 V24 L32 29" />
        </>
      );
      break;
    case 'code':
      body = <path d="M17 13 L6 24 L17 35 M31 13 L42 24 L31 35 M27 9 L21 39" />;
      break;
    case 'box':
      body = (
        <>
          <path d="M24 5 L41 14 V34 L24 43 L7 34 V14 Z" />
          <path d="M7 14 L24 23 L41 14 M24 23 V43" />
        </>
      );
      break;
    case 'network':
      body = (
        <>
          <circle cx={24} cy={10} r={5} />
          <circle cx={10} cy={36} r={5} />
          <circle cx={38} cy={36} r={5} />
          <path d="M21 14 L12 31 M27 14 L36 31 M15 36 H33" />
        </>
      );
      break;
    case 'brain':
      body = (
        <>
          <path d="M24 12 C18 6 8 10 9 19 C4 23 6 33 13 34 C14 41 24 43 24 36 Z" />
          <path d="M24 12 C30 6 40 10 39 19 C44 23 42 33 35 34 C34 41 24 43 24 36 Z" />
          <path d="M16 18 C19 20 19 24 16 26 M32 18 C29 20 29 24 32 26" />
        </>
      );
      break;
    case 'book':
      body = (
        <>
          <path d="M6 10 C13 8 19 9 24 13 C29 9 35 8 42 10 V37 C35 35 29 36 24 40 C19 36 13 35 6 37 Z" />
          <path d="M24 13 V40" />
        </>
      );
      break;
    case 'plug':
      body = (
        <>
          <path d="M17 6 V16 M31 6 V16" />
          <path d="M11 16 H37 V23 C37 30 31 35 24 35 C17 35 11 30 11 23 Z" />
          <path d="M24 35 V43" />
        </>
      );
      break;
    case 'layers':
      body = (
        <>
          <path d="M24 7 L43 17 L24 27 L5 17 Z" />
          <path d="M5 25 L24 35 L43 25 M5 33 L24 43 L43 33" />
        </>
      );
      break;
    case 'search':
      body = (
        <>
          <circle cx={20} cy={20} r={12} />
          <path d="M29 29 L41 41" strokeWidth={stroke + 1.5} />
        </>
      );
      break;
    case 'flag':
      body = (
        <>
          <path d="M11 43 V7" />
          <path d="M11 9 C20 4 27 13 38 9 V27 C27 31 20 22 11 27 Z" />
        </>
      );
      break;
    case 'users':
      body = (
        <>
          <circle cx={17} cy={17} r={6} />
          <circle cx={33} cy={19} r={5} />
          <path d="M5 40 C5 31 11 27 17 27 C23 27 29 31 29 40 M30 28 C37 27 43 31 43 39" />
        </>
      );
      break;
    case 'user':
      body = (
        <>
          <circle cx={24} cy={16} r={8} />
          <path d="M8 42 C8 32 15 27 24 27 C33 27 40 32 40 42" />
        </>
      );
      break;
    case 'flow':
      body = (
        <>
          <rect x={5} y={8} width={11} height={10} rx={2} />
          <rect x={32} y={30} width={11} height={10} rx={2} />
          <rect x={5} y={30} width={11} height={10} rx={2} />
          <path d="M16 13 H24 V35 H32 M24 22 H32" />
        </>
      );
      break;
    case 'refresh':
      body = (
        <>
          <path d="M39 24 A15 15 0 1 1 33 12" />
          <path d="M33 5 V13 H41" />
        </>
      );
      break;
    case 'spark':
      body = <path d="M24 5 L28 18 L42 22 L28 26 L24 41 L20 26 L6 22 L20 18 Z" />;
      break;
    case 'key':
      body = (
        <>
          <circle cx={14} cy={24} r={7} />
          <path d="M21 24 H42 M35 24 V31 M42 24 V30" />
        </>
      );
      break;
    case 'door':
      body = (
        <>
          <path d="M12 42 V8 H34 V42 M7 42 H41" />
          <circle cx={28} cy={25} r={2} fill={color} stroke="none" />
        </>
      );
      break;
    case 'building':
      body = (
        <>
          <path d="M10 42 V12 L28 6 V42 M28 20 L39 24 V42 M5 42 H43" />
          <path d="M16 17 H22 M16 25 H22 M16 33 H22" />
        </>
      );
      break;
    case 'target':
      body = (
        <>
          <circle cx={24} cy={24} r={17} />
          <circle cx={24} cy={24} r={9} />
          <circle cx={24} cy={24} r={2.5} fill={color} stroke="none" />
        </>
      );
      break;
    case 'play':
      body = <path d="M15 9 L40 24 L15 39 Z" />;
      break;
    default:
      body = null;
  }
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      {...common}
      {...rest}
    >
      {body}
    </svg>
  );
};
