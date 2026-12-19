import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const npmRoot = path.resolve(__dirname, "..");
const cliPath = path.join(npmRoot, "bin", "cli.js");

test("CLI --version, list --json (267 skills), --category branding (150), and --category web (115)", () => {
  const ver = spawnSync(process.execPath, [cliPath, "--version"], { encoding: "utf8" });
  assert.equal(ver.status, 0);
  assert.match(ver.stdout, /1\.0\.0/);

  const listAll = spawnSync(process.execPath, [cliPath, "list", "--json"], { encoding: "utf8" });
  assert.equal(listAll.status, 0);
  assert.equal(JSON.parse(listAll.stdout).count, 267);

  const listBranding = spawnSync(process.execPath, [cliPath, "list", "--category", "branding", "--json"], { encoding: "utf8" });
  assert.equal(listBranding.status, 0);
  assert.equal(JSON.parse(listBranding.stdout).count, 150);

  const listWeb = spawnSync(process.execPath, [cliPath, "list", "--category", "web", "--json"], { encoding: "utf8" });
  assert.equal(listWeb.status, 0);
  assert.equal(JSON.parse(listWeb.stdout).count, 115);
});

test("CLI validate branding & web --json and doctor --json pass", () => {
  const valBrand = spawnSync(process.execPath, [cliPath, "validate", "branding", "--json"], { encoding: "utf8" });
  assert.equal(valBrand.status, 0);
  assert.equal(JSON.parse(valBrand.stdout).checked, 150);

  const valWeb = spawnSync(process.execPath, [cliPath, "validate", "web", "--json"], { encoding: "utf8" });
  assert.equal(valWeb.status, 0);
  const valWebJson = JSON.parse(valWeb.stdout);
  assert.equal(valWebJson.valid, true);
  assert.equal(valWebJson.checked, 115);

  const doc = spawnSync(process.execPath, [cliPath, "doctor", "--json"], { encoding: "utf8" });
  assert.equal(doc.status, 0);
  const docJson = JSON.parse(doc.stdout);
  assert.equal(docJson.healthy, true);
  assert.equal(docJson.totalSkills, 267);
});

test("Node CLI rejects unsupported --transport streamable-http with exit code 2", () => {
  const res = spawnSync(process.execPath, [cliPath, "serve", "--transport", "streamable-http"], {
    encoding: "utf8"
  });
  assert.equal(res.status, 2);
  assert.match(res.stderr, /Unsupported transport/i);
});

test("Node Stdio JSON-RPC 2.0 MCP handshake, 40 tools, alias resolution, and originspark_info", async () => {
  const child = spawn(process.execPath, [cliPath, "serve", "--transport", "stdio"], {
    stdio: ["pipe", "pipe", "pipe"]
  });

  const responses = [];
  let buffer = "";
  child.stdout.on("data", (chunk) => {
    buffer += chunk.toString("utf8");
    const lines = buffer.split(/\r?\n/);
    buffer = lines.pop() || "";
    for (const line of lines) {
      if (line.trim()) responses.push(JSON.parse(line));
    }
  });

  const reqs = [
    { jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2024-11-05" } },
    { jsonrpc: "2.0", method: "notifications/initialized" },
    { jsonrpc: "2.0", id: 2, method: "tools/list", params: {} },
    { jsonrpc: "2.0", id: 3, method: "resources/list", params: {} },
    { jsonrpc: "2.0", id: 4, method: "prompts/list", params: {} },
    { jsonrpc: "2.0", id: 5, method: "tools/call", params: { name: "list_brand_skills", arguments: { category: "strategy" } } },
    { jsonrpc: "2.0", id: 6, method: "tools/call", params: { name: "list_web_skills", arguments: { category: "web-architecture" } } },
    { jsonrpc: "2.0", id: 7, method: "tools/call", params: { name: "get_web_prompt", arguments: { skill_id: "web-architect" } } },
    { jsonrpc: "2.0", id: 8, method: "tools/call", params: { name: "originspark_get_skill", arguments: { skill_id: "logo-design" } } },
    { jsonrpc: "2.0", id: 9, method: "tools/call", params: { name: "originspark_info", arguments: {} } }
  ];

  for (const r of reqs) {
    child.stdin.write(`${JSON.stringify(r)}\n`);
  }
  child.stdin.end();

  await new Promise((resolve) => child.on("close", resolve));
  assert.equal(responses.length, 9);
  assert.equal(responses[0].result.serverInfo.name, "origin-spark-mcp");
  assert.match(responses[0].result.instructions, /Create using OriginSpark/);
  assert.equal(responses[1].result.tools.length, 40);
  assert.equal(responses[2].result.resources.length, 6);
  assert.equal(responses[3].result.prompts.length, 3);
  assert.equal(JSON.parse(responses[4].result.content[0].text).count, 15);
  assert.equal(JSON.parse(responses[5].result.content[0].text).count, 10);
  assert.match(JSON.parse(responses[6].result.content[0].text).instructions, /Web Architect/);
  assert.equal(JSON.parse(responses[7].result.content[0].text).canonical_id, "logo-studio");
  assert.equal(JSON.parse(responses[8].result.content[0].text).counts.canonical_skills, 267);
});
