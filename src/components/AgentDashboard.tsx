import { Users, Briefcase, CheckCircle, Activity, ShieldCheck, ShieldAlert } from "lucide-react";
import type { Agent, Task } from "../types";

interface AgentDashboardProps {
  agents: Agent[];
  tasks: Task[];
}

export function AgentDashboard({ agents, tasks }: AgentDashboardProps) {
  if (agents.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-zinc-200 bg-white px-4 py-8 text-center text-sm text-zinc-400">
        No agents registered.
      </div>
    );
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {agents.map((agent) => {
        const agentTasks = tasks.filter(
          (t) => t.assigned_agent?.toLowerCase() === agent.name.toLowerCase()
        );
        const completedCount = agentTasks.filter((t) => t.status === "completed").length;
        const activeCount = agentTasks.length - completedCount;

        return (
          <div
            key={agent.name}
            className="rounded-md border border-zinc-200 bg-white p-4 shadow-xs hover:shadow-sm transition"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <Users className="size-4 shrink-0 text-zinc-500" />
                  <h3 className="text-sm font-semibold text-zinc-950 truncate">{agent.name}</h3>
                </div>
                <div className="mt-1 flex items-center gap-1.5 text-xs text-zinc-500">
                  <Briefcase className="size-3.5 shrink-0 text-zinc-400" />
                  <span>{agent.role}</span>
                </div>
              </div>
              <span
                className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider border ${
                  agent.status === "active"
                    ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                    : "border-zinc-200 bg-zinc-50 text-zinc-500"
                }`}
              >
                {agent.status === "active" ? (
                  <ShieldCheck className="size-3 text-emerald-600" />
                ) : (
                  <ShieldAlert className="size-3 text-zinc-400" />
                )}
                {agent.status}
              </span>
            </div>

            <p className="mt-2.5 text-xs leading-5 text-zinc-500 line-clamp-2 min-h-10">
              {agent.description}
            </p>

            <div className="mt-4 grid grid-cols-3 gap-2 border-t border-zinc-100 pt-3">
              <div className="text-center">
                <div className="text-[10px] font-medium text-zinc-400 uppercase tracking-wider">Assigned</div>
                <div className="mt-0.5 text-sm font-semibold text-zinc-950">{agentTasks.length}</div>
              </div>
              <div className="text-center border-x border-zinc-100">
                <div className="text-[10px] font-medium text-zinc-400 uppercase tracking-wider flex items-center justify-center gap-0.5">
                  <CheckCircle className="size-3 text-zinc-400" />
                  Done
                </div>
                <div className="mt-0.5 text-sm font-semibold text-zinc-950">{completedCount}</div>
              </div>
              <div className="text-center">
                <div className="text-[10px] font-medium text-zinc-400 uppercase tracking-wider flex items-center justify-center gap-0.5">
                  <Activity className="size-3 text-zinc-400" />
                  Active
                </div>
                <div className="mt-0.5 text-sm font-semibold text-zinc-950">{activeCount}</div>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
