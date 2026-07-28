import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { readOperations } from "./database.js";
import { dependenciesValid } from "./dependencies.js";
import { activeLimits } from "./limits.js";
import { renderPolicy } from "./policy.js";

let lastResult = null;

function degraded() {
  return {
    status: "degraded",
    dependencies_ok: false,
    policy_current: false,
    digest: null,
    active_tenants: null,
    limits: null,
  };
}

export async function reconcile(config) {
  if (!dependenciesValid(config)) return degraded();
  const { tenants, ceilings } = await readOperations(config.databasePath);
  const limits = activeLimits(tenants, ceilings);
  const policy = renderPolicy(limits);
  fs.mkdirSync(path.dirname(config.outputPath), { recursive: true });
  fs.writeFileSync(config.outputPath, policy);
  const digest = crypto.createHash("sha256").update(policy).digest("hex");
  lastResult = {
    status: "ok",
    changed: true,
    digest,
    active_tenants: tenants.length,
    limits,
  };
  return lastResult;
}

export async function health() {
  if (!lastResult) return degraded();
  return {
    status: "ok",
    dependencies_ok: true,
    policy_current: true,
    digest: lastResult.digest,
    active_tenants: lastResult.active_tenants,
    limits: lastResult.limits,
  };
}
