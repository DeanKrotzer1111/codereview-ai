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
  Legend,
} from "recharts";
import StatCard from "../components/StatCard";
import { useApi } from "../hooks/useApi";
import api, { type Analytics } from "../utils/api";

const SEVERITY_COLORS: Record<string, string> = {
  critical: "#dc2626",
  error: "#ef4444",
  warning: "#f59e0b",
  info: "#3b82f6",
};

const CATEGORY_COLORS = [
  "#4c6ef5",
  "#7950f2",
  "#e64980",
  "#fd7e14",
  "#20c997",
  "#845ef7",
];

export default function Dashboard() {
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

  if (error) {
    return (
      <div className="card text-center py-12">
        <p className="text-gray-500">Unable to load analytics. Connect your account to get started.</p>
      </div>
    );
  }

  if (!analytics) return null;

  const statusData = Object.entries(analytics.reviews_by_status).map(
    ([status, count]) => ({ name: status, value: count })
  );

  return (
    <div className="space-y-8">
      {/* Stats Grid */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Reviews"
          value={analytics.total_reviews}
          subtitle="All time"
        />
        <StatCard
          title="Issues Found"
          value={analytics.total_comments}
          subtitle={`~${analytics.average_issues_per_review.toFixed(1)} per review`}
        />
        <StatCard
          title="Avg. Score"
          value={analytics.average_score?.toFixed(1) ?? "N/A"}
          subtitle="Out of 10"
        />
        <StatCard
          title="Repositories"
          value={analytics.total_repositories}
          subtitle="Connected"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Severity Distribution */}
        <div className="card">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">
            Issues by Severity
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={analytics.top_severity}
                  dataKey="count"
                  nameKey="severity"
                  cx="50%"
                  cy="50%"
                  outerRadius={90}
                  innerRadius={50}
                  paddingAngle={3}
                  label={({ severity, count }) => `${severity}: ${count}`}
                >
                  {analytics.top_severity.map((entry, index) => (
                    <Cell
                      key={entry.severity}
                      fill={SEVERITY_COLORS[entry.severity] ?? CATEGORY_COLORS[index % CATEGORY_COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Category Distribution */}
        <div className="card">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">
            Issues by Category
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.top_categories} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" />
                <YAxis type="category" dataKey="category" width={120} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                  {analytics.top_categories.map((_entry, index) => (
                    <Cell key={index} fill={CATEGORY_COLORS[index % CATEGORY_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Reviews by Status */}
      {statusData.length > 0 && (
        <div className="card">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">
            Reviews by Status
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={statusData}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#4c6ef5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}
