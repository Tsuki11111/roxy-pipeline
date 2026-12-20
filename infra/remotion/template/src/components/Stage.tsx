import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {FONT_FAMILY, INK, PAPER} from '../theme';
import {DEFAULT_STYLE_ID, useEpisodeStyle} from './StyleTheme';

interface Props {
  children: React.ReactNode;
  bg?: string;
  floor?: string;
}

const PaperStage = ({children}: {children: React.ReactNode}) => (
  <AbsoluteFill
    style={{
      backgroundColor: PAPER,
      color: INK,
      fontFamily: FONT_FAMILY,
      overflow: 'hidden',
      // 建立独立层叠上下文：角色 zIndex -1 只压在本层背景下方，
      // 不会掉到舞台背景之后；所有图示/文字保持在上方。
      isolation: 'isolate',
    }}
  >
    <div
      data-roxy-backdrop="1"
      style={{
        position: 'absolute',
        inset: 0,
        zIndex: -2,
        pointerEvents: 'none',
        overflow: 'hidden',
      }}
    >
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background:
            'radial-gradient(circle at 16% 12%, rgba(191,91,59,0.055), transparent 30%), radial-gradient(circle at 86% 84%, rgba(119,133,111,0.07), transparent 32%)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          inset: 0,
          backgroundImage:
            'radial-gradient(rgba(35,32,27,0.045) 0.7px, transparent 0.7px)',
          backgroundSize: '6px 6px',
          opacity: 0.55,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          height: 230,
          background:
            'linear-gradient(to bottom, rgba(35,32,27,0), rgba(35,32,27,0.07))',
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: 70,
          right: 70,
          bottom: 196,
          height: 1,
          background: 'rgba(35,32,27,0.16)',
        }}
      />
      <svg
        viewBox="0 0 32 32"
        fill="none"
        style={{
          position: 'absolute',
          right: 62,
          top: 52,
          width: 118,
          height: 118,
          color: '#bf5b3b',
          opacity: 0.1,
        }}
      >
        <path
          d="M16 2v28M2 16h28M7 7l18 18M25 7 7 25"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
      </svg>
    </div>
    {children}
  </AbsoluteFill>
);

const CONFETTI = [
  {left: 84, top: 120, size: 28, color: '#FF4D8D', rotate: 18, round: false},
  {left: 1760, top: 150, size: 22, color: '#35D0FF', rotate: -22, round: true},
  {left: 150, top: 880, size: 20, color: '#FF8A3D', rotate: 32, round: true},
  {left: 1740, top: 860, size: 30, color: '#FFE14D', rotate: -14, round: false},
  {left: 1560, top: 70, size: 16, color: '#FF4D8D', rotate: 40, round: true},
  {left: 360, top: 70, size: 18, color: '#35D0FF', rotate: -30, round: false},
];

const PIXEL_STARS = Array.from({length: 32}).map((_, index) => ({
  left: (index * 173 + 37) % 1860,
  top: (index * 97 + 23) % 640,
  size: 4 + (index % 3) * 3,
  color: ['#FFEC27', '#29ADFF', '#FFF1E8', '#83769C'][index % 4],
}));

const liquidRadius = (frame: number, phase: number) => {
  const a = 48 + Math.sin(frame / 20 + phase) * 10;
  const b = 52 - Math.sin(frame / 20 + phase) * 10;
  const c = 58 + Math.cos(frame / 18 + phase) * 8;
  const d = 42 - Math.cos(frame / 18 + phase) * 8;
  const e = 45 + Math.sin(frame / 22 + phase) * 9;
  const f = 55 - Math.sin(frame / 22 + phase) * 9;
  const g = 46 + Math.cos(frame / 24 + phase) * 8;
  const h = 54 - Math.cos(frame / 24 + phase) * 8;
  return `${a}% ${b}% ${c}% ${d}% / ${e}% ${f}% ${g}% ${h}%`;
};

const StyleBackdrop = ({id, frame}: {id: string; frame: number}) => {
  const float = (speed: number, phase: number, amp: number) =>
    Math.sin(frame / speed + phase) * amp;
  switch (id) {
    case 'flat-vector':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              width: 640,
              height: 640,
              borderRadius: '50%',
              background: '#2B2BFF',
              left: -230,
              top: -250,
              opacity: 0.9,
              transform: `translateY(${float(32, 0, 8)}px)`,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 300,
              height: 300,
              borderRadius: 56,
              background: '#FF5A4E',
              right: 90,
              top: -130,
              transform: 'rotate(14deg)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 440,
              height: 160,
              borderRadius: 80,
              background: '#FFC62B',
              right: -100,
              bottom: 270,
              transform: 'rotate(-8deg)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 220,
              height: 220,
              borderRadius: '50%',
              background: '#2EE6A8',
              left: 120,
              bottom: 170,
              opacity: 0.85,
            }}
          />
        </>
      );
    case 'line-art':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background:
                'radial-gradient(circle at 50% 44%, rgba(233,215,165,0.09), transparent 55%)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 38,
              border: '1px solid rgba(233,215,165,0.22)',
              borderRadius: 4,
            }}
          />
          <svg
            viewBox="0 0 1920 1080"
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              opacity: 0.4,
            }}
          >
            <path
              d="M 1320 910 C 1480 770 1640 830 1760 650"
              fill="none"
              stroke="#E9D7A5"
              strokeWidth="2"
              strokeLinecap="round"
              strokeDasharray="10 14"
            />
            <path
              d="M 110 190 C 250 150 360 240 330 360"
              fill="none"
              stroke="#E9D7A5"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeDasharray="4 12"
              opacity="0.6"
            />
          </svg>
        </>
      );
    case 'isometric':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'linear-gradient(30deg, rgba(255,255,255,0.34) 1px, transparent 1px), linear-gradient(150deg, rgba(255,255,255,0.34) 1px, transparent 1px)',
              backgroundSize: '96px 56px',
              opacity: 0.7,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 340,
              height: 340,
              borderRadius: 48,
              background: '#CFC7F2',
              opacity: 0.42,
              right: 80,
              top: 70,
              transform: 'rotate(18deg)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 260,
              height: 260,
              borderRadius: '50%',
              background: '#B8E6CF',
              opacity: 0.4,
              left: 90,
              bottom: 140,
            }}
          />
        </>
      );
    case '3d-render':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              width: 640,
              height: 640,
              borderRadius: '50%',
              background:
                'radial-gradient(circle at 35% 30%, #FFD9EC, #FFB7D5 70%, transparent 100%)',
              filter: 'blur(60px)',
              opacity: 0.55,
              left: -140,
              top: -160,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 520,
              height: 520,
              borderRadius: '50%',
              background:
                'radial-gradient(circle at 35% 30%, #D8E8FF, #B8D8FF 70%, transparent 100%)',
              filter: 'blur(70px)',
              opacity: 0.55,
              right: 40,
              top: 140,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 900,
              height: 280,
              borderRadius: '50%',
              background:
                'radial-gradient(ellipse at center, rgba(42,34,56,0.16), transparent 70%)',
              filter: 'blur(30px)',
              left: 510,
              bottom: 60,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 160,
              height: 160,
              borderRadius: '50%',
              background:
                'radial-gradient(circle at 30% 30%, rgba(255,255,255,0.9), rgba(255,228,138,0.4))',
              right: 260,
              top: 160,
            }}
          />
        </>
      );
    case 'cel-boil':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'radial-gradient(rgba(30,26,22,0.06) 0.8px, transparent 0.8px)',
              backgroundSize: '5px 5px',
              opacity: 0.7,
            }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 30,
              border: '2px solid #1E1A16',
              borderTopLeftRadius: '18px 10px',
              borderTopRightRadius: '12px 20px',
              borderBottomRightRadius: '22px 12px',
              borderBottomLeftRadius: '10px 18px',
              opacity: 0.8,
              transform: `translate(${float(1.7, 0, 0.9)}px, ${float(1.3, 1, 0.9)}px)`,
            }}
          />
        </>
      );
    case 'collage':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'radial-gradient(rgba(27,24,21,0.13) 1.2px, transparent 1.4px)',
              backgroundSize: '9px 9px',
              opacity: 0.5,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 520,
              height: 240,
              background: '#F7F2E7',
              left: -120,
              top: 80,
              transform: 'rotate(-9deg)',
              boxShadow: '6px 8px 0 rgba(27,24,21,0.10)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 420,
              height: 190,
              background: '#D9A441',
              right: -90,
              bottom: 150,
              transform: 'rotate(7deg)',
              opacity: 0.8,
              boxShadow: '6px 8px 0 rgba(27,24,21,0.12)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 150,
              height: 40,
              background: 'rgba(247,242,231,0.75)',
              left: 400,
              top: 56,
              transform: 'rotate(-5deg)',
            }}
          />
        </>
      );
    case 'liquid':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background:
                'radial-gradient(circle at 25% 20%, rgba(34,211,238,0.22), transparent 40%), radial-gradient(circle at 80% 75%, rgba(244,114,182,0.18), transparent 42%)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 760,
              height: 760,
              left: -220,
              top: -260,
              background: 'linear-gradient(135deg, #3B82F6, #22D3EE)',
              borderRadius: liquidRadius(frame, 0),
              filter: 'blur(18px)',
              opacity: 0.45,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 620,
              height: 620,
              right: -160,
              top: 220,
              background: 'linear-gradient(135deg, #F472B6, #7C3AED)',
              borderRadius: liquidRadius(frame, 2),
              filter: 'blur(22px)',
              opacity: 0.4,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 360,
              height: 360,
              left: 360,
              bottom: -140,
              background: 'linear-gradient(135deg, #22D3EE, #3B82F6)',
              borderRadius: liquidRadius(frame, 4),
              filter: 'blur(16px)',
              opacity: 0.35,
            }}
          />
        </>
      );
    case 'morph':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              width: 420,
              height: 420,
              left: -120,
              top: -130,
              background: '#FF6B4A',
              borderRadius: `${28 + Math.sin(frame / 30) * 12}%`,
              transform: `rotate(${Math.sin(frame / 40) * 12}deg)`,
              opacity: 0.88,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 300,
              height: 300,
              right: 90,
              top: 140,
              background: '#2F6BFF',
              borderRadius: `${34 + Math.cos(frame / 28) * 16}% 66% 38% 62% / ${
                42 + Math.sin(frame / 26) * 12
              }% 58% 42% 58%`,
              opacity: 0.8,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 180,
              height: 180,
              left: 160,
              bottom: 160,
              background: '#FFC93C',
              borderRadius: `${50 + Math.sin(frame / 24) * 10}%`,
              opacity: 0.85,
            }}
          />
        </>
      );
    case 'bauhaus':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'linear-gradient(rgba(17,17,17,0.07) 1px, transparent 1px), linear-gradient(90deg, rgba(17,17,17,0.07) 1px, transparent 1px)',
              backgroundSize: '120px 120px',
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 180,
              height: 180,
              background: '#E03C31',
              left: 60,
              top: 80,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 240,
              height: 120,
              background: '#F2B705',
              right: 120,
              top: 90,
              borderTopLeftRadius: 120,
              borderTopRightRadius: 120,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 140,
              height: 260,
              background: '#1E4FA3',
              left: 110,
              bottom: 120,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 320,
              height: 16,
              background: '#111111',
              right: 80,
              bottom: 180,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 120,
              height: 120,
              background: '#111111',
              right: 200,
              bottom: 300,
              transform: 'rotate(45deg)',
            }}
          />
        </>
      );
    case 'synthwave': {
      const scroll = (frame * 3) % 80;
      return (
        <>
          <div
            style={{
              position: 'absolute',
              width: 320,
              height: 320,
              borderRadius: '50%',
              left: '50%',
              top: 90,
              marginLeft: -160,
              background: 'linear-gradient(180deg, #FFE45C 0%, #FF7A3D 45%, #FF2BD6 100%)',
              boxShadow: '0 0 80px rgba(255,43,214,0.45)',
              overflow: 'hidden',
            }}
          >
            {[0, 1, 2, 3, 4].map((index) => (
              <div
                key={index}
                style={{
                  position: 'absolute',
                  left: 0,
                  right: 0,
                  top: 150 + index * 28,
                  height: 10 + index * 4,
                  background: '#15002E',
                  opacity: 0.92,
                }}
              />
            ))}
          </div>
          <div
            style={{
              position: 'absolute',
              left: -300,
              right: -300,
              bottom: -120,
              height: 520,
              transform: 'perspective(700px) rotateX(62deg)',
              transformOrigin: 'bottom center',
              backgroundImage:
                'linear-gradient(rgba(0,229,255,0.55) 2px, transparent 2px), linear-gradient(90deg, rgba(255,43,214,0.4) 2px, transparent 2px)',
              backgroundSize: '80px 80px',
              backgroundPosition: `0 ${scroll}px`,
            }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'repeating-linear-gradient(0deg, rgba(0,0,0,0.16) 0 2px, transparent 2px 4px)',
              opacity: 0.55,
            }}
          />
        </>
      );
    }
    case 'aurora-glass':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              width: 720,
              height: 720,
              borderRadius: '50%',
              background: '#7C6CFF',
              filter: 'blur(120px)',
              opacity: 0.42,
              left: -180,
              top: -200,
              transform: `translate(${float(70, 0, 40)}px, ${float(70, 1, 26)}px)`,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 640,
              height: 640,
              borderRadius: '50%',
              background: '#4CC9F0',
              filter: 'blur(130px)',
              opacity: 0.35,
              right: -140,
              top: 80,
              transform: `translate(${float(70, 2, 40)}px, ${float(70, 3, 30)}px)`,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 520,
              height: 520,
              borderRadius: '50%',
              background: '#FF6EC7',
              filter: 'blur(120px)',
              opacity: 0.28,
              left: 560,
              bottom: -200,
              transform: `translate(${float(70, 4, 30)}px, ${float(70, 5, 22)}px)`,
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 360,
              height: 360,
              borderRadius: '50%',
              background: '#2DD4BF',
              filter: 'blur(110px)',
              opacity: 0.25,
              right: 420,
              bottom: -120,
              transform: `translate(${float(70, 6, 24)}px, ${float(70, 7, 18)}px)`,
            }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'radial-gradient(rgba(255,255,255,0.035) 0.8px, transparent 0.8px)',
              backgroundSize: '4px 4px',
              opacity: 0.6,
            }}
          />
        </>
      );
    case 'variety-captions':
      return (
        <>
          {CONFETTI.map((item, index) => (
            <div
              key={index}
              style={{
                position: 'absolute',
                left: item.left,
                top: item.top,
                width: item.size,
                height: item.size,
                background: item.color,
                borderRadius: item.round ? '50%' : 4,
                border: '3px solid #FFFFFF',
                transform: `rotate(${item.rotate}deg) translateY(${float(
                  24,
                  index * 1.4,
                  8,
                )}px)`,
                opacity: 0.9,
              }}
            />
          ))}
          <svg
            viewBox="0 0 120 120"
            style={{
              position: 'absolute',
              right: 120,
              bottom: 170,
              width: 150,
              height: 150,
              opacity: 0.85,
              transform: `rotate(${float(20, 2, 8)}deg)`,
            }}
          >
            <path
              d="M60 8l12 30 32-8-22 24 22 24-32-8-12 30-12-30-32 8 22-24-22-24 32 8z"
              fill="#FF4D8D"
              stroke="#FFFFFF"
              strokeWidth="6"
              strokeLinejoin="round"
            />
          </svg>
        </>
      );
    case 'sticker-explainer':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'linear-gradient(rgba(51,65,85,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(51,65,85,0.06) 1px, transparent 1px)',
              backgroundSize: '80px 80px',
            }}
          />
          <div
            style={{
              position: 'absolute',
              width: 560,
              height: 560,
              borderRadius: '50%',
              background: 'rgba(255,255,255,0.5)',
              right: -180,
              top: -200,
            }}
          />
        </>
      );
    case 'pixel-art':
      return (
        <>
          {PIXEL_STARS.map((star, index) => (
            <div
              key={index}
              style={{
                position: 'absolute',
                left: star.left,
                top: star.top,
                width: star.size,
                height: star.size,
                background: star.color,
                opacity: index % 3 === 0 ? 0.9 : 0.55,
              }}
            />
          ))}
          <div
            style={{
              position: 'absolute',
              left: 0,
              right: 0,
              bottom: 0,
              height: 100,
              background:
                'repeating-linear-gradient(90deg, #1D2B53 0 32px, #231E4A 32px 64px)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'repeating-linear-gradient(0deg, rgba(0,0,0,0.22) 0 2px, transparent 2px 4px)',
              opacity: 0.5,
            }}
          />
        </>
      );
    case 'hud':
      return (
        <>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'linear-gradient(rgba(0,229,255,0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(0,229,255,0.08) 1px, transparent 1px)',
              backgroundSize: '64px 64px',
              opacity: 0.55,
            }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background:
                'radial-gradient(circle at center, transparent 45%, rgba(0,0,0,0.45) 100%)',
            }}
          />
          <svg
            viewBox="0 0 1920 1080"
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              opacity: 0.45,
            }}
          >
            <g fill="none" stroke="#00E5FF" strokeWidth="1.5" opacity="0.5">
              <circle cx="1700" cy="170" r="120" />
              <circle cx="1700" cy="170" r="78" strokeDasharray="8 10" />
              <circle cx="1700" cy="170" r="36" />
              <path d="M1700 20v60M1700 260v60M1550 170h60M1790 170h60" />
            </g>
            <g transform={`rotate(${(frame * 1.2) % 360} 1700 170)`} opacity="0.55">
              <path
                d="M1700 170 L1700 50 A120 120 0 0 1 1780 80 Z"
                fill="rgba(0,229,255,0.12)"
              />
            </g>
          </svg>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundImage:
                'repeating-linear-gradient(0deg, rgba(0,0,0,0.2) 0 2px, transparent 2px 4px)',
              opacity: 0.5,
            }}
          />
          <div
            style={{
              position: 'absolute',
              left: 0,
              right: 0,
              bottom: 0,
              height: 220,
              background: 'linear-gradient(to top, rgba(0,229,255,0.07), transparent)',
            }}
          />
        </>
      );
    default:
      return null;
  }
};

export const Stage = ({children}: Props) => {
  const theme = useEpisodeStyle();
  const frame = useCurrentFrame();

  return (
    <div
      data-roxy-stage="1"
      style={{position: 'absolute', inset: 0, overflow: 'hidden'}}
    >
      {theme.id === DEFAULT_STYLE_ID ? (
        <PaperStage>{children}</PaperStage>
      ) : (
        <AbsoluteFill
          style={{
            background: theme.stage.background,
            color: theme.stage.text,
            fontFamily: FONT_FAMILY,
            overflow: 'hidden',
            // 独立层叠上下文：风格背景在角色下方（zIndex -2 < -1），
            // 图示与文字保持在上方。
            isolation: 'isolate',
          }}
        >
          <div
            data-roxy-backdrop="1"
            style={{
              position: 'absolute',
              inset: 0,
              zIndex: -2,
              pointerEvents: 'none',
              overflow: 'hidden',
            }}
          >
            <StyleBackdrop id={theme.id} frame={frame} />
          </div>
          {children}
        </AbsoluteFill>
      )}
    </div>
  );
};
