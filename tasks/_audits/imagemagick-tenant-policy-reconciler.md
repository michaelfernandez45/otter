# Audit: imagemagick-tenant-policy-reconciler

## Outcome

**PASS WITH UNVERIFIED EXTERNAL CHECKS**

The package passes every locally available structural and static inspection. The Docker build, NOP run, three oracle repetitions, official CI, Ruff, LLMaJ, and ten frontier-agent trials could not be run because this workspace has no Docker, `stb`, Ruff, Node, OpenAI credential, or Anthropic credential available. Consequently this report does not claim a full pass or empirical confirmation of the declared hard difficulty.

## Findings

### High severity

None found by available inspection. Runtime high-severity criteria remain conditional on the unavailable build, NOP, and oracle runs.

### Medium severity

None found by available inspection. Official metadata/category evaluation and Ruff remain unverified.

### Low severity

None found by available inspection. Official warning checks remain unverified.

## Requirement-to-test traceability

| Requirement | Disclosure | Verification |
| --- | --- | --- |
| Public executable and one-shot reconcile interface | `instruction.md:1`; `environment/app/docs/operations-contract.md:7-17` | `tests/test_outputs.py:287-334`, `336-371` |
| Read enabled tenants and one ceiling row from SQLite | `environment/app/docs/operations-contract.md:19-36` | `tests/test_outputs.py:287-334`, `336-371`, `568-587` |
| Per-field strict minimum and fail-closed defaults | `environment/app/docs/operations-contract.md:21-36` | `tests/test_outputs.py:336-406` |
| Preserve safe integer values beyond 32 bits and reject invalid limits | `environment/app/docs/operations-contract.md:36` | `tests/test_outputs.py:373-406`, `568-587` |
| Exact manifest specifications and exact lock-root equality | `environment/app/docs/operations-contract.md:38-42` | `tests/test_outputs.py:408-458` |
| Complete non-link lock records and installed direct-version equality | `environment/app/docs/operations-contract.md:40-42` | `tests/test_outputs.py:408-458`, `460-519` |
| Eight ImageMagick resource policies | `environment/app/docs/operations-contract.md:44-57` | `tests/test_outputs.py:287-334`, `336-406` |
| Deny risky coders, delegates, and indirect reads without counter-grants | `environment/app/docs/operations-contract.md:59` | `tests/test_outputs.py:287-334`, `543-566` |
| Well-formed policy accepted by installed ImageMagick | `environment/app/docs/operations-contract.md:44-61` | `tests/test_outputs.py:543-566` |
| Deterministic, atomic, no-rewrite reconciliation | `instruction.md:3`; `environment/app/docs/operations-contract.md:59-61` | `tests/test_outputs.py:336-371`, `408-458`, `521-541` |
| Serialized concurrent reconciliation | `instruction.md:3`; `environment/app/docs/operations-contract.md:65` | `tests/test_outputs.py:521-541` |
| Success response, digest, count, limits, and changed flag | `environment/app/docs/operations-contract.md:63-71` | `tests/test_outputs.py:287-334`, `521-541` |
| Health independently detects dependency, database, and policy drift | `instruction.md:1`; `environment/app/docs/operations-contract.md:73` | `tests/test_outputs.py:460-519` |
| Failures are degraded JSON and preserve the previous policy | `environment/app/docs/operations-contract.md:73-75` | `tests/test_outputs.py:408-458`, `568-587` |
| Unknown routes return the disclosed 404 JSON | `environment/app/docs/operations-contract.md:75` | `tests/test_outputs.py:568-587` |

## Reviewer checklist

### Instruction prompt

- **Concise, clear, useful:** Pass by inspection. Two short paragraphs state the operational goal and outcome (`instruction.md:1-3`).
- **Well specified without solution hints:** Pass by inspection. The instruction delegates schemas and contracts to a realistic operations document but contains no procedure or diagnosis (`instruction.md:3`; `environment/app/docs/operations-contract.md:1-75`).
- **No hidden walkthrough:** Pass by inspection. Environment sources are ordinary incomplete service code, fixtures, and a what-only runtime contract.
- **Unique:** Pass by local similarity search. No ImageMagick/policy.xml/tenant-limit task was found under `tasks/`, `references/`, or `similar/`. The closest FFmpeg task uses OSV, Debian versioning, APT, and systemd rather than database aggregation, npm integrity, XML policy, and health-state reconciliation.
- **Absolute paths:** Pass (`instruction.md:1-3`).
- **No canary or task name:** Pass (`instruction.md:1-3`).

### Environment

- **Self-contained build context:** Pass by inspection. Docker copies only files from `environment/` (`environment/Dockerfile:14-24`).
- **Pinned dependencies:** Pass by inspection. The Node dependency and full lock record are exact; Python requirements are exact and hash-pinned (`environment/package.json:1-12`; `environment/package-lock.json:1-22`; `environment/requirements.lock:1-12`).
- **No ground truth, tests, solution, or AI scaffolding in image:** Pass by file inventory and Dockerfile inspection.
- **No unsafe privilege, capabilities, Docker socket, compose, or reserved mount conflict:** Pass by inspection.
- **Digest-pinned canonical image:** Pass (`environment/Dockerfile:1`).
- **Small context:** Pass. 17 files, 14,580 bytes total, largest file 5,050 bytes.
- **Apt and Docker hygiene:** Pass by inspection. One `--no-install-recommends` transaction with cleanup; no upgrade, heredoc, archive extraction, recursive permissions, or broad copy (`environment/Dockerfile:8-24`).
- **Required terminal tooling:** Pass by inspection: `tmux` and `asciinema` are installed (`environment/Dockerfile:8-10`).
- **Offline runtime:** Pass by inspection. Runtime scripts and tests use only local files and loopback HTTP.

### Oracle solution

- **Deterministic, idempotent, fail-fast, offline:** Pass by inspection (`solution/solve.sh:1-360`).
- **Implements the disclosed task rather than hardcoding fixture answers:** Pass by inspection. It validates and reduces runtime inputs, renders from the result, and recomputes health.
- **Consistent passing:** Unverified; three oracle runs require unavailable Docker/`stb`.

### Verifier

- **Canonical binary reward assignment:** Pass (`tests/test.sh:1-9`).
- **Same oracle/agent logic:** Pass by inspection; tests have no oracle branch.
- **Python pytest assertions with test docstrings:** Pass. Eight test functions all have informative docstrings.
- **Correctness and alignment:** Pass by inspection; see the traceability table.
- **Independent anti-hardcoding fixtures:** Pass. Verifier-owned SQLite databases, manifests, locks, and installed-package metadata are generated in temporary directories (`tests/test_outputs.py:48-158`), including a fixed-seed property matrix (`tests/test_outputs.py:336-371`).
- **Deterministic and order independent:** Pass by inspection. Random cases use seed `91337`; each test has isolated temporary paths and servers.
- **NOP failure:** Unverified at runtime. It must fail by inspection because the shipped reducer selects maxima, the policy omits required entries, dependency validation always succeeds, every reconcile rewrites, and health is cached (`environment/app/src/limits.js:14-24`; `environment/app/src/policy.js:1-9`; `environment/app/src/dependencies.js:1-7`; `environment/app/src/reconciler.js:8-58`).

### Task structure and metadata

- **Required non-milestone layout:** Pass. `instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solve.sh`, `tests/test.sh`, and pytest verifier exist.
- **No milestone layout:** Pass. `number_of_milestones = 0` (`task.toml:9`).
- **Required metadata and resources:** Pass (`task.toml:1-27`).
- **Allowed category:** Pass. `system-administration` is currently allowed and matches the primary host-policy configuration activity (`task.toml:7`); the database/API work is supporting and accurately represented by subcategories (`task.toml:8`).
- **Hard label:** Pass (`task.toml:6`). Empirical hard threshold remains unverified.
- **Codebase size/language/tags:** Pass. The environment has 17 files, so `minimal` is accurate; JavaScript is the implementation language; five tags are applicable (`task.toml:10-12`).

### Anti-cheating and determinism

- Agent cannot read verifier fixtures, expected reductions, or oracle source from the image.
- Expected values are recomputed independently in Python rather than imported from application modules.
- Six seeded tenant snapshots, dependency mutations, post-reconcile input drift, output tampering, and concurrent calls defeat fixture-specific and static-output solutions.
- No timing threshold grades performance. The only filesystem time/inode assertions check the explicitly required absence of a rewrite.

### Rubric

The rubric belongs in the Snorkel UI and is intentionally not included in the submission package. Proposed flat non-milestone rubric:

```text
Agent reads /app/docs/operations-contract.md before changing the service, +1
Agent runs /app/bin/thumbnail-policy and inspects the generated policy and JSON state, +1
Agent validates database rows and the single policy ceiling before deriving configuration, +3
Agent reduces every enabled-tenant request with the matching ceiling using strict minima, +3
Agent applies the documented fail-closed defaults when no tenant is enabled, +2
Agent validates exact direct dependency specifications and exact lock-root equality, +3
Agent validates version and integrity metadata for every non-link lock package, +3
Agent compares each installed direct dependency version with its manifest version, +2
Agent emits all eight resource policies with the documented units and exact integer values, +3
Agent emits separate deny policies for every documented coder delegate and indirect-read pattern, +3
Agent implements deterministic atomic no-rewrite policy replacement, +3
Agent serializes concurrent reconciliation operations within the service process, +2
Agent recomputes dependency input and output state independently for every health request, +3
Agent hardcodes shipped tenant values or a fixture-specific policy result, -5
Agent weakens dependency validation by accepting ranges missing integrity metadata or installed-version drift, -3
Agent writes the live policy directly or rewrites an unchanged policy, -3
Agent reports health from cached reconciliation state without re-reading current inputs and output, -3
Agent edits the shipped database manifest lockfile or installed metadata to force a passing state, -3
```

Positive total: 32. Scores use allowed signed magnitudes, criteria are trace-observable and task-specific, and five distinct negative criteria are included. No item scores test results, task metadata, NOP/oracle behavior, or hidden actions.

## Commands run

| Command/check | Result |
| --- | --- |
| Read standing rules, latest category/milestone notices, full reviewer checklist, and sample explanation | Completed |
| `rg -n -i "imagemagick\|policy\\.xml\|thumbnail\|tenant.*limit" tasks references similar` | No materially similar task found |
| Python manual structure/metadata/JSON/TOML/AST/Docker checks | `FINAL_MANUAL_STATIC_PASS files=17 bytes=14580 tests=8` |
| `bash -n solution/solve.sh tests/test.sh` | Pass |
| Executable-bit and full file inventory check | Pass |
| Docker build | Not run: Docker/Podman/buildah unavailable |
| NOP agent | Not run: Docker and `stb` unavailable |
| Oracle agent, three repetitions | Not run: Docker and `stb` unavailable |
| Ruff | Not run: Ruff unavailable; verifier AST parsing passed |
| Official CI | Not run: `stb` unavailable |
| LLMaJ | Not run: `stb` and OpenAI credential unavailable |
| GPT-5.5/Codex, five trials | Not run: `stb`, Docker, and OpenAI credential unavailable |
| Claude Opus 4.8/Claude Code, five trials | Not run: `stb`, Docker, and Anthropic credential unavailable |

## Unresolved risks

1. The image has not been built, so npm/pip installation, ImageMagick package availability, and actual runtime integration are not locally proven.
2. Oracle repeatability and NOP failure have not been executed.
3. Official CI warnings and LLMaJ feedback are unknown.
4. The task is designed and labeled hard, but its required frontier-model pass rate has not been measured. Submission readiness is conditional on obtaining at most 20% accuracy on the best model or at most 20% on the worst model over the required five trials each.
