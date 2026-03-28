import { useApi } from "../hooks/useApi";
import api, { type Repository } from "../utils/api";

export default function Repositories() {
  const { data: repos, loading, error, refetch } = useApi<Repository[]>(
    () => api.getRepositories(),
    []
  );

  const toggleAutoReview = async (repo: Repository) => {
    try {
      await api.updateRepository(repo.id, { auto_review: !repo.auto_review });
      refetch();
    } catch {
      // Error handling would go here
    }
  };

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
        <p className="text-gray-500">Unable to load repositories.</p>
      </div>
    );
  }

  if (!repos || repos.length === 0) {
    return (
      <div className="card text-center py-12">
        <h3 className="text-lg font-semibold text-gray-900">No repositories</h3>
        <p className="mt-2 text-gray-500">
          Connect repositories through the GitHub App to start reviewing PRs.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {repos.map((repo) => (
          <div key={repo.id} className="card">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-sm font-semibold text-gray-900">{repo.full_name}</h3>
                {repo.description && (
                  <p className="mt-1 text-xs text-gray-500 line-clamp-2">{repo.description}</p>
                )}
              </div>
              <span
                className={`badge ${repo.is_active ? "badge-success" : "bg-gray-100 text-gray-500"}`}
              >
                {repo.is_active ? "Active" : "Inactive"}
              </span>
            </div>

            <div className="mt-4 flex items-center gap-3 text-xs text-gray-500">
              {repo.language && (
                <span className="flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-full bg-brand-500" />
                  {repo.language}
                </span>
              )}
              <span>{repo.default_branch}</span>
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-gray-100 pt-4">
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={repo.auto_review}
                  onChange={() => toggleAutoReview(repo)}
                  className="h-4 w-4 rounded border-gray-300 text-brand-600 focus:ring-brand-500"
                />
                Auto Review
              </label>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
