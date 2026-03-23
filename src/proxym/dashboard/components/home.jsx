// components/home.jsx — HomeTab: Quick Action bar, health/budget/queue cards, recent activity.
// Depends on: React (useState, useEffect, useCallback), Card, StatusBadge, CostBar, get, post

// ── QuickDo — reusable "what to do?" form ────────────────────

function QuickDo({ projectId, projectName, onCreated, compact }) {
  const [task, setTask] = useState("");
  const [tool, setTool] = useState("auto");
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const handleSubmit = async () => {
    if (!task.trim() || submitting) return;
    setSubmitting(true);
    setFeedback(null);
    const payload = { task: task.trim() };
    if (projectId) payload.project_id = projectId;
    if (tool !== "auto") payload.tool = tool;
    try {
      const r = await post("/dashboard/tickets", payload);
      if (r && r.id) {
        setFeedback({ ok: true, text: `✅ ${r.id} created` + (r.assigned_tool ? ` → ${r.assigned_tool.tool}` : "") });
        setTask("");
        if (onCreated) onCreated(r);
      } else {
        setFeedback({ ok: false, text: "Failed to create ticket" });
      }
    } catch (e) {
      setFeedback({ ok: false, text: String(e) });
    }
    setSubmitting(false);
    setTimeout(() => setFeedback(null), 4000);
  };

  if (compact) {
    return (
      <div className="flex gap-2 items-center">
        <input value={task} onChange={e => setTask(e.target.value)}
          onKeyDown={e => e.key === "Enter" && handleSubmit()}
          placeholder="Quick task…" className="flex-1 px-3 py-1.5 border rounded text-sm" />
        <select value={tool} onChange={e => setTool(e.target.value)}
          className="px-2 py-1.5 border rounded text-sm text-gray-600">
          <option value="auto">Auto</option>
          <option value="aider">Aider</option>
          <option value="claude-code">Claude Code</option>
        </select>
        <button onClick={handleSubmit} disabled={!task.trim() || submitting}
          className="px-3 py-1.5 bg-blue-600 text-white text-sm rounded hover:bg-blue-700 disabled:opacity-50 whitespace-nowrap">
          {submitting ? "…" : "▶ Go"}
        </button>
        {feedback && <span className={`text-xs ${feedback.ok ? "text-emerald-600" : "text-red-500"}`}>{feedback.text}</span>}
      </div>
    );
  }

  return (
    <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-xl p-5">
      <h3 className="text-sm font-semibold text-blue-900 mb-3">Quick Action</h3>
      <div className="flex gap-3 items-center">
        <input value={task} onChange={e => setTask(e.target.value)}
          onKeyDown={e => e.key === "Enter" && handleSubmit()}
          placeholder="What to do?  e.g. fix crash in /health endpoint"
          className="flex-1 px-4 py-2.5 border border-blue-200 rounded-lg text-sm focus:ring-2 focus:ring-blue-300 focus:outline-none" autoFocus />
        <select value={tool} onChange={e => setTool(e.target.value)}
          className="px-3 py-2.5 border border-blue-200 rounded-lg text-sm text-gray-600">
          <option value="auto">Tool: Auto</option>
          <option value="aider">Aider</option>
          <option value="claude-code">Claude Code</option>
          <option value="windsurf">Windsurf</option>
          <option value="cursor">Cursor</option>
        </select>
        <button onClick={handleSubmit} disabled={!task.trim() || submitting}
          className="px-5 py-2.5 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 whitespace-nowrap">
          {submitting ? "Creating…" : "▶ Go"}
        </button>
      </div>
      {feedback && (
        <div className={`mt-2 text-sm ${feedback.ok ? "text-emerald-700" : "text-red-600"}`}>{feedback.text}</div>
      )}
    </div>
  );
}

// ── HealthCard ────────────────────────────────────────────────

function HealthCard({ health, connected }) {
  const checks = health?.checks || {};
  const total = Object.keys(checks).length;
  const ok = Object.values(checks).filter(v => v === true || v?.status === "ok").length;
  const alerts = total - ok;
  return (
    <div className="bg-white rounded-lg border p-4">
      <h4 className="text-xs font-medium text-gray-500 mb-2">Health</h4>
      <div className="flex items-center gap-2 mb-1">
        <span className={`text-lg font-bold ${connected ? "text-emerald-600" : "text-red-500"}`}>
          {connected ? "✅" : "❌"}
        </span>
        <span className="text-sm font-medium text-gray-900">{connected ? "All OK" : "Disconnected"}</span>
      </div>
      <div className="text-xs text-gray-500">{ok}/{total} checks</div>
      {alerts > 0 && <div className="text-xs text-red-500 mt-1">{alerts} alert{alerts > 1 ? "s" : ""}</div>}
    </div>
  );
}

// ── BudgetMiniCard ───────────────────────────────────────────

function BudgetMiniCard({ budget, costs }) {
  const dailyUsed = costs?.daily_total_usd || 0;
  const monthlyUsed = costs?.monthly_total_usd || 0;
  const monthlyLimit = budget?.monthly_limit_usd || 60;
  const remaining = monthlyLimit - monthlyUsed;
  return (
    <div className="bg-white rounded-lg border p-4">
      <h4 className="text-xs font-medium text-gray-500 mb-2">Budget</h4>
      <div className="space-y-1">
        <div className="flex justify-between">
          <span className="text-xs text-gray-500">Today</span>
          <span className="text-sm font-mono font-bold text-gray-900">${dailyUsed.toFixed(2)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-xs text-gray-500">Month</span>
          <span className="text-sm font-mono font-bold text-gray-900">${monthlyUsed.toFixed(2)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-xs text-gray-500">Remaining</span>
          <span className={`text-sm font-mono font-bold ${remaining > 10 ? "text-emerald-600" : "text-amber-600"}`}>
            ${remaining.toFixed(0)}
          </span>
        </div>
      </div>
    </div>
  );
}

// ── QueueMiniCard ────────────────────────────────────────────

function QueueMiniCard() {
  const [queue, setQueue] = useState(null);

  useEffect(() => {
    const load = async () => {
      const data = await get("/dashboard/tools/queue");
      if (data) setQueue(data);
    };
    load();
    const timer = setInterval(load, 10000);
    return () => clearInterval(timer);
  }, []);

  const qs = queue?.queue_size || 0;
  const running = (queue?.by_status?.running) || 0;
  const done = (queue?.by_status?.done) || 0;
  return (
    <div className="bg-white rounded-lg border p-4">
      <h4 className="text-xs font-medium text-gray-500 mb-2">Queue</h4>
      <div className="space-y-1">
        <div className="flex justify-between">
          <span className="text-xs text-gray-500">Running</span>
          <span className="text-sm font-bold text-gray-900">{running}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-xs text-gray-500">Queued</span>
          <span className="text-sm font-bold text-gray-900">{qs}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-xs text-gray-500">Done</span>
          <span className="text-sm font-bold text-emerald-600">{done}</span>
        </div>
      </div>
    </div>
  );
}

// ── RecentActivity ───────────────────────────────────────────

function RecentActivity() {
  const [events, setEvents] = useState([]);

  useEffect(() => {
    const load = async () => {
      const [ticketData, jobData] = await Promise.all([
        get("/dashboard/tickets?limit=10"),
        get("/dashboard/tools/queue"),
      ]);
      const tickets = (ticketData?.tickets || []).map(t => ({
        ts: t.created_at || 0, icon: "📋",
        text: `${t.id?.slice(0, 12) || "?"} "${t.title || t.task || "?"}"`,
        sub: t.status,
      }));
      const jobs = (jobData?.recent_jobs || []).map(j => ({
        ts: j.started_at || j.created_at || 0,
        icon: j.status === "done" ? "✅" : j.status === "failed" ? "❌" : j.status === "running" ? "🚀" : "○",
        text: `${j.tool || "?"} ${j.status} ${j.ticket_id?.slice(0, 12) || ""}`,
        sub: j.duration_s > 0 ? `${j.duration_s}s` : "",
      }));
      const merged = [...tickets, ...jobs]
        .sort((a, b) => b.ts - a.ts)
        .slice(0, 10);
      setEvents(merged);
    };
    load();
    const timer = setInterval(load, 10000);
    return () => clearInterval(timer);
  }, []);

  const fmtTime = (ts) => {
    if (!ts) return "";
    const d = new Date(typeof ts === "number" && ts < 1e12 ? ts * 1000 : ts);
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  };

  return (
    <Card title="Recent Activity">
      {events.length === 0 ? (
        <p className="text-sm text-gray-400">No recent activity. Use Quick Action above to start.</p>
      ) : (
        <div className="space-y-1.5">
          {events.map((e, i) => (
            <div key={i} className="flex items-center gap-3 text-sm">
              <span className="text-xs text-gray-400 w-12 text-right font-mono">{fmtTime(e.ts)}</span>
              <span>{e.icon}</span>
              <span className="text-gray-700 truncate flex-1">{e.text}</span>
              {e.sub && <span className="text-xs text-gray-400">{e.sub}</span>}
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}

// ── HomeTab (main) ───────────────────────────────────────────

function HomeTab({ health, connected, budget, costs }) {
  return (
    <div className="space-y-6">
      <QuickDo />
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <HealthCard health={health} connected={connected} />
        <BudgetMiniCard budget={budget} costs={costs} />
        <QueueMiniCard />
      </div>
      <RecentActivity />
    </div>
  );
}
