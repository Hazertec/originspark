import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const npmRoot = path.resolve(__dirname, "..");

const sync = spawnSync(process.execPath, [path.join(__dirname, "sync-skills.mjs")], {
  cwd: npmRoot,
  stdio: "inherit"
});
if (sync.status !== 0) process.exit(sync.status || 1);

const check = spawnSync(process.execPath, ["--check", path.join(npmRoot, "src", "index.js")], {
  cwd: npmRoot,
  stdio: "inherit"
});
if (check.status !== 0) process.exit(check.status || 1);

console.log("Node.js package build verified.");
