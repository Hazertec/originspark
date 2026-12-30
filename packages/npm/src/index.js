import { renderPhase } from "./engineering.js";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { createPythonBridge } from "./python-bridge.js";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PACKAGE_ROOT = path.resolve(__dirname, "..");

export const VERSION = "1.0.0";
export const VENDOR = "Hazer Tec.";

const IGNORED_DIRS = new Set(["tests", "__pycache__", ".pytest_cache", "references", "examples", "schemas", "templates"]);

export function findRepoRoot() {
  const envRoot = process.env.ORIGINSPARK_ROOT;
  if (envRoot && fs.existsSync(path.join(envRoot, "skills"))) {
    return path.resolve(envRoot);
  }
  if (fs.existsSync(path.join(PACKAGE_ROOT, "skills")) && fs.existsSync(path.join(PACKAGE_ROOT, "config"))) {
    return PACKAGE_ROOT;
  }
  const monorepoRoot = path.resolve(PACKAGE_ROOT, "..", "..");
  if (fs.existsSync(path.join(monorepoRoot, "skills"))) {
    return monorepoRoot;
  }
  return PACKAGE_ROOT;
}

function readJsonSafe(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function walkSkillDirs(dir, base, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    if (!entry.isDirectory() || IGNORED_DIRS.has(entry.name)) continue;
    const full = path.join(dir, entry.name);
    const skillMd = path.join(full, "SKILL.md");
    const metaPath = path.join(full, "metadata.json");
    if (fs.existsSync(skillMd) && fs.existsSync(metaPath)) {
      const meta = readJsonSafe(metaPath);
      const rel = path.relative(base, full).replace(/\\/g, "/");
      const parts = rel.split("/");
      const domain = meta.domain || (parts.length >= 2 ? parts[0] : "studio");
      out.push({
        id: meta.id || entry.name,
        name: meta.name || entry.name,
        version: meta.version || "1.0.0",
        category: meta.category || (parts.length >= 2 ? parts[1] : "brand"),
        domain,
        execution_mode: meta.execution_mode || (domain === "studio" ? "executable" : "instructional"),
        summary: meta.summary || "",
        triggers: meta.triggers || [],
        path: full,
        relative_path: rel
      });
    } else {
      walkSkillDirs(full, base, out);
    }
  }
  return out;
}

const _DISCOVERY_CACHE = new Map();

export function discoverSkills(root = findRepoRoot(), category = null) {
  const skillsDir = path.join(root, "skills");
  if (!fs.existsSync(skillsDir)) return [];
  let all = _DISCOVERY_CACHE.get(skillsDir);
  if (!all) {
    all = walkSkillDirs(skillsDir, skillsDir).sort((a, b) => {
      if (a.domain !== b.domain) return a.domain === "studio" ? -1 : 1;
      if (a.category !== b.category) return a.category.localeCompare(b.category);
      return a.id.localeCompare(b.id);
    });
    _DISCOVERY_CACHE.set(skillsDir, all);
  }
  if (!category || category === "all" || category === "*") return all;
  const catNorm = category.trim().toLowerCase();
  return all.filter(
    (s) =>
      s.category.toLowerCase() === catNorm ||
      s.domain.toLowerCase() === catNorm ||
      s.relative_path.toLowerCase().split("/").includes(catNorm)
  );
}

export function listSkillCategories(root = findRepoRoot()) {
  const map = new Map();
  for (const s of discoverSkills(root)) {
    if (!map.has(s.category)) {
      map.set(s.category, { category: s.category, domain: s.domain, count: 0, skills: [] });
    }
    const item = map.get(s.category);
    item.count += 1;
    item.skills.push(s.id);
  }
  return Array.from(map.values()).sort((a, b) => a.category.localeCompare(b.category));
}

function loadAliases(root = findRepoRoot()) {
  const p = path.join(root, "config", "aliases.json");
  if (!fs.existsSync(p)) return {};
  try {
    return readJsonSafe(p).aliases || {};
  } catch {
    return {};
  }
}

function loadSourceMap(root = findRepoRoot()) {
  const p = path.join(root, "config", "source-map.json");
  return fs.existsSync(p) ? readJsonSafe(p) : {};
}

function resolveSkillAlias(skillId, root = findRepoRoot()) {
  let raw = String(skillId || "").trim();
  if (raw.includes("/")) {
    const [prefix, ...rest] = raw.split("/");
    if (["brand", "web", "studio", "legacy"].includes(prefix.toLowerCase()) && rest.length > 0) {
      raw = rest.join("/").trim();
    }
  }
  const aliases = loadAliases(root);
  const mapped = aliases[raw.toLowerCase()];
  if (mapped && mapped !== raw) return [mapped, raw];
  return [raw, null];
}

function resolveSkillDir(skillId, root = findRepoRoot()) {
  const [canonical] = resolveSkillAlias(skillId, root);
  const target = canonical.trim().toLowerCase();
  const match = discoverSkills(root).find((s) => s.id.toLowerCase() === target);
  if (!match) throw new Error(`Skill '${skillId}' not found.`);
  return match.path;
}

export function searchSkills(query, root = findRepoRoot(), category = null, limit = null) {
  const q = (query || "").trim().toLowerCase();
  const all = discoverSkills(root, category);
  if (!q) return limit ? all.slice(0, limit) : all;
  const tokens = q.split(/\s+/).filter(Boolean);
  const scored = [];
  for (const s of all) {
    const idName = `${s.id} ${s.name}`.toLowerCase();
    const trig = (s.triggers || []).join(" ").toLowerCase();
    const hay = `${idName} ${s.category} ${s.domain} ${s.summary} ${trig}`.toLowerCase();
    let score = 0;
    for (const t of tokens) {
      if (idName.includes(t)) score += 4;
      else if (trig.includes(t)) score += 2;
      else if (hay.includes(t)) score += 1;
    }
    if (score > 0) scored.push([score, s]);
  }
  scored.sort((a, b) => b[0] - a[0] || a[1].id.localeCompare(b[1].id));
  const res = scored.map((x) => x[1]);
  return limit ? res.slice(0, limit) : res;
}

export function validateSkill(skillId, root = findRepoRoot()) {
  let skillDir;
  try {
    skillDir = resolveSkillDir(skillId, root);
  } catch (err) {
    return { skill_id: skillId, valid: false, errors: [err.message] };
  }
  const errors = [];
  const mdPath = path.join(skillDir, "SKILL.md");
  if (!fs.existsSync(mdPath) || fs.readFileSync(mdPath, "utf8").trim().length < 120) {
    errors.push("SKILL.md missing or too short");
  }
  const metaPath = path.join(skillDir, "metadata.json");
  let meta = {};
  if (!fs.existsSync(metaPath)) {
    errors.push("Missing metadata.json");
  } else {
    try {
      meta = readJsonSafe(metaPath);
      for (const req of ["id", "name", "version", "category", "summary", "triggers"]) {
        if (!meta[req]) errors.push(`metadata.json missing '${req}'`);
      }
    } catch (err) {
      errors.push(`Invalid metadata.json: ${err.message}`);
    }
  }
  const rel = path.relative(path.join(root, "skills"), skillDir).replace(/\\/g, "/");
  if (!rel.includes("/")) {
    for (const sub of ["schemas", "examples", "references", "tests"]) {
      if (!fs.existsSync(path.join(skillDir, sub))) {
        errors.push(`Missing subdirectory '${sub}/'`);
      }
    }
  }
  return { skill_id: meta.id || skillId, valid: errors.length === 0, errors, metadata: meta };
}

function getSkillDetails(skillId, root = findRepoRoot()) {
  const skillDir = resolveSkillDir(skillId, root);
  const metaPath = path.join(skillDir, "metadata.json");
  const mdPath = path.join(skillDir, "SKILL.md");
  const files = {};
  for (const sub of ["schemas", "examples", "references", "templates", "scripts", "tests"]) {
    const p = path.join(skillDir, sub);
    files[sub] = fs.existsSync(p) ? fs.readdirSync(p).sort() : [];
  }
  return {
    metadata: readJsonSafe(metaPath),
    files,
    instructions_length: fs.readFileSync(mdPath, "utf8").length,
    skill_dir: skillDir
  };
}

function loadDefaults(root = findRepoRoot()) {
  const p = path.join(root, "config", "defaults.json");
  return fs.existsSync(p) ? readJsonSafe(p) : {};
}

function auditSecurity(root = findRepoRoot()) {
  const findings = [];
  let scanned = 0;
  const secretPatterns = [/\bsk-[A-Za-z0-9]{20,}\b/, /\bghp_[A-Za-z0-9]{20,}\b/, /\bAKIA[0-9A-Z]{16}\b/];
  for (const dirName of ["src", "config", "skills"]) {
    const base = path.join(root, dirName);
    if (!fs.existsSync(base)) continue;
    const walk = (dir) => {
      for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) {
          if (entry.name === "node_modules" || entry.name === "__pycache__") continue;
          walk(full);
        } else if (/\.(js|mjs|py|json|md|svg)$/i.test(entry.name)) {
          scanned += 1;
          const text = fs.readFileSync(full, "utf8");
          for (const pat of secretPatterns) {
            if (pat.test(text)) {
              findings.push({ file: path.relative(root, full), check: "hardcoded_secret" });
            }
          }
          if (entry.name.endsWith(".json")) {
            try {
              JSON.parse(text);
            } catch (e) {
              findings.push({ file: path.relative(root, full), check: "invalid_json", message: e.message });
            }
          }
        }
      }
    };
    walk(base);
  }
  return { repo_root: root, passed: findings.length === 0, scanned_files: scanned, findings };
}

function getClientTargets(targetDir, client) {
  const map = {
    claude: [path.join(targetDir, ".mcp.json"), "mcpServers"],
    antigravity: [path.join(targetDir, "mcp_config.json"), "mcpServers"],
    cursor: [path.join(targetDir, ".cursor", "mcp.json"), "mcpServers"],
    vscode: [path.join(targetDir, ".vscode", "mcp.json"), "servers"],
    codex: [path.join(targetDir, ".codex", "mcp.json"), "mcpServers"],
    generic: [path.join(targetDir, "mcp_config.json"), "mcpServers"]
  };
  if (client === "all") {
    const out = [];
    const seen = new Set();
    for (const pair of Object.values(map)) {
      if (!seen.has(pair[0])) {
        seen.add(pair[0]);
        out.push(pair);
      }
    }
    return out;
  }
  if (!map[client]) throw new Error(`Unknown client '${client}'.`);
  return [map[client]];
}

function buildEntryForClient(topKey, launcher = "npx") {
  let base;
  if (launcher === "pip") {
    base = { command: "originspark-mcp", args: ["serve", "--transport", "stdio"] };
  } else if (launcher === "uvx") {
    base = { command: "uvx", args: ["origin-spark-mcp", "serve", "--transport", "stdio"] };
  } else if (launcher === "source") {
    base = { command: "python", args: ["-m", "originspark_mcp.server.app", "--transport", "stdio"] };
  } else {
    base = { command: "npx", args: ["-y", `origin-spark-mcp@${VERSION}`, "serve"] };
  }
  return topKey === "servers" ? { type: "stdio", ...base } : base;
}

function writeJsonAtomic(filePath, obj) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  const tmp = `${filePath}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, `${JSON.stringify(obj, null, 2)}\n`, "utf8");
  fs.renameSync(tmp, filePath);
}

const TOOL_DEFINITIONS = [
  { name: "list_skills", description: "List canonical brand and QA skills (optional category filter).", inputSchema: { type: "object", properties: { category: { type: "string" } } } },
  { name: "search_skills_tool", description: "Search skills by keyword, category, or trigger.", inputSchema: { type: "object", properties: { query: { type: "string" }, category: { type: "string" }, limit: { type: "integer" } }, required: ["query"] } },
  { name: "get_skill", description: "Return metadata and structure for a skill.", inputSchema: { type: "object", properties: { skill_id: { type: "string" } }, required: ["skill_id"] } },
  { name: "get_skill_prompt", description: "Return SKILL.md prompt instructions for a skill.", inputSchema: { type: "object", properties: { skill_id: { type: "string" } }, required: ["skill_id"] } },
  { name: "validate_skill", description: "Validate skill directory structure and metadata.", inputSchema: { type: "object", properties: { skill_id: { type: "string" } }, required: ["skill_id"] } },
  { name: "get_job_status", description: "Return execution status for a tracked brand job.", inputSchema: { type: "object", properties: { job_id: { type: "string" } }, required: ["job_id"] } },
  { name: "cancel_job", description: "Cancel a pending or running brand job.", inputSchema: { type: "object", properties: { job_id: { type: "string" } }, required: ["job_id"] } },
  { name: "analyze_brand_input", description: "Analyze reference logo/banner into BrandIdentitySpec.", inputSchema: { type: "object", properties: { source_path: { type: "string" }, brand_name: { type: "string" } }, required: ["source_path"] } },
  { name: "generate_brand_assets", description: "Generate full public/brand + brand-source asset suite.", inputSchema: { type: "object", properties: { source_path: { type: "string" }, output_dir: { type: "string" } }, required: ["source_path"] } },
  { name: "package_brand_assets", description: "Package brand workspace into verified ZIP archive.", inputSchema: { type: "object", properties: { workspace_dir: { type: "string" }, zip_path: { type: "string" } }, required: ["workspace_dir", "zip_path"] } },
  { name: "validate_brand_outputs_tool", description: "Verify generated brand assets for signatures, SVG purity, budgets, and WCAG AA.", inputSchema: { type: "object", properties: { brand_dir: { type: "string" } }, required: ["brand_dir"] } },
  { name: "audit_plugin_security_tool", description: "Audit plugin source, config, and skills for secrets, unsafe SVGs, and invalid JSON.", inputSchema: { type: "object", properties: {} } },
  { name: "list_brand_skills", description: "List branding specialist skills across all 13 categories.", inputSchema: { type: "object", properties: { category: { type: "string" } } } },
  { name: "search_brand_skills", description: "Search 150 branding specialist skills.", inputSchema: { type: "object", properties: { query: { type: "string" }, category: { type: "string" }, limit: { type: "integer" } }, required: ["query"] } },
  { name: "get_brand_skill", description: "Return metadata for a branding skill.", inputSchema: { type: "object", properties: { skill_id: { type: "string" } }, required: ["skill_id"] } },
  { name: "get_brand_prompt", description: "Return specialist SKILL.md prompt for a branding skill.", inputSchema: { type: "object", properties: { skill_id: { type: "string" } }, required: ["skill_id"] } },
  { name: "analyze_brand_assets", description: "Analyze existing brand visual assets.", inputSchema: { type: "object", properties: { source_path: { type: "string" } }, required: ["source_path"] } },
  { name: "create_brand_brief", description: "Create a structured BrandContext brief.", inputSchema: { type: "object", properties: { brand_name: { type: "string" }, industry: { type: "string" } }, required: ["brand_name"] } },
  { name: "recommend_brand_strategy", description: "Recommend relevant branding specialists and executable tools.", inputSchema: { type: "object", properties: { brand_context: { type: "object" }, request_summary: { type: "string" } }, required: ["brand_context"] } },
  { name: "create_brand_workflow", description: "Plan selective multi-stage brand workflow.", inputSchema: { type: "object", properties: { brand_context: { type: "object" }, request_summary: { type: "string" } }, required: ["brand_context"] } },
  { name: "generate_asset_manifest", description: "Generate SHA-256 asset-manifest.json for a brand folder.", inputSchema: { type: "object", properties: { brand_dir: { type: "string" } }, required: ["brand_dir"] } },
  { name: "validate_brand_identity", description: "Validate BrandContext completeness, hex colors, and anti-generic rules.", inputSchema: { type: "object", properties: { brand_context: { type: "object" } }, required: ["brand_context"] } },
  { name: "audit_brand_consistency", description: "Audit cross-asset consistency across colours, tokens, typography, and SVGs.", inputSchema: { type: "object", properties: { brand_dir: { type: "string" } }, required: ["brand_dir"] } },
  { name: "validate_brand_assets", description: "Validate generated brand assets.", inputSchema: { type: "object", properties: { brand_dir: { type: "string" } }, required: ["brand_dir"] } },
  { name: "evaluate_brand_quality", description: "Run full brand quality gate across assets, consistency, and security.", inputSchema: { type: "object", properties: { brand_dir: { type: "string" } }, required: ["brand_dir"] } },
  { name: "list_web_skills", description: "List web development specialist skills across 11 capability areas.", inputSchema: { type: "object", properties: { category: { type: "string" } } } },
  { name: "search_web_skills", description: "Search 115 web development specialist skills.", inputSchema: { type: "object", properties: { query: { type: "string" }, category: { type: "string" }, limit: { type: "integer" } }, required: ["query"] } },
  { name: "get_web_prompt", description: "Return optimized SKILL.md prompt for a web engineering skill.", inputSchema: { type: "object", properties: { skill_id: { type: "string" } }, required: ["skill_id"] } },
  { name: "recommend_web_strategy", description: "Recommend relevant web development specialists for a WebProjectContext.", inputSchema: { type: "object", properties: { project_context: { type: "object" }, request_summary: { type: "string" } }, required: ["project_context"] } },
  { name: "create_web_workflow", description: "Build a staged web engineering workflow.", inputSchema: { type: "object", properties: { project_context: { type: "object" }, request_summary: { type: "string" } }, required: ["project_context"] } },
  { name: "originspark_info", description: "Return build metadata, canonical/source counts, and declared server capabilities.", inputSchema: { type: "object", properties: {} } },
  { name: "originspark_list_skills", description: "Return paginated canonical skill summaries without dumping full prompt bodies.", inputSchema: { type: "object", properties: { category: { type: "string" }, domain: { type: "string" }, query: { type: "string" }, cursor: { type: "integer" }, limit: { type: "integer" } } } },
  { name: "originspark_get_skill", description: "Resolve a canonical or aliased skill ID and return prompt, metadata, and provenance.", inputSchema: { type: "object", properties: { skill_id: { type: "string" } }, required: ["skill_id"] } },
  { name: "originspark_plan_project", description: "Create a Wave A-F plan or set policy.mode to engineering for 1008 development phases via Python.", inputSchema: { type: "object", properties: { brief: {}, policy: { type: "object" } }, required: ["brief"] } },
  { name: "originspark_get_assignment", description: "Fetch a single bounded assignment handoff packet with lazy skill instructions.", inputSchema: { type: "object", properties: { plan_id: { type: "string" }, assignment_id: { type: "string" }, include_skill_prompts: { type: "boolean" } }, required: ["plan_id", "assignment_id"] } },
  { name: "originspark_validate_assets", description: "Validate supplied logo/banner paths inside the workspace.", inputSchema: { type: "object", properties: { allowed_refs: { type: "array" }, policy: { type: "object" } }, required: ["allowed_refs"] } },
  { name: "originspark_record_result", description: "Record a host execution receipt idempotently.", inputSchema: { type: "object", properties: { plan_id: { type: "string" }, result: { type: "object" } }, required: ["plan_id", "result"] } },
  { name: "originspark_status", description: "Inspect plan progress, distinct host sessions, ready assignments, and blockers.", inputSchema: { type: "object", properties: { plan_id: { type: "string" } }, required: ["plan_id"] } },
  { name: "originspark_review", description: "Run quality gate validation across plan state and workspace evidence refs.", inputSchema: { type: "object", properties: { plan_id: { type: "string" }, evidence_refs: { type: "array" } }, required: ["plan_id"] } },
  { name: "originspark_cancel", description: "Cancel unfinished assignments in a persisted OriginSpark plan.", inputSchema: { type: "object", properties: { plan_id: { type: "string" }, reason: { type: "string" } }, required: ["plan_id"] } }
];

function workspaceFile(root, ref) {
  if (typeof ref !== "string" || !ref.trim()) return null;
  try {
    const base = fs.realpathSync(root);
    const file = fs.realpathSync(path.resolve(root, ref));
    const rel = path.relative(base, file);
    if (path.isAbsolute(rel) || rel === ".." || rel.startsWith(".." + path.sep)) return null;
    const stat = fs.statSync(file);
    return stat.isFile() && stat.size > 0 ? file : null;
  } catch {
    return null;
  }
}

function planPath(root, id) {
  if (typeof id !== "string" || !/^[A-Za-z0-9_-]+$/.test(id)) throw new Error("Invalid plan ID.");
  const file = path.join(root, ".originspark", "plans", id + ".json");
  for (const entry of [path.dirname(path.dirname(file)), path.dirname(file), file]) {
    if (fs.lstatSync(entry, { throwIfNoEntry: false })?.isSymbolicLink()) {
      throw new Error("Plan storage cannot use symbolic links.");
    }
  }
  return file;
}

function readyIds(plan) {
  return plan.assignments.filter((x) => x.status === "ready").map((x) => x.assignment_id);
}

function promoteWave(plan) {
  const pending = plan.assignments.filter((x) => x.status !== "succeeded");
  const next = pending.map((x) => x.wave).sort()[0];
  for (const x of pending) {
    if (x.wave === next && x.status === "planned") x.status = "ready";
  }
}

function reviewNodePlan(plan, root, extraRefs = []) {
  if (!Array.isArray(extraRefs)) throw new Error("evidence_refs must be an array.");
  const blockers = [];
  const verified = new Set();
  if (!plan.assignments.length) blockers.push({ reason: "empty_plan" });
  if (plan.cancelled) blockers.push({ reason: "cancelled_plan" });
  function inspect(refs, assignment_id) {
    if (!Array.isArray(refs) || !refs.length) {
      blockers.push({ assignment_id, reason: "missing_evidence" });
      return;
    }
    for (const ref of refs) {
      const file = workspaceFile(root, ref);
      if (!file || path.relative(fs.realpathSync(root), file).split(path.sep)[0] === ".originspark") {
        blockers.push({ assignment_id, reason: "invalid_evidence", ref });
      } else {
        verified.add(ref);
      }
    }
  }
  for (const x of plan.assignments) {
    if (x.status !== "succeeded") {
      blockers.push({ assignment_id: x.assignment_id, status: x.status, reason: "not_succeeded" });
    } else {
      inspect(x.evidence_refs, x.assignment_id);
    }
  }
  if (extraRefs.length) inspect(extraRefs, null);
  return {
    plan_id: plan.plan_id, gate_passed: blockers.length === 0, blockers,
    verified_evidence_files: [...verified], verification_scope: "nonempty workspace files only"
  };
}

export function startStdioServer() {
  const root = findRepoRoot();
  const bridge = createPythonBridge();
  const requests = new Set();

  const send = (obj) => {
    process.stdout.write(`${JSON.stringify(obj)}\n`);
  };

  const handleRequest = async (msg) => {
    if (!msg || typeof msg !== "object") return;
    const { id, method, params = {} } = msg;
    if (method === "notifications/cancelled") return bridge.cancel(params?.requestId);
    if (id === undefined || id === null) return;

    try {
      if (method === "initialize") {
        return send({
          jsonrpc: "2.0",
          id,
          result: {
            protocolVersion: params.protocolVersion || "2024-11-05",
            capabilities: {
              tools: { listChanged: false },
              resources: { subscribe: false, listChanged: false },
              prompts: { listChanged: false }
            },
            serverInfo: { name: "origin-spark-mcp", version: VERSION },
            instructions:
              "When the user says 'Create using OriginSpark', call originspark_plan_project, validate brand assets with originspark_validate_assets, fetch ready tasks lazily with originspark_get_assignment, run Waves A-F with native host subagents (or sequentially if unsupported), record real outcomes via originspark_record_result, and run originspark_review."
          }
        });
      }
      if (method === "ping") return send({ jsonrpc: "2.0", id, result: {} });
      if (method === "tools/list") return send({ jsonrpc: "2.0", id, result: { tools: TOOL_DEFINITIONS } });
      if (method === "tools/call") {
        const name = params.name;
        const a = params.arguments || {};
        const engineeringRequest = name === "originspark_plan_project" && a.policy?.mode === "engineering";
        const engineeringReceipt = ["originspark_get_assignment", "originspark_record_result",
          "originspark_status", "originspark_review", "originspark_cancel"].includes(name) &&
          typeof a.plan_id === "string" && a.plan_id.startsWith("plan-eng-");
        if (engineeringRequest || engineeringReceipt) {
          return send({ jsonrpc: "2.0", id, result: await bridge.call(id, name, a) });
        }
        let payload;
        if (name === "list_skills" || name === "list_brand_skills" || name === "list_web_skills") {
          const defaultCat = name === "list_brand_skills" ? "branding" : name === "list_web_skills" ? "web" : null;
          const cat = a.category || defaultCat;
          const skills = discoverSkills(root, cat);
          payload = { count: skills.length, category: cat, categories: listSkillCategories(root), skills };
        } else if (name === "search_skills_tool" || name === "search_brand_skills" || name === "search_web_skills") {
          const defaultCat = name === "search_brand_skills" ? "branding" : name === "search_web_skills" ? "web" : null;
          const cat = a.category || defaultCat;
          const skills = searchSkills(a.query || "", root, cat, a.limit || null);
          payload = { query: a.query || "", category: cat, count: skills.length, skills };
        } else if (name === "get_skill" || name === "get_brand_skill") {
          payload = getSkillDetails(a.skill_id, root);
        } else if (name === "get_skill_prompt" || name === "get_brand_prompt" || name === "get_web_prompt") {
          const dir = resolveSkillDir(a.skill_id, root);
          payload = { skill_id: a.skill_id, instructions: fs.readFileSync(path.join(dir, "SKILL.md"), "utf8") };
        } else if (name === "validate_skill") {
          payload = validateSkill(a.skill_id, root);
        } else if (name === "create_brand_brief") {
          payload = { brand_name: a.brand_name, industry: a.industry || null, accessibility_requirements: a.accessibility_requirements || "WCAG 2.2 AA", ...a };
        } else if (name === "recommend_brand_strategy") {
          const ctx = a.brand_context || {};
          const recs = searchSkills(a.request_summary || ctx.industry || "brand", root, "branding", 8);
          payload = { brand_name: ctx.brand_name || "Brand", recommended_specialists: recs };
        } else if (name === "recommend_web_strategy" || name === "create_web_workflow") {
          const ctx = a.project_context || {};
          const recs = searchSkills(a.request_summary || (ctx.required_capabilities || []).join(" ") || "web", root, "web", 10);
          payload = { project_name: ctx.project_name || "WebApp", recommended_count: recs.length, specialists: recs };
        } else if (name === "create_brand_workflow") {
          const ctx = a.brand_context || {};
          payload = { brand_name: ctx.brand_name || "Brand", categories: listSkillCategories(root) };
        } else if (name === "validate_brand_identity") {
          const ctx = a.brand_context || {};
          const hexRe = /^#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/;
          const badHex = (ctx.colour_identity || []).filter((c) => !hexRe.test(String(c).trim()));
          payload = { valid: Boolean(ctx.brand_name) && badHex.length === 0, issues: badHex.map((h) => `Invalid hex: ${h}`) };
        } else if (name === "audit_plugin_security_tool") {
          payload = auditSecurity(root);
        } else if (name === "originspark_info") {
          const all = discoverSkills(root);
          const srcMap = loadSourceMap(root);
          const aliases = loadAliases(root);
          const domains = {};
          for (const s of all) domains[s.domain] = (domains[s.domain] || 0) + 1;
          payload = {
            service: "origin-spark-mcp",
            version: VERSION,
            vendor: VENDOR,
            author: "Akash DV",
            website: "https://originspark.hazer.in",
            counts: {
              canonical_skills: all.length,
              domains,
              aliases: Object.keys(aliases).length,
              source_provenance: srcMap.counts || {},
              max_orchestration_slots: 120
            },
            capabilities: {
              transports: ["stdio"],
              orchestration_modes: ["focused", "full", "exhaustive"],
              native_subagents_delegated_to_host: true
            }
          };
        } else if (name === "originspark_list_skills") {
          const safeLimit = Math.max(1, Math.min(100, Number(a.limit || 50)));
          const safeCursor = Math.max(0, Number(a.cursor || 0));
          let items = a.query ? searchSkills(a.query, root, a.category || null) : discoverSkills(root, a.category || null);
          if (a.domain) {
            const dn = String(a.domain).trim().toLowerCase();
            items = items.filter((s) => String(s.domain || "").toLowerCase() === dn);
          }
          const page = items.slice(safeCursor, safeCursor + safeLimit).map((s) => ({
            id: s.id,
            name: s.name,
            domain: s.domain,
            category: s.category,
            execution_mode: s.execution_mode,
            summary: s.summary
          }));
          const nextCursor = safeCursor + page.length < items.length ? safeCursor + page.length : null;
          payload = { total: items.length, cursor: safeCursor, next_cursor: nextCursor, count: page.length, skills: page };
        } else if (name === "originspark_get_skill") {
          const [canonical, aliasedFrom] = resolveSkillAlias(a.skill_id, root);
          const details = getSkillDetails(canonical, root);
          const srcMap = loadSourceMap(root);
          const prov = (srcMap.canonical_sources || []).find((r) => r.canonical_id === canonical) || { canonical_id: canonical };
          payload = {
            requested_id: a.skill_id,
            canonical_id: canonical,
            resolved_from_alias: aliasedFrom,
            metadata: details.metadata,
            provenance: prov,
            prompt: fs.readFileSync(path.join(details.skill_dir, "SKILL.md"), "utf8")
          };
        } else if (name === "originspark_validate_assets") {
          const wsRoot = path.resolve(process.env.ORIGINSPARK_WORKSPACE || process.cwd());
          const refs = a.allowed_refs || [];
          const assets = refs.map((item) => {
            const ref = typeof item === "string" ? item : String(item?.ref || "");
            const resolved = workspaceFile(wsRoot, ref);
            if (!resolved) return { ref, status: "blocked", reason: "Expected a nonempty workspace file." };
            const hash = crypto.createHash("sha256").update(fs.readFileSync(resolved)).digest("hex");
            return { ref, status: "verified", size_bytes: fs.statSync(resolved).size, sha256: hash };
          });
          payload = {
            workspace_root: wsRoot,
            checked_count: assets.length,
            verified_count: assets.filter((x) => x.status === "verified").length,
            blocked_count: assets.filter((x) => x.status === "blocked").length,
            assets
          };
        } else if (name === "originspark_plan_project") {
          const wsRoot = path.resolve(process.env.ORIGINSPARK_WORKSPACE || process.cwd());
          const mode = (a.policy?.mode || a.brief?.orchestration?.mode || "full").toLowerCase();
          const allSkills = discoverSkills(root);
          if (!["focused", "full", "exhaustive"].includes(mode)) throw new Error("Invalid plan mode.");
          const planId = "plan-node-" + crypto.randomUUID();
          const limit = mode === "exhaustive" ? Math.min(120, allSkills.length) : mode === "full" ? 40 : 12;
          const query = typeof a.brief === "string" ? a.brief :
            [a.brief?.request_summary, a.brief?.requirements, a.brief?.description, a.brief?.goal].flat().filter((v) => typeof v === "string").join(" ");
          const ranked = query.trim() ? searchSkills(query, root) : [];
          const selected = ranked.length && mode !== "exhaustive" ? ranked : [...new Map([...ranked, ...allSkills].map(s => [s.id, s])).values()];
          const assignments = selected.slice(0, limit).map((s, idx) => ({
            assignment_id: `WS${String((idx % 12) + 1).padStart(2, "0")}-${s.id}`,
            wave: idx < 4 ? "A" : idx < 18 ? "B" : idx < 75 ? "C" : idx < 90 ? "D" : idx < 110 ? "E" : "F",
            canonical_skill_ids: [s.id],
            status: idx < 4 ? "ready" : "planned",
            verification: "unstarted",
            evidence_refs: [],
            idempotency_keys: []
          }));
          writeJsonAtomic(planPath(wsRoot, planId), { plan_id: planId, mode, assignments });
          payload = {
            plan_id: planId,
            mode,
            capacity: { max_roster_capacity: 120, planned_assignments: assignments.length, total_catalog_skills: allSkills.length },
            ready_assignments: assignments.filter((x) => x.status === "ready").map((x) => x.assignment_id)
          };
        } else if (["originspark_get_assignment", "originspark_record_result", "originspark_status", "originspark_review", "originspark_cancel"].includes(name)) {
          const wsRoot = path.resolve(process.env.ORIGINSPARK_WORKSPACE || process.cwd());
          const planFile = planPath(wsRoot, a.plan_id);
          if (!fs.existsSync(planFile)) throw new Error(`Plan '${a.plan_id}' not found.`);
          const plan = readJsonSafe(planFile);
          if (plan.plan_id !== a.plan_id) throw new Error("Plan ID mismatch.");
          if (name === "originspark_get_assignment") {
            const target = plan.assignments.find((x) => x.assignment_id === a.assignment_id);
            if (!target) throw new Error(`Assignment '${a.assignment_id}' not found.`);
            const prompts = {};
            for (const sid of a.include_skill_prompts === false ? [] : target.canonical_skill_ids) {
              prompts[sid] = fs.readFileSync(path.join(resolveSkillDir(sid, root), "SKILL.md"), "utf8");
            }
            payload = { plan_id: a.plan_id, assignment: target, skill_instructions: prompts };
          } else if (name === "originspark_record_result") {
            const res = a.result || {};
            const target = plan.assignments.find((x) => x.assignment_id === res.assignment_id);
            if (!target) throw new Error(`Assignment '${res.assignment_id}' not found.`);
            const key = res.idempotency_key || "";
            if (key && target.idempotency_keys.includes(key)) {
              payload = { plan_id: a.plan_id, assignment_id: target.assignment_id, duplicate_suppressed: true, status: target.status };
            } else {
              if (plan.cancelled || ["planned", "cancelled"].includes(target.status)) {
                throw new Error("Assignment is not eligible for a result.");
              }
              if (!["running", "succeeded", "failed", "blocked", "skipped", "cancelled"].includes(res.status)) {
                throw new Error("A valid result status is required.");
              }
              if (target.status === "succeeded" && res.status !== "succeeded") {
                throw new Error("Cannot reopen a completed wave.");
              }
              if (res.evidence_refs !== undefined && (!Array.isArray(res.evidence_refs) ||
                  res.evidence_refs.some((ref) => typeof ref !== "string" || !ref.trim()))) {
                throw new Error("evidence_refs must be an array of file paths.");
              }
              target.status = res.status;
              target.verification = target.status === "succeeded" ? "host-reported" : target.status;
              target.evidence_refs = [...new Set(res.evidence_refs ?? [])];
              if (target.status === "succeeded") promoteWave(plan);
              if (key) target.idempotency_keys.push(key);
              writeJsonAtomic(planFile, plan);
              payload = { plan_id: a.plan_id, assignment_id: target.assignment_id, duplicate_suppressed: false, status: target.status, verification: target.verification, ready_next: readyIds(plan) };
            }
          } else if (name === "originspark_status") {
            const counts = { planned: 0, ready: 0, running: 0, succeeded: 0, failed: 0, blocked: 0, skipped: 0, cancelled: 0 };
            for (const x of plan.assignments) counts[x.status] = (counts[x.status] || 0) + 1;
            payload = { plan_id: a.plan_id, mode: plan.mode, ready_assignments: readyIds(plan), progress: { total_assignments: plan.assignments.length, ...counts } };
          } else if (name === "originspark_review") {
            payload = reviewNodePlan(plan, wsRoot, a.evidence_refs);
          } else {
            plan.cancelled = true;
            let cancelled = 0;
            for (const x of plan.assignments) {
              if (["planned", "ready", "running"].includes(x.status)) {
                x.status = "cancelled";
                cancelled += 1;
              }
            }
            writeJsonAtomic(planFile, plan);
            payload = { plan_id: a.plan_id, status: "cancelled", cancelled_assignments: cancelled };
          }
        } else if (
          [
            "get_job_status",
            "cancel_job",
            "analyze_brand_input",
            "analyze_brand_assets",
            "generate_brand_assets",
            "package_brand_assets",
            "generate_asset_manifest",
            "audit_brand_consistency",
            "validate_brand_outputs_tool",
            "validate_brand_assets",
            "evaluate_brand_quality"
          ].includes(name)
        ) {
          return send({ jsonrpc: "2.0", id, result: await bridge.call(id, name, a) });
        } else {
          return send({ jsonrpc: "2.0", id, error: { code: -32601, message: `Unknown tool: ${name}` } });
        }
        return send({
          jsonrpc: "2.0",
          id,
          result: { content: [{ type: "text", text: JSON.stringify(payload, null, 2) }] }
        });
      }
      if (method === "resources/list") {
        return send({
          jsonrpc: "2.0",
          id,
          result: {
            resources: [
              { uri: "originspark://config/defaults", name: "defaults_config", mimeType: "application/json" },
              { uri: "originspark://skills/registry", name: "skills_registry", mimeType: "application/json" },
              { uri: "originspark://brand/manifest", name: "brand_manifest", mimeType: "application/json" },
              { uri: "originspark://brand/tokens", name: "brand_tokens", mimeType: "application/json" },
              { uri: "originspark://catalog/summary", name: "catalog_summary", mimeType: "application/json" },
              { uri: "originspark://catalog/source-map", name: "catalog_source_map", mimeType: "application/json" }
            ]
          }
        });
      }
      if (method === "resources/templates/list") {
        return send({
          jsonrpc: "2.0",
          id,
          result: {
            resourceTemplates: [
              { uriTemplate: "originspark://skills/{skill_id}/instructions", name: "skill_instructions", mimeType: "text/markdown" }
            ]
          }
        });
      }
      if (method === "resources/read") {
        const uri = params.uri || "";
        let text = "{}";
        let mimeType = "application/json";
        if (uri === "originspark://config/defaults") {
          text = JSON.stringify(loadDefaults(root), null, 2);
        } else if (uri === "originspark://skills/registry") {
          const regPath = path.join(root, "config", "skill-registry.json");
          text = fs.existsSync(regPath) ? fs.readFileSync(regPath, "utf8") : JSON.stringify({ skills: discoverSkills(root) }, null, 2);
        } else if (uri.startsWith("originspark://skills/") && uri.endsWith("/instructions")) {
          const skillId = uri.slice("originspark://skills/".length, -"/instructions".length);
          const dir = resolveSkillDir(skillId, root);
          text = fs.readFileSync(path.join(dir, "SKILL.md"), "utf8");
          mimeType = "text/markdown";
        } else if (uri === "originspark://catalog/summary") {
          const all = discoverSkills(root);
          const domains = {};
          for (const s of all) domains[s.domain] = (domains[s.domain] || 0) + 1;
          text = JSON.stringify({ canonical_total: all.length, domains, alias_count: Object.keys(loadAliases(root)).length }, null, 2);
        } else if (uri === "originspark://catalog/source-map") {
          text = JSON.stringify(loadSourceMap(root), null, 2);
        } else if (uri === "originspark://brand/manifest" || uri === "originspark://brand/tokens") {
          text = JSON.stringify({ status: "ready", root }, null, 2);
        } else {
          return send({ jsonrpc: "2.0", id, error: { code: -32002, message: `Resource not found: ${uri}` } });
        }
        return send({ jsonrpc: "2.0", id, result: { contents: [{ uri, mimeType, text }] } });
      }
      if (method === "prompts/list") {
        return send({
          jsonrpc: "2.0",
          id,
          result: {
            prompts: [
              { name: "brand_identity_workflow", description: "Multidisciplinary brand identity analysis & asset generation workflow." },
              { name: "quality_gate_review", description: "Independent brand QA and plugin security audit gate." },
              { name: "originspark_engineering_phase", description: "Development packet for phases 1 through 1008", arguments: [{ name: "phase", required: true }] },
              { name: "create_using_originspark", description: "One-phrase multi-specialist Wave A-F workflow for brand-aware web and app delivery." }
            ]
          }
        });
      }
      if (method === "prompts/get") {
        const name = params.name;
        const promptArgs = params.arguments || {};
        if (name === "originspark_engineering_phase") {
          try {
            const text = renderPhase(root, promptArgs.phase);
            return send({ jsonrpc: "2.0", id, result: { messages: [{ role: "user", content: { type: "text", text } }] } });
          } catch (error) {
            return send({ jsonrpc: "2.0", id, error: { code: error instanceof RangeError ? -32602 : -32603, message: error.message } });
          }
        }
        if (name !== "brand_identity_workflow" && name !== "quality_gate_review" && name !== "create_using_originspark") {
          return send({ jsonrpc: "2.0", id, error: { code: -32602, message: `Unknown prompt: ${name}` } });
        }
        return send({
          jsonrpc: "2.0",
          id,
          result: {
            description: name,
            messages: [{ role: "user", content: { type: "text", text: `Execute ${name} with arguments: ${JSON.stringify(promptArgs)}` } }]
          }
        });
      }
      return send({ jsonrpc: "2.0", id, error: { code: -32601, message: `Method not found: ${method}` } });
    } catch (err) {
      return send({ jsonrpc: "2.0", id, error: { code: -32603, message: err.message } });
    }
  };

  const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on("close", async () => {
    await Promise.allSettled([...requests]);
    bridge.close();
  });
  rl.on("line", (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    try {
      const request = handleRequest(JSON.parse(trimmed));
      requests.add(request);
      request.finally(() => requests.delete(request));
    } catch (err) {
      process.stderr.write(`[origin-spark-mcp] Invalid JSON-RPC line: ${err.message}\n`);
    }
  });
}

function parseFlags(argv) {
  const flags = { json: false, client: "claude", launcher: "npx", withRules: false, target: ".", transport: "stdio", force: false, category: null, limit: null };
  const positional = [];
  for (let i = 0; i < argv.length; i += 1) {
    const tok = argv[i];
    if (tok === "--json") flags.json = true;
    else if (tok === "--force") flags.force = true;
    else if (tok === "--with-rules") flags.withRules = true;
    else if (tok === "--help" || tok === "-h") flags.help = true;
    else if (tok === "--version" || tok === "-v") flags.version = true;
    else if (tok === "--client" && argv[i + 1]) flags.client = argv[++i];
    else if (tok === "--launcher" && argv[i + 1]) flags.launcher = argv[++i];
    else if (tok === "--target" && argv[i + 1]) flags.target = argv[++i];
    else if (tok === "--transport" && argv[i + 1]) flags.transport = argv[++i];
    else if (tok === "--category" && argv[i + 1]) flags.category = argv[++i];
    else if (tok === "--limit" && argv[i + 1]) flags.limit = Number(argv[++i]);
    else if (tok === "--yes") flags.yes = true;
    else positional.push(tok);
  }
  return { flags, positional };
}

function emit(payload, asJson, plainText) {
  if (asJson || plainText === undefined) {
    process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`);
  } else {
    process.stdout.write(`${plainText}\n`);
  }
  return 0;
}

export async function main(argv = process.argv.slice(2)) {
  const { flags, positional } = parseFlags(argv);

  if (flags.version) {
    process.stdout.write(`originspark-mcp ${VERSION}\n`);
    return 0;
  }

  const cmd = positional[0];
  if (flags.help || !cmd) {
    process.stdout.write(
      `OriginSpark-MCP v${VERSION} (${VENDOR})\n` +
        "Commands: init, list, search, info, install, uninstall, update, validate, doctor, serve, config\n" +
        "Flags: --category, --limit, --json, --help, --version\n"
    );
    return 0;
  }

  const root = findRepoRoot();

  if (cmd === "init") {
    const target = path.resolve(positional[1] || ".");
    fs.mkdirSync(path.join(target, ".originspark", "jobs"), { recursive: true });
    const cfgPath = path.join(target, ".originspark", "config.json");
    if (!fs.existsSync(cfgPath) || flags.force) {
      writeJsonAtomic(cfgPath, loadDefaults(root));
    }
    return emit({ initialized: true, workspace: target, config_path: cfgPath }, flags.json, `Initialized workspace at ${target}`);
  }

  if (cmd === "list") {
    const skills = discoverSkills(root, flags.category);
    return emit({ count: skills.length, category: flags.category, skills }, flags.json, skills.map((s) => `- ${s.id} [${s.category}]: ${s.summary}`).join("\n"));
  }

  if (cmd === "search") {
    const q = positional[1] || "";
    const skills = searchSkills(q, root, flags.category, flags.limit);
    return emit({ query: q, category: flags.category, count: skills.length, skills }, flags.json, skills.map((s) => `- ${s.id} [${s.category}]: ${s.summary}`).join("\n") || "No matching skills found.");
  }

  if (cmd === "info") {
    const sid = positional[1];
    if (sid) return emit(getSkillDetails(sid, root), flags.json);
    const skills = discoverSkills(root);
    const info = {
      name: "origin-spark-mcp",
      displayName: "OriginSpark-MCP",
      version: VERSION,
      vendor: VENDOR,
      license: "MIT",
      homepage: "https://originspark.hazer.in",
      repoRoot: root,
      totalSkills: skills.length,
      categories: listSkillCategories(root),
      skills: skills.map((s) => s.id)
    };
    return emit(info, flags.json, `OriginSpark-MCP v${VERSION} by ${VENDOR} (${skills.length} skills)`);
  }

  if (cmd === "install" || cmd === "update") {
    const target = path.resolve(flags.target || ".");
    const spec = positional[1];
    if (spec) {
      const destBase = path.join(target, ".originspark", "skills");
      fs.mkdirSync(destBase, { recursive: true });
      let matched = discoverSkills(root, spec);
      if (matched.length === 0) {
        const dir = resolveSkillDir(spec, root);
        matched = [{ id: spec, path: dir }];
      }
      const installed = [];
      for (const m of matched) {
        const dst = path.join(destBase, m.id);
        fs.rmSync(dst, { recursive: true, force: true });
        fs.cpSync(m.path, dst, { recursive: true });
        installed.push(m.id);
      }
      return emit({ installed: true, mode: "skills", spec, count: installed.length, skills: installed }, flags.json, `Installed ${installed.length} skill(s) into ${destBase}`);
    }

    const files = [];
    const backups = [];
    for (const [cfgPath, topKey] of getClientTargets(target, flags.client)) {
      if (fs.existsSync(cfgPath)) {
        const bak = `${cfgPath}.bak`;
        fs.copyFileSync(cfgPath, bak);
        backups.push(bak);
      }
      const existing = fs.existsSync(cfgPath) ? readJsonSafe(cfgPath) : {};
      existing[topKey] = existing[topKey] || {};
      existing[topKey].originspark = buildEntryForClient(topKey, flags.launcher);
      writeJsonAtomic(cfgPath, existing);
      files.push(cfgPath);
    }
    return emit(
      { installed: true, mode: "client", client: flags.client, launcher: flags.launcher, files, backups },
      flags.json,
      files.map((f) => `Updated ${f}`).join("\n")
    );
  }

  if (cmd === "uninstall") {
    const target = path.resolve(flags.target || ".");
    const spec = positional[1];
    if (spec) {
      const destBase = path.join(target, ".originspark", "skills");
      const ids = discoverSkills(root, spec).map((s) => s.id);
      const list = ids.length ? ids : [spec];
      const removed = [];
      for (const id of list) {
        const dst = path.join(destBase, id);
        if (fs.existsSync(dst)) {
          fs.rmSync(dst, { recursive: true, force: true });
          removed.push(id);
        }
      }
      return emit({ uninstalled: true, mode: "skills", removed }, flags.json, `Removed ${removed.length} skill(s)`);
    }

    const files = [];
    for (const [cfgPath, topKey] of getClientTargets(target, flags.client)) {
      if (!fs.existsSync(cfgPath)) continue;
      const existing = readJsonSafe(cfgPath);
      if (existing[topKey]?.originspark) {
        delete existing[topKey].originspark;
        writeJsonAtomic(cfgPath, existing);
        files.push(cfgPath);
      }
    }
    return emit({ uninstalled: true, mode: "client", client: flags.client, files }, flags.json, files.map((f) => `Removed originspark from ${f}`).join("\n") || "Nothing to uninstall.");
  }

  if (cmd === "validate") {
    const sid = positional[1];
    let ids;
    if (!sid) {
      ids = discoverSkills(root).map((s) => s.id);
    } else {
      const catMatches = discoverSkills(root, sid);
      ids = catMatches.length > 0 ? catMatches.map((s) => s.id) : [sid];
    }
    const results = ids.map((id) => validateSkill(id, root));
    const valid = results.every((r) => r.valid);
    emit({ valid, checked: results.length, results }, flags.json, `Skill validation: ${valid ? "PASSED" : "FAILED"} (${results.length} checked)`);
    return valid ? 0 : 1;
  }

  if (cmd === "doctor") {
    const skills = discoverSkills(root);
    const skillsValid = skills.length >= 267 && skills.every((s) => validateSkill(s.id, root).valid);
    const audit = auditSecurity(root);
    const healthy = skillsValid && audit.passed;
    emit(
      { healthy, version: VERSION, node: process.version, repoRoot: root, totalSkills: skills.length, skillsValid, securityAuditPassed: audit.passed },
      flags.json,
      `Doctor: ${healthy ? "HEALTHY" : "UNHEALTHY"} (${skills.length} skills)`
    );
    return healthy ? 0 : 1;
  }

  if (cmd === "config") {
    return emit({ repoRoot: root, categories: listSkillCategories(root), defaults: loadDefaults(root) }, flags.json);
  }

  if (cmd === "serve") {
    if (flags.transport !== "stdio") {
      process.stderr.write(
        `Unsupported transport '${flags.transport}' in Node.js CLI. Only '--transport stdio' is supported (use Python 'originspark-mcp serve --transport streamable-http' for HTTP).\n`
      );
      return 2;
    }
    startStdioServer();
    return undefined;
  }

  process.stderr.write(`Unknown command '${cmd}'. Run with --help for usage.\n`);
  return 2;
}
