import { FileText } from "lucide-react";
import type { Decision } from "../types";
import { formatDateTime } from "../utils/format";

export function DecisionList({ decisions }: { decisions: Decision[] }) {
  if (decisions.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-zinc-200 bg-white px-4 py-8 text-center text-sm text-zinc-400">
        No decisions recorded.
      </div>
    );
  }

  return (
    <div className="divide-y divide-zinc-200 rounded-md border border-zinc-200 bg-white">
      {decisions.slice(0, 5).map((decision) => (
        <article key={decision.id} className="p-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
            <div className="min-w-0">
              <div className="mb-1 flex items-center gap-2 text-xs font-medium text-zinc-500">
                <FileText className="size-3.5" />
                {decision.id}
              </div>
              <h3 className="text-sm font-semibold text-zinc-950">{decision.title}</h3>
            </div>
            <time className="shrink-0 text-xs text-zinc-400">
              {formatDateTime(decision.created_at)}
            </time>
          </div>
          
          <div className="mt-3 space-y-2">
            <div>
              <span className="text-xs font-medium text-zinc-400 uppercase tracking-wider block">Context</span>
              <p className="text-sm leading-6 text-zinc-700 whitespace-pre-wrap">{decision.context}</p>
            </div>
            <div>
              <span className="text-xs font-medium text-zinc-400 uppercase tracking-wider block">Decision</span>
              <p className="text-sm leading-6 text-zinc-800 font-medium whitespace-pre-wrap">{decision.decision}</p>
            </div>
            {decision.consequences ? (
              <div>
                <span className="text-xs font-medium text-zinc-400 uppercase tracking-wider block">Consequences</span>
                <p className="text-sm leading-6 text-zinc-600 whitespace-pre-wrap">{decision.consequences}</p>
              </div>
            ) : null}
          </div>
        </article>
      ))}
    </div>
  );
}
