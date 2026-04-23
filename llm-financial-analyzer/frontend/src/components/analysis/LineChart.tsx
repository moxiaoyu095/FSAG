export type LinePoint = Record<string, number | string | null | undefined>;

type Series = {
  key: string;
  label: string;
  color: string;
  dashed?: boolean;
};

function toNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

export default function LineChart({
  points,
  series,
  height = 280,
}: {
  points: LinePoint[];
  series: Series[];
  height?: number;
}) {
  const width = 760;
  const padding = 24;
  const values = points.flatMap((point) =>
    series
      .map((item) => toNumber(point[item.key]))
      .filter((value): value is number => value !== null)
  );

  if (points.length < 2 || values.length === 0) {
    return (
      <div
        style={{
          height,
          borderRadius: 18,
          border: "1px dashed var(--line)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          color: "var(--muted)",
        }}
      >
        Not enough points for a chart yet.
      </div>
    );
  }

  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || max || 1;
  const chartMin = min - span * 0.08;
  const chartMax = max + span * 0.08;
  const xStep = (width - padding * 2) / Math.max(points.length - 1, 1);

  const toX = (index: number) => padding + index * xStep;
  const toY = (value: number) => height - padding - ((value - chartMin) / (chartMax - chartMin || 1)) * (height - padding * 2);

  return (
    <div>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        style={{
          width: "100%",
          height,
          borderRadius: 20,
          border: "1px solid var(--line)",
          background: "linear-gradient(180deg, rgba(9,29,42,0.92), rgba(6,16,24,0.92))",
        }}
      >
        {[0, 1, 2, 3].map((step) => {
          const value = chartMin + ((chartMax - chartMin) / 3) * step;
          const y = toY(value);
          return (
            <g key={step}>
              <line x1={padding} y1={y} x2={width - padding} y2={y} stroke="rgba(145,173,191,0.10)" strokeWidth="1" />
              <text x={padding} y={y - 6} fill="rgba(145,173,191,0.75)" fontSize="11">
                {value.toFixed(2)}
              </text>
            </g>
          );
        })}

        {series.map((item) => {
          const path = points
            .map((point, index) => {
              const value = toNumber(point[item.key]);
              if (value === null) {
                return null;
              }
              return `${index === 0 ? "M" : "L"} ${toX(index)} ${toY(value)}`;
            })
            .filter(Boolean)
            .join(" ");

          return (
            <path
              key={item.key}
              d={path}
              fill="none"
              stroke={item.color}
              strokeWidth="2.6"
              strokeDasharray={item.dashed ? "6 5" : undefined}
              strokeLinecap="round"
            />
          );
        })}
      </svg>

      <div style={{ marginTop: 10, display: "flex", flexWrap: "wrap", gap: 14 }}>
        {series.map((item) => (
          <div key={item.key} style={{ display: "flex", alignItems: "center", gap: 8, color: "var(--muted)" }}>
            <span
              style={{
                width: 18,
                height: 2,
                display: "inline-block",
                background: item.color,
                borderRadius: 999,
                opacity: item.dashed ? 0.7 : 1,
              }}
            />
            {item.label}
          </div>
        ))}
      </div>

      <div style={{ marginTop: 8, display: "flex", justifyContent: "space-between", color: "var(--muted)", fontSize: 12 }}>
        <span>{String(points[0]?.date ?? "")}</span>
        <span>{String(points[points.length - 1]?.date ?? "")}</span>
      </div>
    </div>
  );
}
