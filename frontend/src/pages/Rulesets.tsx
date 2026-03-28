import { useState } from "react";
import { useApi } from "../hooks/useApi";
import api, { type Ruleset } from "../utils/api";

const CATEGORIES = [
  "security",
  "performance",
  "style",
  "bugs",
  "best_practices",
  "documentation",
];

export default function Rulesets() {
  const { data: rulesets, loading, error, refetch } = useApi<Ruleset[]>(
    () => api.getRulesets(),
    []
  );
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    name: "",
    description: "",
    categories: [...CATEGORIES],
    severity_threshold: "info",
    max_comments_per_file: 10,
    max_comments_per_review: 50,
    custom_instructions: "",
  });

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createRuleset({
        ...formData,
        rules: {},
      });
      setShowForm(false);
      setFormData({
        name: "",
        description: "",
        categories: [...CATEGORIES],
        severity_threshold: "info",
        max_comments_per_file: 10,
        max_comments_per_review: 50,
        custom_instructions: "",
      });
      refetch();
    } catch {
      // Error handling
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
        <p className="text-gray-500">Unable to load rulesets.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <p className="text-sm text-gray-500">
          Configure review rulesets to control what CodeReview AI checks for.
        </p>
        <button className="btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "New Ruleset"}
        </button>
      </div>

      {/* Create Form */}
      {showForm && (
        <form onSubmit={handleCreate} className="card space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Name</label>
            <input
              className="input mt-1"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Description</label>
            <input
              className="input mt-1"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Categories</label>
            <div className="flex flex-wrap gap-2">
              {CATEGORIES.map((cat) => (
                <label key={cat} className="flex items-center gap-1.5 text-sm">
                  <input
                    type="checkbox"
                    checked={formData.categories.includes(cat)}
                    onChange={(e) => {
                      const updated = e.target.checked
                        ? [...formData.categories, cat]
                        : formData.categories.filter((c) => c !== cat);
                      setFormData({ ...formData, categories: updated });
                    }}
                    className="h-4 w-4 rounded border-gray-300 text-brand-600"
                  />
                  {cat}
                </label>
              ))}
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Custom Instructions</label>
            <textarea
              className="input mt-1"
              rows={3}
              value={formData.custom_instructions}
              onChange={(e) => setFormData({ ...formData, custom_instructions: e.target.value })}
              placeholder="Additional instructions for the AI reviewer..."
            />
          </div>
          <div className="flex gap-3">
            <button type="submit" className="btn-primary">
              Create Ruleset
            </button>
            <button type="button" className="btn-secondary" onClick={() => setShowForm(false)}>
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* Rulesets List */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {rulesets?.map((ruleset) => (
          <div key={ruleset.id} className="card">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-sm font-semibold text-gray-900">{ruleset.name}</h3>
                {ruleset.description && (
                  <p className="mt-1 text-xs text-gray-500">{ruleset.description}</p>
                )}
              </div>
              {ruleset.is_default && <span className="badge-info">Default</span>}
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {ruleset.categories.map((cat) => (
                <span key={cat} className="badge bg-gray-100 text-gray-600">
                  {cat}
                </span>
              ))}
            </div>
            <div className="mt-3 text-xs text-gray-500">
              Threshold: {ruleset.severity_threshold} | Max comments/file:{" "}
              {ruleset.max_comments_per_file} | Max comments/review:{" "}
              {ruleset.max_comments_per_review}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
