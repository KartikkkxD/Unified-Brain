import { FileSearch, Play, ScrollText } from "lucide-react";
import type { ReactNode } from "react";
import type { Task } from "../types";

interface ContextPanelsProps {
  tasks: Task[];
  selectedTaskId: string;
  bootOutput: string;
  taskContextOutput: string;
  isGeneratingBoot: boolean;
  isGeneratingTaskContext: boolean;
  onSelectTask: (taskId: string) => void;
  onGenerateBoot: () => void;
  onGenerateTaskContext: () => void;
}

export function ContextPanels({
  tasks,
  selectedTaskId,
  bootOutput,
  taskContextOutput,
  isGeneratingBoot,
  isGeneratingTaskContext,
  onSelectTask,
  onGenerateBoot,
  onGenerateTaskContext
}: ContextPanelsProps) {
  return (
    <div className="grid gap-4 min-[1500px]:grid-cols-2">
      <ContextViewer
        title="Boot Context"
        icon={<ScrollText className="size-4" />}
        output={bootOutput}
        action={
          <button
            type="button"
            className="inline-flex h-9 items-center justify-center gap-2 whitespace-nowrap rounded-md bg-zinc-950 px-3 text-sm font-medium text-white transition hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-50"
            onClick={onGenerateBoot}
            disabled={isGeneratingBoot}
          >
            <Play className="size-4" />
            Generate Boot Context
          </button>
        }
      />

      <ContextViewer
        title="Task Context"
        icon={<FileSearch className="size-4" />}
        output={taskContextOutput || "Select a task and generate context."}
        action={
          <div className="flex w-full flex-col gap-2 sm:flex-row">
            <select
              className="h-9 min-w-0 flex-1 rounded-md border border-zinc-200 bg-white px-2 text-sm text-zinc-700 outline-none transition focus:border-zinc-500"
              value={selectedTaskId}
              onChange={(event) => onSelectTask(event.target.value)}
              disabled={tasks.length === 0}
            >
              {tasks.length === 0 ? <option value="">No tasks</option> : null}
              {tasks.map((task) => (
                <option key={task.id} value={task.id}>
                  {task.id} - {task.title}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="inline-flex h-9 shrink-0 items-center justify-center gap-2 whitespace-nowrap rounded-md bg-zinc-950 px-3 text-sm font-medium text-white transition hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-50"
              onClick={onGenerateTaskContext}
              disabled={isGeneratingTaskContext || !selectedTaskId}
            >
              <Play className="size-4" />
              Generate Task Context
            </button>
          </div>
        }
      />
    </div>
  );
}

interface ContextViewerProps {
  title: string;
  icon: ReactNode;
  output: string;
  action: ReactNode;
}

function ContextViewer({ title, icon, output, action }: ContextViewerProps) {
  return (
    <div className="min-w-0 rounded-md border border-zinc-200 bg-white">
      <div className="flex flex-col gap-3 border-b border-zinc-200 p-4 min-[900px]:flex-row min-[900px]:items-center min-[900px]:justify-between">
        <div className="flex items-center gap-2 text-sm font-semibold text-zinc-950">
          {icon}
          {title}
        </div>
        <div className="min-w-0">{action}</div>
      </div>
      <pre className="max-h-[28rem] min-h-72 overflow-auto whitespace-pre-wrap p-4 font-mono text-xs leading-6 text-zinc-700">
        {output}
      </pre>
    </div>
  );
}
