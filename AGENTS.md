# Workspace Instructions

This workspace is used to create Snorkel Project Terminus Edition 2 training
tasks.

Before proposing, designing, creating, modifying, or auditing any task:

1. Read `/home/godlike/snorkel/TERMINUS_TASK_RULES.md` in full.
2. Re-check the latest local policy sources for current submission blocks:
   - `/home/godlike/snorkel/docs/getting-started/welcome.md`
   - `/home/godlike/snorkel/docs/understanding-tasks/task-taxonomy.md`
   - `/home/godlike/snorkel/docs/understanding-tasks/diversity-requirements.md`
   - `/home/godlike/snorkel/docs/understanding-tasks/milestones.md`
3. Read and apply the reviewer checklist:
   `/home/godlike/snorkel/docs/reviewing-tasks/reviewer-checklist.md`.
4. Treat the newest dated policy as authoritative when local documents
   conflict. Do not create a task in a currently blocked category.
5. Append any new user-supplied standing rules to
   `/home/godlike/snorkel/TERMINUS_TASK_RULES.md`.
6. Put task packages in `/home/godlike/snorkel/tasks/<task-name>/` and keep
   post-creation audit reports outside the package in
   `/home/godlike/snorkel/tasks/_audits/<task-name>.md`.
7. Audit every completed task comprehensively against the full reviewer
   checklist and the standing rules. Do not report a full pass for checks that
   were unavailable or not run.
8. Every new task must be designed, labeled, and empirically validated as hard.
9. Read `/home/godlike/snorkel/references/sample_explanation.md` before writing
   a task's reviewer-facing `explanation.md`, and use its three-section
   Difficulty/Solution/Verification structure as the model.
10. Category policy: create new tasks only as `system-administration`, `games`,
    or `machine-learning`. In particular, `security`,
    `build-and-dependency-management`, and `scientific-computing` are blocked.
11. Read `/home/godlike/snorkel/references/sample_rubric.md` before creating
    each task's reviewer-facing `rubric.md`. Follow its `# Rubric 1` and
    `Agent …, ±N` format while also applying all current rubric rules.
12. Read the `Errors fixed and prevention lessons` section of
    `/home/godlike/snorkel/TERMINUS_TASK_RULES.md` before task work. Whenever
    an error is corrected, append its symptom, root cause, fix, reusable
    prevention rule, and recurrence-detection check to that section. Audit
    every task against all recorded prevention lessons.

The root `AGENTS.md` is workspace control material. Never copy it, other AI
scaffolding files, reviewer notes, or audit reports into a task's
`environment/` directory or submission package.
