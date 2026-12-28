# AI Agent Skill System for Software Design

**Stable release [v1.0.0](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/releases/tag/v1.0.0)** · [Download ZIP](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/archive/refs/tags/v1.0.0.zip) · [Release notes and checks](release-1.0.md)

In VS Code, install [DRAKON Railway, Petri & Model Checker 0.9.1](https://github.com/InExSu/VSCode-DRAKON-Railway-Petri-Model-Checker/releases/tag/v0.9.1)
(see the [extension documentation](https://github.com/InExSu/VSCode-DRAKON-Railway-Petri-Model-Checker/blob/main/README.en.md), including migration from the old extension ID).
Open [route.dsl](../system/route.dsl) and choose **Reopen Editor With… → DRAKON Preview**
for Railway and Source. For DRAKON (**ДРАКОН**), open [route.drakon](../system/route.drakon)
with the native geometry.

Open [the entry skill](../skills/software-design/SKILL.md) or select a
[specialist](catalog.md). The working instructions are primarily in Russian.
The planner uses Python 3.11+ with no external packages. Run from the root of the clone or extracted ZIP.

```sh
python3 design.py list
python3 design.py plan fix --model hierarchy --effects
python3 design.py plan review --model parallel --json > review.json
python3 design.py next review.json
python3 verify.py --quick
```

`list` shows 19 core skills including the entry point. `list --all` includes
seven optional profiles (three environment-specific, one casual-game
graphics profile and three architecture profiles) and 15 old names. Installing an old name links
its core guide too. See the [migration table](migration.md).

For large projects, use [architecture decomposition](../skills/architecture-decomposition/SKILL.md),
[UI component design](../skills/ui-component-design/SKILL.md) and
[incremental architecture migration](../skills/architecture-migration/SKILL.md).
DRAKON is the authoring model; Railway is a human-readable projection.

To [pin a task](pinning.md), run
`python3 design.py install --target "$HOME/task-a/skills" --pin v1.0.0`
from a Git checkout containing that tag. A full commit ID also works.
For a ZIP installation use the extracted planner directly. Pinning needs Git.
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
Use `--json` for machine-readable output. Version 1.0.0 includes `next`,
`install --pin` and `resume --report-out`.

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
checkout with the tag, `python3 verify.py --pin v1.0.0` runs the selected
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
