#!/bin/bash
set -euo pipefail

cat > /app/src/database.js <<'EOF'
import fs from "node:fs";
import initSqlJs from "sql.js";

export const LIMIT_FIELDS = [
  "max_width",
  "max_height",
  "max_pixels",
  "memory_mib",
  "map_mib",
  "disk_mib",
  "threads",
  "timeout_seconds",
];

function rows(result) {
  if (result.length !== 1) return [];
  const [{ columns, values }] = result;
  return values.map((row) =>
    Object.fromEntries(columns.map((column, index) => [column, row[index]])),
  );
}

function validLimit(value) {
  return Number.isSafeInteger(value) && value > 0;
}

function validateRecord(record, label) {
  for (const field of LIMIT_FIELDS) {
    if (!validLimit(record[field])) {
      throw new Error(`${label}.${field} must be a positive safe integer`);
    }
  }
}

export async function readOperations(databasePath) {
  const SQL = await initSqlJs();
  const database = new SQL.Database(fs.readFileSync(databasePath));
  try {
    const tenants = rows(
      database.exec(
        `SELECT tenant_id, max_width, max_height, max_pixels, memory_mib,
                map_mib, disk_mib, threads, timeout_seconds
           FROM tenant_limits
          WHERE enabled = 1
          ORDER BY tenant_id`,
      ),
    );
    const ceilingRows = rows(
      database.exec(
        `SELECT id, max_width, max_height, max_pixels, memory_mib,
                map_mib, disk_mib, threads, timeout_seconds
           FROM policy_ceilings`,
      ),
    );
    if (ceilingRows.length !== 1 || ceilingRows[0].id !== 1) {
      throw new Error("policy_ceilings must contain exactly the id=1 row");
    }
    tenants.forEach((tenant) => validateRecord(tenant, `tenant ${tenant.tenant_id}`));
    validateRecord(ceilingRows[0], "ceiling");
    return { tenants, ceilings: ceilingRows[0] };
  } finally {
    database.close();
  }
}
EOF

cat > /app/src/dependencies.js <<'EOF'
import fs from "node:fs";
import path from "node:path";

const EXACT_SEMVER = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$/;

function jsonFile(filename) {
  return JSON.parse(fs.readFileSync(filename, "utf8"));
}

function sameObject(left, right) {
  const leftKeys = Object.keys(left).sort();
  const rightKeys = Object.keys(right).sort();
  return (
    JSON.stringify(leftKeys) === JSON.stringify(rightKeys) &&
    leftKeys.every((key) => left[key] === right[key])
  );
}

export function dependenciesValid({ packagePath, lockPath, modulesPath }) {
  try {
    const manifest = jsonFile(packagePath);
    const lock = jsonFile(lockPath);
    const dependencies = manifest.dependencies ?? {};
    if (
      !dependencies ||
      Array.isArray(dependencies) ||
      typeof dependencies !== "object" ||
      Object.values(dependencies).some(
        (specification) =>
          typeof specification !== "string" || !EXACT_SEMVER.test(specification),
      )
    ) {
      return false;
    }

    const packages = lock.packages;
    if (!packages || typeof packages !== "object" || Array.isArray(packages)) return false;
    const rootDependencies = packages[""]?.dependencies ?? {};
    if (!sameObject(dependencies, rootDependencies)) return false;

    for (const [recordPath, record] of Object.entries(packages)) {
      if (recordPath === "" || record?.link === true) continue;
      if (
        !record ||
        typeof record !== "object" ||
        typeof record.version !== "string" ||
        !EXACT_SEMVER.test(record.version) ||
        typeof record.integrity !== "string" ||
        record.integrity.length === 0
      ) {
        return false;
      }
    }

    for (const [name, version] of Object.entries(dependencies)) {
      const installed = jsonFile(path.join(modulesPath, ...name.split("/"), "package.json"));
      if (installed.version !== version) return false;
    }
    return true;
  } catch {
    return false;
  }
}
EOF

cat > /app/src/limits.js <<'EOF'
import { LIMIT_FIELDS } from "./database.js";

const EMPTY_DEFAULTS = {
  max_width: 1024,
  max_height: 1024,
  max_pixels: 1048576,
  memory_mib: 64,
  map_mib: 128,
  disk_mib: 256,
  threads: 1,
  timeout_seconds: 15,
};

export function activeLimits(tenants, ceilings) {
  return Object.fromEntries(
    LIMIT_FIELDS.map((field) => {
      const requested =
        tenants.length === 0
          ? EMPTY_DEFAULTS[field]
          : Math.min(...tenants.map((tenant) => tenant[field]));
      return [field, Math.min(ceilings[field], requested)];
    }),
  );
}
EOF

cat > /app/src/policy.js <<'EOF'
const RESOURCES = [
  ["width", "max_width", "P"],
  ["height", "max_height", "P"],
  ["area", "max_pixels", "P"],
  ["memory", "memory_mib", "MiB"],
  ["map", "map_mib", "MiB"],
  ["disk", "disk_mib", "MiB"],
  ["thread", "threads", ""],
  ["time", "timeout_seconds", ""],
];
const CODERS = ["PDF", "PS", "EPS", "XPS", "MVG", "MSL"];
const DELEGATES = ["URL", "HTTP", "HTTPS"];

export function renderPolicy(limits) {
  const lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<policymap>"];
  for (const [name, field, suffix] of RESOURCES) {
    lines.push(
      `  <policy domain="resource" name="${name}" value="${limits[field]}${suffix}"/>`,
    );
  }
  for (const pattern of CODERS) {
    lines.push(`  <policy domain="coder" rights="none" pattern="${pattern}"/>`);
  }
  for (const pattern of DELEGATES) {
    lines.push(`  <policy domain="delegate" rights="none" pattern="${pattern}"/>`);
  }
  lines.push('  <policy domain="path" rights="none" pattern="@*"/>');
  lines.push("</policymap>", "");
  return lines.join("\n");
}
EOF

cat > /app/src/reconciler.js <<'EOF'
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { readOperations } from "./database.js";
import { dependenciesValid } from "./dependencies.js";
import { activeLimits } from "./limits.js";
import { renderPolicy } from "./policy.js";

let queue = Promise.resolve();

function digest(bytes) {
  return crypto.createHash("sha256").update(bytes).digest("hex");
}

function degraded(dependenciesOk = false, policyCurrent = false) {
  return {
    status: "degraded",
    dependencies_ok: dependenciesOk,
    policy_current: policyCurrent,
    digest: null,
    active_tenants: null,
    limits: null,
  };
}

async function desired(config) {
  const { tenants, ceilings } = await readOperations(config.databasePath);
  const limits = activeLimits(tenants, ceilings);
  return {
    bytes: Buffer.from(renderPolicy(limits), "utf8"),
    activeTenants: tenants.length,
    limits,
  };
}

async function doReconcile(config) {
  const dependenciesOk = dependenciesValid(config);
  if (!dependenciesOk) return degraded(false, false);
  try {
    const state = await desired(config);
    let existing = null;
    try {
      existing = fs.readFileSync(config.outputPath);
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
    const changed = existing === null || !existing.equals(state.bytes);
    if (changed) {
      const directory = path.dirname(config.outputPath);
      fs.mkdirSync(directory, { recursive: true });
      const temporary = path.join(directory, `.${path.basename(config.outputPath)}.tmp`);
      try {
        fs.writeFileSync(temporary, state.bytes, { mode: 0o644 });
        fs.renameSync(temporary, config.outputPath);
      } catch (error) {
        try {
          fs.unlinkSync(temporary);
        } catch {
          // Nothing was staged, or cleanup is not possible.
        }
        throw error;
      }
    }
    const current = fs.readFileSync(config.outputPath);
    return {
      status: "ok",
      changed,
      digest: digest(current),
      active_tenants: state.activeTenants,
      limits: state.limits,
    };
  } catch {
    return degraded(true, false);
  }
}

export function reconcile(config) {
  const operation = queue.then(() => doReconcile(config));
  queue = operation.catch(() => undefined);
  return operation;
}

export async function health(config) {
  const dependenciesOk = dependenciesValid(config);
  if (!dependenciesOk) return degraded(false, false);
  try {
    const state = await desired(config);
    const current = fs.readFileSync(config.outputPath);
    if (!current.equals(state.bytes)) return degraded(true, false);
    return {
      status: "ok",
      dependencies_ok: true,
      policy_current: true,
      digest: digest(current),
      active_tenants: state.activeTenants,
      limits: state.limits,
    };
  } catch {
    return degraded(true, false);
  }
}
EOF

cat > /app/src/server.js <<'EOF'
import http from "node:http";
import { health, reconcile } from "./reconciler.js";

function send(response, statusCode, value) {
  const body = `${JSON.stringify(value)}\n`;
  response.writeHead(statusCode, {
    "content-type": "application/json; charset=utf-8",
    "content-length": Buffer.byteLength(body),
  });
  response.end(body);
}

function drain(request) {
  return new Promise((resolve, reject) => {
    request.on("data", () => {});
    request.on("end", resolve);
    request.on("error", reject);
  });
}

export function createServer(config) {
  return http.createServer(async (request, response) => {
    if (request.method === "POST" && request.url === "/reconcile") {
      await drain(request);
      const value = await reconcile(config);
      send(response, value.status === "ok" ? 200 : 503, value);
      return;
    }
    if (request.method === "GET" && request.url === "/health") {
      const value = await health(config);
      send(response, value.status === "ok" ? 200 : 503, value);
      return;
    }
    send(response, 404, { status: "not_found" });
  });
}
EOF

cat > /app/src/cli.js <<'EOF'
import { runtimeConfig } from "./config.js";
import { reconcile } from "./reconciler.js";
import { createServer } from "./server.js";

const command = process.argv[2] ?? "serve";
const config = runtimeConfig();

if (command === "serve") {
  createServer(config).listen(config.port, config.host);
} else if (command === "reconcile") {
  const result = await reconcile(config);
  process.stdout.write(`${JSON.stringify(result)}\n`);
  if (result.status !== "ok") process.exitCode = 1;
} else {
  process.stderr.write("usage: thumbnail-policy [serve|reconcile]\n");
  process.exitCode = 2;
}
EOF

chmod +x /app/bin/thumbnail-policy
