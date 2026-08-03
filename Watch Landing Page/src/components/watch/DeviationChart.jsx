import React, { useMemo, useState } from "react";
import { motion } from "framer-motion";
import { OBSERVED_DEVIATION, FORECAST_DEVIATION } from "@/lib/horologyData";

export default function DeviationChart({ animate = true }) {
  const [hover, setHover] = useState(null);

  const width = 1120;
  const height = 440;
  const padL = 74;
  const padR = 24;
  const padT = 40;
  const padB = 56;

  const observed = OBSERVED_DEVIATION;
  const forecast = FORECAST_DEVIATION;

  const allValues = useMemo(() => {
    const arr = [...observed];
    forecast.forEach((f) => arr.push(f.p, f.lo, f.hi));
    return arr;
  }, [observed, forecast]);

  const yMin = -0.5;
  const yMax = 1.0;

  const totalPoints = observed.length + forecast.length;
  const stepX = (width - padL - padR) / (totalPoints - 1);

  const xAt = (i) => padL + i * stepX;
  const yAt = (v) => padT + ((yMax - v) / (yMax - yMin)) * (height - padT - padB);

  const observedPath = observed
    .map((v, i) => `${i === 0 ? "M" : "L"} ${xAt(i)} ${yAt(v)}`)
    .join(" ");

  const lastObsIdx = observed.length - 1;
  const forecastPath = [
    `M ${xAt(lastObsIdx)} ${yAt(observed[lastObsIdx])}`,
    ...forecast.map((f, i) => `L ${xAt(lastObsIdx + 1 + i)} ${yAt(f.p)}`),
  ].join(" ");

  const upperPts = forecast.map((f, i) => `${xAt(lastObsIdx + 1 + i)},${yAt(f.hi)}`);
  const lowerPts = forecast.map((f, i) => `${xAt(lastObsIdx + 1 + i)},${yAt(f.lo)}`).reverse();
  const bandPoints = [
    `${xAt(lastObsIdx)},${yAt(observed[lastObsIdx])}`,
    ...upperPts,
    ...lowerPts,
  ].join(" ");

  const gridSteps = 6;
  const gridLines = Array.from({ length: gridSteps + 1 }, (_, i) => {
    const v = yMin + ((yMax - yMin) / gridSteps) * i;
    return { v, y: yAt(v) };
  });

  const transitionX = xAt(lastObsIdx);

  const onMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const scaleX = width / rect.width;
    const localX = (e.clientX - rect.left) * scaleX;
    const idx = Math.round((localX - padL) / stepX);
    if (idx < 0 || idx >= totalPoints) return setHover(null);
    if (idx <= lastObsIdx) {
      setHover({
        idx,
        type: "obs",
        v: observed[idx],
        x: xAt(idx),
        y: yAt(observed[idx]),
      });
    } else {
      const f = forecast[idx - lastObsIdx - 1];
      setHover({
        idx,
        type: "fc",
        v: f.p,
        lo: f.lo,
        hi: f.hi,
        x: xAt(idx),
        y: yAt(f.p),
      });
    }
  };

  return (
    <div className="relative w-full" style={{ color: "var(--ink)" }}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full h-auto"
        onMouseMove={onMove}
        onMouseLeave={() => setHover(null)}
        role="img"
        aria-label="Calibre 9021 Timing Deviation Chart: 30 days observed, 14 days predicted drift with confidence band"
      >
        <defs>
          <linearGradient id="bandGradWatch" x1="0" x2="1" y1="0" y2="0">
            <stop offset="0%" stopColor="var(--gold)" stopOpacity="0.30" />
            <stop offset="100%" stopColor="var(--gold)" stopOpacity="0.08" />
          </linearGradient>

          <clipPath id="revealClipWatch">
            <motion.rect
              x={padL}
              y={0}
              height={height}
              initial={{ width: animate ? 0 : width - padL - padR }}
              animate={{ width: width - padL - padR }}
              transition={{ duration: 2.2, ease: [0.7, 0, 0.15, 1], delay: 0.35 }}
            />
          </clipPath>

          <clipPath id="bandClipWatch">
            <motion.rect
              x={transitionX}
              y={0}
              height={height}
              initial={{ width: animate ? 0 : width - transitionX - padR }}
              animate={{ width: width - transitionX - padR }}
              transition={{ duration: 1.6, ease: [0.7, 0, 0.15, 1], delay: 1.4 }}
            />
          </clipPath>
        </defs>

        {/* Horizontal gridlines */}
        {gridLines.map((g, i) => (
          <g key={i}>
            <line
              x1={padL}
              x2={width - padR}
              y1={g.y}
              y2={g.y}
              stroke="var(--border)"
              strokeWidth="1"
              strokeDasharray={g.v === 0 ? "" : "2 4"}
              opacity={g.v === 0 ? 0.8 : 0.4}
            />
            <text
              x={padL - 12}
              y={g.y + 4}
              textAnchor="end"
              fontSize="10.5"
              fill="var(--ink-2)"
              fontFamily="var(--font-mono)"
            >
              {g.v > 0 ? `+${g.v.toFixed(2)}s` : `${g.v.toFixed(2)}s`}
            </text>
          </g>
        ))}

        {/* Zero baseline highlight */}
        <line
          x1={padL}
          x2={width - padR}
          y1={yAt(0)}
          y2={yAt(0)}
          stroke="var(--brand)"
          strokeWidth="1"
          opacity="0.35"
        />

        {/* X-axis labels */}
        <text
          x={padL}
          y={height - padB + 22}
          fontSize="10.5"
          fill="var(--ink-2)"
          fontFamily="var(--font-mono)"
          letterSpacing="0.06em"
        >
          30 DAYS OBSERVED
        </text>
        <text
          x={transitionX}
          y={height - padB + 22}
          textAnchor="middle"
          fontSize="10.5"
          fill="var(--ink)"
          fontFamily="var(--font-mono)"
          letterSpacing="0.06em"
        >
          ISO 3159 TRANSITION
        </text>
        <text
          x={width - padR}
          y={height - padB + 22}
          textAnchor="end"
          fontSize="10.5"
          fill="var(--ink-2)"
          fontFamily="var(--font-mono)"
          letterSpacing="0.06em"
        >
          +14 DAYS THERMAL DRIFT
        </text>

        {/* Confidence band */}
        <g clipPath="url(#bandClipWatch)">
          <polygon points={bandPoints} fill="url(#bandGradWatch)" stroke="none" />
        </g>

        {/* Vertical divider at transition */}
        <line
          x1={transitionX}
          x2={transitionX}
          y1={padT}
          y2={height - padB}
          stroke="var(--ink-2)"
          strokeWidth="1"
          strokeDasharray="3 4"
          opacity="0.45"
        />

        {/* Observed line */}
        <g clipPath="url(#revealClipWatch)">
          <path
            d={observedPath}
            fill="none"
            stroke="var(--brand)"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </g>

        {/* Forecast line */}
        <g clipPath="url(#bandClipWatch)">
          <path
            d={forecastPath}
            fill="none"
            stroke="var(--gold)"
            strokeWidth="1.8"
            strokeDasharray="5 4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </g>

        {/* End marker on forecast peak */}
        <motion.g
          initial={{ opacity: animate ? 0 : 1 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.6, delay: 2.6 }}
        >
          <circle
            cx={xAt(totalPoints - 1)}
            cy={yAt(forecast[forecast.length - 1].p)}
            r="5"
            fill="var(--bg)"
            stroke="var(--gold)"
            strokeWidth="2"
          />
          <text
            x={xAt(totalPoints - 1) - 10}
            y={yAt(forecast[forecast.length - 1].p) - 14}
            textAnchor="end"
            fontSize="11"
            fill="var(--gold)"
            fontFamily="var(--font-mono)"
            fontWeight="500"
          >
            +0.40s / day
          </text>
        </motion.g>

        {/* Today marker */}
        <circle
          cx={transitionX}
          cy={yAt(observed[lastObsIdx])}
          r="4"
          fill="var(--brand)"
        />

        {/* Hover crosshair */}
        {hover && (
          <g>
            <line
              x1={hover.x}
              x2={hover.x}
              y1={padT}
              y2={height - padB}
              stroke="var(--ink)"
              strokeWidth="1"
              opacity="0.35"
            />
            <circle
              cx={hover.x}
              cy={hover.y}
              r="4"
              fill={hover.type === "obs" ? "var(--brand)" : "var(--gold)"}
            />
          </g>
        )}
      </svg>

      {/* Tooltip */}
      {hover && (
        <div
          className="absolute pointer-events-none px-3 py-2 text-xs font-mono tabular"
          style={{
            left: `${(hover.x / width) * 100}%`,
            top: `${(hover.y / height) * 100}%`,
            transform: "translate(-50%, calc(-100% - 14px))",
            background: "var(--ink)",
            color: "var(--bg)",
            whiteSpace: "nowrap",
          }}
        >
          <div className="opacity-70 mb-0.5" style={{ letterSpacing: "0.06em" }}>
            {hover.type === "obs" ? "OBSERVED RATE" : "PREDICTED DRIFT"}
          </div>
          <div>
            {hover.v >= 0 ? `+${hover.v.toFixed(2)}s` : `${hover.v.toFixed(2)}s`} / day
          </div>
          {hover.type === "fc" && (
            <div className="opacity-70 mt-0.5">
              Range: {hover.lo.toFixed(2)}s to {hover.hi.toFixed(2)}s
            </div>
          )}
        </div>
      )}

      {/* Legend */}
      <div
        className="mt-6 flex flex-wrap items-center gap-x-8 gap-y-3 font-mono text-[11px] tabular"
        style={{ color: "var(--ink-2)", letterSpacing: "0.06em" }}
      >
        <span className="inline-flex items-center gap-2">
          <span className="inline-block w-6 h-[2px]" style={{ background: "var(--brand)" }} />
          30-DAY OBSERVED RATE
        </span>
        <span className="inline-flex items-center gap-2">
          <span
            className="inline-block w-6 h-[2px]"
            style={{
              background:
                "repeating-linear-gradient(90deg, var(--gold) 0 4px, transparent 4px 8px)",
            }}
          />
          14-DAY PREDICTED DRIFT
        </span>
        <span className="inline-flex items-center gap-2">
          <span
            className="inline-block w-6 h-2"
            style={{ background: "var(--gold)", opacity: 0.25 }}
          />
          95% THERMAL CONFIDENCE REGION
        </span>
      </div>
    </div>
  );
}
