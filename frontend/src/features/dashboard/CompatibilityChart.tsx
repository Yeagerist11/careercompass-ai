import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
export default function CompatibilityChart({
  recommended,
}: {
  recommended: { title: string; score: number | null }[];
}) {
  return (
    <div className="dashboard-chart" aria-hidden="true">
      <ResponsiveContainer width="100%" height={recommended.length * 44 + 36} minWidth={0}>
        <BarChart
          accessibilityLayer={false}
          data={recommended}
          layout="vertical"
          margin={{ right: 12 }}
        >
          <CartesianGrid stroke="var(--border)" horizontal={false} />
          <XAxis
            type="number"
            domain={[0, 100]}
            ticks={[0, 25, 50, 75, 100]}
            tick={{ fill: 'var(--muted)', fontSize: 11 }}
          />
          <YAxis
            type="category"
            dataKey="title"
            width={108}
            tick={{ fill: 'var(--text)', fontSize: 12 }}
            tickFormatter={(value) => (value.length > 16 ? value.slice(0, 15) + '…' : value)}
          />
          <Tooltip
            contentStyle={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              color: 'var(--text)',
            }}
            formatter={(value) => [`${Number(value).toFixed(2)} points`, 'Compatibility']}
          />
          <Bar
            dataKey="score"
            fill="var(--primary)"
            radius={[0, 4, 4, 0]}
            isAnimationActive={false}
            barSize={18}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
