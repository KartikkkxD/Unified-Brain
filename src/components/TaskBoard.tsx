import { Plus, UserRound, Pencil } from "lucide-react";
import { FormEvent, useMemo, useState } from "react";
import { TASK_STATUS_LABELS, TASK_STATUS_ORDER } from "../constants";
import type { Task, TaskStatus } from "../types";
import { formatDateTime } from "../utils/format";
import { StatusPill } from "./StatusPill";

interface TaskBoardProps {
  tasks: Task[];
  selectedTaskId: string;
  updatingTaskId: string | null;
  isCreating: boolean;
  onCreateTask: (input: {
    title: string;
    description: string;
    relevantFiles?: string;
  }) => Promise<void>;
  onSelectTask: (taskId: string) => void;
  onUpdateStatus: (taskId: string, status: TaskStatus) => Promise<void>;
  onEditTask?: (task: Task) => void;
}

const emptyForm = {
  title: "",
  description: "",
  relevantFiles: ""
};

export function TaskBoard({
  tasks,
  selectedTaskId,
  updatingTaskId,
  isCreating,
  onCreateTask,
  onSelectTask,
  onUpdateStatus,
  onEditTask
}: TaskBoardProps) {
  const [form, setForm] = useState(emptyForm);
  const [agentFilter, setAgentFilter] = useState<string>("all");

  const filteredTasks = useMemo(() => {
    if (agentFilter === "all") {
      return tasks;
    }
    if (agentFilter === "unassigned") {
      return tasks.filter((task) => !task.assigned_agent);
    }
    return tasks.filter(
      (task) => task.assigned_agent?.toLowerCase() === agentFilter.toLowerCase()
    );
  }, [tasks, agentFilter]);

  const groupedTasks = useMemo(() => {
    return TASK_STATUS_ORDER.reduce<Record<TaskStatus, Task[]>>(
      (acc, status) => {
        acc[status] = filteredTasks.filter((task) => task.status === status);
        return acc;
      },
      { todo: [], in_progress: [], completed: [], blocked: [] }
    );
  }, [filteredTasks]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onCreateTask({
      title: form.title.trim(),
      description: form.description.trim(),
      relevantFiles: form.relevantFiles.trim() || undefined
    });
    setForm(emptyForm);
  }

  return (
    <div className="space-y-4">
      <form
        className="grid gap-3 rounded-md border border-zinc-200 bg-white p-3 lg:grid-cols-[0.8fr_1.2fr_0.8fr_auto]"
        onSubmit={handleSubmit}
      >
        <label className="min-w-0">
          <span className="mb-1 block text-xs font-medium text-zinc-500">Title</span>
          <input
            className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-950 outline-none transition placeholder:text-zinc-400 focus:border-zinc-500"
            value={form.title}
            onChange={(event) => setForm({ ...form, title: event.target.value })}
            placeholder="Name the task"
            required
          />
        </label>
        <label className="min-w-0">
          <span className="mb-1 block text-xs font-medium text-zinc-500">Description</span>
          <input
            className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-950 outline-none transition placeholder:text-zinc-400 focus:border-zinc-500"
            value={form.description}
            onChange={(event) => setForm({ ...form, description: event.target.value })}
            placeholder="What should change"
            required
          />
        </label>
        <label className="min-w-0">
          <span className="mb-1 block text-xs font-medium text-zinc-500">Files</span>
          <input
            className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-950 outline-none transition placeholder:text-zinc-400 focus:border-zinc-500"
            value={form.relevantFiles}
            onChange={(event) => setForm({ ...form, relevantFiles: event.target.value })}
            placeholder="optional"
          />
        </label>
        <button
          type="submit"
          className="mt-5 inline-flex h-9 items-center justify-center gap-2 rounded-md bg-zinc-950 px-3 text-sm font-medium text-white transition hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-50 lg:mt-auto"
          disabled={isCreating || !form.title.trim() || !form.description.trim()}
        >
          <Plus className="size-4" />
          New Task
        </button>
      </form>

      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-200 pb-3">
        <div className="flex flex-wrap gap-1.5">
          {[
            { id: "all", label: "All Tasks" },
            { id: "gpt", label: "GPT" },
            { id: "codex", label: "Codex" },
            { id: "antigravity", label: "Antigravity" },
            { id: "unassigned", label: "Unassigned" }
          ].map((filter) => {
            const isActive = agentFilter === filter.id;
            return (
              <button
                key={filter.id}
                type="button"
                className={`inline-flex h-8 items-center justify-center rounded-md px-3 text-xs font-semibold transition cursor-pointer ${
                  isActive
                    ? "bg-zinc-950 text-white"
                    : "border border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50 hover:text-zinc-950"
                }`}
                onClick={() => setAgentFilter(filter.id)}
              >
                {filter.label}
              </button>
            );
          })}
        </div>
        <div className="text-xs text-zinc-500">
          Showing {filteredTasks.length} of {tasks.length} tasks
        </div>
      </div>

      <div className="grid gap-3 lg:grid-cols-2 min-[1360px]:grid-cols-4">
        {TASK_STATUS_ORDER.map((status) => (
          <div key={status} className="min-w-0 rounded-md border border-zinc-200 bg-white">
            <div className="flex items-center justify-between border-b border-zinc-200 px-3 py-2.5">
              <div className="text-sm font-medium text-zinc-950">
                {TASK_STATUS_LABELS[status]}
              </div>
              <div className="text-xs text-zinc-500">{groupedTasks[status].length}</div>
            </div>
            <div className="min-h-28 space-y-2 p-2">
              {groupedTasks[status].map((task) => (
                <TaskRow
                  key={task.id}
                  task={task}
                  isSelected={task.id === selectedTaskId}
                  isUpdating={task.id === updatingTaskId}
                  onSelect={() => onSelectTask(task.id)}
                  onUpdateStatus={(nextStatus) => onUpdateStatus(task.id, nextStatus)}
                  onEdit={() => onEditTask?.(task)}
                />
              ))}
              {groupedTasks[status].length === 0 ? (
                <div className="rounded-md border border-dashed border-zinc-200 px-3 py-6 text-center text-xs text-zinc-400">
                  Empty
                </div>
              ) : null}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

interface TaskRowProps {
  task: Task;
  isSelected: boolean;
  isUpdating: boolean;
  onSelect: () => void;
  onUpdateStatus: (status: TaskStatus) => Promise<void>;
  onEdit: () => void;
}

function TaskRow({ task, isSelected, isUpdating, onSelect, onUpdateStatus, onEdit }: TaskRowProps) {
  return (
    <div
      role="button"
      tabIndex={0}
      data-testid={`task-card-${task.id}`}
      className={`block w-full rounded-md border p-3 text-left transition ${
        isSelected
          ? "border-zinc-950 bg-zinc-50"
          : "border-zinc-200 bg-white hover:border-zinc-300 hover:bg-zinc-50"
      }`}
      onClick={onSelect}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          onSelect();
        }
      }}
    >
      <div className="mb-2 flex items-center justify-between gap-2">
        <div className="min-w-0 flex items-center gap-1.5">
          <span className="truncate text-xs font-medium text-zinc-500">{task.id}</span>
          <button
            type="button"
            className="inline-flex size-5 items-center justify-center rounded text-zinc-400 hover:bg-zinc-200 hover:text-zinc-950 transition cursor-pointer"
            onClick={(event) => {
              event.stopPropagation();
              onEdit();
            }}
            title="Edit Task"
          >
            <Pencil className="size-3" />
          </button>
        </div>
        <StatusPill status={task.status} />
      </div>

      <div className="mb-2 text-sm font-medium leading-5 text-zinc-950">{task.title}</div>
      <p className="line-clamp-3 text-sm leading-5 text-zinc-600">{task.description}</p>

      <div className="mt-3 flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-1.5 text-xs text-zinc-500">
          <UserRound className="size-3.5 shrink-0" />
          <span className="truncate">{task.assigned_agent || "Unassigned"}</span>
        </div>
        <span className="shrink-0 text-xs text-zinc-400">{formatDateTime(task.updated_at)}</span>
      </div>

      <select
        data-testid={`task-status-${task.id}`}
        className="mt-3 h-8 w-full rounded-md border border-zinc-200 bg-white px-2 text-xs text-zinc-700 outline-none transition focus:border-zinc-500 disabled:opacity-50"
        value={task.status}
        disabled={isUpdating}
        onClick={(event) => event.stopPropagation()}
        onKeyDown={(event) => event.stopPropagation()}
        onChange={(event) => onUpdateStatus(event.target.value as TaskStatus)}
      >
        {TASK_STATUS_ORDER.map((status) => (
          <option key={status} value={status}>
            {TASK_STATUS_LABELS[status]}
          </option>
        ))}
      </select>
    </div>
  );
}
