# AI Agent Skill System for Software Design

[v1.0.0-rc.1](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/releases/tag/v1.0.0-rc.1) is published as a prerelease.
[Commit 831a64d](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/831a64d12b7ddba0ea64c2235aadc2c321cccd88)
adds post-RC recovery and blocker handling. See the [verification record](release-1.0.md).

In VS Code, install [DRAKON Preview](https://github.com/InExSu/VSCode-DRAKON/releases/tag/v0.4.0), open [route.dsl](../system/route.dsl)
and choose **Reopen Editor With… → DRAKON Preview** for railway and source views.
Open [route.drakon](../system/route.drakon) for native geometry.

Open [the entry skill](../skills/software-design/SKILL.md) or select a
[specialist](catalog.md). The working instructions are primarily in Russian.
The planner uses Python 3.11+ with no external packages. Run in the repository root.

```sh
python3 design.py list
python3 design.py plan fix --model hierarchy --effects
python3 design.py plan review --model parallel --json > review.json
python3 design.py next review.json
python3 verify.py --quick
```

`list` shows 19 core skills including the entry point. `list --all` includes
four optional profiles (three environment-specific and one casual-game
graphics profile) and 15 old names. Installing an old name links
its core guide too. See the [migration table](migration.md).

To [pin a task](pinning.md), run
`python3 design.py install --target "$HOME/task-a/skills" --pin "$(git rev-parse HEAD)"`
in an updated checkout. A trusted local tag also works.
Use the printed planner path and a separate target for each version.
The snapshot provides the commands of the selected revision.

Choose one task (`design`, `feature`, `fix`, `refactor`, `review`) and a control
model (`plain`, `native`, `hierarchy`, `parallel`, `composition`). Add `--ui`
for visible behavior and `--effects` for external writes. The interpreter
executes the [routing graph](../system/route.dsl) to plan work. No product
commands run during planning.

Use `--spec-first` for ambiguous requirements or a recurring bug in plain code.
Design, diagram-based projects and external effects already select this path.
Record a domain contract before changing behavior, then compare independent
expectations and observations. For design work, compare the proposed checks
with the requirements. [Previous names](migration.md) still work in a full checkout.

Use `next` on a fresh template or a validated report to display one unfinished
step, its instructions and relevant references. The report is read-only.
Use `--json` for machine-readable output. `next` and `install --pin` were added
after the RC. For these commands pin the full commit containing them.

Fill in the tested `revision` and each step's `status` and `evidence`.
Run `python3 design.py check review.json --revision REVISION`.
Exit 0 means the report is complete, 1 means unfinished, 2 means invalid.
For the legacy v1 format this checks structure and completeness only. The [order review](order.md)
shows a real, local execution with simulated effects. Full verification uses
Node.js 24 and optionally PHP 8.3+ CLI with `proc_open`.

For structured evidence v2 and resuming work, see the [data contract](evidence-contract.md)
and [checkpoint/resume guide](handoff.md). The checkpoint binds the goal,
revision, plan and instruction fingerprint; it never replays external actions.
On plan, revision or goal changes reconcile evidence and use a new checkpoint.
Only run verification commands when the task permits them. In an updated
checkout, `python3 verify.py --pin "$(git rev-parse HEAD)"` runs the selected
commit's tests in a separate installation and repeats the installation.
Use only trusted commits. Add `--php` for the PHP suite.

To install, use `python3 design.py install --target "$HOME/.agents/skills" --dry-run`
and then omit `--dry-run`. The default links only the entry skill. Keep the
full checkout accessible. Add skill names to link specialists instead.

After an interruption, use `next progress.json --goal "$GOAL" --revision "$REVISION" --evidence-root artifacts` with the same planner.
Use `resume` with the same arguments and `--report-out recovered.json` to
extract the report to a new file. Saving to the same checkpoint retains
unresolved blockers. Add a new one with `--blocker`. After reconciliation,
use `--resolve-blocker` with its exact saved description. Older releases
without that flag require restating every open blocker on each save.
For the final check, use `check progress.json` with the same goal, revision
and evidence root. A standalone report cannot see unresolved blockers.
The local interruption test uses a simulated journal and a single writer.
