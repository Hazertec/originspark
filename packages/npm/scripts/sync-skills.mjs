import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const npmRoot = path.resolve(__dirname, "..");
const repoRoot = path.resolve(npmRoot, "..", "..");

function copyDirClean(src, dest) {
  if (!fs.existsSync(src)) {
    throw new Error(`Missing canonical source directory: ${src}`);
  }
  fs.rmSync(dest, { recursive: true, force: true });
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    if (entry.name === "__pycache__" || entry.name === ".pytest_cache") continue;
    const s = path.join(src, entry.name);
    const d = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDirClean(s, d);
    } else if (entry.isFile()) {
      fs.copyFileSync(s, d);
    }
  }
}

copyDirClean(path.join(repoRoot, "skills"), path.join(npmRoot, "skills"));
copyDirClean(path.join(repoRoot, "config"), path.join(npmRoot, "config"));
if (fs.existsSync(path.join(repoRoot, "integrations"))) {
  copyDirClean(path.join(repoRoot, "integrations"), path.join(npmRoot, "integrations"));
}
fs.copyFileSync(path.join(repoRoot, "LICENSE"), path.join(npmRoot, "LICENSE"));
console.log("Synced canonical skills/, config/, and integrations/ into packages/npm/.");
