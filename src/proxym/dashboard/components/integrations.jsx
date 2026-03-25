// components/integrations.jsx — Webhook integrations panel.
// Manages GitHub, GitLab, and Jira webhooks from the dashboard.

const useState = React.useState;
const useEffect = React.useEffect;
const useCallback = React.useCallback;

const SUPPORTED_WEBHOOK_SYSTEMS = [
  {
    id: "github",
    label: "GitHub",
    description: "Sync ticket status changes and orchestrator review comments to GitHub issues.",
  },
  {
    id: "gitlab",
    label: "GitLab",
    description: "Sync ticket status changes and orchestrator review comments to GitLab issues.",
  },
  {
    id: "jira",
    label: "Jira",
    description: "Sync ticket status changes and orchestrator review comments to Jira issues.",
  },
];

const WEBHOOK_PLACEHOLDERS = {
  github: "https://example.com/webhooks/github",
  gitlab: "https://example.com/webhooks/gitlab",
  jira: "https://example.com/webhooks/jira",
};

function _systemMeta(system) {
  return SUPPORTED_WEBHOOK_SYSTEMS.find((item) => item.id === system) || {
    id: system,
    label: system,
    description: "",
  };
}

function _extractErrorMessage(response, fallback) {
  if (!response) return fallback;
  if (typeof response === "string") return response;
  if (response.body) {
    if (typeof response.body === "string") return response.body;
    if (typeof response.body?.detail === "string") return response.body.detail;
    if (typeof response.body?.message === "string") return response.body.message;
  }
  if (typeof response.detail === "string") return response.detail;
  if (typeof response.message === "string") return response.message;
  return fallback;
}

function _formatWebhookTime(value) {
  if (!value) return "—";
  try {
    return new Date(value * 1000).toLocaleString();
  } catch (_err) {
    return "—";
  }
}

function useWebhookIntegrations() {
  const [webhooks, setWebhooks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [savingSystem, setSavingSystem] = useState("");
  const [testingSystem, setTestingSystem] = useState("");
  const [message, setMessage] = useState({ kind: "", text: "" });
  const [form, setForm] = useState({
    system: "github",
    url: "",
  });

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const data = await get("/dashboard/integrations/webhooks");
      if (data && data.ok === false) {
        throw new Error(_extractErrorMessage(data, "Failed to load webhooks"));
      }
      setWebhooks(Array.isArray(data) ? data : data?.webhooks || []);
      setMessage((current) => (current.kind === "error" ? { kind: "", text: "" } : current));
    } catch (err) {
      setWebhooks([]);
      setMessage({ kind: "error", text: err?.message || "Failed to load webhooks" });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const registerWebhook = useCallback(async (event) => {
    event.preventDefault();
    const url = form.url.trim();
    if (!url) {
      setMessage({ kind: "error", text: "Provide a webhook URL first." });
      return;
    }

    setSavingSystem(form.system);
    try {
      const response = await post("/dashboard/integrations/webhooks", {
        system: form.system,
        url,
      });
      if (response && response.ok === false) {
        throw new Error(_extractErrorMessage(response, "Failed to register webhook"));
      }
      setMessage({ kind: "success", text: `Registered ${form.system} webhook.` });
      setForm((current) => ({ ...current, url: "" }));
      await refresh();
    } catch (err) {
      setMessage({ kind: "error", text: err?.message || "Failed to register webhook" });
    } finally {
      setSavingSystem("");
    }
  }, [form.system, form.url, refresh]);

  const deleteWebhook = useCallback(async (system) => {
    if (globalThis.confirm && !globalThis.confirm(`Delete the ${system} webhook?`)) {
      return;
    }

    setSavingSystem(system);
    try {
      const response = await del(`/dashboard/integrations/webhooks/${system}`);
      if (response && response.ok === false) {
        throw new Error(_extractErrorMessage(response, "Failed to delete webhook"));
      }
      setMessage({ kind: "success", text: `Deleted ${system} webhook.` });
      await refresh();
    } catch (err) {
      setMessage({ kind: "error", text: err?.message || "Failed to delete webhook" });
    } finally {
      setSavingSystem("");
    }
  }, [refresh]);

  const testWebhook = useCallback(async (system, url) => {
    setTestingSystem(system);
    try {
      const response = await post(
        `/dashboard/integrations/webhooks/test?system=${encodeURIComponent(system)}&url=${encodeURIComponent(url)}`,
        {}
      );
      if (response && response.ok === false) {
        throw new Error(_extractErrorMessage(response, "Failed to test webhook"));
      }
      setMessage({ kind: "success", text: `Sent a test payload to ${system}.` });
    } catch (err) {
      setMessage({ kind: "error", text: err?.message || "Failed to test webhook" });
    } finally {
      setTestingSystem("");
    }
  }, []);

  return {
    webhooks,
    loading,
    form,
    setForm,
    message,
    savingSystem,
    testingSystem,
    refresh,
    registerWebhook,
    deleteWebhook,
    testWebhook,
  };
}

function IntegrationsPanel() {
  const {
    webhooks,
    loading,
    form,
    setForm,
    message,
    savingSystem,
    testingSystem,
    registerWebhook,
    deleteWebhook,
    testWebhook,
  } = useWebhookIntegrations();

  const messageClass = message.kind === "success"
    ? "border-emerald-200 bg-emerald-50 text-emerald-700"
    : message.kind === "error"
      ? "border-red-200 bg-red-50 text-red-700"
      : "border-blue-200 bg-blue-50 text-blue-700";

  return (
    <div className="space-y-6">
      <Card
        title="Webhook integrations"
        badge={<StatusBadge ok={webhooks.length > 0} label={`${webhooks.length} configured`} />}
      >
        <div className="space-y-4">
          <p className="text-sm text-gray-500">
            Register GitHub, GitLab, or Jira webhooks to receive ticket status changes,
            manual updates, and LLM review comments.
          </p>

          <div className="grid gap-4 xl:grid-cols-[minmax(0,1.35fr)_minmax(280px,0.65fr)]">
            <form onSubmit={registerWebhook} className="space-y-3 rounded-lg border border-gray-200 p-4">
              <div className="grid gap-3 md:grid-cols-2">
                <label className="space-y-1 text-sm">
                  <span className="block text-xs font-medium uppercase tracking-wide text-gray-500">System</span>
                  <select
                    value={form.system}
                    onChange={(event) => setForm((current) => ({ ...current, system: event.target.value }))}
                    className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-gray-900"
                  >
                    {SUPPORTED_WEBHOOK_SYSTEMS.map((system) => (
                      <option key={system.id} value={system.id}>{system.label}</option>
                    ))}
                  </select>
                </label>

                <label className="space-y-1 text-sm">
                  <span className="block text-xs font-medium uppercase tracking-wide text-gray-500">Webhook URL</span>
                  <input
                    value={form.url}
                    onChange={(event) => setForm((current) => ({ ...current, url: event.target.value }))}
                    placeholder={WEBHOOK_PLACEHOLDERS[form.system]}
                    className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-gray-900"
                  />
                </label>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="submit"
                  disabled={savingSystem === form.system}
                  className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-500 disabled:cursor-not-allowed disabled:bg-blue-300"
                >
                  {savingSystem === form.system ? "Saving…" : "Register webhook"}
                </button>
                <button
                  type="button"
                  onClick={() => setForm({ system: form.system, url: "" })}
                  className="rounded-lg border border-gray-200 bg-white px-4 py-2 text-sm font-medium text-gray-700 transition-colors hover:bg-gray-50"
                >
                  Clear
                </button>
              </div>
            </form>

            <div className="rounded-lg border border-gray-200 bg-gray-50 p-4 text-sm text-gray-600">
              <h4 className="mb-2 text-sm font-semibold text-gray-900">What gets synced</h4>
              <ul className="space-y-2">
                <li>Ticket status transitions from the orchestrator.</li>
                <li>LLM-generated review comments and audit notes.</li>
                <li>Manual ticket edits that change workflow state.</li>
              </ul>
              <p className="mt-3 text-xs text-gray-500">
                Test payloads use the same shape as real events, so you can validate payload mapping before going live.
              </p>
            </div>
          </div>
        </div>
      </Card>

      {message.text && (
        <div className={`rounded-lg border px-4 py-3 text-sm ${messageClass}`} role="status">
          {message.text}
        </div>
      )}

      <Card title="Registered webhooks">
        {loading ? (
          <p className="text-sm text-gray-500">Loading webhook registrations…</p>
        ) : webhooks.length === 0 ? (
          <div className="rounded-lg border border-dashed border-gray-200 bg-gray-50 p-4 text-sm text-gray-500">
            No webhooks registered yet. Add one above to mirror ticket changes into GitHub, GitLab, or Jira.
          </div>
        ) : (
          <div className="space-y-3">
            {webhooks.map((webhook) => {
              const meta = _systemMeta(webhook.system);
              const isBusy = savingSystem === webhook.system || testingSystem === webhook.system;
              return (
                <div key={webhook.system} className="rounded-lg border border-gray-200 p-4">
                  <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                    <div className="min-w-0 space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <h4 className="font-semibold text-gray-900">{meta.label}</h4>
                        <StatusBadge ok={webhook.status === "active"} label={webhook.status || "unknown"} />
                      </div>
                      <p className="text-sm text-gray-500">{meta.description}</p>
                      <p className="break-all font-mono text-xs text-gray-600">{webhook.url}</p>
                      <div className="flex flex-wrap gap-3 text-xs text-gray-500">
                        <span>Registered: {_formatWebhookTime(webhook.created_at)}</span>
                        <span>Updated: {_formatWebhookTime(webhook.updated_at)}</span>
                      </div>
                    </div>

                    <div className="flex flex-wrap gap-2 lg:justify-end">
                      <button
                        type="button"
                        onClick={() => testWebhook(webhook.system, webhook.url)}
                        disabled={isBusy}
                        className="rounded-lg border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-medium text-blue-700 transition-colors hover:bg-blue-100 disabled:cursor-not-allowed disabled:opacity-60"
                      >
                        {testingSystem === webhook.system ? "Testing…" : "Test"}
                      </button>
                      <button
                        type="button"
                        onClick={() => deleteWebhook(webhook.system)}
                        disabled={isBusy}
                        className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-medium text-red-700 transition-colors hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-60"
                      >
                        {savingSystem === webhook.system ? "Deleting…" : "Delete"}
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
}
