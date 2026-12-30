import fs from "node:fs";
import path from "node:path";

export function renderPhase(root, phase) {
  if (typeof phase !== "string" || !/^[1-9][0-9]{0,3}$/.test(phase)) {
    throw new RangeError("Use a phase ID from 1 to 1008");
  }
  const plan = JSON.parse(fs.readFileSync(path.join(root, "config", "engineering-plan.json"), "utf8"));
  const n = Number(phase);
  const item = plan.items[Math.floor((n - 1) / plan.steps.length)];
  if (!item) throw new RangeError("Phase outside engineering plan");
  const index = (n - 1) % plan.steps.length;
  const [owner, action] = plan.steps[index];
  return [
    plan.instructions,
    `Phase ${n} | slot OS-${phase.padStart(4, "0")} | release ${item.release}`,
    `${item.id} ${item.title} | ${owner}`,
    `Action: ${action}`,
    `Acceptance: ${item.accept}`,
    `Prerequisite: ${index ? n - 1 : "entry review for " + item.release + " and applicable upstream contracts"}`
  ].join("\n");
}
