export function runtimeConfig(environment = process.env) {
  return {
    host: environment.THUMB_POLICY_HOST ?? "127.0.0.1",
    port: Number(environment.THUMB_POLICY_PORT ?? "8080"),
    databasePath: environment.THUMB_POLICY_DB ?? "/app/data/operations.db",
    outputPath: environment.THUMB_POLICY_OUTPUT ?? "/app/runtime/policy.xml",
    packagePath: environment.THUMB_POLICY_PACKAGE_JSON ?? "/app/package.json",
    lockPath: environment.THUMB_POLICY_LOCKFILE ?? "/app/package-lock.json",
    modulesPath: environment.THUMB_POLICY_NODE_MODULES ?? "/app/node_modules",
  };
}
