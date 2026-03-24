// components/tasks.jsx — TasksPanel: unified Tickets + Tools view.
// Board with inline job logs, queue controls, QuickDo at top.
// Depends on: React (useState, useCallback, useEffect, useMemo),
//             Card, StatusBadge, get, post, put from api.js,
//             QuickDo from home.jsx

const TICKET_STATUSES = ["backlog", "todo", "in_progress", "in_review", "done", "cancelled"];
const TICKET_PRIORITIES = ["critical", "high", "medium", "low"];
const TICKET_TYPES = ["task", "bug", "feature", "refactor", "test", "docs"];
const TOOLS = ["vscode", "aider", "claude-code", "windsurf", "cursor", "roo-code", "continue", "copilot", "human"];
const TASKS_THEME_CONTROL_STYLE = {
  backgroundColor: "var(--dashboard-surface)",
  borderColor: "var(--dashboard-border)",
  color: "var(--dashboard-text)",
};

const STATUS_COLORS = {
  backlog: "bg-gray-100 text-gray-600",
  todo: "bg-blue-100 text-blue-700",
  in_progress: "bg-amber-100 text-amber-700",
  in_review: "bg-purple-100 text-purple-700",
  done: "bg-emerald-100 text-emerald-700",
  cancelled: "bg-red-100 text-red-600",
};

const PRIORITY_COLORS = {
  critical: "bg-red-200 text-red-800",
  high: "bg-orange-100 text-orange-700",
  medium: "bg-yellow-100 text-yellow-700",
  low: "bg-gray-100 text-gray-600",
};

const TYPE_ICONS = {
  task: "📋", bug: "🐛", feature: "✨", refactor: "🔧", test: "🧪", docs: "📄",
};

const JOB_STATUS_COLORS = {
  queued: "bg-gray-100 text-gray-600",
  running: "bg-amber-100 text-amber-700",
  done: "bg-emerald-100 text-emerald-700",
  failed: "bg-red-100 text-red-600",
  cancelled: "bg-gray-200 text-gray-500",
};

// ── Table Export Component ─────────────────────────────────────

function _resolveToolEnvironment(toolName, tools) {
  if (!toolName || !Array.isArray(tools)) return null;
  return tools.find((tool) => tool.name === toolName)?.environment || null;
}

function _resolveJobEnvironment(ticket, job, tools) {
  if (!job) return null;

  if (job.environment && typeof job.environment === "object") {
    return {
      id: job.environment.id || "",
      name: job.environment.name || "",
      kind: job.environment.kind || "",
      target: job.environment.target || "",
      tool_instance_name: job.environment.tool_instance_name || "",
      tool_instance: job.environment.tool_instance || null,
    };
  }

  if (
    job.environment_name
    || job.environment_kind
    || job.environment_target
    || job.environment_tool_instance_name
    || job.environment_tool_instance
  ) {
    return {
      id: job.environment_id || "",
      name: job.environment_name || "",
      kind: job.environment_kind || "",
      target: job.environment_target || "",
      tool_instance_name: job.environment_tool_instance_name || "",
      tool_instance: job.environment_tool_instance || null,
    };
  }

  const assignedToolName = ticket?.assigned_tool?.tool || job.tool || "";
  return _resolveToolEnvironment(assignedToolName, tools);
}

function TableExport({ data, filename, title }) {
  const [showMenu, setShowMenu] = useState(false);

  const convertToCSV = (rows) => {
    if (!rows || rows.length === 0) return '';

    const headers = Object.keys(rows[0]);
    const csvHeaders = headers.join(',');

    const csvRows = rows.map(row => {
      return headers.map(header => {
        const value = row[header];
        // Handle nested objects and arrays
        if (typeof value === 'object' && value !== null) {
          return `"${JSON.stringify(value).replaceAll('"', '""')}"`;
        }
        // Escape commas, quotes, and newlines in strings
        if (typeof value === 'string' && (value.includes(',') || value.includes('"') || value.includes('\n') || value.includes('\r'))) {
          return `"${value.replaceAll('"', '""')}"`;
        }
        return value ?? '';
      }).join(',');
    });

    return [csvHeaders, ...csvRows].join('\n');
  };

  const downloadCSV = () => {
    const csv = convertToCSV(data);
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.setAttribute('href', url);
    link.setAttribute('download', `${filename}.csv`);
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  const downloadJSON = () => {
    const json = JSON.stringify(data, null, 2);
    const blob = new Blob([json], { type: 'application/json;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.setAttribute('href', url);
    link.setAttribute('download', `${filename}.json`);
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  const copyToClipboard = (format, event) => {
    let content;
    if (format === 'csv') {
      content = convertToCSV(data);
    } else {
      content = JSON.stringify(data, null, 2);
    }
    
    navigator.clipboard.writeText(content).then(() => {
      // Show brief success feedback
      const button = event.target;
      const originalText = button.textContent;
      button.textContent = 'Copied!';
      button.className = button.className.replace('bg-gray-100', 'bg-green-100').replace('text-gray-600', 'text-green-600');
      setTimeout(() => {
        button.textContent = originalText;
        button.className = button.className.replace('bg-green-100', 'bg-gray-100').replace('text-green-600', 'text-gray-600');
      }, 2000);
    });
  };

  if (!data || data.length === 0) {
    return null;
  }

  return (
    <div className="relative">
      <button
        onClick={() => setShowMenu(!showMenu)}
        className="text-xs px-2 py-1 rounded bg-gray-100 text-gray-600 hover:bg-gray-200 flex items-center gap-1"
        title="Export table data"
      >
        📊 Export ▼
      </button>
      
      {showMenu && (
        <div className="absolute right-0 mt-1 w-48 bg-white rounded-md shadow-lg border border-gray-200 z-10">
          <div className="py-1">
            <button
              onClick={() => { downloadCSV(); setShowMenu(false); }}
              className="block w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
            >
              📄 Download CSV
            </button>
            <button
              onClick={() => { downloadJSON(); setShowMenu(false); }}
              className="block w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
            >
              📋 Download JSON
            </button>
            <button
              onClick={(e) => { copyToClipboard('csv', e); setShowMenu(false); }}
              className="block w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
            >
              📋 Copy CSV
            </button>
            <button
              onClick={(e) => { copyToClipboard('json', e); setShowMenu(false); }}
              className="block w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
            >
              📋 Copy JSON
            </button>
          </div>
        </div>
      )}
      
      {/* Close menu when clicking outside */}
      {showMenu && (
        <button
          type="button"
          aria-label="Close export menu"
          className="fixed inset-0 z-0 cursor-default border-0 bg-transparent p-0"
          onClick={() => setShowMenu(false)}
        />
      )}
    </div>
  );
}

// ── Hook: useTasksData — tickets + queue + tools in one ─────

function useTasksData() {
  const [tickets, setTickets] = useState([]);
  const [sprints, setSprints] = useState([]);
  const [milestones, setMilestones] = useState([]);
  const [projects, setProjects] = useState([]);
  const [queue, setQueue] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const [tData, sData, mData, pData, qData, toolData] = await Promise.all([
        get("/dashboard/tickets"),
        get("/dashboard/sprints"),
        get("/dashboard/milestones"),
        get("/dashboard/projects"),
        get("/dashboard/tools/queue"),
        get("/dashboard/tools/"),
      ]);
      setTickets(tData?.tickets || []);
      setSprints(sData?.sprints || []);
      setMilestones(mData?.milestones || []);
      setProjects(Array.isArray(pData) ? pData : []);
      setQueue(qData);
      setJobs(qData?.recent_jobs || []);
      setTools(toolData?.tools || []);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  // SSE: subscribe to domain events for real-time task/ticket/job updates
  useEffect(() => {
    // Use shared SSE service to avoid connection limits
    if (!globalThis.SSEService) {
      console.warn("SSEService not available");
      // Fallback to polling if SSE service unavailable
      const timer = setInterval(refresh, 30000);
      return () => clearInterval(timer);
    }
    
    const taskEvents = new Set([
      "TaskCreated", "TaskUpdated", "TaskDeleted",
      "TaskAssigned", "TaskCompleted", "TaskFailed",
      "JobDispatched", "JobCompleted", "JobFailed",
      "ProjectCreated", "ProjectUpdated", "ProjectRemoved",
    ]);
    const unsubscribe = globalThis.SSEService.subscribe(
      "TasksPanel",
      taskEvents,
      () => {
        refresh();
      }
    );
    
    // Keep fallback polling at 30s in case SSE connection drops
    const timer = setInterval(refresh, 30000);
    return () => {
      clearInterval(timer);
      unsubscribe();
    };
  }, [refresh]);

  return { tickets, sprints, milestones, projects, queue, jobs, tools, loading, refresh };
}

// ── TaskCardHeader — title + priority + status badges ────────

function TaskCardHeader({ ticket }) {
  const statusColor = STATUS_COLORS[ticket.status] || "bg-gray-100 text-gray-600";
  const priorityColor = PRIORITY_COLORS[ticket.priority] || "bg-gray-100 text-gray-600";
  const typeIcon = TYPE_ICONS[ticket.type] || "📋";
  return (
    <div className="flex items-start justify-between gap-2">
      <div className="flex items-center gap-1.5 min-w-0">
        <span title={ticket.type}>{typeIcon}</span>
        <span className="font-medium text-gray-900 truncate">{ticket.task || ticket.title}</span>
      </div>
      <div className="flex items-center gap-1 shrink-0">
        <span className={`text-[10px] px-1.5 py-0.5 rounded-full ${priorityColor}`}>{ticket.priority}</span>
        <span className={`text-[10px] px-1.5 py-0.5 rounded-full ${statusColor}`}>{ticket.status?.replace("_", " ")}</span>
      </div>
    </div>
  );
}

// ── TaskCardMeta — ticket id + tool + job execution status ───

function TaskCardMeta({ ticket, ticketJob, tools }) {
  const job = ticketJob || ticket.last_job;
  const resultSuccess = job?.result?.success ?? job?.success;
  let resultLabel = null;
  let resultLabelClass = "text-gray-500";
  if (typeof resultSuccess === "boolean") {
    resultLabel = resultSuccess ? "success" : "failed";
    resultLabelClass = resultSuccess ? "text-emerald-600" : "text-red-600";
  } else if (job) {
    const isActiveJob = job.status === "queued" || job.status === "running";
    resultLabel = isActiveJob ? "pending" : "unknown";
  }
  const environment = _resolveJobEnvironment(ticket, job, tools);
  return (
    <div className="mt-1.5 space-y-1">
      <div className="flex items-center gap-2 text-xs text-gray-400">
        <span className="font-mono">{ticket.id?.slice(0, 12)}</span>
        {ticket.assigned_tool && (
          <span className="px-1.5 py-0.5 bg-indigo-50 text-indigo-600 rounded">
            🔧 {ticket.assigned_tool.tool}
          </span>
        )}
        {ticket.milestone_name && (
          <span className="px-1.5 py-0.5 bg-purple-50 text-purple-700 rounded">
            milestone: {ticket.milestone_name}
          </span>
        )}
        {ticket.sprint_name && (
          <span className="px-1.5 py-0.5 bg-sky-50 text-sky-700 rounded">
            sprint: {ticket.sprint_name}
          </span>
        )}
        {environment && (
          <span className="px-1.5 py-0.5 bg-emerald-50 text-emerald-700 rounded border border-emerald-100" title={environment.target || environment.name}>
            env: {environment.name}{environment.kind ? ` · ${environment.kind.replace("_", " ")}` : ""}
          </span>
        )}
        {(environment?.tool_instance_name || environment?.tool_instance?.name) && (
          <span className="px-1.5 py-0.5 bg-blue-50 text-blue-700 rounded border border-blue-100" title={environment.tool_instance?.description || ""}>
            instance: {environment.tool_instance_name || environment.tool_instance?.name}{environment.tool_instance?.kind ? ` · ${environment.tool_instance.kind}` : ""}
          </span>
        )}
      </div>
      {job && (
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-gray-500">
          {job.project_dir && (
            <span className="font-mono truncate max-w-[220px]" title={job.project_dir}>
              📁 {job.project_dir}
            </span>
          )}
          {environment?.target && (
            <span className="font-mono truncate max-w-[260px]" title={environment.target}>
              🖥 {environment.target}
            </span>
          )}
          {job.prompt_length ? <span>{job.prompt_length} chars prompt</span> : null}
          {resultLabel && (
            <span className={resultLabelClass}>
              tool result: {resultLabel}
            </span>
          )}
        </div>
      )}
      {job && <TaskJobBadge job={job} />}
    </div>
  );
}

// ── TaskJobBadge — compact execution status line ─────────────

function TaskJobBadge({ job }) {
  if (!job) return null;

  const statusIconMap = {
    queued: "○",
    running: "⏳",
    done: "✅",
    failed: "❌",
    cancelled: "⊘",
  };
  const statusIcon = statusIconMap[job.status] || "?";

  const duration = job.duration_s > 0 ? `${Math.round(job.duration_s)}s` : null;
  const filesChanged = job.result?.files_changed;
  const hasOutput = job.result?.stdout;
  const resultSuccess = job.result?.success ?? job.success;
  let resultLabel = "unknown";
  let resultLabelClass = "text-gray-400";
  if (typeof resultSuccess === "boolean") {
    resultLabel = resultSuccess ? "success" : "failed";
    resultLabelClass = resultSuccess ? "text-emerald-500" : "text-red-500";
  } else if (job.status === "queued" || job.status === "running") {
    resultLabel = "pending";
  }

  let statusClass = "bg-gray-50 text-gray-500";
  if (job.status === "done") {
    statusClass = "bg-emerald-50 text-emerald-700";
  } else if (job.status === "failed") {
    statusClass = "bg-red-50 text-red-600";
  } else if (job.status === "running") {
    statusClass = "bg-amber-50 text-amber-700";
  }

  return (
    <div className={`flex items-center gap-1.5 text-[11px] px-2 py-1 rounded ${statusClass}`}>
      <span>{statusIcon}</span>
      <span className="font-medium">{job.status}</span>
      {job.tool && <span className="text-gray-400">via {job.tool}</span>}
      {resultLabel && (
        <span className={resultLabelClass}>
          • tool result: {resultLabel}
        </span>
      )}
      {duration && <span className="text-gray-400">• {duration}</span>}
      {filesChanged?.length > 0 && (
        <span className="text-gray-400">• {filesChanged.length} file{filesChanged.length > 1 ? "s" : ""}</span>
      )}
      {job.status === "done" && hasOutput && (
        <span className="text-emerald-500">• has output</span>
      )}
      {job.error && (
        <span className="text-red-400 truncate max-w-[150px]" title={job.error}>• {job.error}</span>
      )}
    </div>
  );
}

// ── TaskInlineLogs — poll + display stdout for running jobs ──

function TaskInlineLogs({ jobId, onDone }) {
  const [logs, setLogs] = useState("");

  useEffect(() => {
    if (!jobId) return;
    const timer = setInterval(async () => {
      const j = await get(`/dashboard/tools/queue/jobs/${jobId}`);
      if (j?.result?.stdout) setLogs(j.result.stdout.slice(-500));
      if (j?.status === "done" || j?.status === "failed") {
        clearInterval(timer);
        if (onDone) onDone();
      }
    }, 3000);
    return () => clearInterval(timer);
  }, [jobId]);

  return (
    <pre className="mt-2 p-2 bg-gray-900 text-green-300 text-[11px] rounded overflow-auto max-h-[120px] font-mono leading-tight">
      {logs || "Waiting for output..."}
    </pre>
  );
}

// ── TaskJobError — show error for failed jobs ────────────────

function TaskJobError({ error }) {
  if (!error) return null;
  return (
    <div className="mt-2 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-700 truncate">
      {error}
    </div>
  );
}

// ── TaskJobResult — collapsible output for done jobs ─────────

function TaskJobResult({ result }) {
  const [expanded, setExpanded] = useState(false);
  if (!result) return null;
  const output = result.stdout || "";
  const files = result.files_changed || [];
  const preview = output.slice(-200).trim();
  return (
    <div className="mt-2">
      <button onClick={() => setExpanded(!expanded)}
        className="text-[11px] text-emerald-600 hover:text-emerald-800 font-medium">
        {expanded ? "▾ Hide output" : "▸ Show output"}
        {files.length > 0 && ` (${files.length} file${files.length > 1 ? "s" : ""} changed)`}
      </button>
      {expanded && (
        <div className="mt-1 space-y-1">
          {files.length > 0 && (
            <div className="text-[11px] text-gray-500">
              {files.slice(0, 8).map((f) => <div key={f} className="font-mono truncate">📄 {f}</div>)}
              {files.length > 8 && <div className="text-gray-400">...+{files.length - 8} more</div>}
            </div>
          )}
          {output && (
            <pre className="p-2 bg-gray-900 text-green-300 text-[11px] rounded overflow-auto max-h-[120px] font-mono leading-tight">
              {preview}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}

// ── TaskStatusActions — expandable status change buttons ─────

function TaskStatusActions({ ticket, ticketJob, onRefresh }) {
  const [expanded, setExpanded] = useState(false);

  const handleStatusChange = async (newStatus) => {
    await put(`/dashboard/tickets/${ticket.id}`, { status: newStatus });
    if (onRefresh) onRefresh();
  };

  return (
    <div>
      <button onClick={() => setExpanded(!expanded)}
        className="mt-1.5 text-xs text-gray-400 hover:text-gray-600">
        {expanded ? "▴ Less" : "▸ Actions"}
      </button>
      {expanded && (
        <div className="mt-2 pt-2 border-t border-gray-100 flex flex-wrap gap-1">
          {TICKET_STATUSES.filter(s => s !== ticket.status).map(s => (
            <button key={s} onClick={() => handleStatusChange(s)}
              className="text-[11px] px-2 py-0.5 rounded border border-gray-200 hover:bg-gray-50">
              {s.replace("_", " ")}
            </button>
          ))}
          <TicketDispatchButton ticket={ticket} ticketJob={ticketJob} onRefresh={onRefresh} />
        </div>
      )}
    </div>
  );
}

function TicketDispatchButton({ ticket, ticketJob, onRefresh, className = "" }) {
  const [busy, setBusy] = useState(false);
  const assignedTool = ticket.assigned_tool || null;
  const toolName = assignedTool?.tool || "";
  const job = ticketJob || ticket.last_job;
  const isActive = job?.status === "queued" || job?.status === "running";

  if (!toolName) return null;

  const handleDispatch = async (e) => {
    e.stopPropagation();
    if (busy || isActive) return;
    setBusy(true);
    try {
      await post("/dashboard/tools/dispatch", {
        ticket_id: ticket.id,
        tool: toolName,
        mode: assignedTool?.agent_mode || "",
        model: assignedTool?.model || "",
        instance: assignedTool?.instance || "",
      });
      if (onRefresh) onRefresh();
    } catch (err) {
      console.error("Dispatch failed:", err);
    } finally {
      setBusy(false);
    }
  };

  const label = toolName === "human" ? "Assign human" : "Dispatch now";

  return (
    <button
      type="button"
      onClick={handleDispatch}
      disabled={busy || isActive}
      title={isActive ? "A job for this ticket is already queued or running" : `Dispatch ${toolName}`}
      className={`text-[11px] px-2 py-0.5 rounded border border-indigo-200 text-indigo-700 hover:bg-indigo-50 disabled:cursor-not-allowed disabled:opacity-50 ${className}`}
    >
      {busy ? "Dispatching..." : isActive ? "Running..." : label}
    </button>
  );
}

function TaskSelectionCheckbox({ checked, onToggle, label }) {
  return (
    <input
      type="checkbox"
      checked={checked}
      disabled={!onToggle}
      onChange={(e) => {
        e.stopPropagation();
        if (onToggle) onToggle();
      }}
      onClick={(e) => e.stopPropagation()}
      className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
      aria-label={label}
    />
  );
}

function TaskBulkEditBar({ visibleTickets, selectedTickets, tools, onToggleVisibleSelection, onClearSelection, onApplyBulkUpdate }) {
  const [bulkStatus, setBulkStatus] = useState("");
  const [bulkPriority, setBulkPriority] = useState("");
  const [bulkTool, setBulkTool] = useState("");
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const selectAllRef = React.useRef(null);

  const visibleIds = React.useMemo(
    () => visibleTickets.map((ticket) => ticket.id).filter(Boolean),
    [visibleTickets],
  );
  const selectedVisibleCount = React.useMemo(
    () => visibleIds.filter((id) => selectedTickets.has(id)).length,
    [visibleIds, selectedTickets],
  );
  const allVisibleSelected = visibleIds.length > 0 && selectedVisibleCount === visibleIds.length;
  const someVisibleSelected = selectedVisibleCount > 0 && selectedVisibleCount < visibleIds.length;

  useEffect(() => {
    if (selectAllRef.current) {
      selectAllRef.current.indeterminate = someVisibleSelected;
    }
  }, [someVisibleSelected]);

  const toolOptions = React.useMemo(() => {
    const names = [];
    const seen = new Set();
    (Array.isArray(tools) ? tools : []).forEach((tool) => {
      const name = tool?.name || tool;
      if (!name || seen.has(name)) return;
      seen.add(name);
      names.push(name);
    });
    if (!seen.has("human")) {
      names.push("human");
    }
    return names;
  }, [tools]);

  const handleApply = async () => {
    if (busy || !selectedTickets.size || (!bulkStatus && !bulkPriority && !bulkTool)) {
      return;
    }

    const count = selectedTickets.size;
    setBusy(true);
    setFeedback(null);

    try {
      await onApplyBulkUpdate({
        priority: bulkPriority,
        status: bulkStatus,
        tool: bulkTool,
      });

      const changes = [];
      if (bulkStatus) changes.push(`status → ${bulkStatus}`);
      if (bulkPriority) changes.push(`priority → ${bulkPriority}`);
      if (bulkTool) changes.push(`tool → ${bulkTool}`);

      setFeedback({
        ok: true,
        text: `Updated ${count} ticket${count === 1 ? "" : "s"} (${changes.join(", ")})`,
      });
      setBulkStatus("");
      setBulkPriority("");
      setBulkTool("");
    } catch (error) {
      setFeedback({
        ok: false,
        text: error?.message || "Bulk update failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (!feedback) return undefined;
    const timer = setTimeout(() => setFeedback(null), 3500);
    return () => clearTimeout(timer);
  }, [feedback]);

  return (
    <div className="bg-amber-50 border border-amber-200 rounded-lg p-4">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-2 text-sm font-medium text-amber-800">
            <input
              ref={selectAllRef}
              type="checkbox"
              checked={allVisibleSelected}
              onChange={onToggleVisibleSelection}
              disabled={visibleIds.length === 0}
              className="h-4 w-4 rounded border-amber-300 text-blue-600 focus:ring-blue-500"
            />
            <span>Select all visible</span>
          </label>
          <span className="text-xs text-amber-700">
            {selectedTickets.size} selected · {selectedVisibleCount}/{visibleIds.length} visible
          </span>
          <button
            type="button"
            onClick={onClearSelection}
            disabled={selectedTickets.size === 0}
            className="text-xs text-amber-700 hover:text-amber-900 disabled:opacity-50"
          >
            Clear
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={bulkStatus}
            onChange={(e) => setBulkStatus(e.target.value)}
            className="px-3 py-1 border rounded text-sm bg-white"
          >
            <option value="">Status...</option>
            {TICKET_STATUSES.map((s) => (
              <option key={s} value={s}>{s.replace("_", " ")}</option>
            ))}
          </select>
          <select
            value={bulkPriority}
            onChange={(e) => setBulkPriority(e.target.value)}
            className="px-3 py-1 border rounded text-sm bg-white"
          >
            <option value="">Priority...</option>
            {TICKET_PRIORITIES.map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
          <select
            value={bulkTool}
            onChange={(e) => setBulkTool(e.target.value)}
            className="px-3 py-1 border rounded text-sm bg-white"
          >
            <option value="">Tool...</option>
            {toolOptions.map((toolName) => (
              <option key={toolName} value={toolName}>{toolName}</option>
            ))}
          </select>
          <button
            type="button"
            onClick={handleApply}
            disabled={busy || !selectedTickets.size || (!bulkStatus && !bulkPriority && !bulkTool)}
            className="px-4 py-1.5 bg-amber-600 text-white rounded text-sm hover:bg-amber-700 disabled:opacity-50"
          >
            {busy ? "Applying..." : "Apply bulk edit"}
          </button>
        </div>
      </div>

      {feedback && (
        <p className={`mt-3 text-xs ${feedback.ok ? "text-emerald-600" : "text-red-600"}`}>
          {feedback.text}
        </p>
      )}
    </div>
  );
}

// ── TaskTicketCard — thin shell composing sub-components ─────

function TaskTicketCard({ ticket, jobs, tools, onRefresh, isSelected = false, onToggleSelect }) {
  // Prefer real-time job from queue, fallback to server-enriched last_job
  const liveJob = jobs.find(j => j.ticket_id === ticket.id);
  const job = liveJob || ticket.last_job;
  const isActive = job?.status === "running" || job?.status === "queued";
  const isDone = job?.status === "done";
  const isFailed = job?.status === "failed";
  let cardClassName = "bg-white rounded-lg border p-3 text-sm transition-shadow hover:shadow-sm";

  if (isSelected) {
    cardClassName += " border-blue-400 bg-blue-50 ring-1 ring-blue-100";
  } else if (isActive) {
    cardClassName += " border-amber-300 ring-1 ring-amber-100";
  } else if (isDone) {
    cardClassName += " border-emerald-200";
  } else if (isFailed) {
    cardClassName += " border-red-200";
  } else {
    cardClassName += " border-gray-200";
  }

  return (
    <div className={cardClassName}>
      <div className="flex items-start gap-3">
        <TaskSelectionCheckbox
          checked={isSelected}
          onToggle={() => onToggleSelect && onToggleSelect(ticket.id)}
          label={`Select ticket ${ticket.id}`}
        />
        <div className="min-w-0 flex-1">
          <TaskCardHeader ticket={ticket} />
          <TaskCardMeta ticket={ticket} ticketJob={job} tools={tools} />
          {isActive && <TaskInlineLogs jobId={job?.id} onDone={onRefresh} />}
          {isFailed && <TaskJobError error={job.error} />}
          {isDone && job.result?.stdout && <TaskJobResult result={job.result} />}
          <TaskStatusActions ticket={ticket} ticketJob={job} onRefresh={onRefresh} />
        </div>
      </div>
    </div>
  );
}

// ── QueueBar — compact queue controls ────────────────────────

function QueueBar({ queue, onStartStop }) {
  if (!queue) return null;
  const byStatus = queue.by_status || {};
  return (
    <div className="flex items-center gap-4 px-4 py-2 bg-gray-50 rounded-lg border text-sm">
      <span className="font-medium text-gray-700">Queue</span>
      <span className="text-gray-500"><strong>{queue.queue_size || 0}</strong> pending</span>
      {byStatus.running > 0 && <span className="text-amber-600"><strong>{byStatus.running}</strong> running</span>}
      {byStatus.done > 0 && <span className="text-emerald-600"><strong>{byStatus.done}</strong> done</span>}
      {byStatus.failed > 0 && <span className="text-red-500"><strong>{byStatus.failed}</strong> failed</span>}
      <div className="ml-auto flex items-center gap-2">
        <span className={`text-xs font-medium ${queue.running ? "text-emerald-600" : "text-gray-400"}`}>
          {queue.running ? "● Running" : "○ Stopped"}
        </span>
        <button onClick={() => onStartStop(!queue.running)}
          className={`text-xs px-2.5 py-1 rounded font-medium ${
            queue.running
              ? "bg-red-100 text-red-600 hover:bg-red-200"
              : "bg-emerald-100 text-emerald-600 hover:bg-emerald-200"
          }`}>
          {queue.running ? "⏸ Pause" : "▶ Start"}
        </button>
      </div>
    </div>
  );
}

function _extractTags(text) {
  const tags = [];
  const lower = text.toLowerCase();
  const keywords = {
    bug: ['bug', 'crash', 'error', 'fix', 'broken', 'fails', 'exception'],
    feature: ['feature', 'add', 'new', 'implement', 'create', 'build'],
    refactor: ['refactor', 'cleanup', 'optimize', 'simplify', 'restructure'],
    test: ['test', 'spec', 'coverage', 'unit test', 'e2e'],
    docs: ['docs', 'documentation', 'readme', 'docstring', 'comment'],
    ui: ['ui', 'design', 'layout', 'css', 'style', 'frontend'],
    api: ['api', 'endpoint', 'rest', 'graphql', 'backend'],
    security: ['security', 'auth', 'token', 'login', 'password', 'encrypt'],
    performance: ['performance', 'slow', 'fast', 'speed', 'cache', 'optimize'],
    database: ['db', 'database', 'sql', 'migration', 'schema'],
    deploy: ['deploy', 'release', 'ci/cd', 'pipeline', 'docker'],
  };
  for (const [tag, words] of Object.entries(keywords)) {
    if (words.some(w => lower.includes(w))) tags.push(tag);
  }
  return tags.slice(0, 5);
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

// ── CreateMilestoneForm ──────────────────────────────────────
function CreateMilestoneForm({ onCreated, onCancel }) {
  const [form, setForm] = useState({ name: "", goal: "", start_date: "", end_date: "" });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    await post("/dashboard/milestones", form);
    onCreated();
  };

  const field = (name, value) => setForm(prev => ({ ...prev, [name]: value }));

  return (
    <form onSubmit={handleSubmit} className="bg-white rounded-lg border border-purple-200 p-4 space-y-3">
      <h4 className="font-medium text-purple-900">New Milestone</h4>
      <input className="w-full px-3 py-2 border rounded text-sm" placeholder="Milestone name *"
        value={form.name} onChange={e => field("name", e.target.value)} required />
      <input className="w-full px-3 py-2 border rounded text-sm" placeholder="Milestone goal"
        value={form.goal} onChange={e => field("goal", e.target.value)} />
      <div className="grid grid-cols-2 gap-2">
        <input className="px-2 py-1 border rounded text-sm" type="date"
          value={form.start_date} onChange={e => field("start_date", e.target.value)} />
        <input className="px-2 py-1 border rounded text-sm" type="date"
          value={form.end_date} onChange={e => field("end_date", e.target.value)} />
      </div>
      <div className="flex gap-2">
        <button type="submit" className="px-4 py-2 bg-purple-600 text-white text-sm rounded hover:bg-purple-700">
          Create Milestone
        </button>
        <button type="button" onClick={onCancel} className="px-4 py-2 bg-gray-100 text-gray-700 text-sm rounded hover:bg-gray-200">
          Cancel
        </button>
      </div>
    </form>
  );
}

// ── CreateSprintForm ─────────────────────────────────────────
function CreateSprintForm({ milestones = [], defaultMilestoneId = "", onCreated, onCancel }) {
  const [form, setForm] = useState({ name: "", goal: "", milestone_id: defaultMilestoneId, start_date: "", end_date: "" });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    await post("/dashboard/sprints", form);
    onCreated();
  };

  const field = (name, value) => setForm(prev => ({ ...prev, [name]: value }));

  return (
    <form onSubmit={handleSubmit} className="bg-white rounded-lg border border-green-200 p-4 space-y-3">
      <h4 className="font-medium text-green-900">New Sprint</h4>
      <input className="w-full px-3 py-2 border rounded text-sm" placeholder="Sprint name *"
        value={form.name} onChange={e => field("name", e.target.value)} required />
      <input className="w-full px-3 py-2 border rounded text-sm" placeholder="Sprint goal"
        value={form.goal} onChange={e => field("goal", e.target.value)} />
      <select
        className="w-full px-3 py-2 border rounded text-sm"
        value={form.milestone_id}
        onChange={e => field("milestone_id", e.target.value)}
      >
        <option value="">No milestone</option>
        {milestones.map(milestone => (
          <option key={milestone.id} value={milestone.id} title={milestone.goal || milestone.id}>
            {milestone.name}
          </option>
        ))}
      </select>
      <div className="grid grid-cols-2 gap-2">
        <input className="px-2 py-1 border rounded text-sm" type="date"
          value={form.start_date} onChange={e => field("start_date", e.target.value)} />
        <input className="px-2 py-1 border rounded text-sm" type="date"
          value={form.end_date} onChange={e => field("end_date", e.target.value)} />
      </div>
      <div className="flex gap-2">
        <button type="submit" className="px-4 py-2 bg-green-600 text-white text-sm rounded hover:bg-green-700">
          Create Sprint
        </button>
        <button type="button" onClick={onCancel} className="px-4 py-2 bg-gray-100 text-gray-700 text-sm rounded hover:bg-gray-200">
          Cancel
        </button>
      </div>
    </form>
  );
}

// ── QuickTaskCreator — unified simple task creation ──────────

function QuickTaskCreator({ projects, sprints, tools, onCreated, defaultTool = "auto" }) {
  const [task, setTask] = useState("");
  const [projectId, setProjectId] = useState("");
  const [sprintId, setSprintId] = useState("");
  const [priority, setPriority] = useState("medium");
  const [type, setType] = useState("task");
  const [tool, setTool] = useState(defaultTool);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const [autoTags, setAutoTags] = useState([]);

  // Auto-extract tags when task text changes
  useEffect(() => {
    setAutoTags(_extractTags(task));
  }, [task]);

  // Filter sprints by selected project
  const availableSprints = projectId
    ? sprints.filter(s => s.project_id === projectId || !s.project_id)
    : sprints;
  const priorityClassName = (() => {
    if (priority === "critical") return "text-xs px-2 py-1.5 border rounded font-medium border-red-300 bg-red-50 text-red-700";
    if (priority === "high") return "text-xs px-2 py-1.5 border rounded font-medium border-orange-300 bg-orange-50 text-orange-700";
    if (priority === "low") return "text-xs px-2 py-1.5 border rounded font-medium border-gray-300 bg-gray-50 text-gray-700";
    return "text-xs px-2 py-1.5 border rounded font-medium border-blue-200 bg-white text-gray-700";
  })();

  const handleSubmit = async () => {
    if (!task.trim() || submitting) return;
    setSubmitting(true);
    setFeedback(null);

    const payload = {
      task: task.trim(),
      project_id: projectId || null,
      sprint_id: sprintId || null,
      priority,
      type,
      tags: autoTags,
      status: "todo",
    };

    // Add tool assignment if specified
    if (tool && tool !== "auto") {
      payload.tool = tool;
    }

    try {
      const r = await post("/dashboard/tickets", payload);
      if (r?.id) {
        let toolInfo = "";
        if (r.assigned_tool?.tool) {
          toolInfo = ` -> ${r.assigned_tool.tool}`;
        }
        setFeedback({ ok: true, text: `${r.id} created${toolInfo}` });
        setTask("");
        setProjectId("");
        setSprintId("");
        setPriority("medium");
        setType("task");
        setTool("auto");
        setAutoTags([]);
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

  const onKey = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSubmit(); } };
  const canSubmit = task.trim() && !submitting;

  const toolOptions = React.useMemo(() => {
    const options = [
      { key: "builtin:auto", value: "auto", label: "Auto assign", icon: "🤖" },
      { key: "builtin:human", value: "human", label: "Human task", icon: "👤" },
      ...tools.map(t => ({ key: `tool:${t.name}`, value: t.name, label: t.name, icon: "🔧" })),
    ];

    const seen = new Set();
    return options.filter(option => {
      if (seen.has(option.value)) return false;
      seen.add(option.value);
      return true;
    });
  }, [tools]);

  return (
    <Card title="Quick Create" className="bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200">
      <div className="space-y-3">
        {/* Main task input */}
        <div className="flex gap-2 items-start">
          <textarea
            value={task}
            onChange={e => setTask(e.target.value)}
            onKeyDown={onKey}
            placeholder="What needs to be done? Describe in one sentence..."
            rows={2}
            className="flex-1 px-3 py-2 border border-blue-200 rounded-lg text-sm focus:ring-2 focus:ring-blue-300 focus:outline-none resize-none"
            style={TASKS_THEME_CONTROL_STYLE}
            autoFocus
          />
          <button
            onClick={handleSubmit}
            disabled={!canSubmit}
            className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 whitespace-nowrap h-fit"
          >
            {submitting ? "..." : "Create"}
          </button>
        </div>

        {/* Controls row */}
        <div className="flex flex-wrap gap-2 items-center">
          {/* Project selector */}
          <select
            value={projectId}
            onChange={e => { setProjectId(e.target.value); setSprintId(""); }}
            className="text-xs px-2 py-1.5 border border-blue-200 rounded text-gray-700 bg-white"
            style={TASKS_THEME_CONTROL_STYLE}
          >
            <option value="">No project</option>
            {projects.map(p => (
              <option key={p.id} value={p.id}>{p.name || p.id}</option>
            ))}
          </select>

          {/* Sprint selector (filtered by project) */}
          <select
            value={sprintId}
            onChange={e => setSprintId(e.target.value)}
            className="text-xs px-2 py-1.5 border border-blue-200 rounded text-gray-700 bg-white"
            style={TASKS_THEME_CONTROL_STYLE}
            disabled={!projectId}
          >
            <option value="">No sprint</option>
            {availableSprints.map(s => (
              <option key={s.id} value={s.id} title={s.milestone_name || s.goal || s.id}>
                {s.name}
                {s.milestone_name ? ` · ${s.milestone_name}` : ""}
              </option>
            ))}
          </select>

          {/* Priority */}
          <select
            value={priority}
            onChange={e => setPriority(e.target.value)}
            className={priorityClassName}
            style={TASKS_THEME_CONTROL_STYLE}
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>

          {/* Type */}
          <select
            value={type}
            onChange={e => setType(e.target.value)}
            className="text-xs px-2 py-1.5 border border-blue-200 rounded text-gray-700 bg-white"
            style={TASKS_THEME_CONTROL_STYLE}
          >
            {TICKET_TYPES.map(t => (
              <option key={t} value={t}>{TYPE_ICONS[t]} {t.replace("_", " ")}</option>
            ))}
          </select>

          {/* Tool assignment */}
          <select
            value={tool}
            onChange={e => setTool(e.target.value)}
            className="text-xs px-2 py-1.5 border border-blue-200 rounded text-gray-700 bg-white"
            style={TASKS_THEME_CONTROL_STYLE}
          >
            {toolOptions.map(t => (
              <option key={t.key} value={t.value}>{t.icon} {t.label}</option>
            ))}
          </select>
        </div>

        {/* Auto tags preview */}
        {autoTags.length > 0 && (
          <div className="flex items-center gap-2 text-xs">
            <span className="text-gray-500">Auto tags:</span>
            <div className="flex gap-1">
              {autoTags.map(tag => (
                <span key={tag} className="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded-full">
                  {tag}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Feedback */}
        {feedback && (
          <p className={`text-xs ${feedback.ok ? "text-emerald-600" : "text-red-500"}`}>
            {feedback.text}
          </p>
        )}
      </div>
    </Card>
  );
}

// ── TasksPanel (main) ────────────────────────────────────────

function _isHumanTicket(ticket) {
  return ticket?.assigned_tool?.tool === "human";
}

function TasksPanel({
  viewMode: viewModeProp, setViewMode: setViewModeProp,
  filterStatus: filterStatusProp, setFilterStatus: setFilterStatusProp,
  filterAgent: filterAgentProp, setFilterAgent: setFilterAgentProp,
  searchQuery: searchQueryProp, setSearchQuery: setSearchQueryProp,
} = {}) {
  const { tickets, sprints, milestones, projects, queue, jobs, tools, loading, refresh } = useTasksData();
  const [localView, setLocalView] = useState("table");
  const [localFilterStatus, setLocalFilterStatus] = useState("");
  const [localFilterAgent, setLocalFilterAgent] = useState("");
  const [localSearchQuery, setLocalSearchQuery] = useState("");

  const view = viewModeProp || localView;
  const setView = setViewModeProp || setLocalView;
  const filterStatus = filterStatusProp !== undefined ? filterStatusProp : localFilterStatus;
  const setFilterStatus = setFilterStatusProp || setLocalFilterStatus;
  const filterAgent = filterAgentProp !== undefined ? filterAgentProp : localFilterAgent;
  const setFilterAgent = setFilterAgentProp || setLocalFilterAgent;
  const searchQuery = searchQueryProp !== undefined ? searchQueryProp : localSearchQuery;
  const setSearchQuery = setSearchQueryProp || setLocalSearchQuery;
  const [showCreateMilestone, setShowCreateMilestone] = useState(false);
  const [showCreateSprint, setShowCreateSprint] = useState(false);
  const [selectedTickets, setSelectedTickets] = useState(new Set());

  const filtered = React.useMemo(() => {
    let result = tickets;
    if (filterAgent === "human") result = result.filter(_isHumanTicket);
    else if (filterAgent === "auto") result = result.filter(t => !_isHumanTicket(t));
    if (filterStatus) result = result.filter(t => t.status === filterStatus);
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      result = result.filter(t => (
        (t.task || "").toLowerCase().includes(q)
        || (t.title || "").toLowerCase().includes(q)
        || (t.description || "").toLowerCase().includes(q)
        || (t.id || "").toLowerCase().includes(q)
        || (t.sprint_name || "").toLowerCase().includes(q)
        || (t.milestone_name || "").toLowerCase().includes(q)
        || (t.tags || []).some(tag => String(tag).toLowerCase().includes(q))
      ));
    }
    return result;
  }, [tickets, filterStatus, filterAgent, searchQuery]);

  const boardColumns = React.useMemo(() => {
    const cols = {};
    // Simplified board columns: Backlog, To Do, In Progress, Done, Failed
    const boardStatuses = ["backlog", "todo", "in_progress", "in_review", "done", "cancelled"];
    boardStatuses.forEach(s => { cols[s] = []; });
    filtered.forEach(t => {
      if (cols[t.status]) cols[t.status].push(t);
    });
    return cols;
  }, [filtered]);

  const handleStartStop = async (start) => {
    await post(`/dashboard/tools/queue/${start ? "start" : "stop"}`, {});
    refresh();
  };

  useEffect(() => {
    setSelectedTickets(prev => {
      const validIds = new Set(tickets.map(ticket => ticket.id));
      let changed = false;
      const next = new Set();

      prev.forEach((id) => {
        if (validIds.has(id)) {
          next.add(id);
        } else {
          changed = true;
        }
      });

      if (changed || next.size !== prev.size) return next;
      return prev;
    });
  }, [tickets]);

  const toggleTicketSelection = useCallback((ticketId) => {
    setSelectedTickets(prev => {
      const next = new Set(prev);
      if (next.has(ticketId)) {
        next.delete(ticketId);
      } else {
        next.add(ticketId);
      }
      return next;
    });
  }, []);

  const toggleVisibleSelection = useCallback(() => {
    setSelectedTickets(prev => {
      const visibleIds = filtered.map(ticket => ticket.id).filter(Boolean);
      if (visibleIds.length === 0) return prev;

      const visibleSet = new Set(visibleIds);
      const allVisibleSelected = visibleIds.every(id => prev.has(id));

      if (allVisibleSelected) {
        const next = new Set();
        prev.forEach((id) => {
          if (!visibleSet.has(id)) next.add(id);
        });
        return next;
      }

      const next = new Set(prev);
      visibleIds.forEach((id) => next.add(id));
      return next;
    });
  }, [filtered]);

  const clearSelection = useCallback(() => {
    setSelectedTickets(new Set());
  }, []);

  const handleBulkUpdate = useCallback(async ({ status, priority, tool }) => {
    const ids = Array.from(selectedTickets);
    if (ids.length === 0) return;

    const ticketUpdates = {};
    if (status) ticketUpdates.status = status;
    if (priority) ticketUpdates.priority = priority;

    if (Object.keys(ticketUpdates).length > 0) {
      await Promise.all(ids.map((id) => put(`/dashboard/tickets/${id}`, ticketUpdates)));
    }

    if (tool) {
      const toolPayload = tool === "human"
        ? { tool, agent_mode: "manual" }
        : { tool };
      await Promise.all(ids.map((id) => post(`/dashboard/tickets/${id}/assign`, toolPayload)));
    }

    await refresh();
    clearSelection();
  }, [selectedTickets, refresh, clearSelection]);

  if (loading) {
    return <Card title="Tasks"><p className="text-gray-400 text-sm">Loading…</p></Card>;
  }

  return (
    <div className="space-y-4">
      <Card title={`Planning (${milestones.length} milestones · ${sprints.length} sprints)`}>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h4 className="text-sm font-medium text-purple-900">Milestones</h4>
                <p className="text-xs text-gray-500">Group related work and roadmap slices.</p>
              </div>
              <button
                type="button"
                onClick={() => setShowCreateMilestone((value) => !value)}
                className="text-sm text-purple-600 hover:text-purple-700"
              >
                {showCreateMilestone ? "Hide" : "+ New Milestone"}
              </button>
            </div>
            {showCreateMilestone && (
              <CreateMilestoneForm
                onCreated={() => { setShowCreateMilestone(false); refresh(); }}
                onCancel={() => setShowCreateMilestone(false)}
              />
            )}
          </div>

          <div className="space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h4 className="text-sm font-medium text-green-900">Sprints</h4>
                <p className="text-xs text-gray-500">Create time-boxed work slices under a milestone.</p>
              </div>
              <button
                type="button"
                onClick={() => setShowCreateSprint((value) => !value)}
                className="text-sm text-green-600 hover:text-green-700"
              >
                {showCreateSprint ? "Hide" : "+ New Sprint"}
              </button>
            </div>
            {showCreateSprint && (
              <CreateSprintForm
                milestones={milestones}
                onCreated={() => { setShowCreateSprint(false); refresh(); }}
                onCancel={() => setShowCreateSprint(false)}
              />
            )}
          </div>
        </div>
      </Card>

      {/* Quick Create - unified task creation for tools and human */}
      <QuickTaskCreator projects={projects} sprints={sprints} tools={tools} onCreated={refresh} />

      {/* Queue controls */}
      <QueueBar queue={queue} onStartStop={handleStartStop} />

      <TaskBulkEditBar
        visibleTickets={filtered}
        selectedTickets={selectedTickets}
        tools={tools}
        onToggleVisibleSelection={toggleVisibleSelection}
        onClearSelection={clearSelection}
        onApplyBulkUpdate={handleBulkUpdate}
      />

      {/* Toolbar */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="flex border rounded overflow-hidden">
            <button onClick={() => setView("board")}
              className={`px-3 py-1 text-xs font-medium ${view === "board" ? "bg-blue-600 text-white" : "bg-white text-gray-600 hover:bg-gray-50"}`}>
              Board
            </button>
            <button onClick={() => setView("list")}
              className={`px-3 py-1 text-xs font-medium ${view === "list" ? "bg-blue-600 text-white" : "bg-white text-gray-600 hover:bg-gray-50"}`}>
              List
            </button>
            <button onClick={() => setView("table")}
              className={`px-3 py-1 text-xs font-medium ${view === "table" ? "bg-blue-600 text-white" : "bg-white text-gray-600 hover:bg-gray-50"}`}>
              Table
            </button>
          </div>
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search keywords, IDs, tags..."
            className="text-xs px-3 py-1 border rounded w-56 text-gray-700"
          />
          <select value={filterAgent} onChange={e => setFilterAgent(e.target.value)}
            className={`text-xs px-2 py-1 border rounded font-medium ${
              filterAgent === "human" ? "border-amber-300 bg-amber-50 text-amber-700" :
              filterAgent === "auto" ? "border-indigo-300 bg-indigo-50 text-indigo-700" :
              "text-gray-600"
            }`}>
            <option value="">All tasks</option>
            <option value="auto">🤖 Automated</option>
            <option value="human">👤 Human</option>
          </select>
          <select value={filterStatus} onChange={e => setFilterStatus(e.target.value)}
            className="text-xs px-2 py-1 border rounded text-gray-600">
            <option value="">All statuses</option>
            {TICKET_STATUSES.map(s => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
          </select>
          <span className="text-xs text-gray-400">{filtered.length} task{filtered.length !== 1 ? "s" : ""}</span>
        </div>
        <button onClick={refresh} className="text-xs px-3 py-1 bg-gray-100 text-gray-600 rounded hover:bg-gray-200">
          ↻ Refresh
        </button>
      </div>

      {/* Board view */}
      {view === "board" && (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          {TICKET_STATUSES.map(status => (
            <div key={status} className="bg-gray-50 rounded-lg p-2 min-h-[200px]">
              <h5 className={`text-xs font-medium px-2 py-1 rounded mb-2 ${STATUS_COLORS[status] || "bg-gray-100 text-gray-600"}`}>
                {status.replace("_", " ")} ({boardColumns[status]?.length || 0})
              </h5>
              <div className="space-y-2">
                {(boardColumns[status] || []).map(t => (
                  <TaskTicketCard
                    key={t.id}
                    ticket={t}
                    jobs={jobs}
                    tools={tools}
                    onRefresh={refresh}
                    isSelected={selectedTickets.has(t.id)}
                    onToggleSelect={toggleTicketSelection}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* List view */}
      {view === "list" && (
        <div className="space-y-2">
          {filtered.length === 0 ? (
            <Card title="No tasks"><p className="text-gray-400 text-sm">Use Quick Action above to create your first task.</p></Card>
          ) : (
            filtered.map(t => (
              <TaskTicketCard
                key={t.id}
                ticket={t}
                jobs={jobs}
                tools={tools}
                onRefresh={refresh}
                isSelected={selectedTickets.has(t.id)}
                onToggleSelect={toggleTicketSelection}
              />
            ))
          )}
        </div>
      )}

      {/* Table view */}
      {view === "table" && (
        <Card title={`Tasks Table (${filtered.length})`}>
          <div className="flex justify-between items-center mb-2">
            <span className="text-xs text-gray-500">Tasks ({filtered.length})</span>
            <TableExport 
              data={filtered.map(t => ({
                id: t.id,
                type: t.type || '',
                title: t.task || t.title || '',
                description: t.description || '',
                status: t.status || '',
                priority: t.priority || '',
                assigned_tool: t.assigned_tool?.tool || '',
                project_id: t.project_id || '',
                created_at: t.created_at || '',
                updated_at: t.updated_at || '',
                estimated_hours: t.estimated_hours || '',
                actual_hours: t.actual_hours || '',
                assigned_user: t.assigned_user?.name || '',
                tags: Array.isArray(t.tags) ? t.tags.join(', ') : '',
              }))}
              filename="tasks"
              title="Tasks"
            />
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase">
                  <th className="py-2 px-3 w-12">Select</th>
                  <th className="py-2 px-3">ID</th>
                  <th className="py-2 px-3">Type</th>
                  <th className="py-2 px-3">Title</th>
                  <th className="py-2 px-3">Status</th>
                  <th className="py-2 px-3">Priority</th>
                  <th className="py-2 px-3">Tool</th>
                  <th className="py-2 px-3">Project</th>
                </tr>
              </thead>
              <tbody>
                {filtered.length === 0 ? (
                  <tr>
                    <td colSpan="8" className="py-4 px-3 text-center text-gray-400">No tasks found</td>
                  </tr>
                ) : (
                  filtered.map(t => (
                    <tr key={t.id} className={`border-b border-gray-100 hover:bg-gray-50 ${selectedTickets.has(t.id) ? "bg-blue-50" : ""}`}>
                      <td className="py-2 px-3">
                        <TaskSelectionCheckbox
                          checked={selectedTickets.has(t.id)}
                          onToggle={() => toggleTicketSelection(t.id)}
                          label={`Select ticket ${t.id}`}
                        />
                      </td>
                      <td className="py-2 px-3 text-xs font-mono text-gray-400">{t.id?.slice(0, 10)}</td>
                      <td className="py-2 px-3">
                        <span className="text-sm">{TYPE_ICONS[t.type] || "📋"}</span>
                      </td>
                      <td className="py-2 px-3">
                        <div className="font-medium text-gray-900">{t.task || t.title}</div>
                        {t.description && (
                          <div className="text-xs text-gray-500 truncate max-w-[300px]">{t.description}</div>
                        )}
                      </td>
                      <td className="py-2 px-3">
                        <select
                          value={t.status}
                          onChange={async (e) => {
                            e.stopPropagation();
                            await put(`/dashboard/tickets/${t.id}`, { status: e.target.value });
                            refresh();
                          }}
                          onClick={(e) => e.stopPropagation()}
                          className={`text-[11px] px-1.5 py-0.5 rounded-full border-0 cursor-pointer ${STATUS_COLORS[t.status] || "bg-gray-100"}`}
                        >
                          {TICKET_STATUSES.map(s => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
                        </select>
                      </td>
                      <td className="py-2 px-3">
                        <select
                          value={t.priority}
                          onChange={async (e) => {
                            e.stopPropagation();
                            await put(`/dashboard/tickets/${t.id}`, { priority: e.target.value });
                            refresh();
                          }}
                          onClick={(e) => e.stopPropagation()}
                          className={`text-[11px] px-1.5 py-0.5 rounded-full border-0 cursor-pointer ${PRIORITY_COLORS[t.priority] || "bg-gray-100"}`}
                        >
                          {TICKET_PRIORITIES.map(p => <option key={p} value={p}>{p}</option>)}
                        </select>
                      </td>
                      <td className="py-2 px-3 text-xs">
                        <select
                          value={t.assigned_tool?.tool || ""}
                          onChange={async (e) => {
                            e.stopPropagation();
                            const toolName = e.target.value;
                            if (toolName) {
                              await post(`/dashboard/tickets/${t.id}/assign`, { tool: toolName });
                            } else {
                              await put(`/dashboard/tickets/${t.id}`, { assigned_tool: null });
                            }
                            refresh();
                          }}
                          onClick={(e) => e.stopPropagation()}
                          className="text-[11px] px-1.5 py-0.5 rounded border-0 cursor-pointer bg-indigo-50 text-indigo-700"
                        >
                          <option value="">— none —</option>
                          {tools.map(tool => (
                            <option key={tool.name} value={tool.name}>{tool.name}</option>
                          ))}
                          {!tools.some(tool => tool.name === "human") && (
                            <option value="human">human</option>
                          )}
                        </select>
                        <div className="mt-2">
                          <TicketDispatchButton
                            ticket={t}
                            ticketJob={jobs.find((job) => job.ticket_id === t.id) || t.last_job}
                            onRefresh={refresh}
                          />
                        </div>
                      </td>
                      <td className="py-2 px-3 text-xs">
                        <select
                          value={t.project_id || ""}
                          onChange={async (e) => {
                            e.stopPropagation();
                            await put(`/dashboard/tickets/${t.id}`, { project_id: e.target.value || "" });
                            refresh();
                          }}
                          onClick={(e) => e.stopPropagation()}
                          className="text-[11px] px-1.5 py-0.5 rounded border-0 cursor-pointer bg-gray-50 text-gray-600"
                        >
                          <option value="">— no project —</option>
                          {projects.map(p => (
                            <option key={p.id} value={p.id}>{p.name || p.id}</option>
                          ))}
                        </select>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Recent jobs table (collapsed) */}
      {jobs.length > 0 && (
        <Card title={`Recent Jobs (${jobs.length})`}>
          <div className="flex justify-between items-center mb-2">
            <span className="text-xs text-gray-500">Recent jobs ({jobs.length})</span>
            <TableExport 
              data={jobs.map(job => ({
                id: job.id,
                ticket: job.ticket_id,
                ticket_title: job.ticket?.title || job.ticket?.task || '',
                ticket_status: job.ticket?.status || '',
                ticket_priority: job.ticket?.priority || '',
                ticket_type: job.ticket?.type || '',
                ticket_project_id: job.ticket?.project_id || '',
                ticket_assigned_tool: job.ticket?.assigned_tool?.tool || '',
                tool: job.tool,
                mode: job.mode || '',
                status: job.status,
                duration: job.duration_s > 0 ? `${job.duration_s}s` : '—',
                exit_code: job.result?.exit_code ?? '',
                stdout_lines: job.result?.stdout_lines ?? 0,
                stderr_lines: job.result?.stderr_lines ?? 0,
                stdout: job.result?.stdout || '',
                stderr: job.result?.stderr || '',
                files_changed: Array.isArray(job.result?.files_changed) ? job.result.files_changed.join(', ') : '',
                error: job.error || ''
              }))}
              filename="recent_jobs"
              title="Recent Jobs"
            />
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase">
                  <th className="py-2 px-3">ID</th>
                  <th className="py-2 px-3">Ticket</th>
                  <th className="py-2 px-3">Tool</th>
                  <th className="py-2 px-3">Status</th>
                  <th className="py-2 px-3">Duration</th>
                  <th className="py-2 px-3">Error</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map(j => (
                  <tr key={j.id} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="py-1.5 px-3 text-xs font-mono text-gray-400">{j.id?.slice(0, 10)}</td>
                    <td className="py-1.5 px-3 text-xs font-mono text-gray-500">{j.ticket_id?.slice(0, 12)}</td>
                    <td className="py-1.5 px-3 text-xs font-medium">{j.tool}</td>
                    <td className="py-1.5 px-3">
                      <span className={`text-[11px] px-1.5 py-0.5 rounded-full ${JOB_STATUS_COLORS[j.status] || "bg-gray-100"}`}>{j.status}</span>
                    </td>
                    <td className="py-1.5 px-3 text-xs text-gray-400">{j.duration_s > 0 ? `${j.duration_s}s` : "—"}</td>
                    <td className="py-1.5 px-3 text-xs text-red-400 truncate max-w-[200px]">{j.error || ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
