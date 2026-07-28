import fs from "node:fs";

export function dependenciesValid({ packagePath, lockPath }) {
  JSON.parse(fs.readFileSync(packagePath, "utf8"));
  JSON.parse(fs.readFileSync(lockPath, "utf8"));
  return true;
}
