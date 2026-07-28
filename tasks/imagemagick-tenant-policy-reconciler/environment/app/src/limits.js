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
  if (tenants.length === 0) return { ...EMPTY_DEFAULTS };
  return Object.fromEntries(
    LIMIT_FIELDS.map((field) => [
      field,
      Math.max(Number(ceilings[field]), ...tenants.map((tenant) => Number(tenant[field]))),
    ]),
  );
}
