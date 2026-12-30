import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import test from "node:test";
import { createPythonBridge } from "../src/python-bridge.js";

test("bridge negotiates a single session and preserves each tool result", async (t) => {
  let starts = 0;
  const bridge = createPythonBridge({
    launch: () => {
      starts++;
      return spawn(process.execPath, ["-e", `
        let initialized = false;
        require("node:readline").createInterface({ input: process.stdin }).on("line", line => {
          const { id, method, params } = JSON.parse(line);
          if (method === "notifications/initialized") { initialized = true; return; }
          const result = method === "initialize" ? { capabilities: {tools:{}} } : {
            content: [{ type: "text", text: params.name + ":" + params.arguments.brand_dir }],
            isError: !initialized || params.arguments.brand_dir === "missing"
          };
          console.log(JSON.stringify({ jsonrpc: "2.0", id, result }));
        });
      `]);
    }
  });
  t.after(() => bridge.close());
  const [a, b] = await Promise.all([
    bridge.call(1, "generate_asset_manifest", { brand_dir: "assets" }),
    bridge.call(2, "validate_brand_assets", { brand_dir: "missing" })
  ]);
  assert.equal(starts, 1);
  assert.equal(a.content[0].text, "generate_asset_manifest:assets");
  assert.equal(a.isError, false);
  assert.equal(b.isError, true);
});

test("missing Python runtime fails closed", async (t) => {
  const bridge = createPythonBridge({ launch: () => spawn("originspark-missing-interpreter-test") });
  t.after(() => bridge.close());
  const result = await bridge.call(1, "generate_brand_assets", { source_path: "sample.png" });
  assert.equal(result.isError, true);
  assert.match(result.content[0].text, /Python MCP worker unavailable/);
});

test("timeout tears down a stalled worker", async (t) => {
  const bridge = createPythonBridge({
    timeoutMs: 100,
    launch: () => spawn(process.execPath, ["-e", "process.stdin.resume()"])
  });
  t.after(() => bridge.close());
  const result = await bridge.call(1, "analyze_brand_input", {source_path:"sample.png"});
  assert.equal(result.isError, true);
  assert.match(result.content[0].text, /timed out/);
});

// The repository CI installs the Python package before running npm test.
// Standalone npm users can opt in with ORIGINSPARK_TEST_PYTHON=1.
test("Python MCP creates a real manifest through stdio", {
  skip: !process.env.GITHUB_ACTIONS && process.env.ORIGINSPARK_TEST_PYTHON !== "1"
}, async (t) => {
  const folder = mkdtempSync(path.join(tmpdir(), "os-bridge-"));
  const bridge = createPythonBridge({
    launch: (command, args, opts) => spawn(command, args, {
      ...opts, env: { ...process.env, ORIGINSPARK_WORKSPACE: folder }
    })
  });
  t.after(() => {
    bridge.close();
    rmSync(folder, { recursive: true, force: true });
  });
  const brand = mkdtempSync(path.join(folder, "brand-"));
  writeFileSync(path.join(brand, "test.svg"), '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><circle cx="5" cy="5" r="4"/></svg>');
  const result = await bridge.call(1, "generate_asset_manifest", { brand_dir: brand });
  assert.ok(!result.isError, JSON.stringify(result.content));
  const saved = JSON.parse(readFileSync(path.join(brand, "asset-manifest.json"), "utf8"));
  assert.ok(saved.files.some((f) => f.path === "test.svg" && /^[a-f0-9]{64}$/.test(f.sha256)));
});
