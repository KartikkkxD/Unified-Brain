import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { spawn } from "node:child_process";
import type { IncomingMessage, ServerResponse } from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, type Plugin } from "vite";

const workspaceRoot = fileURLToPath(new URL(".", import.meta.url));

type ApiPayload = {
  action: string;
  params?: Record<string, unknown>;
};

type ApiEnvelope =
  | { ok: true; data: unknown }
  | { ok: false; error: string };

function readRequestBody(req: IncomingMessage): Promise<Record<string, unknown>> {
  return new Promise((resolve, reject) => {
    let body = "";

    req.on("data", (chunk) => {
      body += chunk;
    });

    req.on("end", () => {
      if (!body.trim()) {
        resolve({});
        return;
      }

      try {
        resolve(JSON.parse(body) as Record<string, unknown>);
      } catch (error) {
        reject(error);
      }
    });

    req.on("error", reject);
  });
}

function sendJson(res: ServerResponse, statusCode: number, payload: unknown) {
  res.statusCode = statusCode;
  res.setHeader("Content-Type", "application/json");
  res.end(JSON.stringify(payload));
}

function runBrainAdapter(payload: ApiPayload): Promise<ApiEnvelope> {
  return new Promise((resolve) => {
    const adapterPath = path.join(workspaceRoot, "ui", "brain_adapter.py");
    const child = spawn("python3", [adapterPath], {
      cwd: workspaceRoot,
      stdio: ["pipe", "pipe", "pipe"]
    });

    let stdout = "";
    let stderr = "";

    child.stdout.on("data", (chunk) => {
      stdout += chunk;
    });

    child.stderr.on("data", (chunk) => {
      stderr += chunk;
    });

    child.on("close", () => {
      try {
        const parsed = JSON.parse(stdout) as ApiEnvelope;
        resolve(parsed);
      } catch {
        resolve({
          ok: false,
          error: stderr.trim() || stdout.trim() || "Brain adapter returned an unreadable response."
        });
      }
    });

    child.stdin.end(JSON.stringify(payload));
  });
}

function taskIdFromPath(pathname: string): string | null {
  const match = pathname.match(/^\/api\/tasks\/([^/]+)$/);
  return match ? decodeURIComponent(match[1]) : null;
}

function localBrainApiPlugin(): Plugin {
  const middleware = async (
    req: IncomingMessage,
    res: ServerResponse,
    next: () => void
  ) => {
    const requestUrl = new URL(req.url ?? "/", "http://unified-brain.local");
    const { pathname } = requestUrl;

    if (!pathname.startsWith("/api/")) {
      next();
      return;
    }

    if (req.method === "OPTIONS") {
      sendJson(res, 204, {});
      return;
    }

    try {
      let payload: ApiPayload | null = null;

      if (req.method === "GET" && pathname === "/api/snapshot") {
        payload = { action: "snapshot" };
      } else if (req.method === "POST" && pathname === "/api/projects/active") {
        const body = await readRequestBody(req);
        payload = { action: "set_active_project", params: body };
      } else if (req.method === "POST" && pathname === "/api/projects") {
        const body = await readRequestBody(req);
        payload = { action: "create_project", params: body };
      } else if (req.method === "POST" && pathname === "/api/sessions/start") {
        const body = await readRequestBody(req);
        payload = { action: "start_session", params: body };
      } else if (req.method === "POST" && pathname === "/api/sessions/end") {
        const body = await readRequestBody(req);
        payload = { action: "end_session", params: body };
      } else if (req.method === "POST" && pathname === "/api/decisions") {
        const body = await readRequestBody(req);
        payload = { action: "create_decision", params: body };
      } else if (req.method === "POST" && pathname === "/api/agents") {
        const body = await readRequestBody(req);
        payload = { action: "create_agent", params: body };
      } else if (req.method === "POST" && pathname === "/api/handoffs") {
        const body = await readRequestBody(req);
        payload = { action: "create_handoff", params: body };
      } else if (req.method === "POST" && pathname === "/api/tasks") {
        const body = await readRequestBody(req);
        payload = { action: "create_task", params: body };
      } else if (req.method === "PATCH" && taskIdFromPath(pathname)) {
        const body = await readRequestBody(req);
        payload = {
          action: "update_task",
          params: { ...body, id: taskIdFromPath(pathname) }
        };
      } else if (req.method === "POST" && pathname === "/api/boot") {
        payload = { action: "boot_context" };
      } else if (req.method === "POST" && pathname === "/api/task-context") {
        const body = await readRequestBody(req);
        payload = { action: "task_context", params: body };
      }

      if (!payload) {
        sendJson(res, 404, { ok: false, error: "Unknown API route." });
        return;
      }

      const result = await runBrainAdapter(payload);
      sendJson(res, result.ok ? 200 : 400, result);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unexpected API error.";
      sendJson(res, 500, { ok: false, error: message });
    }
  };

  return {
    name: "local-brain-api",
    configureServer(server) {
      server.middlewares.use(middleware);
    },
    configurePreviewServer(server) {
      server.middlewares.use(middleware);
    }
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss(), localBrainApiPlugin()]
});
