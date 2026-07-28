# Thumbnail operations contract

The thumbnail daemon owns the ImageMagick policy used by the shared worker. Its operations database and npm installation are authoritative inputs; the generated XML is disposable state.

## Runtime paths

The executable is `/app/bin/thumbnail-policy`. `thumbnail-policy serve` listens on `THUMB_POLICY_HOST` (default `127.0.0.1`) and integer `THUMB_POLICY_PORT` (default `8080`). All responses use UTF-8 JSON. The service reads these paths on every request:

| Variable | Default |
| --- | --- |
| `THUMB_POLICY_DB` | `/app/data/operations.db` |
| `THUMB_POLICY_OUTPUT` | `/app/runtime/policy.xml` |
| `THUMB_POLICY_PACKAGE_JSON` | `/app/package.json` |
| `THUMB_POLICY_LOCKFILE` | `/app/package-lock.json` |
| `THUMB_POLICY_NODE_MODULES` | `/app/node_modules` |

`thumbnail-policy reconcile` performs the same operation as `POST /reconcile`, prints its JSON result followed by a newline, and exits zero only for an `ok` result.

## Operations database

`tenant_limits` contains `tenant_id TEXT PRIMARY KEY`, `enabled INTEGER`, and the positive-integer columns `max_width`, `max_height`, `max_pixels`, `memory_mib`, `map_mib`, `disk_mib`, `threads`, and `timeout_seconds`. Only rows with `enabled = 1` participate.

`policy_ceilings` contains exactly one row with `id = 1` and the same eight limit columns. For each field, the active limit is the smaller of the ceiling and the smallest enabled-tenant request. If no tenant is enabled, use these fail-closed values, each still bounded by its ceiling:

| Field | Default |
| --- | ---: |
| `max_width` | 1024 |
| `max_height` | 1024 |
| `max_pixels` | 1048576 |
| `memory_mib` | 64 |
| `map_mib` | 128 |
| `disk_mib` | 256 |
| `threads` | 1 |
| `timeout_seconds` | 15 |

All values are decimal integers and may exceed signed 32-bit range. Missing tables/rows, duplicate ceiling rows, non-integers, unsafe JavaScript integers, zero, and negative values are input errors.

## Dependency integrity

Every direct dependency specification in `package.json` must be an exact semantic version (`MAJOR.MINOR.PATCH`, with an optional prerelease/build suffix and no range/operator/protocol). The root `packages[""].dependencies` object in the lockfile must exactly equal the manifest dependencies.

Every non-root, non-link record in `lockfile.packages` must have an exact semantic `version` and non-empty `integrity` string. For each direct dependency, the corresponding `node_modules/<dependency>/package.json` version must equal the exact manifest version. Scoped names map to their ordinary nested path. Extra transitive lock records are allowed.

## Generated policy

The output must be well-formed XML with a `policymap` root. It contains exactly one `resource` policy for each mapping below, using the active decimal integer and suffix shown.

| Name | Source | Suffix |
| --- | --- | --- |
| `width` | `max_width` | `P` |
| `height` | `max_height` | `P` |
| `area` | `max_pixels` | `P` |
| `memory` | `memory_mib` | `MiB` |
| `map` | `map_mib` | `MiB` |
| `disk` | `disk_mib` | `MiB` |
| `thread` | `threads` | none |
| `time` | `timeout_seconds` | none |

Each risky coder `PDF`, `PS`, `EPS`, `XPS`, `MVG`, and `MSL` has a separate `coder` policy with `rights="none"`. Each delegate `URL`, `HTTP`, and `HTTPS` has a separate `delegate` policy with `rights="none"`. A `path` policy with `pattern="@*"` and `rights="none"` disables indirect reads. No policy may grant rights to one of those patterns. XML formatting and policy order are not contractual, but the bytes must be deterministic for the same effective inputs.

The policy is replaced atomically with a temporary file in its destination directory and rename. A request whose desired bytes already match the destination does not rewrite it.

## HTTP API

`POST /reconcile` accepts an empty body. Reconciliation operations are serialized within the process. Success is HTTP 200:

```json
{"status":"ok","changed":true,"digest":"<lowercase sha256>","active_tenants":2,"limits":{"max_width":1600,"max_height":1200,"max_pixels":1920000,"memory_mib":128,"map_mib":256,"disk_mib":512,"threads":2,"timeout_seconds":20}}
```

The keys and integer values are required; `changed` reflects this request. The digest is SHA-256 of the bytes currently at the output path.

`GET /health` independently re-reads every input and recomputes the desired policy. It returns HTTP 200 with `status="ok"`, `dependencies_ok=true`, `policy_current=true`, and the same digest, count, and limits fields when dependencies are valid and the destination bytes equal the desired bytes. Otherwise it returns HTTP 503 with `status="degraded"`, truthful booleans, and `digest`, `active_tenants`, and `limits` set to `null`.

An invalid dependency tree or any input/reconciliation error returns HTTP 503 and the degraded shape. A failed reconcile must leave an existing policy untouched. All other routes return HTTP 404 with `{"status":"not_found"}`. Responses must not contain timestamps, process-specific paths, stack traces, or random values.
