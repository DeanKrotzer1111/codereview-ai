import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
} from "recharts";
import StatCard from "../components/StatCard";
import { useApi } from "../hooks/useApi";
import api, { type Analytics } from "../utils/api";

const COLORS = ["#4c6ef5", "#7950f2", "#e64980", "#fd7e14", "#20c997", "#845ef7"];

export default function AnalyticsPage() {
  const { data: analytics, loading, error } = useApi<Analytics>(
    () => api.getAnalytics(),
    []
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin h-8 w-8 border-4 border-brand-600 border-t-transparent rounded-full" />
      </div>
    );
  }

  if (error || !analytics) {
    return (
      <div className="card text-center py-12">
        <p className="text-gray-500">Unable to load analytics data.</p>
      </div>
    );
  }

  const statusData = Object.entries(analytics.reviews_by_status).map(
    ([name, value]) => ({ name, value })
  );

  return (
    <div className="space-y-8">
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Total Reviews" value={analytics.total_reviews} />
        <StatCard title="Total Issues Found" value={analytics.total_comments} />
        <StatCard
          title="Avg. Score"
          value={analytics.average_score?.toFixed(1) ?? "N/A"}
        />
        <StatCard
          title="Avg. Issues/Review"
          value={analytics.average_issues_per_review.toFixed(1)}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Reviews by Day */}
        {analytics.reviews_by_day.length > 0 && (
          <div className="card">
            <h3 className="text-sm font-semibold text-gray-900 mb-4">
              Reviews Over Time
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={analytics.reviews_by_day}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="count"
                    stroke="#4c6ef5"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Review Status Distribution */}
        {statusData.length > 0 && (
          <div className="card">
            <h3 className="text-sm font-semibold text-gray-900 mb-4">
              Reviews by Status
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={statusData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={90}
                    innerRadius={50}
                    paddingAngle={3}
                    label
                  >
                    {statusData.map((_entry, index) => (
                      <Cell key={index} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Top Categories */}
        <div className="card">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">
            Top Issue Categories
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.top_categories}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {analytics.top_categories.map((_entry, index) => (
                    <Cell key={index} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Severity Breakdown */}
        <div className="card">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">
            Severity Breakdown
          </h3>
          <div className="space-y-3">
            {analytics.top_severity.map((item) => {
              const pct =
                analytics.total_comments > 0
                  ? (item.count / analytics.total_comments) * 100
                  : 0;
              const color: Record<string, string> = {
                critical: "bg-red-500",
                error: "bg-red-400",
                warning: "bg-yellow-400",
                info: "bg-blue-400",
              };
              return (
                <div key={item.severity}>
                  <div className="flex items-center justify-between text-sm">
                    <span className="capitalize text-gray-700">{item.severity}</span>
                    <span className="text-gray-500">
                      {item.count} ({pct.toFixed(0)}%)
                    </span>
                  </div>
                  <div className="mt-1 h-2 w-full rounded-full bg-gray-100">
                    <div
                      className={`h-2 rounded-full ${color[item.severity] ?? "bg-gray-400"}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
