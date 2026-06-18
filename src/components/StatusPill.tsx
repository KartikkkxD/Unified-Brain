import { CheckCircle2, Circle, CircleDashed, OctagonAlert } from "lucide-react";
import type { ComponentType } from "react";
import { TASK_STATUS_LABELS } from "../constants";
import type { TaskStatus } from "../types";

const iconByStatus: Record<TaskStatus, ComponentType<{ className?: string }>> = {
  todo: Circle,
  in_progress: CircleDashed,
  completed: CheckCircle2,
  blocked: OctagonAlert
};

const classByStatus: Record<TaskStatus, string> = {
  todo: "border-zinc-200 bg-white text-zinc-500",
  in_progress: "border-zinc-950 bg-zinc-950 text-white",
  completed: "border-zinc-200 bg-zinc-100 text-zinc-600",
  blocked: "border-zinc-400 bg-white text-zinc-900"
};

export function StatusPill({ status }: { status: TaskStatus }) {
  const Icon = iconByStatus[status];

  return (
    <span
      className={`inline-flex h-6 shrink-0 items-center gap-1.5 rounded-md border px-2 text-xs font-medium ${classByStatus[status]}`}
    >
      <Icon className="size-3.5" />
      {TASK_STATUS_LABELS[status]}
    </span>
  );
}
