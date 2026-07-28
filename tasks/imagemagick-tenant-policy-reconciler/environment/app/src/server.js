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

export function createServer(config) {
  return http.createServer(async (request, response) => {
    try {
      if (request.method === "POST" && request.url === "/reconcile") {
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
    } catch {
      send(response, 503, {
        status: "degraded",
        dependencies_ok: false,
        policy_current: false,
        digest: null,
        active_tenants: null,
        limits: null,
      });
    }
  });
}
