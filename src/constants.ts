import type { TaskStatus } from "./types";

export const TASK_STATUS_ORDER: TaskStatus[] = [
  "in_progress",
  "todo",
  "blocked",
  "completed"
];

export const TASK_STATUS_LABELS: Record<TaskStatus, string> = {
  todo: "Todo",
  in_progress: "In Progress",
  completed: "Completed",
  blocked: "Blocked"
};
