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
