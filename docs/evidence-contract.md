# Evidence contract (proposed v2)

The existing v1 report remains supported. A complete report is not proof of correctness.

## Evidence

For each completed step, record the step ID, requirement IDs, exact Git commit, command argument array, exit code, relative artifact path and SHA-256 of artifact bytes. Record producer identity and execution environment. Non-executable review steps use a review record with reviewer, scope and findings instead of a fabricated command.

Separate three levels: declared, integrity-checked, independently verified. A matching digest proves integrity, not that a command ran. Independent verification requires a trusted runner or independently authenticated provenance. Never promote a self-reported result to verified merely because its fields are complete.

The validator must not execute report-supplied commands. Reject paths outside the evidence root, including symlink escapes. Reject missing artifacts, mismatched digests, stale revisions and duplicate step IDs. Failed, blocked and pending steps cannot count as passed. Preserve v1 semantics and label them explicitly as completeness-only.

## Resume

A checkpoint records schema version, task input, plan digest, source revision, completed step IDs, evidence references, pending steps and blockers. Persist atomically; never store credentials. Resume only after checking revision and plan identity. If either changes, invalidate affected evidence conservatively. External effects require reconciliation before retry; never replay blindly.

## Implementation order

1. Introduce an opt-in v2 evidence format and integrity validator.
2. Add checkpoint persistence and resume with explicit drift handling.
3. Review duplicated skills while retaining compatibility aliases.
4. Update documentation and prepare a release candidate.

Comparative agent experiments and real-project trials are outside the current scope. No execution results are claimed by this specification.
