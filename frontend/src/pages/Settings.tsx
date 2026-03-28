import { useState } from "react";

export default function Settings() {
  const [provider, setProvider] = useState("anthropic");
  const [model, setModel] = useState("claude-sonnet-4-20250514");

  return (
    <div className="max-w-2xl space-y-8">
      {/* GitHub Connection */}
      <div className="card">
        <h3 className="text-sm font-semibold text-gray-900">GitHub Connection</h3>
        <p className="mt-1 text-sm text-gray-500">
          Manage your GitHub App installation and OAuth connection.
        </p>
        <div className="mt-4">
          <button className="btn-primary">Connect GitHub Account</button>
        </div>
      </div>

      {/* LLM Provider */}
      <div className="card">
        <h3 className="text-sm font-semibold text-gray-900">LLM Provider</h3>
        <p className="mt-1 text-sm text-gray-500">
          Choose which AI model reviews your code.
        </p>
        <div className="mt-4 space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Provider</label>
            <select
              className="input mt-1"
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
            >
              <option value="anthropic">Anthropic (Claude)</option>
              <option value="openai">OpenAI (GPT)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Model</label>
            <select
              className="input mt-1"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            >
              {provider === "anthropic" ? (
                <>
                  <option value="claude-sonnet-4-20250514">Claude Sonnet 4</option>
                  <option value="claude-opus-4-20250514">Claude Opus 4</option>
                </>
              ) : (
                <>
                  <option value="gpt-4o">GPT-4o</option>
                  <option value="gpt-4o-mini">GPT-4o Mini</option>
                </>
              )}
            </select>
          </div>
        </div>
      </div>

      {/* Notifications */}
      <div className="card">
        <h3 className="text-sm font-semibold text-gray-900">Notifications</h3>
        <p className="mt-1 text-sm text-gray-500">
          Configure how you receive review notifications.
        </p>
        <div className="mt-4 space-y-3">
          <label className="flex items-center gap-3">
            <input
              type="checkbox"
              defaultChecked
              className="h-4 w-4 rounded border-gray-300 text-brand-600 focus:ring-brand-500"
            />
            <span className="text-sm text-gray-700">Email notifications for completed reviews</span>
          </label>
          <label className="flex items-center gap-3">
            <input
              type="checkbox"
              defaultChecked
              className="h-4 w-4 rounded border-gray-300 text-brand-600 focus:ring-brand-500"
            />
            <span className="text-sm text-gray-700">Post review comments on GitHub PR</span>
          </label>
          <label className="flex items-center gap-3">
            <input
              type="checkbox"
              className="h-4 w-4 rounded border-gray-300 text-brand-600 focus:ring-brand-500"
            />
            <span className="text-sm text-gray-700">Notify on critical issues only</span>
          </label>
        </div>
      </div>

      {/* Danger Zone */}
      <div className="card border-red-200">
        <h3 className="text-sm font-semibold text-red-600">Danger Zone</h3>
        <p className="mt-1 text-sm text-gray-500">
          Irreversible actions for your account.
        </p>
        <div className="mt-4">
          <button className="inline-flex items-center rounded-lg border border-red-300 bg-white px-4 py-2.5 text-sm font-semibold text-red-600 hover:bg-red-50">
            Delete Account
          </button>
        </div>
      </div>
    </div>
  );
}
