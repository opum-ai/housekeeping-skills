# Opum Tasks and Opum Context: exact commands and traps

Commands checked against Opum Tasks and Opum Context 1.0.2 (2026-12-29). The installed
CLI's `opum-tasks instructions <guide>`, `opum-tasks help`, and
`opum-context instructions <topic>` win when they disagree with this page. The traps at the
end were first seen with quest 0.10.0 and lore 0.9.3 and were not all tested again.

In a project that has only `.quest/` and `.lore/`, run the same lines with `quest` and
`lore`, the names before 1.0 (checked with 0.15.1). Two things differ there: `lore tasks <id>`
replaces `opum-context rollup <id>`, and the actor variables start with `LORE_QUEST_`. Which
command a project needs is in the skill's section 0.

## Contents
- Envelopes and exit codes
- Tasks: find, record, close
- Docs: find, write, gate
- How they interact
- Traps

## Envelopes and exit codes

Both CLIs:
- accept `--json` and write `{schemaVersion, kind, data, ...}` to stdout;
- write errors to stderr.

| Exit | Meaning | What to do |
|---|---|---|
| 0 | ok | read the payload: `opum-tasks doctor`, `opum-context orphans`, and `edit-batch` exit 0 with findings |
| 2 | usage | fix the flags (`opum-tasks help <cmd>`) |
| 3 | not found | wrong id, or a Story naming a missing task (fix with `opum-context unlink`) |
| 4 | denied | missing or wrong actor flags |
| 5 | conflict | re-read the task, reapply, and retry a bounded number of times; the CLI never retries for you |
| 6 | validation / drift | an illegal transition, an out-of-range AC, agents drift, or `opum-context check` failures |
| 7 | indeterminate (docs) | `opum-context` cannot judge from here; never "fix" it with `opum-context schema export` |

Never pipe a tracker write through `grep` or `tail`: the pipe hides its exit code.

## Tasks

```bash
A=(--actor "$ACTOR" --actor-kind delegated-agent --accountable-human "$HUMAN" --json)

opum-tasks task list --status "In Progress" --json      # read .scope {branch, otherRefsRead, unseenTaskIds}
opum-tasks task list --ready --json                     # dependencies satisfied
opum-tasks task list --unresolved-at-completion --json  # closed with unchecked criteria
opum-tasks task view HS-4 --json                        # acceptanceCriteria[].position is 1-based
opum-tasks search "words" --json                        # before creating anything

opum-tasks task start HS-4 "${A[@]}"
opum-tasks task edit HS-4 --add-note "Established … / Blocked … / Next …" "${A[@]}"
opum-tasks task edit HS-4 --add-reference https://github.com/o/r/pull/42 --add-modified-file skills/tidy/SKILL.md "${A[@]}"
opum-tasks task edit HS-4 --check-ac 1 --check-ac 3 "${A[@]}"            # only with evidence
opum-tasks task edit HS-4 --append-final-summary "Review changed …" "${A[@]}"
opum-tasks task complete HS-4 --final-summary "What, why, how verified: PR #42, CI run 123456" "${A[@]}"
opum-tasks task pause HS-4 "${A[@]}"                                     # the only way to Paused

opum-tasks task create "Title" --parent HS-1 --description "why" \
  --acceptance-criteria '["observable outcome"]' "${A[@]}"
opum-tasks draft create "Idea not yet committed work" "${A[@]}"

opum-tasks doctor --json                                  # data.healthy, data.issues[]
opum-tasks agents --check --require-installed --target claude   # target defaults to codex: pass claude
```

- No `task delete` exists. Close a task with `complete`, `archive`, or `demote --to`.
- `opum-tasks cleanup` is a dry run unless you pass `--confirm`. It removes closed,
  unreferenced milestones and superseded decisions, never tasks. Use it only with the
  user.
- The CLI never commits `.opum/tasks/`. You commit it, with the code, on the task branch.

## Docs

```bash
opum-context query "cleanliness levels" --limit 5 && opum-context read specs/cleanliness-levels
opum-context new story "Title" --summary "…" --tags a,b     # also: adr, spec, reference, runbook, epic
opum-context link stories/tidy-orchestrator-skill HS-4      # needs OPUM_CONTEXT_QUEST_ACTOR, _ACTOR_KIND, _ACCOUNTABLE_HUMAN
opum-context rollup stories/tidy-orchestrator-skill         # the live rollup of linked tasks
opum-context sync                                           # regenerate managed blocks and status rollups
opum-context check                                          # the gate: drift, links, anchors, schema (exit 6 on findings)
opum-context orphans --json                                 # tasks without docs, links to missing tasks (exits 0)
opum-context agents --check                                 # bridge drift (6 = a hand-edited or stale bridge)
```

- A Story has two status fields:
  - `lore_task_status` is the rollup that `sync` writes;
  - `status` (draft/stable/deprecated) is hand-authored.
- `docs/log.md` is generated from commits that touch `docs/`. Hand-written lines are
  dropped. Session history reaches it through good commit subjects.

## How they interact

With `[tracker] backend = "quest"`, a task status move makes the linked Stories drift.
- **Sequence:** tracker write → `opum-context sync` → `opum-context check` → commit `.opum/`, `docs/`, and
  the code together.
- **Automation:** opum-workflow's PostToolUse hook runs the sync for you and names the
  files it rewrote. Commit them in the same change.

## Traps

1. **`task edit --status Done` does not complete a task.** A later `complete` fails with
   "Done -> Done" (exit 6). Recover with `demote --to "In Progress"`, then `complete`.
2. **Unchecked criteria don't block `complete`.** They are saved as
   `unresolvedAtCompletion`. Check or explain each one before closing.
3. **`--check-ac` takes the 1-based `position`, not the 0-based `index`.** Positions
   renumber after `--remove-ac`, so re-read the task.
4. **`--final-summary` replaces the summary.** Use `--append-final-summary` to extend it.
5. **`opum-context link` without the actor env still writes the Story side.** Set the three
   `OPUM_CONTEXT_QUEST_*` variables first.
6. **`lore link` 0.9.3 stripped the Story's `# yaml-language-server: $schema=…` line, even
   on success** (not seen with 0.15.1 or 1.0.2). `check` does not flag its absence.
7. **The In Progress listing is branch-scoped.** Read `scope`, and cross-check
   `gh pr list --state open`.
