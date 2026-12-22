import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ChartCard from "../common/ChartCard.jsx";

const STATUS_CLASS_COLORS = {
  "2xx": "#10b981",
  "3xx": "#a855f7",
  "4xx": "#f59e0b",
  "5xx": "#e11d48",
  "1xx": "#71717a",
};

const STATUS_CLASS_SHADES = {
  "2xx": ["#10b981", "#059669", "#34d399", "#16a34a"],
  "3xx": ["#a855f7", "#9333ea", "#c084fc", "#d946ef"],
  "4xx": ["#f59e0b", "#d97706", "#fbbf24", "#ea580c"],
  "5xx": ["#e11d48", "#be123c", "#f43f5e", "#dc2626"],
  "1xx": ["#71717a", "#52525b", "#a1a1aa"],
};

const PALETTE = [
  "#059669",
  "#d97706",
  "#a855f7",
  "#e11d48",
  "#ea580c",
  "#16a34a",
  "#c026d3",
  "#71717a",
];

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-zinc-200 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-3 py-2 text-xs text-zinc-900 dark:text-zinc-100 shadow-lg">
      {label !== undefined && (
        <div className="font-semibold text-zinc-800 dark:text-zinc-200 mb-1">{label}</div>
      )}
      {payload.map((entry, idx) => (
        <div key={idx} className="flex items-center gap-2">
          <span
            className="h-2 w-2 rounded-full"
            style={{ backgroundColor: entry.color || "#059669" }}
          />
          <span className="text-zinc-500 dark:text-zinc-400">{entry.name} :</span>
          <span className="font-semibold">{entry.value}</span>
        </div>
      ))}
    </div>
  );
}

export function TrafficTimelineChart({ chart, showErrorsOnly = false }) {
  const data = chart?.data || [];
  const hasErrors = data.some(
    (pt) => (pt.client_error_4xx || 0) > 0 || (pt.server_error_5xx || 0) > 0
  );

  if (showErrorsOnly) {
    return (
      <ChartCard
        title="Évolution des erreurs HTTP dans le temps"
        subtitle={chart?.granularity ? `Granularité : par ${chart.granularity}` : undefined}
        available={Boolean(chart?.available) && hasErrors}
        emptyReason={
          chart?.available
            ? "Aucune erreur HTTP (4xx ou 5xx) enregistrée sur cette sélection."
            : chart?.empty_reason
        }
      >
        <ResponsiveContainer width="100%" height={270}>
          <BarChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#52525b" opacity={0.25} />
            <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#71717a" }} minTickGap={18} />
            <YAxis tick={{ fontSize: 11, fill: "#71717a" }} allowDecimals={false} />
            <Tooltip content={<CustomTooltip />} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar
              dataKey="client_error_4xx"
              name="Erreurs client (4xx)"
              stackId="errors"
              fill="#f59e0b"
              radius={[2, 2, 0, 0]}
              maxBarSize={28}
            />
            <Bar
              dataKey="server_error_5xx"
              name="Erreurs serveur (5xx)"
              stackId="errors"
              fill="#e11d48"
              radius={[2, 2, 0, 0]}
              maxBarSize={28}
            />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>
    );
  }

  const showDot = data.length <= 45 ? { r: 2.5 } : false;

  return (
    <ChartCard
      title={chart?.title}
      subtitle={chart?.granularity ? `Granularité : par ${chart.granularity}` : undefined}
      available={chart?.available}
      emptyReason={chart?.empty_reason}
    >
      <ResponsiveContainer width="100%" height={270}>
        <AreaChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
          <defs>
            <linearGradient id="reqFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#10b981" stopOpacity={0.28} />
              <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#52525b" opacity={0.25} />
          <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#71717a" }} minTickGap={18} />
          <YAxis tick={{ fontSize: 11, fill: "#71717a" }} allowDecimals={false} />
          <Tooltip content={<CustomTooltip />} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Area
            type="linear"
            dataKey="requests"
            name="Requêtes totales"
            stroke="#10b981"
            strokeWidth={2}
            fill="url(#reqFill)"
            dot={data.length === 1 ? { r: 4 } : showDot}
            activeDot={{ r: 4 }}
          />
          <Line
            type="linear"
            dataKey="client_error_4xx"
            name="Erreurs client (4xx)"
            stroke="#f59e0b"
            strokeWidth={1.8}
            dot={showDot}
          />
          <Line
            type="linear"
            dataKey="server_error_5xx"
            name="Erreurs serveur (5xx)"
            stroke="#e11d48"
            strokeWidth={1.8}
            dot={showDot}
          />
        </AreaChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function TopResourcesBarChart({ chart }) {
  const data = (chart?.data || []).map((d) => ({
    ...d,
    shortUrl: d.url.length > 28 ? `${d.url.slice(0, 26)}…` : d.url,
  }));

  return (
    <ChartCard
      title={chart?.title}
      subtitle="Volume de requêtes par URL"
      available={chart?.available}
      emptyReason={chart?.empty_reason}
    >
      <ResponsiveContainer width="100%" height={270}>
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, left: 10, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#52525b" opacity={0.25} />
          <XAxis type="number" tick={{ fontSize: 11, fill: "#71717a" }} allowDecimals={false} />
          <YAxis
            type="category"
            dataKey="shortUrl"
            width={155}
            tick={{ fontSize: 11, fill: "#71717a" }}
          />
          <Tooltip content={<CustomTooltip />} />
          <Bar dataKey="requests" name="Requêtes" fill="#059669" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function StatusPieChart({ chart }) {
  const classCounters = {};
  const entries = (chart?.data || []).map((entry, idx) => {
    const cls = entry.status_class || "other";
    const countIdx = classCounters[cls] || 0;
    classCounters[cls] = countIdx + 1;
    const shades = STATUS_CLASS_SHADES[cls];
    const color = shades
      ? shades[countIdx % shades.length]
      : PALETTE[idx % PALETTE.length];
    return { ...entry, fillColor: color };
  });

  return (
    <ChartCard
      title={chart?.title}
      subtitle="Codes HTTP observés dans le jeu analysé"
      available={chart?.available}
      emptyReason={chart?.empty_reason}
    >
      <ResponsiveContainer width="100%" height={270}>
        <PieChart>
          <Pie
            data={entries}
            dataKey="count"
            nameKey="label"
            cx="50%"
            cy="50%"
            innerRadius={56}
            outerRadius={92}
            paddingAngle={2}
          >
            {entries.map((entry) => (
              <Cell key={entry.code} fill={entry.fillColor} />
            ))}
          </Pie>
          <Tooltip content={<CustomTooltip />} />
          <Legend wrapperStyle={{ fontSize: 11 }} />
        </PieChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function StatusClassBarChart({ chart }) {
  return (
    <ChartCard
      title={chart?.title}
      subtitle="Répartition par classe de réponse"
      available={chart?.available}
      emptyReason={chart?.empty_reason}
    >
      <ResponsiveContainer width="100%" height={270}>
        <BarChart data={chart?.data || []} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#52525b" opacity={0.25} />
          <XAxis dataKey="status_class" tick={{ fontSize: 12, fill: "#71717a" }} />
          <YAxis tick={{ fontSize: 11, fill: "#71717a" }} allowDecimals={false} />
          <Tooltip content={<CustomTooltip />} />
          <Bar dataKey="count" name="Requêtes" radius={[4, 4, 0, 0]}>
            {(chart?.data || []).map((entry) => (
              <Cell
                key={entry.status_class}
                fill={STATUS_CLASS_COLORS[entry.status_class] || "#059669"}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function SimpleBarChart({ chart, dataKeyX, dataKeyY = "count", seriesName = "Requêtes", color = "#059669" }) {
  return (
    <ChartCard
      title={chart?.title}
      available={chart?.available}
      emptyReason={chart?.empty_reason}
    >
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={chart?.data || []} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#52525b" opacity={0.25} />
          <XAxis dataKey={dataKeyX} tick={{ fontSize: 11, fill: "#71717a" }} />
          <YAxis tick={{ fontSize: 11, fill: "#71717a" }} allowDecimals={false} />
          <Tooltip content={<CustomTooltip />} />
          <Bar dataKey={dataKeyY} name={seriesName} fill={color} radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function DayHourHeatmapCard({ chart }) {
  const days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"];
  const cells = chart?.data || [];
  const maxVal = chart?.max_value || 1;

  const lookup = new Map();
  for (const c of cells) {
    lookup.set(`${c.day_index}-${c.hour}`, c.requests);
  }

  const subtitle = chart?.partial_coverage
    ? `Intensité des requêtes par jour et heure (UTC) — couverture partielle (${chart.unique_dates || 1} jour observé)`
    : "Intensité des requêtes par jour et heure (UTC)";

  return (
    <ChartCard
      title={chart?.title}
      subtitle={subtitle}
      available={chart?.available}
      emptyReason={chart?.empty_reason}
    >
      <div className="overflow-x-auto">
        <div className="min-w-[640px]">
          <div className="grid grid-cols-[90px_repeat(24,minmax(0,1fr))] gap-1 text-[10px] text-zinc-500 dark:text-zinc-400 mb-1">
            <div />
            {Array.from({ length: 24 }, (_, h) => (
              <div key={h} className="text-center">
                {h}h
              </div>
            ))}
          </div>
          <div className="space-y-1">
            {days.map((dayName, dIdx) => (
              <div
                key={dayName}
                className="grid grid-cols-[90px_repeat(24,minmax(0,1fr))] gap-1 items-center"
              >
                <div className="text-xs font-medium text-zinc-600 dark:text-zinc-300 pr-2">
                  {dayName}
                </div>
                {Array.from({ length: 24 }, (_, h) => {
                  const val = lookup.get(`${dIdx}-${h}`) || 0;
                  const ratio = maxVal > 0 ? val / maxVal : 0;
                  const bg =
                    val === 0
                      ? "bg-zinc-200/70 dark:bg-zinc-800"
                      : ratio < 0.25
                      ? "bg-emerald-500/25"
                      : ratio < 0.5
                      ? "bg-emerald-500/50"
                      : ratio < 0.75
                      ? "bg-emerald-500/75"
                      : "bg-emerald-600";
                  return (
                    <div
                      key={h}
                      title={`${dayName} ${h}h : ${val} requête(s)`}
                      className={`h-6 rounded ${bg} flex items-center justify-center text-[10px] font-mono ${
                        ratio >= 0.5 ? "text-white" : "text-zinc-600 dark:text-zinc-300"
                      }`}
                    >
                      {val > 0 ? val : ""}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        </div>
      </div>
    </ChartCard>
  );
}
