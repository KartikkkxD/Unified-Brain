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

  createProject(input: { name: string; description: string; goal: string }) {
    return request<BrainSnapshot>("/api/projects", {
      method: "POST",
      body: JSON.stringify(input)
    });
  },

  startSession(input: { agentName: string; goal: string }) {
    return request<BrainSnapshot>("/api/sessions/start", {
      method: "POST",
      body: JSON.stringify(input)
    });
  },

  endSession(input: { status: string; summary: string }) {
    return request<BrainSnapshot>("/api/sessions/end", {
      method: "POST",
      body: JSON.stringify(input)
    });
  },

  createDecision(input: { title: string; context: string; decision: string; consequences?: string }) {
    return request<BrainSnapshot>("/api/decisions", {
      method: "POST",
      body: JSON.stringify(input)
    });
  },
  
  createAgent(input: { name: string; description: string; role: string; status?: "active" | "inactive" }) {
    return request<BrainSnapshot>("/api/agents", {
      method: "POST",
      body: JSON.stringify(input)
    });
  },

  createHandoff(input: {
    sessionId: number;
    whatWasDone: string;
    filesChanged: string;
    remains: string;
    risks: string;
    projectStage: string;
    completionPercentage: number;
    currentObjective: string;
    recommendedNextAction: string;
    criticalFiles: string;
    nextTaskId?: string;
    nextAgent?: string;
  }) {
    return request<BrainSnapshot>("/api/handoffs", {
      method: "POST",
      body: JSON.stringify(input)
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

  updateTask(taskId: string, input: {
    status?: TaskStatus;
    assignedAgent?: string;
    relevantFiles?: string;
    title?: string;
    description?: string;
  }) {
    return request<BrainSnapshot>(`/api/tasks/${encodeURIComponent(taskId)}`, {
      method: "PATCH",
      body: JSON.stringify(input)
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
