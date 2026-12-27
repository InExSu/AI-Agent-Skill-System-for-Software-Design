# Evidence and checkpoint contract

This is the authoritative data contract for reports and resumption. The
[user guide](handoff.md) gives commands. A complete report is not proof of
correctness.

## Evidence reports

A report records the route input, version, revision and ordered steps.
The outer step includes id, title, read, expect, status and evidence.
A v1 report uses free text for evidence and checks completeness only.
For a v2 passed step the evidence is an object with:

- revision: the same full Git commit (40 or 64 lowercase hex characters);
- producer and environment: nonempty identifiers/description;
- requirements: a nonempty array of unique nonempty requirement identifiers;
- kind: command or review;
- artifact: path relative to the selected evidence root; sha256: digest of its bytes;
- for command, argv: array of strings with nonempty executable and exit_code: 0;
- for review, reviewer, scope and findings: nonempty descriptions.

The validator compares steps to the current plan, enforces revision and
artifact integrity, and rejects missing or escaped paths and wrong digests.
Pending, failed or blocked steps cannot count as complete. Requirements
IDs are recorded, not independently verified against a semantic trace.
A matching digest proves integrity of the referenced bytes, not provenance,
coverage, independence or actual execution. No command from evidence is run.
Keep declared, integrity-checked and independently verified results distinct.

## Next step

`next` uses the same validation as `check` for populated reports. It also accepts
an unchanged, blank plan template without an expected revision. This exception
does not apply to `check`, `checkpoint` or `resume`. For a checkpoint, both
`next` and `check` require the expected goal and revision and run the same
validation as `resume`. Checkpoint blockers take precedence over completion.
`check` returns 0 only for a valid input with no pending steps or blockers,
1 for unfinished or blocked work and 2 on validation errors. A standalone
report cannot report blockers stored separately in a checkpoint.
References in `guides` come from the action registry and do not add plan steps.

## Checkpoint

The checkpoint v2 object contains version, goal, revision, plan_digest,
report (full evidence report), pending and blockers. Completed step IDs
derive from the validated report and pending list; they are returned by
resume. The plan digest covers the input, report version, ordered step
descriptors and local instruction fingerprint (routing sources, requirements,
policy, report/checkpoint code, the skill catalog, and Markdown files under
skills, extensions, and docs). It deliberately
invalidates old checkpoints when authoritative rules change, including
changes to currently unselected skills. It is not an authentication signature,
a workspace snapshot, or an exhaustive fingerprint of tool binaries.
When the fingerprint coverage itself changes, existing points from older
versions must be opened with their original pinned planner, or reconciled
and saved as new points. The report and checkpoint data formats are unchanged.

The caller must establish the actual target project revision independently;
the CLI does not inspect the target checkout. If the goal, revision or plan
changes, reconcile and save to a new path. A mismatched or old checkpoint
must not be treated as a completed run. The destination of a saved checkpoint
must not be a symbolic link, the source report, or an unrelated checkpoint.
The save operation atomically replaces a file on one filesystem; one writer
is assumed. It is not a transactional journal or durable multi-host lock.

`resume --report-out FILE` requires an explicit goal. After validation it
creates a new report file exclusively. Existing paths are never overwritten.
The report omits the checkpoint's separate blockers. Consult the validated
checkpoint before proceeding.

When updating the same checkpoint, retain unresolved blockers in order.
Append new `--blocker` descriptions once. Remove only existing descriptions
explicitly named by `--resolve-blocker` using exact string equality.
Reject the entire update on unknown descriptions to resolve or conflicts
between additions and removals. A new file starts with no inherited blockers.
Resolution is an operator decision and does not mark any step as passed.

Before retrying any external operation, reconcile its observed effect by
stable operation ID. Record unknown outcomes as blocked, with a reason and
references. Resume only emits remaining work; it never replays operations.
Do not persist credentials or transfer material beyond the permitted scope.

No comparison experiments, third-party project trials, or independent
runtime verification are claimed by this specification.
