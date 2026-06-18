import { AlertCircle } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { brainClient } from "./api/brainClient";
import { ContextPanels } from "./components/ContextPanels";
import { DecisionList } from "./components/DecisionList";
import { EventList } from "./components/EventList";
import { ProjectOverview } from "./components/ProjectOverview";
import { Section } from "./components/Section";
import { Sidebar } from "./components/Sidebar";
import { TaskBoard } from "./components/TaskBoard";
import type { BrainSnapshot, TaskStatus } from "./types";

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
        Loading Unified Brain...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-zinc-50 text-zinc-950 lg:flex">
      <Sidebar
        projects={snapshot?.projects ?? []}
        activeProjectId={snapshot?.activeProjectId ?? null}
        pendingProjectId={pendingProjectId}
        isRefreshing={isRefreshing}
        onSelectProject={handleSelectProject}
        onRefresh={loadSnapshot}
      />

      <main className="min-w-0 flex-1">
        <div className="mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8">
          {error ? (
            <div className="mt-4 flex items-start gap-2 rounded-md border border-zinc-300 bg-white p-3 text-sm text-zinc-700">
              <AlertCircle className="mt-0.5 size-4 shrink-0 text-zinc-950" />
              <span>{error}</span>
            </div>
          ) : null}

          {snapshot ? (
            <>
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
                />
              </Section>

              <div className="grid gap-6 xl:grid-cols-2">
                <Section title="Recent Decisions">
                  <DecisionList decisions={snapshot.decisions} />
                </Section>

                <Section title="Recent Events">
                  <EventList events={snapshot.events} />
                </Section>
              </div>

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
    </div>
  );
}
