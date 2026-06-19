import { AlertCircle, Loader2 } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { brainClient } from "./api/brainClient";
import { ContextPanels } from "./components/ContextPanels";
import { DecisionList } from "./components/DecisionList";
import { EventList } from "./components/EventList";
import { ProjectOverview } from "./components/ProjectOverview";
import { Section } from "./components/Section";
import { Sidebar } from "./components/Sidebar";
import { TaskBoard } from "./components/TaskBoard";
import { AgentDashboard } from "./components/AgentDashboard";
import { HandoffList } from "./components/HandoffList";
import type { BrainSnapshot, TaskStatus, Task } from "./types";
import { formatDateTime } from "./utils/format";

function chooseInitialTask(snapshot: BrainSnapshot): string {
  const inProgressTask = snapshot.tasks.find((task) => task.status === "in_progress");
  const todoTask = snapshot.tasks.find((task) => task.status === "todo");
  return inProgressTask?.id ?? todoTask?.id ?? snapshot.tasks[0]?.id ?? "";
}

export default function App() {
  const [snapshot, setSnapshot] = useState<BrainSnapshot | null>(null);
  const [selectedTaskId, setSelectedTaskId] = useState("");
  const [bootOutput, setBootOutput] = useState("");
  const [taskContextOutput, setTaskContextOutput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [pendingProjectId, setPendingProjectId] = useState<string | null>(null);
  const [isCreatingTask, setIsCreatingTask] = useState(false);
  const [updatingTaskId, setUpdatingTaskId] = useState<string | null>(null);
  const [isGeneratingBoot, setIsGeneratingBoot] = useState(false);
  const [isGeneratingTaskContext, setIsGeneratingTaskContext] = useState(false);

  // Modals state
  const [isCreateProjectOpen, setIsCreateProjectOpen] = useState(false);
  const [isStartSessionOpen, setIsStartSessionOpen] = useState(false);
  const [isEndSessionOpen, setIsEndSessionOpen] = useState(false);
  const [isCreateDecisionOpen, setIsCreateDecisionOpen] = useState(false);
  const [isCreateHandoffOpen, setIsCreateHandoffOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);

  const applySnapshot = useCallback((nextSnapshot: BrainSnapshot) => {
    setSnapshot(nextSnapshot);
    setBootOutput(nextSnapshot.bootContext);
    setSelectedTaskId((currentTaskId) => {
      const currentStillExists = nextSnapshot.tasks.some((task) => task.id === currentTaskId);
      return currentStillExists ? currentTaskId : chooseInitialTask(nextSnapshot);
    });
  }, []);

  const loadSnapshot = useCallback(async () => {
    setError(null);
    setIsRefreshing(true);
    try {
      const nextSnapshot = await brainClient.getSnapshot();
      applySnapshot(nextSnapshot);
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Failed to load Brain state.");
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }, [applySnapshot]);

  useEffect(() => {
    void loadSnapshot();
  }, [loadSnapshot]);

  const selectedTask = useMemo(() => {
    return snapshot?.tasks.find((task) => task.id === selectedTaskId) ?? null;
  }, [selectedTaskId, snapshot]);

  const autoCompletionPercentage = useMemo(() => {
    if (!snapshot || snapshot.tasks.length === 0) return 0;
    const completed = snapshot.tasks.filter((t) => t.status === "completed").length;
    return Math.round((completed / snapshot.tasks.length) * 100);
  }, [snapshot]);

  async function handleSelectProject(projectId: string) {
    setError(null);
    setPendingProjectId(projectId);
    setTaskContextOutput("");
    try {
      const nextSnapshot = await brainClient.setActiveProject(projectId);
      applySnapshot(nextSnapshot);
    } catch (switchError) {
      setError(switchError instanceof Error ? switchError.message : "Failed to switch project.");
    } finally {
      setPendingProjectId(null);
    }
  }

  async function handleCreateProject(input: { name: string; description: string; goal: string }) {
    setError(null);
    setIsRefreshing(true);
    try {
      const nextSnapshot = await brainClient.createProject(input);
      applySnapshot(nextSnapshot);
      setIsCreateProjectOpen(false);
    } catch (createErr) {
      setError(createErr instanceof Error ? createErr.message : "Failed to create project.");
    } finally {
      setIsRefreshing(false);
    }
  }

  async function handleStartSession(input: { agentName: string; goal: string }) {
    setError(null);
    setIsRefreshing(true);
    try {
      const nextSnapshot = await brainClient.startSession(input);
      applySnapshot(nextSnapshot);
      setIsStartSessionOpen(false);
    } catch (startErr) {
      setError(startErr instanceof Error ? startErr.message : "Failed to start session.");
    } finally {
      setIsRefreshing(false);
    }
  }

  async function handleEndSession(input: { status: string; summary: string }) {
    setError(null);
    setIsRefreshing(true);
    try {
      const nextSnapshot = await brainClient.endSession(input);
      applySnapshot(nextSnapshot);
      setIsEndSessionOpen(false);
    } catch (endErr) {
      setError(endErr instanceof Error ? endErr.message : "Failed to end session.");
    } finally {
      setIsRefreshing(false);
    }
  }

  async function handleCreateDecision(input: { title: string; context: string; decision: string; consequences?: string }) {
    setError(null);
    setIsRefreshing(true);
    try {
      const nextSnapshot = await brainClient.createDecision(input);
      applySnapshot(nextSnapshot);
      setIsCreateDecisionOpen(false);
    } catch (decisionErr) {
      setError(decisionErr instanceof Error ? decisionErr.message : "Failed to create decision.");
    } finally {
      setIsRefreshing(false);
    }
  }

  async function handleCreateHandoff(input: {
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
    setError(null);
    setIsRefreshing(true);
    try {
      const nextSnapshot = await brainClient.createHandoff(input);
      applySnapshot(nextSnapshot);
      setIsCreateHandoffOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create handoff.");
    } finally {
      setIsRefreshing(false);
    }
  }

  async function handleCreateTask(input: {
    title: string;
    description: string;
    relevantFiles?: string;
  }) {
    setError(null);
    setIsCreatingTask(true);
    try {
      const nextSnapshot = await brainClient.createTask(input);
      applySnapshot(nextSnapshot);
    } catch (createError) {
      setError(createError instanceof Error ? createError.message : "Failed to create task.");
    } finally {
      setIsCreatingTask(false);
    }
  }

  async function handleUpdateTaskStatus(taskId: string, status: TaskStatus) {
    setError(null);
    setUpdatingTaskId(taskId);
    try {
      const nextSnapshot = await brainClient.updateTaskStatus(taskId, status);
      applySnapshot(nextSnapshot);
    } catch (updateError) {
      setError(updateError instanceof Error ? updateError.message : "Failed to update task.");
    } finally {
      setUpdatingTaskId(null);
    }
  }

  async function handleUpdateTask(
    taskId: string,
    input: {
      title?: string;
      description?: string;
      assignedAgent?: string;
      relevantFiles?: string;
      status?: TaskStatus;
    }
  ) {
    setError(null);
    setUpdatingTaskId(taskId);
    try {
      const nextSnapshot = await brainClient.updateTask(taskId, input);
      applySnapshot(nextSnapshot);
      setEditingTask(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update task.");
    } finally {
      setUpdatingTaskId(null);
    }
  }

  async function handleGenerateBootContext() {
    setError(null);
    setIsGeneratingBoot(true);
    try {
      const result = await brainClient.generateBootContext();
      setBootOutput(result.output);
    } catch (bootError) {
      setError(bootError instanceof Error ? bootError.message : "Failed to generate boot context.");
    } finally {
      setIsGeneratingBoot(false);
    }
  }

  async function handleGenerateTaskContext() {
    if (!selectedTaskId) {
      return;
    }

    setError(null);
    setIsGeneratingTaskContext(true);
    try {
      const result = await brainClient.generateTaskContext(selectedTaskId);
      setTaskContextOutput(result.output);
    } catch (contextError) {
      setError(
        contextError instanceof Error ? contextError.message : "Failed to generate task context."
      );
    } finally {
      setIsGeneratingTaskContext(false);
    }
  }

  if (isLoading && !snapshot) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-zinc-50 p-6 text-sm text-zinc-500">
        <Loader2 className="mr-2 size-4 animate-spin text-zinc-950" />
        Loading Unified Brain...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-zinc-50 text-zinc-955 lg:flex">
      {/* Loading Overlay */}
      {isRefreshing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-white/60 backdrop-blur-xs">
          <Loader2 className="size-8 animate-spin text-zinc-955" />
        </div>
      )}

      <Sidebar
        projects={snapshot?.projects ?? []}
        activeProjectId={snapshot?.activeProjectId ?? null}
        pendingProjectId={pendingProjectId}
        isRefreshing={isRefreshing}
        onSelectProject={handleSelectProject}
        onRefresh={loadSnapshot}
        onCreateProjectClick={() => setIsCreateProjectOpen(true)}
      />

      <main className="min-w-0 flex-1">
        <div className="mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8 pb-12">
          {error ? (
            <div className="mt-4 flex items-start gap-2 rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-700 shadow-xs">
              <AlertCircle className="mt-0.5 size-4 shrink-0 text-zinc-950" />
              <span>{error}</span>
            </div>
          ) : null}

          {snapshot ? (
            <>
              {/* Active Session Banner */}
              {snapshot.activeSession ? (
                <div className="mt-6 rounded-lg bg-zinc-900 text-zinc-100 p-4 shadow-md flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-zinc-400">
                      <span className="relative flex h-2 w-2">
                        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                        <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                      </span>
                      <span>ACTIVE SESSION</span>
                      <span>•</span>
                      <span>Agent: {snapshot.activeSession.agent_name}</span>
                      <span>•</span>
                      <span>Started {formatDateTime(snapshot.activeSession.start_time)}</span>
                    </div>
                    <h2 className="mt-1.5 text-sm font-medium text-white truncate">
                      Goal: {snapshot.activeSession.goal}
                    </h2>
                  </div>
                  <button
                    type="button"
                    onClick={() => setIsEndSessionOpen(true)}
                    className="inline-flex h-9 shrink-0 items-center justify-center rounded-md bg-white px-4 text-xs font-semibold text-zinc-950 shadow-sm transition hover:bg-zinc-200 cursor-pointer"
                  >
                    End Session
                  </button>
                </div>
              ) : (
                <div className="mt-6 rounded-lg border border-zinc-200 bg-white p-4 shadow-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                  <div>
                    <div className="text-sm font-semibold text-zinc-950">No active session</div>
                    <div className="text-xs text-zinc-500 mt-0.5">Start a session to track agent progress and log state-changing events.</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setIsStartSessionOpen(true)}
                    className="inline-flex h-9 shrink-0 items-center justify-center rounded-md bg-zinc-950 px-4 text-xs font-semibold text-white shadow-xs transition hover:bg-zinc-800 cursor-pointer"
                  >
                    Start Session
                  </button>
                </div>
              )}

              <ProjectOverview snapshot={snapshot} />

              <Section
                title="Tasks"
                subtitle={
                  selectedTask
                    ? `Selected: ${selectedTask.id} - ${selectedTask.title}`
                    : "No selected task"
                }
              >
                <TaskBoard
                  tasks={snapshot.tasks}
                  selectedTaskId={selectedTaskId}
                  updatingTaskId={updatingTaskId}
                  isCreating={isCreatingTask}
                  onCreateTask={handleCreateTask}
                  onSelectTask={(taskId) => {
                    setSelectedTaskId(taskId);
                    setTaskContextOutput("");
                  }}
                  onUpdateStatus={handleUpdateTaskStatus}
                  onEditTask={(task) => setEditingTask(task)}
                />
              </Section>

              <div className="grid gap-6 xl:grid-cols-2">
                <Section
                  title="Recent Decisions"
                  action={
                    <button
                      type="button"
                      onClick={() => setIsCreateDecisionOpen(true)}
                      className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md bg-zinc-950 px-2.5 text-xs font-medium text-white transition hover:bg-zinc-800 cursor-pointer"
                    >
                      + New Decision
                    </button>
                  }
                >
                  <DecisionList decisions={snapshot.decisions} />
                </Section>

                <Section title="Recent Events">
                  <EventList events={snapshot.events} />
                </Section>
              </div>

              <Section title="Agent Workload Registry">
                <AgentDashboard agents={snapshot.agents} tasks={snapshot.tasks} />
              </Section>

              <Section
                title="Handoff Snapshots"
                action={
                  <button
                    type="button"
                    onClick={() => setIsCreateHandoffOpen(true)}
                    className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md bg-zinc-950 px-2.5 text-xs font-medium text-white transition hover:bg-zinc-800 cursor-pointer"
                  >
                    + Record Handoff
                  </button>
                }
              >
                <HandoffList handoffs={snapshot.handoffs} latestHandoff={snapshot.latestHandoff} />
              </Section>

              <Section title="Context">
                <ContextPanels
                  tasks={snapshot.tasks}
                  selectedTaskId={selectedTaskId}
                  bootOutput={bootOutput}
                  taskContextOutput={taskContextOutput}
                  isGeneratingBoot={isGeneratingBoot}
                  isGeneratingTaskContext={isGeneratingTaskContext}
                  onSelectTask={(taskId) => {
                    setSelectedTaskId(taskId);
                    setTaskContextOutput("");
                  }}
                  onGenerateBoot={handleGenerateBootContext}
                  onGenerateTaskContext={handleGenerateTaskContext}
                />
              </Section>
            </>
          ) : null}
        </div>
      </main>

      {/* --- MODALS --- */}

      {/* Create Project Modal */}
      {isCreateProjectOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/40 backdrop-blur-xs">
          <div className="relative w-full max-w-md rounded-xl border border-zinc-200 bg-white p-6 shadow-xl animate-in fade-in duration-200">
            <h3 className="text-base font-semibold text-zinc-950 mb-4">Create New Project</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                void handleCreateProject({
                  name: (data.get("name") as string).trim(),
                  description: (data.get("description") as string).trim(),
                  goal: (data.get("goal") as string).trim()
                });
              }}
              className="space-y-4"
            >
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Project Name</label>
                <input
                  name="name"
                  required
                  placeholder="e.g. Unified Brain v0.2"
                  className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-950 outline-none transition focus:border-zinc-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Description</label>
                <textarea
                  name="description"
                  required
                  rows={3}
                  placeholder="Briefly describe the project scope..."
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Primary Goal</label>
                <textarea
                  name="goal"
                  required
                  rows={3}
                  placeholder="What is the main objective or goal..."
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setIsCreateProjectOpen(false)}
                  className="h-9 rounded-md border border-zinc-200 bg-white px-4 text-sm font-medium text-zinc-700 hover:bg-zinc-50 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-9 rounded-md bg-zinc-950 px-4 text-sm font-medium text-white hover:bg-zinc-800 transition"
                >
                  Create Project
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* Start Session Modal */}
      {isStartSessionOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/40 backdrop-blur-xs">
          <div className="relative w-full max-w-md rounded-xl border border-zinc-200 bg-white p-6 shadow-xl animate-in fade-in duration-200">
            <h3 className="text-base font-semibold text-zinc-950 mb-4">Start Session</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                void handleStartSession({
                  agentName: (data.get("agentName") as string).trim(),
                  goal: (data.get("goal") as string).trim()
                });
              }}
              className="space-y-4"
            >
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Agent Name</label>
                <select
                  name="agentName"
                  required
                  className="h-9 w-full rounded-md border border-zinc-200 bg-white px-2 text-sm text-zinc-700 outline-none transition focus:border-zinc-500"
                >
                  {snapshot?.agents.map((agent) => (
                    <option key={agent.name} value={agent.name}>
                      {agent.name} ({agent.role})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Session Goal</label>
                <textarea
                  name="goal"
                  required
                  rows={3}
                  placeholder="What is the objective of this session?"
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setIsStartSessionOpen(false)}
                  className="h-9 rounded-md border border-zinc-200 bg-white px-4 text-sm font-medium text-zinc-700 hover:bg-zinc-50 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-9 rounded-md bg-zinc-950 px-4 text-sm font-medium text-white hover:bg-zinc-800 transition"
                >
                  Start Session
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* End Session Modal */}
      {isEndSessionOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/40 backdrop-blur-xs">
          <div className="relative w-full max-w-md rounded-xl border border-zinc-200 bg-white p-6 shadow-xl animate-in fade-in duration-200">
            <h3 className="text-base font-semibold text-zinc-950 mb-4">End Session</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                void handleEndSession({
                  status: data.get("status") as string,
                  summary: (data.get("summary") as string).trim()
                });
              }}
              className="space-y-4"
            >
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Session Status</label>
                <select
                  name="status"
                  required
                  className="h-9 w-full rounded-md border border-zinc-200 bg-white px-2 text-sm text-zinc-700 outline-none transition focus:border-zinc-500"
                >
                  <option value="success">Success</option>
                  <option value="failed">Failed</option>
                  <option value="incomplete">Incomplete</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Summary of Work</label>
                <textarea
                  name="summary"
                  required
                  rows={3}
                  placeholder="Describe what was accomplished or why the session ended..."
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setIsEndSessionOpen(false)}
                  className="h-9 rounded-md border border-zinc-200 bg-white px-4 text-sm font-medium text-zinc-700 hover:bg-zinc-50 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-9 rounded-md bg-zinc-950 px-4 text-sm font-medium text-white hover:bg-zinc-800 transition"
                >
                  End Session
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* Create Decision Modal */}
      {isCreateDecisionOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/40 backdrop-blur-xs">
          <div className="relative w-full max-w-md rounded-xl border border-zinc-200 bg-white p-6 shadow-xl animate-in fade-in duration-200">
            <h3 className="text-base font-semibold text-zinc-950 mb-4">Create Decision (ADR)</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                void handleCreateDecision({
                  title: (data.get("title") as string).trim(),
                  context: (data.get("context") as string).trim(),
                  decision: (data.get("decision") as string).trim(),
                  consequences: (data.get("consequences") as string).trim() || undefined
                });
              }}
              className="space-y-4"
            >
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Title</label>
                <input
                  name="title"
                  required
                  placeholder="e.g. Use SQLite for caching"
                  className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Context</label>
                <textarea
                  name="context"
                  required
                  rows={2}
                  placeholder="Why are we making this decision? Background context..."
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Decision</label>
                <textarea
                  name="decision"
                  required
                  rows={2}
                  placeholder="What is the decision?"
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Consequences (Optional)</label>
                <textarea
                  name="consequences"
                  rows={2}
                  placeholder="What are the implications or results of this decision?"
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setIsCreateDecisionOpen(false)}
                  className="h-9 rounded-md border border-zinc-200 bg-white px-4 text-sm font-medium text-zinc-700 hover:bg-zinc-50 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-9 rounded-md bg-zinc-950 px-4 text-sm font-medium text-white hover:bg-zinc-800 transition"
                >
                  Create Decision
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* Create Handoff Modal */}
      {isCreateHandoffOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/40 backdrop-blur-xs">
          <div className="relative w-full max-w-2xl rounded-xl border border-zinc-200 bg-white p-6 shadow-xl max-h-[90vh] overflow-y-auto animate-in fade-in duration-200">
            <h3 className="text-base font-semibold text-zinc-950 mb-4">Record Handoff Snapshot</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                void handleCreateHandoff({
                  sessionId: parseInt(data.get("sessionId") as string),
                  projectStage: (data.get("projectStage") as string).trim(),
                  completionPercentage: parseInt(data.get("completionPercentage") as string),
                  currentObjective: (data.get("currentObjective") as string).trim(),
                  recommendedNextAction: (data.get("recommendedNextAction") as string).trim(),
                  criticalFiles: (data.get("criticalFiles") as string).trim(),
                  nextTaskId: (data.get("nextTaskId") as string) || undefined,
                  nextAgent: (data.get("nextAgent") as string) || undefined,
                  whatWasDone: (data.get("whatWasDone") as string).trim(),
                  filesChanged: (data.get("filesChanged") as string).trim(),
                  remains: (data.get("remains") as string).trim(),
                  risks: (data.get("risks") as string).trim()
                });
              }}
              className="space-y-4"
            >
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-zinc-500 mb-1">Link to Session</label>
                  <select
                    name="sessionId"
                    required
                    className="h-9 w-full rounded-md border border-zinc-200 bg-white px-2 text-sm text-zinc-700 outline-none transition focus:border-zinc-500"
                  >
                    {snapshot?.sessions.map((session) => (
                      <option key={session.id} value={session.id ?? 0}>
                        Session #{session.id} by {session.agent_name} ({session.status})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-500 mb-1">Project Stage</label>
                  <input
                    name="projectStage"
                    required
                    defaultValue={snapshot?.project?.current_phase ?? "MVP"}
                    className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-950 outline-none transition focus:border-zinc-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-500 mb-1">Completion Percentage (%)</label>
                  <input
                    name="completionPercentage"
                    type="number"
                    required
                    defaultValue={autoCompletionPercentage}
                    className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-950 outline-none transition focus:border-zinc-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-500 mb-1">Current Objective</label>
                  <input
                    name="currentObjective"
                    required
                    defaultValue={snapshot?.project?.goal ?? ""}
                    className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-500 mb-1">Recommended Next Action</label>
                  <input
                    name="recommendedNextAction"
                    required
                    defaultValue={snapshot?.recommendedAction ?? ""}
                    className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-500 mb-1">Critical Files (Comma-separated)</label>
                  <input
                    name="criticalFiles"
                    required
                    defaultValue={snapshot?.tasks.find(t => t.status === 'in_progress')?.relevant_files ?? ""}
                    placeholder="e.g. brain.py,core/api.py"
                    className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-500 mb-1">Next Task Recommendation</label>
                  <select
                    name="nextTaskId"
                    className="h-9 w-full rounded-md border border-zinc-200 bg-white px-2 text-sm text-zinc-700 outline-none transition focus:border-zinc-500"
                  >
                    <option value="">None</option>
                    {snapshot?.tasks.filter(t => t.status !== 'completed').map((task) => (
                      <option key={task.id} value={task.id}>
                        {task.id} - {task.title} ({task.status})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-500 mb-1">Next Agent Recommendation</label>
                  <select
                    name="nextAgent"
                    className="h-9 w-full rounded-md border border-zinc-200 bg-white px-2 text-sm text-zinc-700 outline-none transition focus:border-zinc-500"
                  >
                    <option value="">None</option>
                    {snapshot?.agents.map((agent) => (
                      <option key={agent.name} value={agent.name}>
                        {agent.name} ({agent.role})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">What Was Completed</label>
                <textarea
                  name="whatWasDone"
                  required
                  rows={2}
                  defaultValue={snapshot?.sessions.find(s => s.status !== 'running')?.summary ?? ""}
                  placeholder="Describe the accomplishments..."
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Files Changed (Comma-separated)</label>
                <input
                  name="filesChanged"
                  required
                  defaultValue={snapshot?.tasks.find(t => t.status === 'in_progress')?.relevant_files ?? ""}
                  placeholder="e.g. brain.py,core/api.py"
                  className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Remaining Work</label>
                <textarea
                  name="remains"
                  required
                  rows={2}
                  defaultValue={snapshot?.tasks.filter(t => t.status !== 'completed').map(t => `${t.id}: ${t.title}`).join("; ") ?? ""}
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Risks / Notes</label>
                <textarea
                  name="risks"
                  required
                  rows={2}
                  defaultValue={snapshot?.tasks.filter(t => t.status === 'blocked').map(t => `Blocked: ${t.title}`).join("; ") || "No known blockers or high risks."}
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setIsCreateHandoffOpen(false)}
                  className="h-9 rounded-md border border-zinc-200 bg-white px-4 text-sm font-medium text-zinc-700 hover:bg-zinc-50 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-9 rounded-md bg-zinc-950 px-4 text-sm font-medium text-white hover:bg-zinc-800 transition"
                >
                  Record Handoff
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* Edit Task Modal */}
      {editingTask ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/40 backdrop-blur-xs">
          <div className="relative w-full max-w-md rounded-xl border border-zinc-200 bg-white p-6 shadow-xl animate-in fade-in duration-200">
            <h3 className="text-base font-semibold text-zinc-950 mb-4">Edit Task ({editingTask.id})</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                void handleUpdateTask(editingTask.id, {
                  title: (data.get("title") as string).trim(),
                  description: (data.get("description") as string).trim(),
                  assignedAgent: (data.get("assignedAgent") as string).trim(),
                  relevantFiles: (data.get("relevantFiles") as string).trim(),
                  status: data.get("status") as TaskStatus
                });
              }}
              className="space-y-4"
            >
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Title</label>
                <input
                  name="title"
                  required
                  defaultValue={editingTask.title}
                  className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Description</label>
                <textarea
                  name="description"
                  required
                  rows={3}
                  defaultValue={editingTask.description}
                  className="w-full rounded-md border border-zinc-200 bg-white p-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500 resize-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Assigned Agent</label>
                <select
                  name="assignedAgent"
                  defaultValue={editingTask.assigned_agent ?? ""}
                  className="h-9 w-full rounded-md border border-zinc-200 bg-white px-2 text-sm text-zinc-700 outline-none transition focus:border-zinc-500"
                >
                  <option value="">Unassigned</option>
                  {snapshot?.agents.map((agent) => (
                    <option key={agent.name} value={agent.name}>
                      {agent.name} ({agent.role})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Relevant Files</label>
                <input
                  name="relevantFiles"
                  placeholder="comma-separated paths"
                  defaultValue={editingTask.relevant_files ?? ""}
                  className="h-9 w-full rounded-md border border-zinc-200 bg-white px-3 text-sm text-zinc-955 outline-none transition focus:border-zinc-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-500 mb-1">Status</label>
                <select
                  name="status"
                  defaultValue={editingTask.status}
                  className="h-9 w-full rounded-md border border-zinc-200 bg-white px-2 text-sm text-zinc-700 outline-none transition focus:border-zinc-500"
                >
                  <option value="todo">Todo</option>
                  <option value="in_progress">In Progress</option>
                  <option value="completed">Completed</option>
                  <option value="blocked">Blocked</option>
                </select>
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingTask(null)}
                  className="h-9 rounded-md border border-zinc-200 bg-white px-4 text-sm font-medium text-zinc-700 hover:bg-zinc-50 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-9 rounded-md bg-zinc-950 px-4 text-sm font-medium text-white hover:bg-zinc-800 transition"
                >
                  Save Changes
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}
    </div>
  );
}
