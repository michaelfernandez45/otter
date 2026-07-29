# Terminus Edition 2 Task-Creation Rules

This file is the persistent working specification for every task created in this
workspace. It summarizes the local `docs/` corpus as reviewed on 2026-07-28.
When documents conflict, the newest dated changelog or more specific rule wins.
User-supplied additions must be appended to this file and applied from then on.

## Current submission constraints

- Create net-new tasks only under `tasks/<kebab-case-task-name>/`.
- Store audit reports outside submission packages at
  `tasks/_audits/<kebab-case-task-name>.md`.
- Before starting each new task, re-read the current blocked-category notices
  in `docs/getting-started/welcome.md`,
  `docs/understanding-tasks/task-taxonomy.md`,
  `docs/understanding-tasks/diversity-requirements.md`, and
  `docs/understanding-tasks/milestones.md`. The list below is a snapshot, not a
  substitute for that pre-creation check.
- New milestone tasks are blocked. Use `number_of_milestones = 0` and the
  regular non-milestone layout.
- Currently usable categories are `system-administration`, `games`, and
  `machine-learning`. The docs currently block
  `build-and-dependency-management`, `data-processing`,
  `software-engineering`, `debugging`, `security`, and
  `scientific-computing`.
- New tasks must test at medium or hard model difficulty; easy tasks are
  blocked. Python tasks must be hard.
- Prefer one container. Avoid FastAPI and Python overrepresentation.

## Required package layout

```text
<task>/
├── instruction.md
├── task.toml
├── environment/
│   ├── Dockerfile
│   ├── .dockerignore
│   └── <agent-visible files>
├── solution/
│   └── solve.sh
└── tests/
    ├── test.sh
    └── test_outputs.py
```

- Do not leave contributor notes, logs, generated artifacts, AI scaffolding
  (`AGENTS.md`, `CLAUDE.md`, `skills.md`, `.cursor/`), or unrelated files in
  the task package.
- The Docker build context is exactly `environment/`; everything referenced by
  the Dockerfile must live there.
- Never place the solution, tests, expected answers, or hidden verifier assets
  in the image or agent-visible environment.

## Task design and instruction

- Design a genuine, useful engineering challenge requiring multi-step terminal
  work and reasoning, not trivia, a tutorial, a one-liner, or instruction-load
  difficulty.
- The task must be novel in initial state or expected output relative to
  Terminal-Bench and prior Terminus tasks. Check `references/`, `similar/`, and
  existing `tasks/` before committing to an idea.
- `instruction.md` must sound human-written, normally one sentence to three
  short paragraphs, with limited Markdown and no emojis.
- State the goal, observable requirements, exact absolute paths, required
  output files, and complete schemas/contracts. Give the what, not a procedure,
  algorithm, diagnosis, solution values, hints, or rubric.
- Do not put the task name or a canary string in `instruction.md`.
- Environment documentation may contain realistic contracts/specifications,
  but must not act as a second prompt, evade instruction length limits, or
  reveal a step-by-step solution.
- Avoid excessive edge-case lists. Difficulty must come from engineering
  reasoning, not merely following many requirements.
- The task must be standalone, deterministic, offline at agent/verifier
  runtime, and solvable without human input or unsafe privileges.

## `task.toml`

- Use `version = "2.0"`.
- Include all required metadata:
  `author_name`, `author_email`, `difficulty`, `category`, `subcategories`,
  `number_of_milestones`, `codebase_size`, `languages`, `tags`,
  `expert_time_estimate_min`, and `junior_time_estimate_min`.
- Use 3–6 relevant tags. List only primary implementation/oracle languages;
  do not list Python merely because pytest is the verifier.
- Subcategories are limited to `long_context`, `tool_specific`,
  `api_integration`, `db_interaction`, and `ui_building`; leave the list empty
  when none applies.
- Codebase-size bands describe agent-visible environment files:
  `minimal` about 0–20, `small` 20+, `large` 200+.
- Include `[verifier].timeout_sec`, `[agent].timeout_sec`, and
  `[environment]` with realistic `build_timeout_sec`, `cpus`, `memory_mb`,
  `storage_mb`, and `allow_internet = false`.
- `gpus`, `gpu_types`, and `docker_flags` are optional.
- If compose is used, set `custom_docker_compose = true`; if it is actually
  multi-container, also set `is_multi_container = true`.

## Environment and Docker

- Every `FROM` and pulled compose `image:` must include an immutable
  `@sha256:<digest>`.
- Use the exact canonical runtime image from
  `docs/creating-tasks/dockerfile-best-practices.md` when applicable.
  A non-canonical final image requires a brief, credible Dockerfile or README
  justification.
- Install `tmux` and `asciinema`.
- Pin application dependencies exactly or use complete lockfiles. Preinstall
  all agent, oracle, and verifier dependencies during the image build.
- Runtime agent, oracle, and verifier work must not fetch from the network.
- Keep `environment/` at most 100 MiB total and each file at most 50 MiB.
- Use a strict `.dockerignore` and narrow `COPY` statements.
- Use clean apt transactions with `--no-install-recommends` and same-layer
  cleanup; do not run `apt-get upgrade`.
- Order stable dependency layers before volatile source layers. Prefer
  multi-stage builds when compilers are not part of the task.
- Keep source as normal files, not Dockerfile heredocs or opaque archives.
  Avoid broad recursive `chmod`/`chown`.
- Never require privileged mode, dangerous capabilities, the Docker socket, or
  modifications to Harbor-reserved `/tests`, `/oracle`, `/solution`, or
  `/logs` mounts.

## Oracle solution

- `solution/solve.sh` must be human-authored, deterministic, idempotent,
  self-contained, offline, and fail fast (`set -euo pipefail`).
- It must implement every instruction requirement through a credible expert
  process, not hardcode final outputs merely to satisfy tests.
- It must pass repeatedly under the declared resource limits.

## Verifier

- All verifier assertions must be Python pytest tests, even for non-Python
  tasks. Every test function needs an informative docstring.
- Maintain exact bidirectional alignment:
  every explicit/implicit instruction behavior has meaningful test coverage,
  and every tested behavior is disclosed by the instruction or its legitimate
  contract.
- Test observable behavior and correctness, not source text, implementation
  details, formatting accidents, timing/latency, or near-oracle performance.
- Tests must be deterministic, order-independent, robust to alternate correct
  implementations, and cover critical edge cases.
- Use verifier-only fixtures and independently compute expected properties so
  that editable agent files, hardcoded answers, deleted tests, or copied output
  cannot bypass the task.
- Oracle and agents must be tested by identical logic.
- `tests/test.sh` must run pytest using preinstalled dependencies, capture its
  status immediately, and always write binary `1` or `0` to
  `/logs/verifier/reward.txt`. The reward `if/else` is the canonical end; do
  not append a trailing `exit`.
- A NOP run must fail.

## Difficulty and validation

- Run the oracle at least three times; every run must pass.
- Run GPT-5.5/Codex and Claude Opus 4.8/Claude Code five times each when
  credentials are available. Failures must arise from legitimate reasoning
  difficulty, not ambiguity, verifier brittleness, missing dependencies, or
  infrastructure.
- Hard: accuracy at most 20% on the best model, or at most 20% on the worst.
  Medium: worst-model accuracy above 20% and at most 60%.
- Run local structural checks, Ruff, CI checks, LLMaJ checks, and inspect
  warnings. Fix warnings unless a documented exception applies.

## Rubric

- Create a reviewer-facing `rubric.md` for each task using
  `references/sample_rubric.md` as the structural model. Keep it at the task
  root and never copy it into the agent-visible environment. The Snorkel UI
  remains the submission system of record, so keep the local rubric synchronized
  with the UI version.
- For a non-milestone task, use a flat list of trace-observable,
  task-specific, binary criteria. Each line starts with `Agent` and ends with
  `, +N` or `, -N`.
- A single `# Rubric 1` heading, as shown in the sample, is allowed for these
  non-milestone tasks.
- Allowed magnitudes are 1, 2, 3, and 5 only; positive values require `+`.
- Positive criteria total 10–40 points. Include at least three distinct
  negative criteria.
- Do not score final pytest results, instruction/task metadata reading,
  oracle/NOP behavior, vague qualities, or actions unavailable in the trace.

## Required post-creation audit

After implementation, create `tasks/_audits/<task>.md` with:

1. an outcome of `PASS`, `PASS WITH UNVERIFIED EXTERNAL CHECKS`, or `FAIL`;
2. findings ordered by high, medium, then low severity, with exact file/line
   references and actionable fixes;
3. a requirement-to-test traceability table;
4. structure, metadata, instruction, environment, oracle, verifier,
   anti-cheating, determinism, and rubric checks;
5. commands run and their results (build, NOP, oracle repetitions, static/CI,
   LLMaJ, real-agent trials);
6. measured build-context size and codebase file count;
7. unresolved risks and any checks unavailable locally.

Do not declare a task fully passing when required checks were not run. Audit the
entire package, not merely the first defect.

The audit must explicitly apply every section of
`docs/reviewing-tasks/reviewer-checklist.md`, including its high/medium/low
severity policy. Any high-severity failure means the task is not ready.
Multiple medium-severity failures also block readiness; a single medium issue
must at least be recorded. Low-severity issues should be fixed when practical
and included whenever other revisions are required.

## User-supplied standing rules

- Each task will be developed in a separate chat session.
- At the beginning of every task session, load this file through the workspace
  `AGENTS.md` instructions before acting on the idea.
- Never place a task in a category that the current platform documentation
  marks as blocked.
- Every task must target and declare `difficulty = "hard"`. Do not create easy
  or medium tasks. Validate that the implemented task actually meets the hard
  frontier-model pass-rate threshold rather than merely labeling it hard.
- Create a reviewer-facing `explanation.md` for each task using
  `references/sample_explanation.md` as the structural model. It should include
  task-specific Difficulty, Solution, and Verification explanations, describe
  why failures measure genuine agent capability, explain the intended expert
  approach without leaking into the agent-visible environment, and document
  verifier independence and anti-hardcoding measures.
- Create `rubric.md` using `references/sample_rubric.md` as the template for
  tone, specificity, trace-observable criteria, scoring, and formatting.
- Treat `security`, `build-and-dependency-management`, and
  `scientific-computing` as explicitly blocked categories.
- Use only this category allowlist for future tasks:
  `system-administration`, `games`, or `machine-learning`. Do not create a task
  under any category outside this allowlist, even if another category later
  appears unblocked, unless the user explicitly changes this standing rule.

## Errors fixed and prevention lessons

This is the persistent error-memory section. Whenever an error is found and
fixed while creating, modifying, validating, or auditing a task, append a
concise entry here before finishing the work. Each entry must record:

- the affected task and file(s);
- the error and its observable symptom;
- the root cause;
- the correction applied;
- the reusable prevention rule;
- the static, unit, build, oracle, or audit check that detects recurrence.

Before creating or modifying any task, review every entry in this section and
apply its prevention rules. Before completing a task audit, explicitly check
that none of the recorded errors have recurred.

### Recorded errors

No task-specific corrected errors have been recorded yet.
