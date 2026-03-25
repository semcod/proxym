// components/integrations.jsx — Webhook integrations panel.
// Manages GitHub, GitLab, and Jira webhooks from the dashboard.

const useState = React.useState;
const useEffect = React.useEffect;
const useCallback = React.useCallback;
const useMemo = React.useMemo;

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

// Platform-specific configuration guides
const PLATFORM_GUIDES = {
  github: {
    settingsUrl: "https://github.com/{owner}/{repo}/settings/hooks",
    docsUrl: "https://docs.github.com/en/webhooks/using-webhooks/creating-webhooks",
    steps: [
      "Go to your repository → Settings → Webhooks",
      "Click 'Add webhook'",
      "Paste the webhook URL below into 'Payload URL'",
      "Set Content type to 'application/json'",
      "Select events: Issues, Issue comments, Pull requests (optional)",
      "Click 'Add webhook'"
    ],
    quickLink: "https://github.com/settings/hooks"
  },
  gitlab: {
    settingsUrl: "https://gitlab.com/{owner}/{repo}/-/settings/integrations",
    docsUrl: "https://docs.gitlab.com/ee/user/project/integrations/webhooks.html",
    steps: [
      "Go to your project → Settings → Webhooks",
      "Paste the webhook URL below into 'URL'",
      "Select Trigger events: Issues, Comments",
      "Optional: Enable SSL verification",
      "Click 'Add webhook'"
    ],
    quickLink: "https://gitlab.com/dashboard/projects"
  },
  jira: {
    settingsUrl: "https://{domain}.atlassian.net/plugins/servlet/webhooks",
    docsUrl: "https://developer.atlassian.com/server/jira/platform/webhooks/",
    steps: [
      "Go to Jira Administration → System → WebHooks",
      "Click 'Create a WebHook'",
      "Name: 'Proxym Sync'",
      "Paste the webhook URL below into 'URL'",
      "Select events: Issue created, Issue updated, Comment created",
      "Click 'Create'"
    ],
    quickLink: "https://support.atlassian.com/jira-cloud-administration/docs/manage-webhooks/"
  }
};

const WEBHOOK_PLACEHOLDERS = {
  github: "https://example.com/webhooks/github",
  gitlab: "https://example.com/webhooks/gitlab",
  jira: "https://example.com/webhooks/jira",
};

// Build the proxym webhook endpoint URL based on current origin
function _buildWebhookBaseUrl() {
  if (typeof globalThis === "undefined" || !globalThis.location) {
    return "http://localhost:4001";
  }
  const origin = globalThis.location.origin;
  // Remove /dashboard-ui or similar paths, keep base
  return origin.replace(/\/dashboard.*$/, "");
}

function _getProxymWebhookUrl(system) {
  const base = _buildWebhookBaseUrl();
  return `${base}/dashboard/integrations/webhooks/${system}`;
}

// Copy to clipboard helper
async function _copyToClipboard(text) {
  try {
    if (globalThis.navigator?.clipboard) {
      await globalThis.navigator.clipboard.writeText(text);
      return true;
    }
    // Fallback
    const textarea = globalThis.document?.createElement("textarea");
    if (!textarea) return false;
    textarea.value = text;
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    globalThis.document.body.appendChild(textarea);
    textarea.select();
    const success = globalThis.document.execCommand("copy");
    globalThis.document.body.removeChild(textarea);
    return success;
  } catch (_err) {
    return false;
  }
}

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
  const [lastTestResult, setLastTestResult] = useState({ system: "", success: null, time: null });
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

  // SSE: subscribe to webhook events for real-time updates
  useEffect(() => {
    if (!globalThis.SSEService) {
      // Fallback to polling if SSE service unavailable
      const timer = setInterval(refresh, 30000);
      return () => clearInterval(timer);
    }

    const webhookEvents = new Set([
      "WebhookRegistered", "WebhookUpdated", "WebhookDeleted", "WebhookTested"
    ]);
    const unsubscribe = globalThis.SSEService.subscribe(
      "IntegrationsPanel",
      webhookEvents,
      (event) => {
        // Update last test result for visual feedback
        if (event.event_type === "WebhookTested" && event.data) {
          setLastTestResult({
            system: event.data.system,
            success: event.data.success,
            time: event.timestamp
          });
        }
        // Refresh webhook list
        refresh();
      }
    );

    return () => {
      unsubscribe();
    };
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
      setLastTestResult((current) => current.system === system ? { system: "", success: null, time: null } : current);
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
      setMessage({ kind: "success", text: `Test payload sent to ${system} successfully.` });
    } catch (err) {
      setMessage({ kind: "error", text: err?.message || "Failed to test webhook" });
      setLastTestResult({ system, success: false, time: Date.now() / 1000 });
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
    lastTestResult,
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
    lastTestResult,
    registerWebhook,
    deleteWebhook,
    testWebhook,
  } = useWebhookIntegrations();

  const [copiedUrl, setCopiedUrl] = useState(null);
  const [expandedGuide, setExpandedGuide] = useState(null);

  const proxymWebhookUrl = useMemo(() => _getProxymWebhookUrl(form.system), [form.system]);
  const guide = PLATFORM_GUIDES[form.system];

  const handleCopyUrl = useCallback(async () => {
    const success = await _copyToClipboard(proxymWebhookUrl);
    if (success) {
      setCopiedUrl(proxymWebhookUrl);
      setTimeout(() => setCopiedUrl(null), 2000);
    }
  }, [proxymWebhookUrl]);

  const handleUseSuggestedUrl = useCallback(() => {
    setForm((current) => ({ ...current, url: proxymWebhookUrl }));
  }, [proxymWebhookUrl, setForm]);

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

          {/* Your Webhook Endpoint Section */}
          <div className="rounded-lg border border-blue-200 bg-blue-50 p-4">
            <div className="flex items-center justify-between gap-4">
              <div className="min-w-0 flex-1">
                <h4 className="text-sm font-semibold text-blue-900">Your Proxym Webhook Endpoint</h4>
                <p className="mt-1 break-all font-mono text-sm text-blue-800">{proxymWebhookUrl}</p>
                <p className="mt-1 text-xs text-blue-600">
                  Copy this URL and paste it into your {form.system} webhook settings.
                </p>
              </div>
              <button
                type="button"
                onClick={handleCopyUrl}
                className="shrink-0 rounded-lg border border-blue-300 bg-white px-3 py-2 text-sm font-medium text-blue-700 transition-colors hover:bg-blue-100"
              >
                {copiedUrl === proxymWebhookUrl ? "✓ Copied!" : "Copy URL"}
              </button>
            </div>
          </div>

          <div className="grid gap-4 xl:grid-cols-[minmax(0,1.35fr)_minmax(280px,0.65fr)]">
            <form onSubmit={registerWebhook} className="space-y-3 rounded-lg border border-gray-200 p-4">
              <div className="grid gap-3 md:grid-cols-2">
                <label className="space-y-1 text-sm">
                  <span className="block text-xs font-medium uppercase tracking-wide text-gray-500">System</span>
                  <select
                    value={form.system}
                    onChange={(event) => setForm((current) => ({ ...current, system: event.target.value, url: "" }))}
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

              {/* Suggested URL button */}
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleUseSuggestedUrl}
                  className="text-xs text-blue-600 hover:text-blue-800 underline"
                >
                  Use suggested URL for {form.system}
                </button>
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

              {/* Platform Setup Guide - Expandable */}
              <div className="mt-4 border-t border-gray-200 pt-4">
                <button
                  type="button"
                  onClick={() => setExpandedGuide(expandedGuide === form.system ? null : form.system)}
                  className="flex w-full items-center justify-between text-left"
                >
                  <span className="text-sm font-medium text-gray-700">
                    How to configure webhooks in {form.system}
                  </span>
                  <span className="text-gray-500">{expandedGuide === form.system ? "▲" : "▼"}</span>
                </button>

                {expandedGuide === form.system && (
                  <div className="mt-3 space-y-3 rounded-lg border border-gray-200 bg-gray-50 p-3">
                    <ol className="list-decimal space-y-1 pl-4 text-sm text-gray-600">
                      {guide.steps.map((step, idx) => (
                        <li key={idx}>{step}</li>
                      ))}
                    </ol>
                    <div className="flex flex-wrap gap-2 pt-2">
                      <a
                        href={guide.quickLink}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="rounded border border-gray-300 bg-white px-3 py-1 text-xs font-medium text-gray-700 hover:bg-gray-100"
                      >
                        Open {form.system} settings →
                      </a>
                      <a
                        href={guide.docsUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="rounded border border-gray-300 bg-white px-3 py-1 text-xs font-medium text-gray-700 hover:bg-gray-100"
                      >
                        View {form.system} docs →
                      </a>
                    </div>
                  </div>
                )}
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
          <div className="flex items-center gap-3 text-sm text-gray-500">
            <span className="inline-block h-4 w-4 animate-pulse rounded-full bg-blue-400"></span>
            Loading webhook registrations…
          </div>
        ) : webhooks.length === 0 ? (
          <div className="rounded-lg border border-dashed border-gray-200 bg-gray-50 p-4 text-sm text-gray-500">
            No webhooks registered yet. Add one above to mirror ticket changes into GitHub, GitLab, or Jira.
          </div>
        ) : (
          <div className="space-y-3">
            {webhooks.map((webhook) => {
              const meta = _systemMeta(webhook.system);
              const isBusy = savingSystem === webhook.system || testingSystem === webhook.system;
              const isJustTested = lastTestResult.system === webhook.system && lastTestResult.time;
              const testSuccess = lastTestResult.success;

              // Live status badge with pulse for active
              const isActive = webhook.status === "active";
              const statusBadge = isActive ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-700">
                  <span className="relative flex h-2 w-2">
                    <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75"></span>
                    <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500"></span>
                  </span>
                  active
                </span>
              ) : (
                <StatusBadge ok={false} label={webhook.status || "unknown"} />
              );

              // Test result indicator
              const testIndicator = isJustTested ? (
                <span className={`ml-2 inline-flex items-center gap-1 text-xs ${testSuccess ? "text-emerald-600" : "text-red-600"}`}>
                  {testSuccess ? "✓ test passed" : "✗ test failed"}
                </span>
              ) : null;

              return (
                <div key={webhook.system} className="rounded-lg border border-gray-200 p-4">
                  <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                    <div className="min-w-0 space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <h4 className="font-semibold text-gray-900">{meta.label}</h4>
                        {statusBadge}
                        {testIndicator}
                        {testingSystem === webhook.system && (
                          <span className="inline-flex items-center gap-1 text-xs text-blue-600">
                            <span className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-blue-300 border-t-blue-600"></span>
                            testing…
                          </span>
                        )}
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
