import type { BrainSnapshot, ContextOutput, TaskStatus } from "../types";

type ApiEnvelope<T> =
  | { ok: true; data: T }
  | { ok: false; error: string };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers
    }
  });

  const payload = (await response.json()) as ApiEnvelope<T>;

  if (!response.ok || !payload.ok) {
    throw new Error(payload.ok ? response.statusText : payload.error);
  }

  return payload.data;
}

export const brainClient = {
  getSnapshot() {
    return request<BrainSnapshot>("/api/snapshot");
  },

  setActiveProject(projectId: string) {
    return request<BrainSnapshot>("/api/projects/active", {
      method: "POST",
      body: JSON.stringify({ projectId })
    });
  },

  createTask(input: {
    title: string;
    description: string;
    relevantFiles?: string;
  }) {
    return request<BrainSnapshot>("/api/tasks", {
      method: "POST",
      body: JSON.stringify(input)
    });
  },

  updateTaskStatus(taskId: string, status: TaskStatus) {
    return request<BrainSnapshot>(`/api/tasks/${encodeURIComponent(taskId)}`, {
      method: "PATCH",
      body: JSON.stringify({ status })
    });
  },

  generateBootContext() {
    return request<ContextOutput>("/api/boot", {
      method: "POST"
    });
  },

  generateTaskContext(taskId: string) {
    return request<ContextOutput>("/api/task-context", {
      method: "POST",
      body: JSON.stringify({ taskId })
    });
  }
};
