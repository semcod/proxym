// TicketConstants — shared constants for ticket/task UI across all panels.
// Loaded as a global script; do NOT use import/export.

const TICKET_STATUSES = globalThis.TICKET_STATUSES || ["backlog", "todo", "in_progress", "in_review", "done", "cancelled"];
const TICKET_PRIORITIES = globalThis.TICKET_PRIORITIES || ["critical", "high", "medium", "low"];
const TICKET_TYPES = globalThis.TICKET_TYPES || ["task", "bug", "feature", "refactor", "test", "docs"];

const STATUS_COLORS = globalThis.STATUS_COLORS || {
  backlog: "bg-gray-100 text-gray-600",
  todo: "bg-blue-100 text-blue-700",
  in_progress: "bg-amber-100 text-amber-700",
  in_review: "bg-purple-100 text-purple-700",
  done: "bg-emerald-100 text-emerald-700",
  cancelled: "bg-red-100 text-red-600",
};

const PRIORITY_COLORS = globalThis.PRIORITY_COLORS || {
  critical: "bg-red-200 text-red-800",
  high: "bg-orange-100 text-orange-700",
  medium: "bg-yellow-100 text-yellow-700",
  low: "bg-gray-100 text-gray-600",
};

const TYPE_ICONS = globalThis.TYPE_ICONS || {
  task: "📋", bug: "🐛", feature: "✨", refactor: "🔧", test: "🧪", docs: "📄",
  improvement: "⚡", documentation: "📚", research: "🔍", review: "👀",
  testing: "🧪", deployment: "🚀", maintenance: "🔧",
};

const JOB_STATUS_COLORS = globalThis.JOB_STATUS_COLORS || {
  queued: "bg-gray-100 text-gray-600",
  running: "bg-amber-100 text-amber-700",
  done: "bg-emerald-100 text-emerald-700",
  failed: "bg-red-100 text-red-600",
  cancelled: "bg-gray-200 text-gray-500",
};

// Expose on globalThis so all panels can reuse
globalThis.TICKET_STATUSES = TICKET_STATUSES;
globalThis.TICKET_PRIORITIES = TICKET_PRIORITIES;
globalThis.TICKET_TYPES = TICKET_TYPES;
globalThis.STATUS_COLORS = STATUS_COLORS;
globalThis.PRIORITY_COLORS = PRIORITY_COLORS;
globalThis.TYPE_ICONS = TYPE_ICONS;
globalThis.JOB_STATUS_COLORS = JOB_STATUS_COLORS;
