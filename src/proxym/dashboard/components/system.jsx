// components/system.jsx — SystemPanel: merged Models + Providers + Diagnostics.
// Depends on: React (useState, useEffect, useCallback), Card, StatusBadge, get from api.js,
//             ModelsTable from models.jsx, ProvidersCard from overview.jsx,
//             DiagnosticsPanel from diagnostics.jsx

function useSystemData() {
  const [models, setModels] = useState([]);
  const [providers, setProviders] = useState([]);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    setLoading(true);
    const [m, p, h] = await Promise.all([
      get("/v1/models"),
      get("/dashboard/providers"),
      get("/health"),
    ]);
    setModels(m?.data || []);
    setProviders(p?.providers || []);
    setHealth(h);
    setLoading(false);
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  return { models, providers, health, loading, refresh };
}

const HUMAN_REQUEST_TYPES = [
  { id: "api_token", label: "API token / secret" },
  { id: "dependency_install", label: "Install dependency" },
  { id: "clickthrough", label: "Click-through / onboarding" },
  { id: "provider_account", label: "Create provider account" },
  { id: "verification", label: "Verify / approve" },
  { id: "other", label: "Other manual step" },
];

function _humanRequestLabel(requestType) {
  return HUMAN_REQUEST_TYPES.find(type => type.id === requestType)?.label || "Manual task";
}

function useHumanTaskData() {
  const [projects, setProjects] = useState([]);
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const [projectsData, ticketsData] = await Promise.all([
        get("/dashboard/projects"),
        get("/dashboard/tickets?tool=human"),
      ]);
      setProjects(Array.isArray(projectsData) ? projectsData : []);
      setTickets(ticketsData?.tickets || []);
    } catch (e) {
      console.error("Failed to load human tasks:", e);
      setProjects([]);
      setTickets([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  return { projects, tickets, loading, refresh };
}

function HumanTaskPanel() {
  const { projects, tickets, loading, refresh } = useHumanTaskData();
  const [submitting, setSubmitting] = useState(false);
  const [noteDrafts, setNoteDrafts] = useState({});
  const [form, setForm] = useState({
    projectId: "",
    requestType: "api_token",
    priority: "medium",
    task: "",
    details: "",
  });

  const humanTickets = tickets.filter(ticket => {
    const assignedTool = ticket.assigned_tool?.tool;
    const tags = Array.isArray(ticket.tags) ? ticket.tags : [];
    return assignedTool === "human" || tags.includes("human");
  });

  const openTickets = humanTickets.filter(ticket => !["done", "cancelled"].includes(ticket.status));

  const projectOptions = projects.map(project => ({
    id: project.id,
    label: project.name || project.id,
    path: project.local_path || project.source_path || "",
  }));

  const updateForm = (key, value) => {
    setForm(prev => ({ ...prev, [key]: value }));
  };

  const submitTask = async () => {
    if (!form.task.trim()) return;
    setSubmitting(true);
    try {
      await post("/dashboard/tickets", {
        task: form.task.trim(),
        description: [
          `Human request type: ${_humanRequestLabel(form.requestType)}`,
          form.details.trim() ? `Details: ${form.details.trim()}` : "",
        ].filter(Boolean).join("\n\n"),
        project_id: form.projectId || null,
        priority: form.priority,
        type: "task",
        tags: ["human", "manual", form.requestType],
        tool: "human",
      });
      setForm({
        projectId: "",
        requestType: "api_token",
        priority: "medium",
        task: "",
        details: "",
      });
      await refresh();
    } catch (e) {
      console.error("Failed to create human task:", e);
    } finally {
      setSubmitting(false);
    }
  };

  const addNote = async (ticketId) => {
    const content = (noteDrafts[ticketId] || "").trim();
    if (!content) return;
    try {
      await post(`/dashboard/tickets/${ticketId}/comment`, {
        author: "human",
        content,
      });
      setNoteDrafts(prev => ({ ...prev, [ticketId]: "" }));
      await refresh();
    } catch (e) {
      console.error("Failed to add human note:", e);
    }
  };

  const markDone = async (ticketId) => {
    try {
      await put(`/dashboard/tickets/${ticketId}`, { status: "done" });
      await refresh();
    } catch (e) {
      console.error("Failed to mark human task done:", e);
    }
  };

  if (loading) {
    return <Card title="Human tasks"><p className="text-gray-400 text-sm">Loading human tasks…</p></Card>;
  }

  return (
    <Card title={`Human tasks (${openTickets.length} open, ${humanTickets.length} total)`}>
      <div className="grid gap-4 lg:grid-cols-[1.1fr_1fr]">
        <div className="space-y-3">
          <p className="text-xs text-gray-500">
            Create manual tickets for API tokens, dependency installs, onboarding clicks, provider account creation, and other steps a human must complete.
          </p>
          <div className="grid gap-2 md:grid-cols-2">
            <select
              value={form.projectId}
              onChange={e => updateForm("projectId", e.target.value)}
              className="rounded-lg border px-3 py-2 text-sm"
            >
              <option value="">No project</option>
              {projectOptions.map(project => (
                <option key={project.id} value={project.id} title={project.path || project.label}>
                  {project.label}{project.path ? ` · ${project.path}` : ""}
                </option>
              ))}
            </select>
            <select
              value={form.requestType}
              onChange={e => updateForm("requestType", e.target.value)}
              className="rounded-lg border px-3 py-2 text-sm"
            >
              {HUMAN_REQUEST_TYPES.map(type => (
                <option key={type.id} value={type.id}>{type.label}</option>
              ))}
            </select>
            <select
              value={form.priority}
              onChange={e => updateForm("priority", e.target.value)}
              className="rounded-lg border px-3 py-2 text-sm"
            >
              <option value="low">low</option>
              <option value="medium">medium</option>
              <option value="high">high</option>
              <option value="critical">critical</option>
            </select>
          </div>
          <input
            value={form.task}
            onChange={e => updateForm("task", e.target.value)}
            placeholder="What should a human do?"
            className="w-full rounded-lg border px-3 py-2 text-sm"
          />
          <textarea
            value={form.details}
            onChange={e => updateForm("details", e.target.value)}
            placeholder="What data, access, or action is needed?"
            rows={4}
            className="w-full rounded-lg border px-3 py-2 text-sm"
          />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={submitTask}
              disabled={submitting || !form.task.trim()}
              className="rounded-lg bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {submitting ? "Creating…" : "Create human task"}
            </button>
            <button
              type="button"
              onClick={refresh}
              className="rounded-lg bg-gray-100 px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-200"
            >
              Refresh
            </button>
          </div>
        </div>

        <div className="space-y-3">
          {openTickets.length > 0 ? openTickets.map(ticket => {
            const project = projects.find(projectItem => projectItem.id === ticket.project_id) || null;
            const requestType = Array.isArray(ticket.tags)
              ? ticket.tags.find(tag => HUMAN_REQUEST_TYPES.some(type => type.id === tag))
              : null;

            return (
              <div key={ticket.id} className="rounded-xl border border-gray-200 bg-gray-50 p-3 shadow-sm">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-sm font-medium text-gray-900 truncate" title={ticket.task || ticket.title}>{ticket.task || ticket.title}</div>
                    <div className="mt-1 text-xs text-gray-500">
                      {project ? `${project.name || project.id}${project.local_path || project.source_path ? ` · ${project.local_path || project.source_path}` : ""}` : "No project"}
                    </div>
                    <div className="mt-1 flex flex-wrap gap-1 text-[11px]">
                      <span className="rounded-full bg-blue-100 px-2 py-0.5 text-blue-700">human</span>
                      {requestType && (
                        <span className="rounded-full bg-gray-100 px-2 py-0.5 text-gray-600">{_humanRequestLabel(requestType)}</span>
                      )}
                      <span className="rounded-full bg-amber-100 px-2 py-0.5 text-amber-700">{ticket.priority}</span>
                      <span className="rounded-full bg-purple-100 px-2 py-0.5 text-purple-700">{ticket.status}</span>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => markDone(ticket.id)}
                    className="shrink-0 rounded-lg bg-emerald-100 px-2 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-200"
                  >
                    Mark done
                  </button>
                </div>

                {ticket.description && (
                  <div className="mt-2 whitespace-pre-wrap rounded-lg bg-white px-3 py-2 text-xs text-gray-600 border border-gray-100">
                    {ticket.description}
                  </div>
                )}

                <div className="mt-2 space-y-2">
                  <textarea
                    value={noteDrafts[ticket.id] || ""}
                    onChange={e => setNoteDrafts(prev => ({ ...prev, [ticket.id]: e.target.value }))}
                    placeholder="Add human update, missing token, install note, or approval status..."
                    rows={3}
                    className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-xs"
                  />
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => addNote(ticket.id)}
                      disabled={!(noteDrafts[ticket.id] || "").trim()}
                      className="rounded-lg bg-gray-100 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-200 disabled:opacity-50"
                    >
                      Add note
                    </button>
                  </div>
                </div>
              </div>
            );
          }) : (
            <div className="rounded-xl border border-dashed border-gray-200 bg-gray-50 px-3 py-4 text-sm text-gray-400">
              No open human tasks yet. Create one above when a manual step, token, install, or account setup is needed.
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}

function SystemPanel() {
  const { models, providers, health, loading, refresh } = useSystemData();
  const [section, setSection] = useState("overview"); // overview | models | diagnostics | human

  if (loading) {
    return <Card title="System"><p className="text-gray-400 text-sm">Loading…</p></Card>;
  }

  const activeProviders = providers.filter(p => p.has_key);

  return (
    <div className="space-y-4">
      {/* Section switcher */}
      <div className="flex items-center gap-2">
        {[
          { id: "overview", label: "Overview" },
          { id: "models", label: `Models (${models.length})` },
          { id: "diagnostics", label: "Diagnostics" },
          { id: "human", label: "Human tasks" },
        ].map(s => (
          <button key={s.id} onClick={() => setSection(s.id)}
            className={`px-3 py-1.5 text-sm rounded-lg font-medium transition-colors ${
              section === s.id
                ? "bg-blue-600 text-white"
                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}>{s.label}</button>
        ))}
        <button onClick={refresh} className="ml-auto text-xs px-3 py-1 bg-gray-100 text-gray-600 rounded hover:bg-gray-200">
          ↻ Refresh
        </button>
      </div>

      {/* Overview section */}
      {section === "overview" && (
        <div className="space-y-4">
          {/* Health summary */}
          <Card title="System Health">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-gray-900">{health?.version || "?"}</div>
                <div className="text-xs text-gray-500">Version</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-emerald-600">{activeProviders.length}</div>
                <div className="text-xs text-gray-500">Active Providers</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-blue-600">{models.length}</div>
                <div className="text-xs text-gray-500">Available Models</div>
              </div>
              <div className="text-center">
                <StatusBadge ok={!!health} label={health ? "Healthy" : "Down"} />
              </div>
            </div>
          </Card>

          {/* Providers */}
          <Card title={`Providers (${activeProviders.length}/${providers.length} active)`}>
            <div className="space-y-2">
              {providers.map(p => (
                <div key={p.name} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
                  <div className="flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${p.has_key ? "bg-emerald-500" : "bg-gray-300"}`} />
                    <span className="font-medium text-sm text-gray-900">{p.name}</span>
                  </div>
                  <div className="flex items-center gap-3 text-xs text-gray-500">
                    <span>{p.model_count} models</span>
                    <span className={p.has_key ? "text-emerald-600" : "text-gray-400"}>
                      {p.has_key ? "✓ Key configured" : "✗ No key"}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          {/* Quick model list — top 10 */}
          <Card title="Top Models">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {models.slice(0, 10).map(m => (
                <div key={m.id} className="flex items-center justify-between py-1.5 px-3 bg-gray-50 rounded text-sm">
                  <span className="font-mono text-xs text-gray-700 truncate">{m.id}</span>
                  <span className="text-xs text-gray-400">{m.owned_by}</span>
                </div>
              ))}
            </div>
            {models.length > 10 && (
              <button onClick={() => setSection("models")} className="mt-2 text-xs text-blue-600 hover:text-blue-700">
                Show all {models.length} models →
              </button>
            )}
          </Card>
          <ToolHealthPanel />
        </div>
      )}

      {/* Models section — full table */}
      {section === "models" && (
        <Card title={`All Models (${models.length})`}>
          <ModelsTable models={models} />
        </Card>
      )}

      {/* Diagnostics section — reuse existing panel */}
      {section === "diagnostics" && (
        <DiagnosticsPanel />
      )}

      {/* Human loop section — manual tasks and notes */}
      {section === "human" && (
        <HumanTaskPanel />
      )}
    </div>
  );
}
