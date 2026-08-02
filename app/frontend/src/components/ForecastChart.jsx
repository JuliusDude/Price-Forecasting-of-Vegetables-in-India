import React from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ComposedChart, Line } from 'recharts';

export const ForecastChart = ({ data }) => {
  if (!data || data.length === 0) return null;

  const chartData = data.map(d => ({
    date: new Date(d.date).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }),
    price: d.price,
    confidenceRange: [d.low, d.high]
  }));

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const item = payload[0]?.payload;
      return (
        <div style={{
          background: 'var(--surface)',
          padding: '12px 14px',
          border: '1px solid var(--border)',
          borderRadius: '8px',
          boxShadow: 'var(--shadow-md)',
          fontFamily: "var(--font-mono)",
          minWidth: '140px'
        }}>
          <p style={{
            margin: '0 0 4px 0',
            fontSize: '11px',
            color: 'var(--text-muted)',
            letterSpacing: '0.05em',
            textTransform: 'uppercase'
          }}>
            {label}
          </p>
          <p style={{
            margin: 0,
            fontSize: '18px',
            fontWeight: 700,
            color: 'var(--gold)',
            fontVariantNumeric: 'tabular-nums'
          }}>
            ₹{payload[0]?.value?.toFixed(2)}
          </p>
          {item?.confidenceRange && (
            <p style={{
              margin: '4px 0 0 0',
              fontSize: '10px',
              color: 'var(--text-sub)'
            }}>
              Range: ₹{item.confidenceRange[0]?.toFixed(0)} – ₹{item.confidenceRange[1]?.toFixed(0)}
            </p>
          )}
        </div>
      );
    }
    return null;
  };

  return (
    <div style={{ width: '100%', height: 220, marginTop: 12 }}>
      <ResponsiveContainer>
        <ComposedChart data={chartData} margin={{ top: 12, right: 12, left: -16, bottom: 0 }}>
          <CartesianGrid
            strokeDasharray="3 3"
            vertical={false}
            stroke="var(--border)"
          />
          <XAxis
            dataKey="date"
            tick={{ fill: 'var(--text-muted)', fontSize: 10, fontFamily: "var(--font-mono)" }}
            axisLine={false}
            tickLine={false}
            tickMargin={8}
            minTickGap={20}
          />
          <YAxis
            tick={{ fill: 'var(--text-muted)', fontSize: 10, fontFamily: "var(--font-mono)" }}
            axisLine={false}
            tickLine={false}
            tickFormatter={(v) => `₹${v}`}
            width={46}
          />
          <Tooltip content={<CustomTooltip />} />
          <Area
            type="monotone"
            dataKey="confidenceRange"
            stroke="none"
            fill="var(--gold)"
            opacity={0.18}
          />
          <Line
            type="monotone"
            dataKey="price"
            stroke="var(--brand)"
            strokeWidth={2.5}
            dot={{ r: 3, fill: 'var(--brand)', strokeWidth: 2, stroke: 'var(--surface)' }}
            activeDot={{ r: 5, fill: 'var(--gold)', stroke: 'var(--surface)', strokeWidth: 2 }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
};
