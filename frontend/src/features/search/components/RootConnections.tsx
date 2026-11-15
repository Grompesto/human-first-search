import React from "react";
import type { CardPosition } from "./SearchResultsGarden";

type RootConnectionsProps = {
    positions: CardPosition[];
};

export default function RootConnections({ positions }: RootConnectionsProps) {
    const width = 1000;
    const height = Math.max(600, positions.length * 150);
    const centerX = width / 2;

    const x0 = centerX;
    const y0 = 0;
    const x1 = centerX - 40;
    const y1 = height / 4;
    const x2 = centerX + 40;
    const y2 = (height / 4) * 3;
    const x3 = centerX;
    const y3 = height;

    const getTrunkXAtY = (targetY: number) => {
        const t = Math.max(0, Math.min(1, targetY / height));
        const mt = 1 - t;
        return (
            mt * mt * mt * x0 +
            3 * mt * mt * t * x1 +
            3 * mt * t * t * x2 +
            t * t * t * x3
        );
    };

    return (
        <svg 
            viewBox={`0 0 ${width} ${height}`}
            width="100%"
            height="100%"
            preserveAspectRatio="none"
            aria-hidden="true"
            className="overflow-visible"
        >
            <path
                d={`M ${x0} ${y0} C ${x1} ${y1}, ${x2} ${y2}, ${x3} ${y3}`}
                stroke="#82966A"
                strokeWidth="4"
                fill="none"
                strokeLinecap="round"
                className="animate-path"
                style={{ strokeDasharray: 1500, strokeDashoffset: 1500, animationDelay: '0s' }}
            />
            {positions.map((card, index) => {
                const startX = getTrunkXAtY(card.y);
                const startY = card.y;
                
                const isLeftCard = card.x < centerX;
                const cardWidth = 380;
                const endX = isLeftCard ? card.x + cardWidth : card.x;
                const endY = card.y;

                const offset = isLeftCard ? -50 : 50;
                const controlPointX1 = startX + offset;
                const controlPointY1 = startY;
                
                const controlPointX2 = endX + (isLeftCard ? 30 : -30);
                const controlPointY2 = endY;

                const leafX = startX + (endX - startX) * 0.55;
                const leafY = startY;
                
                const branchDelay = 0.4 + index * 0.2;
                const leafDelay = branchDelay + 0.35;

                const leafAngle = isLeftCard 
                    ? (index % 2 === 0 ? -35 : 145) 
                    : (index % 2 === 0 ? -145 : 35);

                return (
                    <g key={`branch-group-${card.id}`}>
                        <path
                            d={`M ${startX} ${startY} C ${controlPointX1} ${controlPointY1}, ${controlPointX2} ${controlPointY2}, ${endX} ${endY}`}
                            stroke="#82966A"
                            strokeWidth="3"
                            fill="none"
                            strokeLinecap="round"
                            className="animate-path"
                            style={{ 
                                strokeDasharray: 1500, 
                                strokeDashoffset: 1500, 
                                animationDelay: `${branchDelay}s` 
                            }}
                        />

                        <g transform={`translate(${leafX}, ${leafY}) rotate(${leafAngle})`}>
                            <path
                                d="M 0 0 C 6 -10, 18 -10, 24 0 C 18 10, 6 10, 0 0 Z"
                                fill="#9BB082"
                                stroke="#82966A"
                                strokeWidth="1.5"
                                className="animate-leaf"
                                style={{ animationDelay: `${leafDelay}s` }}
                            />
                            <path
                                d="M 2 0 L 18 0"
                                stroke="#82966A"
                                strokeWidth="1"
                                strokeLinecap="round"
                                className="animate-leaf"
                                style={{ animationDelay: `${leafDelay}s` }}
                            />
                        </g>
                    </g>
                );
            })}
        </svg>
    );
}