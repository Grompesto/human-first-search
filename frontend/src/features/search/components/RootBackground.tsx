"use client";

import { RefObject, useEffect, useState } from "react";

type RootBackgroundProps = {
  hasSearched: boolean;
  titleRef?: RefObject<HTMLElement | null>;
};

export default function RootBackground({
  hasSearched,
  titleRef,
}: RootBackgroundProps) {
  const [origin, setOrigin] = useState({ x: 720, y: 240 });
  const [size, setSize] = useState({ width: 1440, height: 1100 });

  useEffect(() => {
    const updatePosition = () => {
      const width = document.documentElement.clientWidth || window.innerWidth;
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
          : { x: width / 2, y: Math.min(window.innerHeight * 0.24, 250) }
      );
    };

    updatePosition();
    const t1 = setTimeout(updatePosition, 150);
    const t2 = setTimeout(updatePosition, 550);

    const resizeObserver = new ResizeObserver(updatePosition);
    resizeObserver.observe(document.body);
    window.addEventListener("resize", updatePosition);

    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      resizeObserver.disconnect();
      window.removeEventListener("resize", updatePosition);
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
          hasSearched ? "opacity-[0.24]" : "opacity-[0.2]"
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
            {/* MAIN ROOTS */}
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

            {/* SECONDARY ROOTS */}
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

            {/* FINE ROOT BRANCHES */}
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

            {/* SMALL ROOT HAIRS */}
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
          </g>
        </g>
      </svg>
    </div>
  );
}