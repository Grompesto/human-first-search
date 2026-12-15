"use client";

import { useEffect, useState } from "react";
import type { RefObject } from "react";

type RootBackgroundProps = {
  hasSearched: boolean;
  titleRef?: RefObject<HTMLElement | null>;
};

type LadybugTrack = {
  id: string;
  path: string;
  duration: string;
  begin: string;
  scale: number;
};

const LADYBUG_TRACKS: LadybugTrack[] = [
  {
    id: "bug-right-main",
    path: "M40 0 C220 -15 440 -45 680 -10 C920 25 1180 -20 1480 20 C1650 40 1780 20 1900 30",
    duration: "34s",
    begin: "1s",
    scale: 1,
  },
  {
    id: "bug-left-branch",
    path: "M-40 0 C-180 -15 -340 -40 -520 -10 C-680 15 -840 -20 -1020 10",
    duration: "29s",
    begin: "6s",
    scale: 0.88,
  },
  {
    id: "bug-bottom-right",
    path: "M30 15 C210 100 410 230 630 390 C850 550 1090 730 1360 930 C1520 1050 1680 1160 1820 1260",
    duration: "42s",
    begin: "12s",
    scale: 0.95,
  },
  {
    id: "bug-bottom-left",
    path: "M-30 15 C-170 90 -310 210 -450 350 C-580 480 -710 630 -850 790",
    duration: "38s",
    begin: "18s",
    scale: 0.82,
  },
];

type FireflyConfig = {
  id: string;
  cx: number;
  cy: number;
  r: number;
  color: string;
  glowColor: string;
  interval: number;
  delay: number;
  opacity: number;
};

const FIREFLIES: FireflyConfig[] = [
  {
    id: "ff-1",
    cx: -320,
    cy: 140,
    r: 2.8,
    color: "#F9FFCC",
    glowColor: "#D5E98B",
    interval: 6500,
    delay: 500,
    opacity: 0.9,
  },
  {
    id: "ff-2",
    cx: 410,
    cy: 95,
    r: 3.8,
    color: "#FFF4B0",
    glowColor: "#E8D878",
    interval: 8200,
    delay: 1800,
    opacity: 0.8,
  },
  {
    id: "ff-3",
    cx: 680,
    cy: 310,
    r: 2.4,
    color: "#E8FFB5",
    glowColor: "#B8D96C",
    interval: 7200,
    delay: 2800,
    opacity: 0.95,
  },
  {
    id: "ff-4",
    cx: -480,
    cy: 420,
    r: 3.2,
    color: "#FFF0A3",
    glowColor: "#E9D477",
    interval: 9100,
    delay: 1000,
    opacity: 0.75,
  },
  {
    id: "ff-5",
    cx: 210,
    cy: 520,
    r: 2.6,
    color: "#F5FFB8",
    glowColor: "#C7DF79",
    interval: 7800,
    delay: 3500,
    opacity: 0.9,
  },
  {
    id: "ff-6",
    cx: -160,
    cy: 680,
    r: 3.6,
    color: "#FFF5C4",
    glowColor: "#E8D98A",
    interval: 8500,
    delay: 2200,
    opacity: 0.85,
  },
];
function FireflySprite({ ff }: { ff: FireflyConfig }) {
  const [position, setPosition] = useState({
    x: ff.cx,
    y: ff.cy,
  });

  const [visible, setVisible] = useState(true);

  useEffect(() => {
    let hideTimer: ReturnType<typeof setTimeout>;
    let showTimer: ReturnType<typeof setTimeout>;
    let nextTimer: ReturnType<typeof setTimeout>;

    const getRandomPosition = () => ({
      x: Math.random() * 1500 - 650,
      y: Math.random() * 1050 + 50,
    });

    const scheduleNextMove = () => {
      const delay = ff.interval + Math.random() * 5000;

      nextTimer = setTimeout(() => {
        setVisible(false);

        hideTimer = setTimeout(() => {
          setPosition(getRandomPosition());

          showTimer = setTimeout(() => {
            setVisible(true);
            scheduleNextMove();
          }, 150);
        }, 1200);
      }, delay);
    };

    scheduleNextMove();

    return () => {
      clearTimeout(hideTimer);
      clearTimeout(showTimer);
      clearTimeout(nextTimer);
    };
  }, [ff.interval]);

  return (
    <g
      transform={`translate(${position.x}, ${position.y})`}
      style={{
        opacity: visible ? 1 : 0,
        transition: "opacity 1.2s ease-in-out",
      }}
    >
      <circle
        r={ff.r * 5}
        fill={ff.glowColor}
        opacity={ff.opacity * 0.18}
        className="firefly-outer-glow"
        style={{
          animationDelay: `${ff.delay}ms`,
        }}
      />

      <circle
        r={ff.r * 2.5}
        fill={ff.glowColor}
        opacity={ff.opacity * 0.45}
        className="firefly-inner-glow"
        style={{
          animationDelay: `${ff.delay}ms`,
        }}
      />

      <circle
        r={ff.r * 0.8}
        fill={ff.color}
        opacity={ff.opacity}
        className="firefly-core"
        style={{
          animationDelay: `${ff.delay}ms`,
        }}
      />

      <circle
        cx={-ff.r * 0.2}
        cy={-ff.r * 0.2}
        r={ff.r * 0.3}
        fill="#FFFFFF"
        opacity={0.75}
        className="firefly-highlight"
        style={{
          animationDelay: `${ff.delay}ms`,
        }}
      />
    </g>
  );
}

function LadybugSprite({ scale = 1 }: { scale?: number }) {
  return (
    <g transform={`scale(${scale})`} stroke="none">
      <ellipse
        cx="-1"
        cy="2.5"
        rx="8.5"
        ry="6"
        fill="#2A331E"
        opacity="0.28"
      />

      <path
        d="M8 -2 Q11 -4 12 -3 M8 2 Q11 4 12 3"
        stroke="#2B2623"
        strokeWidth="1"
        strokeLinecap="round"
        fill="none"
      />

      <circle cx="7" cy="0" r="3.4" fill="#262220" />

      <circle
        cx="7.8"
        cy="-1.3"
        r="0.8"
        fill="#F4F1EA"
        opacity="0.85"
      />
      <circle
        cx="7.8"
        cy="1.3"
        r="0.8"
        fill="#F4F1EA"
        opacity="0.85"
      />

      <ellipse cx="-1" cy="0" rx="7.5" ry="5.8" fill="#D9483B" />

      <ellipse
        cx="-0.5"
        cy="-2.2"
        rx="4.2"
        ry="1.4"
        fill="#FF8A7A"
        opacity="0.45"
      />

      <line
        x1="-8.5"
        y1="0"
        x2="5.5"
        y2="0"
        stroke="#262220"
        strokeWidth="1.1"
      />

      <circle cx="1.5" cy="-2.5" r="1.15" fill="#262220" />
      <circle cx="-2.5" cy="-3.1" r="1.25" fill="#262220" />
      <circle cx="-5.2" cy="-1.6" r="0.95" fill="#262220" />

      <circle cx="1.5" cy="2.5" r="1.15" fill="#262220" />
      <circle cx="-2.5" cy="3.1" r="1.25" fill="#262220" />
      <circle cx="-5.2" cy="1.6" r="0.95" fill="#262220" />
    </g>
  );
}

export default function RootBackground({
  hasSearched,
  titleRef,
}: RootBackgroundProps) {
  const [origin, setOrigin] = useState({ x: 720, y: 240 });
  const [size, setSize] = useState({ width: 1440, height: 1100 });
  const [isDark, setIsDark] = useState(false);
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false);

  useEffect(() => {
    const checkPreferences = () => {
      const root = document.documentElement;

      setIsDark(root.classList.contains("dark"));
      setPrefersReducedMotion(root.classList.contains("reduce-motion"));
    };

    checkPreferences();

    const observer = new MutationObserver(checkPreferences);

    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["class"],
    });

    return () => {
      observer.disconnect();
    };
  }, []);

  useEffect(() => {
    const updatePosition = () => {
      const width =
        document.documentElement.clientWidth || window.innerWidth;

      const height = Math.max(
        window.innerHeight,
        document.documentElement.scrollHeight
      );

      setSize({ width, height });

      if (titleRef?.current) {
        const rect = titleRef.current.getBoundingClientRect();

        if (rect.width > 0 || rect.height > 0) {
          setOrigin({
            x: rect.left + rect.width / 2 + window.scrollX,
            y: rect.top + rect.height / 2 + window.scrollY,
          });

          return;
        }
      }

      setOrigin(
        hasSearched
          ? { x: 145, y: 46 }
          : {
              x: width / 2,
              y: Math.min(window.innerHeight * 0.24, 250),
            }
      );
    };

    updatePosition();

    const t1 = setTimeout(updatePosition, 150);
    const t2 = setTimeout(updatePosition, 550);

    const resizeObserver = new ResizeObserver(updatePosition);
    resizeObserver.observe(document.body);

    window.addEventListener("resize", updatePosition);
    window.addEventListener("scroll", updatePosition, {
      passive: true,
    });

    return () => {
      clearTimeout(t1);
      clearTimeout(t2);

      resizeObserver.disconnect();

      window.removeEventListener("resize", updatePosition);
      window.removeEventListener("scroll", updatePosition);
    };
  }, [hasSearched, titleRef]);

  return (
    <div
      aria-hidden="true"
      className="absolute inset-0 z-0 pointer-events-none overflow-hidden"
    >
      <svg
        viewBox={`0 0 ${size.width} ${size.height}`}
        className={`w-full h-full transition-opacity duration-700 ${
          hasSearched ? "opacity-[0.28]" : "opacity-[0.24]"
        }`}
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <radialGradient
            id="title-origin-fade"
            gradientUnits="userSpaceOnUse"
            cx={origin.x}
            cy={origin.y}
            r="240"
          >
            <stop offset="0%" stopColor="white" stopOpacity="0.18" />
            <stop offset="50%" stopColor="white" stopOpacity="0.88" />
            <stop offset="100%" stopColor="white" stopOpacity="1" />
          </radialGradient>

          <radialGradient id="firefly-glow">
            <stop offset="0%" stopColor="#E9F59E" stopOpacity="1" />
            <stop offset="45%" stopColor="#B8D96C" stopOpacity="0.55" />
            <stop offset="100%" stopColor="#82966A" stopOpacity="0" />
          </radialGradient>

          <mask id="root-mask">
            <rect
              width={size.width}
              height={size.height}
              fill="url(#title-origin-fade)"
            />
          </mask>
        </defs>

        <g
          mask="url(#root-mask)"
          stroke="#6E8256"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <g
            style={{
              transform: `translate(${origin.x}px, ${origin.y}px)`,
              transition: "transform 500ms cubic-bezier(0.22, 1, 0.36, 1)",
            }}
          >
            <g strokeWidth="2.5">
              <path d="M-40 0 C-180 -15 -340 -40 -520 -10 C-680 15 -840 -20 -1020 10" />
              <path d="M-25 -15 C-140 -80 -290 -140 -460 -190 C-610 -235 -760 -260 -920 -300" />
              <path d="M-30 15 C-170 90 -310 210 -450 350 C-580 480 -710 630 -850 790" />

              <path d="M40 0 C220 -15 440 -45 680 -10 C920 25 1180 -20 1480 20 C1650 40 1780 20 1900 30" />
              <path d="M25 -15 C170 -85 360 -145 580 -195 C800 -245 1040 -270 1320 -310" />
              <path d="M30 15 C210 100 410 230 630 390 C850 550 1090 730 1360 930 C1520 1050 1680 1160 1820 1260" />
              <path d="M45 10 C280 55 540 130 820 230 C1100 330 1390 440 1720 560" />

              <path d="M-15 20 C-75 180 -130 360 -190 560 C-245 750 -310 940 -380 1140" />
              <path d="M15 20 C85 180 150 360 225 560 C295 750 375 940 465 1140" />
              <path d="M5 25 C25 240 15 480 45 740 C70 960 55 1160 80 1340" />
            </g>

            <g strokeWidth="1.65">
              <path d="M-340 -25 C-420 -75 -520 -95 -630 -125 C-720 -150 -810 -160 -900 -155" />
              <path d="M-520 -10 C-590 60 -680 120 -790 170 C-860 200 -920 220 -980 235" />
              <path d="M-310 210 C-420 225 -530 265 -650 315 C-750 355 -840 395 -930 435" />
              <path d="M-450 350 C-490 460 -545 570 -620 680 C-685 775 -750 860 -820 950" />

              <path d="M440 -25 C540 -80 660 -105 800 -135 C920 -160 1050 -170 1190 -160" />
              <path d="M680 -10 C780 65 900 130 1040 185 C1160 230 1290 260 1430 285" />
              <path d="M1180 -5 C1280 75 1400 145 1540 205 C1660 255 1780 290 1900 320" />
              <path d="M410 230 C540 245 680 290 840 350 C980 400 1130 455 1290 510" />
              <path d="M630 390 C680 510 750 630 840 760 C920 875 1010 980 1110 1090" />
              <path d="M820 230 C950 180 1100 155 1270 145 C1410 135 1560 145 1710 165" />

              <path d="M-130 360 C-215 435 -305 520 -405 620 C-490 705 -570 800 -640 910" />
              <path d="M150 360 C245 435 345 520 455 620 C550 705 640 800 720 910" />
              <path d="M-190 560 C-155 680 -130 810 -145 940 L-160 1120" />
              <path d="M225 560 C185 680 160 810 175 940 L190 1120" />
              <path d="M0 -25 C-10 -105 -25 -190 -40 -280" />
              <path d="M10 -25 C35 -110 65 -195 100 -285" />
            </g>

            <g strokeWidth="1.05">
              <path d="M-630 -125 C-685 -165 -735 -195 -785 -225" />
              <path d="M-680 120 C-735 95 -795 80 -860 75" />
              <path d="M-650 315 C-705 375 -755 435 -805 500" />
              <path d="M-405 620 C-465 660 -520 705 -570 755" />

              <path d="M800 -135 C865 -175 925 -205 985 -235" />
              <path d="M900 130 C965 100 1035 85 1110 80" />
              <path d="M1400 145 C1475 110 1555 90 1640 85" />
              <path d="M840 350 C905 415 965 480 1025 550" />
              <path d="M455 620 C525 660 590 705 650 755" />
              <path d="M840 760 C915 805 985 855 1050 910" />

              <path d="M-245 750 C-295 805 -340 865 -380 930" />
              <path d="M295 750 C345 805 390 865 430 930" />
              <path d="M45 740 C95 815 135 895 170 980" />
            </g>

            <g strokeWidth="0.75">
              <path d="M-790 170 L-840 145 M-790 170 L-830 205" />
              <path d="M-805 500 L-850 480 M-805 500 L-835 540" />
              <path d="M-570 755 L-615 740 M-570 755 L-595 795" />

              <path d="M1040 185 L1095 160 M1040 185 L1080 220" />
              <path d="M1540 205 L1600 180 M1540 205 L1585 240" />
              <path d="M1025 550 L1075 530 M1025 550 L1055 590" />
              <path d="M650 755 L700 740 M650 755 L680 795" />
              <path d="M1050 910 L1100 895 M1050 910 L1080 950" />

              <path d="M-380 930 L-420 975 M-380 930 L-355 985" />
              <path d="M430 930 L470 975 M430 930 L405 985" />
            </g>

            {!isDark &&
              !prefersReducedMotion &&
              LADYBUG_TRACKS.map((bug) => (
                <g key={bug.id}>
                  <LadybugSprite scale={bug.scale} />
                  <animateMotion
                    path={bug.path}
                    dur={bug.duration}
                    begin={bug.begin}
                    repeatCount="indefinite"
                    rotate="auto"
                    calcMode="linear"
                  />
                </g>
              ))}

{isDark &&
  !prefersReducedMotion &&
  FIREFLIES.map((ff) => (
    <FireflySprite key={ff.id} ff={ff} />
  ))}
          </g>
        </g>
      </svg>
    </div>
  );
}