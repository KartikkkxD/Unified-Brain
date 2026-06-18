import { Activity, CircleCheck, ListTodo, LockKeyhole, PlayCircle } from "lucide-react";
import type { BrainSnapshot, TaskStatus } from "../types";

const countIcons: Record<TaskStatus, typeof ListTodo> = {
  todo: ListTodo,
  in_progress: PlayCircle,
  completed: CircleCheck,
  blocked: LockKeyhole
};

const countLabels: Record<TaskStatus, string> = {
  todo: "Todo",
  in_progress: "Working",
  completed: "Done",
  blocked: "Blocked"
};

export function ProjectOverview({ snapshot }: { snapshot: BrainSnapshot }) {
  const { project, tasks, activeSession, recommendedAction, nextPriorityTask } = snapshot;
  const counts = tasks.reduce<Record<TaskStatus, number>>(
    (acc, task) => {
      acc[task.status] += 1;
      return acc;
    },
    { todo: 0, in_progress: 0, completed: 0, blocked: 0 }
  );

  if (!project) {
    return (
      <section className="py-8">
        <h1 className="text-2xl font-semibold text-zinc-950">No active project</h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-zinc-600">
          Run the existing Brain initialization flow to create project memory.
        </p>
      </section>
    );
  }

  return (
    <section className="py-7">
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start xl:justify-between">
        <div className="min-w-0">
          <div className="mb-3 flex flex-wrap items-center gap-2 text-xs text-zinc-500">
            <span>{project.project_id}</span>
            <span className="h-1 w-1 rounded-full bg-zinc-300" />
            <span>{project.current_phase}</span>
            <span className="h-1 w-1 rounded-full bg-zinc-300" />
            <span>{project.status}</span>
          </div>
          <h1 className="text-3xl font-semibold tracking-normal text-zinc-950">
            {project.name}
          </h1>
          <p className="mt-3 max-w-3xl text-base leading-7 text-zinc-600">
            {project.goal}
          </p>
        </div>

        <div className="grid min-w-0 grid-cols-2 gap-2 sm:grid-cols-4 xl:w-[28rem]">
          {(Object.keys(counts) as TaskStatus[]).map((status) => {
            const Icon = countIcons[status];
            return (
              <div
                key={status}
                className="rounded-md border border-zinc-200 bg-white px-3 py-3"
              >
                <div className="flex items-center gap-2 text-xs text-zinc-500">
                  <Icon className="size-3.5" />
                  {countLabels[status]}
                </div>
                <div className="mt-2 text-xl font-semibold text-zinc-950">
                  {counts[status]}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="mt-6 grid gap-3 lg:grid-cols-[1.2fr_0.8fr]">
        <div className="rounded-md border border-zinc-200 bg-white p-4">
          <div className="mb-2 flex items-center gap-2 text-xs font-medium uppercase text-zinc-500">
            <Activity className="size-3.5" />
            Recommended Action
          </div>
          <p className="text-sm leading-6 text-zinc-950">
            {recommendedAction || "No recommendation available."}
          </p>
        </div>
        <div className="rounded-md border border-zinc-200 bg-white p-4">
          <div className="mb-2 text-xs font-medium uppercase text-zinc-500">
            Current Focus
          </div>
          <p className="text-sm leading-6 text-zinc-950">
            {nextPriorityTask && nextPriorityTask !== "None"
              ? nextPriorityTask
              : activeSession
                ? activeSession.goal
                : "No active task."}
          </p>
        </div>
      </div>
    </section>
  );
}
