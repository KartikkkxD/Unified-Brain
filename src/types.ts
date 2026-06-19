export type TaskStatus = "todo" | "in_progress" | "completed" | "blocked";

export type ProjectStatus = "active" | "paused" | "completed";

export interface Project {
  project_id: string;
  name: string;
  description: string;
  goal: string;
  current_phase: string;
  status: ProjectStatus;
  created_at: string;
  updated_at: string;
}

export interface Session {
  id: number | null;
  agent_name: string;
  goal: string;
  start_time: string;
  end_time: string | null;
  summary: string | null;
  status: "running" | "success" | "failed" | "incomplete";
  commit_hash: string | null;
  project_id: string | null;
}

export interface Task {
  id: string;
  title: string;
  description: string;
  status: TaskStatus;
  assigned_agent: string | null;
  created_at: string;
  updated_at: string;
  project_id: string | null;
  relevant_files: string | null;
}

export interface Decision {
  id: string;
  title: string;
  context: string;
  decision: string;
  consequences: string | null;
  created_at: string;
  project_id: string | null;
}

export interface Event {
  event_id: string;
  agent_name: string;
  action: string;
  target_type: string;
  target_id: string;
  timestamp: string;
  project_id: string | null;
}

export interface Agent {
  name: string;
  description: string;
  role: string;
  status: "active" | "inactive";
}

export interface Handoff {
  handoff_id: string;
  project_id: string;
  session_id: number;
  created_at: string;
  what_was_done: string;
  files_changed: string;
  remains: string;
  risks: string;
  project_stage: string;
  completion_percentage: number;
  current_objective: string;
  recommended_next_action: string;
  critical_files: string;
  next_task_id: string | null;
  next_agent: string | null;
}

export interface BrainSnapshot {
  activeProjectId: string | null;
  projects: Project[];
  project: Project | null;
  sessions: Session[];
  activeSession: Session | null;
  tasks: Task[];
  decisions: Decision[];
  events: Event[];
  bootContext: string;
  nextPriorityTask: string;
  recommendedAction: string;
  agents: Agent[];
  handoffs: Handoff[];
  latestHandoff: Handoff | null;
}

export interface ContextOutput {
  output: string;
}
