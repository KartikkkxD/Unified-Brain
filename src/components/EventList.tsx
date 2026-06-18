import { GitCommitHorizontal } from "lucide-react";
import type { Event } from "../types";
import { formatDateTime } from "../utils/format";

export function EventList({ events }: { events: Event[] }) {
  if (events.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-zinc-200 bg-white px-4 py-8 text-center text-sm text-zinc-400">
        No events recorded.
      </div>
    );
  }

  return (
    <div className="rounded-md border border-zinc-200 bg-white">
      {events.slice(0, 8).map((event) => (
        <div
          key={event.event_id}
          className="grid gap-3 border-b border-zinc-100 px-4 py-3 last:border-b-0 sm:grid-cols-[1fr_auto]"
        >
          <div className="min-w-0">
            <div className="flex min-w-0 items-center gap-2">
              <GitCommitHorizontal className="size-4 shrink-0 text-zinc-400" />
              <span className="truncate text-sm font-medium text-zinc-950">
                {event.action} {event.target_type}
              </span>
              <span className="shrink-0 rounded-md border border-zinc-200 px-1.5 py-0.5 text-xs text-zinc-500">
                {event.target_id}
              </span>
            </div>
            <div className="mt-1 text-xs text-zinc-500">{event.agent_name}</div>
          </div>
          <time className="text-xs text-zinc-400">{formatDateTime(event.timestamp)}</time>
        </div>
      ))}
    </div>
  );
}
