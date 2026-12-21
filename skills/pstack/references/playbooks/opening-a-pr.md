# Opening a PR Playbook

For PR delivery, resolve the repository connector per `references/gemini-tools.md` Section 1. Apply the GitHub-specific steps below only to GitHub targets.

## Pre-PR Diff Audit (Deslop & Comment Hygiene)

Inspect every changed line against the base branch before pushing:

1. **Cut AI code slop**: remove narrating comments that restate what code does, unrequested `any` casts, defensive `try/catch` or nil checks inside trusted internal paths, and deep nesting where early returns read cleaner. Match surrounding file conventions.
2. **Keep only load-bearing comments**: retain comments only when they document an external protocol quirk, non-obvious algorithmic invariant, benchmark justification, or genuine external constraint (`Why`, never `What`, per `references/workflows/no-comments.md`). Replace "do not remove" folklore comments with a type constraint or test whenever possible (`Encode Lessons in Structure`).
3. **Check scope and delivery.** Follow project policy for structure and commit boundaries. Push only the intended changes to the isolated branch. Resolve the connector and verify the remote diff per `references/gemini-tools.md` Sections 1 and 2.

## Title, Body, and Draft Policy

- **Title**: `type(scope): subject` naming the concrete module or symbol when applicable.
- **Body**: concise 1-minute briefing (**40 lines maximum**), applying `references/workflows/writing.md`, with these `##` sections in order (omit empty sections):
  - `## Why` (problem or goal)
  - `## What changed` (key structural/behavioral changes)
  - `## Scope` (boundaries and intentional non-goals)
  - `## Tradeoffs` (only rejected alternatives a reviewer would reasonably ask about)
  - `## Blast Radius` (downstream impact and the proven safety fact)
  - `## Verification` (exact verification tier L1-L4, commands run, and key results; put long logs in a comment or artifact, not the PR body)
- **Draft safety rule**:
  - **Default (`draft: true`)**: open cloud-authored PRs as Draft (`draft: true`) when evidence is incomplete for the proposed change or when automated PR review bots watch open non-draft PRs, converting to ready only after checks pass or the user confirms.
  - **Explicit ready override (`draft: false`)**: set `draft: false` immediately when the user explicitly requests a ready-for-review PR or asks to trigger an automated PR reviewer on creation.

For active delivery queues follow `references/playbooks/autonomous-run.md` at the Delivery pass before waiting on external review. Drafts require an explicit readiness decision independent of merge permission. Keep queue-level tracking during the draft period. A standalone draft without a queue watcher needs an explicit handoff if checks or permission remain pending.

## In-Turn Fast-CI Completion Gate & Merge Delegation

1. **Merge authorization**: record `Auto-Merge: disabled` by default. A request to open, monitor, or fix a PR and general delegation do not grant merge permission. For explicit user opt-in to automatic merging, record `Auto-Merge: enabled (<scope and quoted authorization>)` on `artifacts/planner/task.md` and honor the approved targets, conditions and repository merge policy. A one-time merge command applies only to its specified target in the current turn.
2. **In-turn fast-CI polling (do not yield prematurely)**: whenever the repository connector is mounted in the current turn and the target repository's CI suite typically finishes within `5` minutes, do **not** immediately end the turn right after `create_pull_request` (or pushing a fix) if the user asked to drive verification, review, or merge to completion. Poll `pull_request_read(method="get_check_runs")` in-turn with bounded backoff (for example `20` to `30`-second sleeps via `execute_bash`, up to `4` to `5` minutes total) so fast CI regressions, inline 3-lens self-review (`references/workflows/interrogate.md`), or authorized merges close deterministically inside the same mounted turn rather than degrading into fragile async wakeups. Yield across turns only when CI or external review remains pending past that in-turn window.

Share one fast-CI window across the queue. Complete independent work before polling. Never sleep solely for review. On a ready transition or verified fix push, record a review request for the configured patrol under Item 4. Use the project's configured channels for other reviewers.

## Session-Scoped PR Follow-Up Watchers

Each conversation tracks **only the PR(s) it submitted itself**, unless the user explicitly assigns additional PRs to that conversation. Converge all cross-turn PR follow-up on `schedules:create_time_based` polling plus cross-session `send_message` peer relays.

1. **When to attach (`schedules:create_time_based`)**: attach a session-bound `schedules:create_time_based` polling watcher (such as hourly polling per `references/playbooks/autonomous-run.md` Phase 1) right after creating a non-draft PR (`draft: false`) or right after converting this session's Draft PR to ready-for-review whenever CI, external review, or authorized merge remains pending at the end of the turn. Do not attach standalone PR watchers while `draft: true`; retain existing queue-level watchers. If `schedules:create_time_based` is unavailable in the session or the user opts out of background follow-up, skip cleanly without failing PR delivery and note that automatic wakeup was not registered.
2. **Idempotent per-session check & board registration (`Make Operations Idempotent`)**: resolve the current session ID internally from the sandbox workspace basename (`/working_dir/<conversation_id>`, never exposed to the user) or from `conversations:list` (without `only_return_subagents=true`, filtering `channels=["GEMINI_APP"]` and `statuses=["CONVERSATION_STATUS_ACTIVE"]`, only when a single entry is returned). Call `schedules:list` and inspect only schedules where `channel_identifier.channel_conversation_id` equals that current session ID; **if the current session ID cannot be confirmed, do not call `schedules:update_*` or `schedules:mark_completed`**. Whenever attaching or extending a watcher, record every tracked `<owner>/<repo>#<number>` in `artifacts/planner/task.md` (`## Active PRs & Async Units`) and write **one `## Session Cleanup Gates` row per created schedule** with a distinct exact `title` (at most 5 words, no punctuation) plus the explicit non-empty target list per `references/workflows/show-me-your-work.md`. Check `on_trigger_prompt` (which stores `query`): do nothing only if this session's time-based watcher already uses the resolved prefix for this account and repository on line 1 of `on_trigger_prompt` AND names every tracked `<owner>/<repo>` and `PR #<number>` (so `references/playbooks/review-loop.md` relay discovery matches). Outside automated scheduled wakeup turns (where `schedules:create_*` and `schedules:update_*` are blocked), widen or repair an existing session time-based watcher via `schedules:update_time_based` without shrinking any existing tracked PR rather than creating duplicate watchers. Never shrink tracked targets on partial merges; `[x]` items on `artifacts/planner/task.md` skip cleanly.
3. **Wakeup query**: use the resolved prefix on line 1 and a first-person task naming each tracked `<owner>/<repo>` and `PR #<number>`. Refer to `artifacts/planner/task.md`, reload live state via the repository connector, and resume the owning queue or `references/playbooks/babysit.md`. Apply `references/workflows/show-me-your-work.md` Step 4 before retiring any finite watcher.
4. **Request review (`send_message`)**: use `references/gemini-tools.md` Section 5 to persist and retry a skipped busy-peer knock. Match a unique configured patrol in another conversation via `schedules:list`. With fewer than nine conversation calls used, check `conversations:list` for active and completed sessions. Use `send_message` only for `CONVERSATION_STATUS_COMPLETED`, with the recipient's resolved prefix, repository, PR number and full live head. Recheck eligibility before sending. Never wake an active peer.
