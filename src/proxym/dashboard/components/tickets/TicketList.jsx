// TicketList - Extracted ticket display logic from TicketsPanel
import React, { useState } from 'react';
import TicketCard from './TicketCard';

function TicketList({ 
  filtered, 
  selectedTicket, 
  setSelectedTicket,
  selectedTickets,
  toggleTicketSelection,
  handleRefresh,
  visibleSprints 
}) {
  const [view, setView] = useState("list"); // list | board

  if (filtered.length === 0) {
    return (
      <div className="bg-white rounded-lg border p-8 text-center">
        <div className="text-gray-400 text-4xl mb-4">📋</div>
        <h3 className="text-lg font-medium text-gray-900 mb-2">No tickets found</h3>
        <p className="text-gray-500">Try adjusting your filters or create a new ticket.</p>
      </div>
    );
  }

  if (view === "board") {
    // Kanban board view - simplified for this extraction
    const TICKET_STATUSES = ["backlog", "todo", "in_progress", "in_review", "done", "cancelled"];
    const STATUS_COLORS = {
      backlog: "bg-gray-100 text-gray-600",
      todo: "bg-blue-100 text-blue-700",
      in_progress: "bg-amber-100 text-amber-700",
      in_review: "bg-purple-100 text-purple-700",
      done: "bg-emerald-100 text-emerald-700",
      cancelled: "bg-red-100 text-red-600",
    };

    const boardColumns = {};
    TICKET_STATUSES.forEach(s => { boardColumns[s] = []; });
    filtered.forEach(t => { if (boardColumns[t.status]) boardColumns[t.status].push(t); });

    return (
      <div className="space-y-4">
        {/* View toggle */}
        <div className="flex justify-between items-center">
          <h3 className="text-sm font-medium text-gray-900">Kanban Board</h3>
          <button
            onClick={() => setView("list")}
            className="text-xs text-gray-500 hover:text-gray-700"
          >
            Switch to List View
          </button>
        </div>

        {/* Board columns */}
        <div className="grid grid-cols-6 gap-4">
          {TICKET_STATUSES.map(status => (
            <div key={status} className="bg-gray-50 rounded-lg p-3">
              <div className={`text-xs font-medium px-2 py-1 rounded mb-3 ${STATUS_COLORS[status]}`}>
                {status} ({boardColumns[status].length})
              </div>
              <div className="space-y-2">
                {boardColumns[status].map(ticket => (
                  <div key={ticket.id} className="bg-white p-2 rounded border text-xs">
                    <div className="font-medium truncate">{ticket.title || ticket.task}</div>
                    <div className="text-gray-500 truncate">{ticket.id}</div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* View toggle */}
      <div className="flex justify-between items-center">
        <h3 className="text-sm font-medium text-gray-900">Ticket List ({filtered.length})</h3>
        <button
          onClick={() => setView("board")}
          className="text-xs text-gray-500 hover:text-gray-700"
        >
          Switch to Board View
        </button>
      </div>

      {/* Ticket cards */}
      <div className="space-y-3">
        {filtered.map(ticket => (
          <TicketCard 
            key={ticket.id} 
            ticket={ticket} 
            onUpdate={handleRefresh} 
            sprints={visibleSprints}
            isSelected={selectedTicket === ticket.id}
            onSelect={setSelectedTicket}
            isBulkMode={selectedTickets.size > 0}
            isChecked={selectedTickets.has(ticket.id)}
            onToggleCheck={toggleTicketSelection}
          />
        ))}
      </div>
    </div>
  );
}

export default TicketList;
