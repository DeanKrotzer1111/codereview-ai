import { useState } from "react";
import { Link } from "react-router-dom";
import StatusBadge from "../components/StatusBadge";
import { useApi } from "../hooks/useApi";
import api, { type ReviewList } from "../utils/api";

export default function Reviews() {
  const [page, setPage] = useState(1);
  const { data, loading, error } = useApi<ReviewList>(
    () => api.getReviews({ page: String(page), page_size: "20" }),
    [page]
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
        <p className="text-gray-500">Unable to load reviews.</p>
      </div>
    );
  }

  if (!data || data.items.length === 0) {
    return (
      <div className="card text-center py-12">
        <h3 className="text-lg font-semibold text-gray-900">No reviews yet</h3>
        <p className="mt-2 text-gray-500">
          Reviews will appear here once CodeReview AI processes a pull request.
        </p>
      </div>
    );
  }

  const totalPages = Math.ceil(data.total / data.page_size);

  return (
    <div className="space-y-6">
      <div className="card overflow-hidden p-0">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                Pull Request
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                Score
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                Issues
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                Date
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200 bg-white">
            {data.items.map((review) => (
              <tr key={review.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-6 py-4">
                  <Link
                    to={`/reviews/${review.id}`}
                    className="text-sm font-medium text-brand-600 hover:text-brand-700"
                  >
                    #{review.pr_number} {review.pr_title}
                  </Link>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {review.head_branch} &rarr; {review.base_branch}
                  </p>
                </td>
                <td className="px-6 py-4">
                  <StatusBadge status={review.status} />
                </td>
                <td className="px-6 py-4 text-sm text-gray-900">
                  {review.score != null ? `${review.score.toFixed(1)}/10` : "--"}
                </td>
                <td className="px-6 py-4 text-sm text-gray-900">
                  {review.issues_found}
                </td>
                <td className="px-6 py-4 text-sm text-gray-500">
                  {new Date(review.created_at).toLocaleDateString()}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-gray-500">
            Showing {(page - 1) * data.page_size + 1}--
            {Math.min(page * data.page_size, data.total)} of {data.total}
          </p>
          <div className="flex gap-2">
            <button
              className="btn-secondary"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Previous
            </button>
            <button
              className="btn-secondary"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
