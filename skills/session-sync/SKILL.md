---
name: session-sync
description: Reconcile the tracker and the docs with what this session actually did - progress notes, acceptance criteria checked only with evidence, tasks closed the right way, follow-up tasks for discovered work, lore docs updated and gated, and two-way spec drift resolved. Native to Opum Tasks (opum-tasks) and Opum Context (opum-context); falls back to GitHub issues or plain notes. Use this skill whenever the user asks to update the issue, quest, task, ticket, tracker, or docs from this session - "record progress", "close out HS-12", "mark the task done", "update the story", "sync the docs", "the spec is out of date", "leave notes for the next session", "write up what we did" - and at the Record phase of every housekeeping pass, even when the user only said "wrap up".
---

# session-sync

The tracker and the docs are the durable record. The session is not: whatever it
established and did not write down dies with it. This skill turns a session's work into
records that someone else can verify. It runs **before** anything is cleared, because
clearing can destroy the evidence a record needs.

Exact command syntax and known traps are in `references/tasks-and-context.md`. Read it
before your first tracker or docs write in a session.

## 0. Detect what the repo uses

**The project's folder decides the command**, not only what is installed. Decide for tasks
and for docs separately. `hk status` prints the choice:
`python3 "<this skill's dir>/../../scripts/hk.py" status --no-gh`.

| Project folder | Commands |
|---|---|
| `.opum/tasks/`, `.opum/context/` | `opum-tasks`, `opum-context` |
| both a 1.0 folder and its old one | the 1.0 folder wins: `opum-tasks`, `opum-context`. They read but **write nothing** until the old folder is renamed or removed; say so, and leave that to the user (the refusal of a write lists the steps) |
| only `.quest/`, `.lore/` (the layout before 1.0) | `quest`, `lore` (the same tools' old names) if installed. Otherwise `opum-tasks`, `opum-context` **for reading only**: 1.0 refuses to write there. Name `opum-tasks migrate` and `opum-context migrate`; migrating is the user's decision |
| neither | say the project has no tracker (or no docs bundle) and that `opum-tasks init` (`opum-context init`) starts one; starting one is the user's decision. Until then: GitHub issues if there is a remote and `gh` (comment only when the user asks), else notes in the PR body or a handoff |

A write refused with exit 6 that names `migrate` means the 1.0 commands are installed under
the old name (the current `@opum-ai/quest` and `@opum-ai/lore` packages do that). Nothing
was saved: report it, and ask the person before migrating.

If the command the row calls for is not installed, say which one, and that `opum add tasks`
or `opum add context` installs it.

The rest of this skill writes `opum-tasks` and `opum-context`; run whichever command the
table chose. `opum-context` couples Stories to tasks when its config has
`[tracker] backend = "quest"`.

Run `opum-tasks instructions task-execution` and
`opum-tasks instructions task-finalization` when the repo has a tracker. The installed CLI's
own guide wins over anything written here.

**Actor.** Every tracker write declares an actor:
`--actor <id> --actor-kind delegated-agent --accountable-human <id>`. Look for the ids in:
1. `OPUM_HOOK_ACTOR` / `OPUM_HOOK_ACCOUNTABLE_HUMAN`;
2. `.claude/settings.json` `env`;
3. the repo's existing task records (`opum-tasks task view <id> --json`, author fields).

Ask the user once if none is found. An agent session is never `--actor-kind human`.

## 1. Gather what happened

The state is live and verifiable. Your memory of the session is neither.
- `git log --oneline <trunk>..HEAD` and `git diff --stat <trunk>...HEAD` show what
  changed.
- `opum-tasks task list --status "In Progress" --json` shows what is claimed. Read its `scope`
  key: the listing only sees this branch.
- `opum-tasks task view <id> --json` gives the acceptance criteria (1-based `position`), notes,
  and references.
- `gh pr list --head <branch> --json number,url,state` shows the PR, if any.
- The evidence: test runs, CI run ids (`gh run list --branch <b> --limit 3`), commands you
  ran and their exit codes.

## 2. Record, by level

### Minimal and Light (every pass)
Minimal stops after the progress note: its only job is a recoverable stopping point. Light
also updates the immediate issue: its criteria, references, and modified files.
- **Progress note** on each task the session touched: what was established, what is
  blocked, and what is next. Reference things by id (commit, PR, doc) instead of pasting
  them.
  ```bash
  opum-tasks task edit HS-4 --add-note "Established: … Blocked: … Next: …" <ACTOR> --json
  ```
- **Criteria**: check an acceptance criterion **only with evidence in hand**. A criterion
  checked on faith is worse than one left open, because it stops anyone else from looking.
  For each one you check, name the evidence in the note ("AC2: `pytest` 20 passed, CI run
  123"). A criterion you cannot prove stays unchecked, with the reason noted.
- `--add-reference <PR url>` and `--add-modified-file <path>` when they help the next
  reader.

### Standard (the default): the routine checklist
- **Docs the session touched.**
  1. Find the related concepts with `opum-context query "<topic>" --limit 5`, then `opum-context read <id>`.
  2. Update the prose **outside** the managed blocks (`<!-- lore:… -->`). `opum-context sync`
     overwrites anything inside them.
  3. A new decision that governs later work gets an ADR (`opum-context new adr "…"`). Routine work
     doesn't.
- **Follow-up work.**
  1. Work discovered outside the task's criteria becomes a *new* task, not a silent
     addition. Search first (`opum-tasks search "<words>" --json`); create only if nothing
     matches.
  2. Write the criteria as outcomes someone else can verify.
  3. Link a dependency only when the new task truly blocks on it.

### Standard, when the task is finished
- **Close the task in the PR that delivers its last criterion.**
  1. Check the criteria that the evidence proves.
  2. Run `opum-tasks task complete <id> --final-summary "<what, why, how verified: PR #N, CI run <id>>"`.
  3. Cite the **PR number and CI run id**, both knowable before the merge. **Never cite
     the merge SHA**: that forces a second closing PR.

  Close only with `opum-tasks task complete`. `task edit --status Done` leaves the record in
  place, and a later `complete` then fails with "Done -> Done".
- **Gates**, all of which read their payload (several exit 0 on findings):
  ```bash
  opum-context sync && opum-context check                                  # exit 0 required; commit the sync output
  opum-tasks agents --check --require-installed --target claude # 6 = managed instructions drifted
  opum-context agents --check
  opum-tasks doctor --json                                      # read data.healthy; the exit code is 0 either way
  opum-context orphans --json                                      # offer opum-context link / unlink for what it finds
  ```
- **Commit together**: the tracker folder (`.opum/tasks/`), the `opum-context sync` output, and the code go in
  **one commit** (the git-hygiene skill stages them). A tracker status move is a docs
  change in a repo where the two are coupled: the Story's task block goes stale the moment the task
  moves.

### Deep: outdated status, obsolete docs, two-way spec drift
For each spec, Story, or ADR requirement the session's changes touch, compare it with the
code. Resolve each mismatch in **one** of three ways, and say which:
1. **Fix the code.** The spec is right. File or continue a task.
2. **Amend the spec.** The code is right and the spec is stale. Edit the spec, and note
   the reason in the same commit.
3. **Record a deviation.** Both stand for now. Add an ADR, or a "Deviations" note in the
   spec that names the task that will close the gap.

Never silently rewrite a spec to match the code. That erases the decision that someone
made. Tools that reconcile only one way (code catches up to spec, or spec catches up to
code) are how drift hides.

### Immaculate: a disposition for everything touched
Every task and document the session touched gets an intentional disposition:
- **landed**: completed, citing the PR and CI run;
- **deferred**: to a named follow-up task;
- **kept**: with the reason;
- **accepted**: a known, deliberate state.

Put the summary of the tidy report's disposition record on the task (as a note or with
`--append-final-summary`), and the full record in the PR body.

## 3. Before reporting "nothing open"

The listing is branch-scoped. A task In Progress on an unmerged branch is invisible from
`dev`.
- Read `scope`: `otherRefsRead: false` is not a clear, and `unseenTaskIds` names ids to go
  and look at.
- **Cross-check** `gh pr list --state open`.
- Fetch with `--prune` first, or both detectors inherit stale refs.

## 4. Handoff

If the session stops on a decision only a person can make, or before a forced renewal:
- ask with AskUserQuestion when the person is present;
- otherwise hand off with the `opum-handoff` skill if it is installed, or leave a note on
  the task with the question, the options, and your recommendation.

A finished task, an opened PR, or a merged branch is not a handoff; it is a report.

## Without a tracker or docs bundle

- **GitHub issues**: `gh issue comment <n> --body …`, only when the user asked. Closing an
  issue is the user's call unless the PR says `Fixes #n`.
- **Plain repos**: put the record in the PR description, or in a
  `docs/`/`CHANGELOG.md` entry if the repo keeps one. Never invent a new tracker file.
