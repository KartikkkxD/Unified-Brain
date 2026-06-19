import { Folder, RefreshCw, Plus } from "lucide-react";
import type { Project } from "../types";

interface SidebarProps {
  projects: Project[];
  activeProjectId: string | null;
  pendingProjectId: string | null;
  isRefreshing: boolean;
  onSelectProject: (projectId: string) => void;
  onRefresh: () => void;
  onCreateProjectClick: () => void;
}

export function Sidebar({
  projects,
  activeProjectId,
  pendingProjectId,
  isRefreshing,
  onSelectProject,
  onRefresh,
  onCreateProjectClick
}: SidebarProps) {
  return (
    <aside className="flex border-b border-zinc-200 bg-white lg:min-h-screen lg:w-72 lg:flex-col lg:border-b-0 lg:border-r">
      <div className="flex w-full flex-col gap-4 p-4 lg:p-5">
        <div className="flex items-center justify-between gap-3">
          <div className="min-w-0">
            <div className="text-sm font-semibold tracking-normal text-zinc-950">
              Unified Brain
            </div>
            <div className="text-xs text-zinc-500">Local Control</div>
          </div>
          <button
            type="button"
            className="inline-flex size-8 items-center justify-center rounded-md border border-zinc-200 text-zinc-600 transition hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-950 disabled:cursor-not-allowed disabled:opacity-50"
            onClick={onRefresh}
            disabled={isRefreshing}
            title="Refresh"
            aria-label="Refresh"
          >
            <RefreshCw className={`size-4 ${isRefreshing ? "animate-spin" : ""}`} />
          </button>
        </div>

        <nav aria-label="Projects" className="space-y-1">
          <div className="flex items-center justify-between px-2 pb-1">
            <span className="text-xs font-medium text-zinc-500">Projects</span>
            <button
              type="button"
              className="inline-flex items-center gap-1 text-xs font-semibold text-zinc-905 hover:text-zinc-600 transition cursor-pointer"
              onClick={onCreateProjectClick}
              title="Create Project"
            >
              <Plus className="size-3" />
              New
            </button>
          </div>
          {projects.length === 0 ? (
            <div className="px-2 py-3 text-xs text-zinc-400 italic">
              No projects. Click New to create one.
            </div>
          ) : (
            projects.map((project) => {
              const isActive = project.project_id === activeProjectId;
              const isPending = project.project_id === pendingProjectId;

              return (
                <button
                  type="button"
                  key={project.project_id}
                  className={`flex min-h-10 w-full items-center gap-2 rounded-md px-2.5 text-left text-sm transition ${
                    isActive
                      ? "bg-zinc-950 text-white"
                      : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-950"
                  }`}
                  onClick={() => onSelectProject(project.project_id)}
                  disabled={isActive || Boolean(pendingProjectId)}
                >
                  <Folder className="size-4 shrink-0" />
                  <div className="min-w-0 flex-1 truncate">
                    <div className="truncate font-medium">{project.name}</div>
                    <div className="truncate text-[10px] opacity-75">{project.current_phase} • {project.status}</div>
                  </div>
                  {isPending ? (
                    <span className="size-1.5 shrink-0 rounded-full bg-current opacity-70" />
                  ) : null}
                </button>
              );
            })
          )}
        </nav>
      </div>
    </aside>
  );
}
