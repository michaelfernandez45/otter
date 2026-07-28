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

function objects(result) {
  if (result.length === 0) return [];
  return result[0].values.map((values) =>
    Object.fromEntries(result[0].columns.map((column, index) => [column, values[index]])),
  );
}

export async function readOperations(databasePath) {
  const SQL = await initSqlJs();
  const database = new SQL.Database(fs.readFileSync(databasePath));
  try {
    const tenants = objects(database.exec("SELECT * FROM tenant_limits WHERE enabled = 1"));
    const ceilings = objects(database.exec("SELECT * FROM policy_ceilings"))[0];
    return { tenants, ceilings };
  } finally {
    database.close();
  }
}
