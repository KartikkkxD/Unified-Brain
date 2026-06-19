import { ArrowRight, FileText, CheckCircle2, AlertTriangle, Play, HelpCircle } from "lucide-react";
import type { Handoff } from "../types";
import { formatDateTime } from "../utils/format";

interface HandoffListProps {
  handoffs: Handoff[];
  latestHandoff: Handoff | null;
}

export function HandoffList({ handoffs, latestHandoff }: HandoffListProps) {
  if (handoffs.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-zinc-200 bg-white px-4 py-8 text-center text-sm text-zinc-400">
        No handoff records found. Ending a session will automatically compile the first handoff.
      </div>
    );
  }

  // Handoff History (excluding the latest one)
  const history = handoffs.slice(1);

  return (
    <div className="space-y-6">
      {/* Latest Handoff Snapshot Card */}
      {latestHandoff && (
        <div className="rounded-lg border border-zinc-200 bg-white shadow-xs overflow-hidden">
          {/* Header Banner */}
          <div className="bg-zinc-900 px-4 py-3 text-zinc-100 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-semibold text-zinc-400">
                <FileText className="size-4 text-zinc-300" />
                <span>LATEST HANDOFF SNAPSHOT</span>
                <span>•</span>
                <span>{latestHandoff.handoff_id}</span>
              </div>
              <p className="text-xs text-zinc-300 mt-0.5">
                Session #{latestHandoff.session_id} ended {formatDateTime(latestHandoff.created_at)}
              </p>
            </div>
            {/* Completion Percentage Progress Bar */}
            <div className="flex items-center gap-3 shrink-0">
              <span className="text-xs font-bold text-white">{latestHandoff.completion_percentage}% Done</span>
              <div className="h-2 w-24 rounded-full bg-zinc-700 overflow-hidden">
                <div
                  className="h-full bg-emerald-400 transition-all duration-500"
                  style={{ width: `${latestHandoff.completion_percentage}%` }}
                />
              </div>
            </div>
          </div>

          <div className="p-4 grid gap-6 md:grid-cols-2 lg:grid-cols-3 border-b border-zinc-100">
            {/* Column 1: Current State */}
            <div className="space-y-3">
              <h4 className="text-xs font-bold uppercase text-zinc-400 tracking-wider">Current State</h4>
              <div>
                <span className="text-[10px] font-semibold text-zinc-400 block uppercase">Project Stage</span>
                <span className="text-sm font-semibold text-zinc-950">{latestHandoff.project_stage}</span>
              </div>
              <div>
                <span className="text-[10px] font-semibold text-zinc-400 block uppercase">Active Objective</span>
                <p className="text-xs text-zinc-700 font-medium leading-relaxed">{latestHandoff.current_objective}</p>
              </div>
            </div>

            {/* Column 2: What Happens Next */}
            <div className="space-y-3">
              <h4 className="text-xs font-bold uppercase text-zinc-400 tracking-wider">What Happens Next</h4>
              <div>
                <span className="text-[10px] font-semibold text-zinc-400 block uppercase">Recommended Next Action</span>
                <p className="text-xs text-zinc-950 font-semibold leading-relaxed flex items-center gap-1">
                  <Play className="size-3.5 shrink-0 text-zinc-950 fill-zinc-950" />
                  {latestHandoff.recommended_next_action}
                </p>
              </div>
              <div className="flex items-center gap-4">
                {latestHandoff.next_task_id && (
                  <div>
                    <span className="text-[10px] font-semibold text-zinc-400 block uppercase">Next Task</span>
                    <span className="inline-flex rounded-md border border-zinc-200 bg-zinc-50 px-1.5 py-0.5 text-xs font-medium text-zinc-700">
                      {latestHandoff.next_task_id}
                    </span>
                  </div>
                )}
                {latestHandoff.next_agent && (
                  <div>
                    <span className="text-[10px] font-semibold text-zinc-400 block uppercase">Next Agent</span>
                    <span className="inline-flex rounded-md border border-zinc-200 bg-zinc-50 px-1.5 py-0.5 text-xs font-medium text-zinc-700">
                      {latestHandoff.next_agent}
                    </span>
                  </div>
                )}
              </div>
            </div>

            {/* Column 3: Critical Context */}
            <div className="space-y-3">
              <h4 className="text-xs font-bold uppercase text-zinc-400 tracking-wider">Critical Context</h4>
              <div>
                <span className="text-[10px] font-semibold text-zinc-400 block uppercase">Files to Inspect First</span>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {latestHandoff.critical_files.split(",").map((file) => (
                    <span
                      key={file}
                      className="rounded bg-zinc-100 px-1.5 py-0.5 text-[10px] font-mono text-zinc-700"
                    >
                      {file.trim()}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Details Section */}
          <div className="p-4 grid gap-5 sm:grid-cols-2">
            <div>
              <h4 className="text-xs font-bold uppercase text-zinc-400 tracking-wider mb-2 flex items-center gap-1.5">
                <CheckCircle2 className="size-3.5 text-emerald-600" />
                What Was Completed
              </h4>
              <p className="text-xs leading-5 text-zinc-700 whitespace-pre-wrap bg-zinc-50 p-3 rounded border border-zinc-100">
                {latestHandoff.what_was_done}
              </p>
            </div>
            <div>
              <h4 className="text-xs font-bold uppercase text-zinc-400 tracking-wider mb-2">
                Files Touched
              </h4>
              <div className="flex flex-wrap gap-1.5 bg-zinc-50 p-3 rounded border border-zinc-100 max-h-24 overflow-y-auto">
                {latestHandoff.files_changed.split(",").map((file) => (
                  <span
                    key={file}
                    className="rounded border border-zinc-200 bg-white px-1.5 py-0.5 text-[10px] font-mono text-zinc-600"
                  >
                    {file.trim()}
                  </span>
                ))}
              </div>
            </div>
            <div>
              <h4 className="text-xs font-bold uppercase text-zinc-400 tracking-wider mb-2 flex items-center gap-1.5">
                <HelpCircle className="size-3.5 text-zinc-400" />
                Remaining Work
              </h4>
              <p className="text-xs leading-5 text-zinc-700 whitespace-pre-wrap bg-zinc-50 p-3 rounded border border-zinc-100">
                {latestHandoff.remains}
              </p>
            </div>
            <div>
              <h4 className="text-xs font-bold uppercase text-zinc-400 tracking-wider mb-2 flex items-center gap-1.5">
                <AlertTriangle className="size-3.5 text-amber-600" />
                Risks / Notes
              </h4>
              <p className="text-xs leading-5 text-zinc-700 whitespace-pre-wrap bg-zinc-50 p-3 rounded border border-zinc-100">
                {latestHandoff.risks}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Handoff History Accordion */}
      {history.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-xs font-bold uppercase text-zinc-400 tracking-wider">Handoff History</h3>
          <div className="divide-y divide-zinc-200 rounded-md border border-zinc-200 bg-white">
            {history.map((h) => (
              <details key={h.handoff_id} className="group p-4 [&_summary::-webkit-details-marker]:hidden">
                <summary className="flex cursor-pointer items-center justify-between gap-4 outline-none">
                  <div className="min-w-0">
                    <span className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider block">
                      {h.handoff_id} • Session #{h.session_id}
                    </span>
                    <h4 className="text-sm font-semibold text-zinc-950 truncate mt-0.5">
                      Stage: {h.project_stage} | Completion: {h.completion_percentage}%
                    </h4>
                  </div>
                  <div className="flex items-center gap-4 text-xs text-zinc-500">
                    <span>{formatDateTime(h.created_at)}</span>
                    <span className="transition group-open:-rotate-90">
                      <ArrowRight className="size-4" />
                    </span>
                  </div>
                </summary>
                <div className="mt-4 border-t border-zinc-100 pt-4 grid gap-4 sm:grid-cols-2 text-xs leading-relaxed text-zinc-600">
                  <div>
                    <span className="font-bold text-zinc-700 block mb-1">What Was Completed</span>
                    <p className="bg-zinc-50 p-2.5 rounded">{h.what_was_done}</p>
                  </div>
                  <div>
                    <span className="font-bold text-zinc-700 block mb-1">Remaining Work</span>
                    <p className="bg-zinc-50 p-2.5 rounded">{h.remains}</p>
                  </div>
                </div>
              </details>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
