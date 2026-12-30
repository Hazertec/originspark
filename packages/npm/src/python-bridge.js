import { spawn } from "node:child_process";
import { createInterface } from "node:readline";

const unavailable = "Python MCP worker unavailable. Install origin-spark-mcp in ORIGINSPARK_PYTHON and check stderr.";
const toolError = (text) => ({ isError: true, content: [{ type: "text", text }] });

// One MCP session per Node server. Jobs stay in the same Python JobManager.
// Never replay a failed write automatically: the original call may have committed.
export function createPythonBridge({ timeoutMs = 120000, launch = spawn } = {}) {
  let worker;
  let nextId = 1;
  const active = new Map();

  function connect() {
    const child = launch(process.env.ORIGINSPARK_PYTHON || "python", [
      "-P", "-u", "-c", "from originspark_mcp.server.app import run_server; run_server(transport='stdio')"
    ], { stdio: ["pipe", "pipe", "inherit"], windowsHide: true });
    const pending = new Map();
    const session = { child };
    worker = session;

    function stop(reason = unavailable) {
      if (worker !== session) return;
      worker = undefined;
      for (const entry of pending.values()) {
        clearTimeout(entry.timer);
        entry.reject(new Error(reason));
      }
      pending.clear();
      child.stdin.destroy();
      if (child.exitCode === null) child.kill();
    }
    session.stop = stop;
    child.on("error", () => stop());
    child.on("close", () => stop());
    child.stdin.on("error", () => stop());
    child.stdout.on("error", () => stop());

    function send(message) {
      child.stdin.write(JSON.stringify({ jsonrpc: "2.0", ...message }) + "\n");
    }

    function request(id, method, params) {
      return new Promise((resolve, reject) => {
        if (worker !== session) return reject(new Error(unavailable));
        const timer = setTimeout(() => stop("Python worker timed out. Check output before retrying."), timeoutMs);
        pending.set(id, { resolve, reject, timer });
        send({ id, method, params });
      });
    }
    session.request = request;
    session.cancel = (id) => {
      if (pending.has(id)) send({ method: "notifications/cancelled", params: { requestId: id } });
    };

    const lines = createInterface({ input: child.stdout, crlfDelay: Infinity });
    lines.on("line", (line) => {
      let msg;
      try { msg = JSON.parse(line); } catch { return stop("Malformed Python MCP response."); }
      if (msg?.jsonrpc !== "2.0") return stop("Invalid Python MCP message.");
      if (msg.method || !pending.has(msg.id)) return;
      const entry = pending.get(msg.id);
      clearTimeout(entry.timer);
      pending.delete(msg.id);
      if (msg.error) entry.reject(new Error(msg.error.message || "Python MCP call failed."));
      else entry.resolve(msg.result);
    });

    session.ready = request(nextId++, "initialize", {
      protocolVersion: "2025-11-25", capabilities: {},
      clientInfo: { name: "originspark-node", version: "1.0.0" }
    }).then((result) => {
      if (!result?.capabilities?.tools || worker !== session) throw new Error(unavailable);
      send({ method: "notifications/initialized" });
    }).catch((error) => { stop(); throw error; });
    return session;
  }

  return {
    async call(id, name, args) {
      if (active.has(id)) return toolError("Duplicate request ID.");
      if (active.size >= 16) return toolError("Python worker queue is full.");
      const task = { rpcId: nextId++ };
      active.set(id, task);
      try {
        const session = worker ?? connect();
        task.session = session;
        await session.ready;
        if (task.cancelled) return toolError("Cancelled before dispatch.");
        const result = await session.request(task.rpcId, "tools/call", { name, arguments: args });
        if (task.cancelled) return toolError("Cancellation requested. Check output before retrying.");
        if (!Array.isArray(result?.content) || (!result.content.length && !result.structuredContent)) return toolError("Invalid Python MCP tool response.");
        return result;
      } catch (error) {
        return toolError(error.message);
      } finally {
        active.delete(id);
      }
    },
    cancel(id) {
      const task = active.get(id);
      if (task) {
        task.cancelled = true;
        task.session?.cancel(task.rpcId);
      }
    },
    close() { worker?.stop(); }
  };
}
