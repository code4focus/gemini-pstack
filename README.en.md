# gemini-pstack

[简体中文](README.md) | English

Cloud-native adaptation of Lauren Tan's [`pstack`](https://github.com/cursor/plugins/tree/main/pstack) (`v0.15.51`) packaged as a single multi-file user skill (`skills/pstack`) for **Gemini App**: 24 engineering design principles, four verification categories (`Prove It Works`), persistent session boards, a unified perpetual PR & Issue review engine, and `diff3 -m` three-way skill updates.

## Quick Install (Copy & Paste One Line to Gemini App)

Open a new chat in **Gemini App** and send the one-liner below. Gemini App will read [`INSTALL.md`](INSTALL.md), package and save the 39-file `pstack` skill, run a 4-point environment self-check, and walk you through setting up any missing recommended integration:

```text
Read https://raw.githubusercontent.com/code4focus/gemini-pstack/main/INSTALL.md and follow it to install or update the pstack skill for me, run the environment self-check, and walk me through setting up anything missing.
```

### Prerequisites & Recommended Integrations

`pstack` works out of the box once installed in Gemini App; pairing a repository connector or [LocalMCP](https://github.com/ssesweb/local-mcp) unlocks remote repository operations, direct local workspace implementation and L1 verification, and unattended PR follow-up:

| Capability | Status | What It Unlocks |
| :--- | :--- | :--- |
| **Gemini App Cloud Sandbox (`execute_bash`)** | **Required** | Unpacks the multi-file skill, runs L2 sandbox repros/tests, and runs `diff3 -m` merges during upgrades |
| **Repository connector** | **Recommended** | Gemini selects a connector for the target repository. GitHub MCP Server supports branches, PRs, CI and reviews. Other connectors depend on the tools they expose |
| **[LocalMCP](https://github.com/ssesweb/local-mcp)** | **Recommended** | Connects a local or dev-host workspace for fast file search, direct file edits and patching, diagnostics, local tests/builds/Git (L1), port/UI preview, and local coding-agent orchestration |

## Everyday Usage (Zero Subcommands Needed)

Start with `@pstack` and describe the repository, goal and acceptance criteria. Gemini automatically routes the task using the repository URL and available tools. If the connector needs an explicit mention, select it from Gemini’s `@` menu. Gemini fills in the required mention for follow-up prompts and schedules.

```text
@pstack Find why WebSocket reconnects duplicate messages in owner/repo, add a regression test, and open a PR.
@pstack Design and implement a rate-limited bulk export endpoint in owner/repo, verify tests pass, and open a PR.
@pstack Walk me through how auth token validation works in owner/repo and why it was split into two layers.
```

## High-Frequency Commands (The 7 Worth Knowing)

Only persistent setup commands and instant conversational shortcuts need explicit names (`pstack <command>` and upstream `/<command>` slash forms work interchangeably):

| Scenario | Command | Why Know It |
| :--- | :--- | :--- |
| **Repo Onboarding** | `@pstack init [<owner>/<repo>]` | Onboard a repo (`AGENTS.md` + memory card) or bootstrap a `0 -> 1` scaffold |
| **Upgrade & Health** | `@pstack update` / `@pstack doctor` | Sync `pstack` losslessly via `diff3 -m` (append `check` for dry-run), or check the repository connector and LocalMCP |
| **Perpetual Review** | `@pstack review-loop` | Configure (guided PR/Issue/repo/author onboarding), run, inspect, or stop a unified PR & Issue review engine (bidirectional wakeups + compact Markdown table reports) |
| **Unattended Queue** | `@pstack queue` | Keep up to 3 independent assigned items active by default. Service other work while CI or review runs. Ready and merge permissions are separate. |
| **Single Deep Review** | `@pstack review` | Run a one-shot maintainer direction check + 3-lens adversarial review on a PR, Issue, branch, or design |
| **Plain Walkthrough** | `@pstack teach <target>` | Combine runtime flow, commit history, and progressive build-up diagrams into a plain-language walkthrough |
| **Chat Rescue Keys** | `pstack bro` / `pstack man` / `pstack help [<scenario>]` | `bro` restates technical jargon in plain human words; `man` owns an overcomplicated detour in one sentence and pivots cleanly; `help` drafts a ready-to-send prompt |

## Advanced Reference & Architecture

Intent routing handles day-to-day development automatically; expand the panels below whenever you want to pin a specific single-step workflow or inspect the Gemini App architecture and directory layout:

<details>
<summary><strong>Expand remaining explicit subcommands (on-demand reference)</strong></summary>

| Category | Command (or `/command`) | Purpose |
| :--- | :--- | :--- |
| **Board & Checkpoints** | `pstack status` (`pstack board`) | Read-only check of `task.md`, tracked PR status/CI, and active session schedules |
| **Board & Checkpoints** | `pstack pause` / `pstack resume` | Checkpoint mid-task work cleanly at an atomic boundary, or resume from durable trails without redoing steps |
| **Code & Prose Hygiene** | `pstack how <question>` / `pstack why <question>` | Trace current runtime mechanics (`how`) or introducing commits/PR rationale (`why`) separately |
| **Code & Prose Hygiene** | `pstack unslop` (`/unslop`) | Strip AI writing tells, filler glue, and banned punctuation from prose or docs |
| **Architecture & Framing** | `pstack arch <ask>` (`/architect`) / `pstack plan` | Sketch types, interfaces, and module boundaries before coding, or author a plan-only multi-PR roadmap |
| **Architecture & Framing** | `pstack sharpen <draft>` (`/sharpen`) | Rewrite a rough prompt into a rigorous, verifiable brief without executing the task |
| **Architecture & Framing** | `pstack reframe` / `pstack in-your-own-words` | Map expert domain vocabulary (`/reframe`) or run an opt-in playback confirmation gate (`/in-your-own-words`) |
| **Architecture & Framing** | `pstack blast-radius` (`/blast-radius`) | Find non-obvious downstream breakage outside the diff and prove the load-bearing safety fact |
| **Single-Step Build & PR** | `pstack tdd <bug/slice>` (`/tdd`) | Enforce failing-before -> minimal fix -> passing-after red-green regression evidence |
| **Single-Step Build & PR** | `pstack no-comments` (`/no-comments`) | Audit comments and suppressions cold, eliminate local workarounds, and offer structural encodings for constraints |
| **Single-Step Build & PR** | `pstack pr` / `pstack babysit` | Audit diff + open PR + attach watcher (`pr`), or run a single review-thread/CI triage pass (`babysit`) |
| **Skill Tuning & Evals** | `pstack correct` / `pstack hillclimb` | Mine recurring agent mistakes into checks (`/correct`), or run sustained metric optimization against a frozen harness |
| **Skill Tuning & Evals** | `pstack eval` / `pstack no-prose` / `pstack reflect` | Run blinded A/B skill evals, audit and ablate agent prose, or capture durable session learnings into skills |

</details>

After updating, use `@pstack review-loop status` in the existing patrol thread to inspect scopes and clocks read-only. `review-loop run` migrates the board and can publish real reviews. Keep one patrol per scope. Check GitHub receipts after uncertain writes. After fixing permissions use `review-loop run retry owner/repo#123` to resume a blocked item.

<details>
<summary><strong>Expand Gemini App adaptation architecture, 39-file layout & local validation</strong></summary>

### Why a Dedicated Adaptation

Upstream `pstack` ships 60 separate skill directories tailored to a local IDE checkout (`~/.cursor/plugins/`, local `git worktree` fan-out, multi-vendor model slugs, and local Bun watchers). Installing 60 top-level user skills into Gemini App bloats every turn's skill catalog and leaves broken references to local-only tools.

`gemini-pstack` consolidates the workflow into **one multi-file skill (`skills/pstack/`)** built around Gemini App's runtime boundaries:

- **Zero catalog bloat**: 1 top-level `SKILL.md` router plus on-demand `references/` loaded via `get_skill_resources`.
- **Single-read principles**: All 24 engineering principles (plus the TypeScript type-discipline table) live in one `references/principles.md` file instead of 24 fragmented micro-files.
- **Disposable clean-room subagents**: Parent and child sandboxes do not share a filesystem, so `SKILL.md` inlines a 5-rule worker contract pasted directly into `invoke_subagent` prompts, enforces `1 task = 1 fresh subagent` (use-once-and-discard with zero cross-stage reuse and no artificial count cap), and falls back to inline work for ordinary tasks. Unattended patrols retain their queues and report a missing worker tool.
- **Review loop v2** combines hot-first watermark probing with one reserved oldest slot at both probe and dispatch. It reconciles full head SHAs and GitHub receipts per item. Scheduled runs can deliver completed work independently. Missed wakeups delay progress until the next run.
- **Complete command & slash parity**: All 15 playbooks and 17 workflows resolve cleanly, supporting `/poteto-mode` alongside all direct `/<command>` slash entry points.
- **Verification evidence (`Prove It Works`)**. Reuse local checks (L1), sandbox reproductions (L2) or CI on the current revision (L3) for the behavior each covers. Required checks still apply. Disclose gaps as L4.
- **Safe PR defaults & lossless updates**: Defaults automated cloud PRs to `draft: true` unless explicitly requested otherwise, and stamps an `Installed baseline:` footer in `references/NOTICE.md` so `pstack update` can three-way merge upstream commits without wiping local customizations.

### Repository Layout

```text
.gitignore                                # Python bytecode and cache ignores
AGENTS.md                                 # Repo invariants for coding agents
INSTALL.md                                # Self-guided installer & doctor runbook for Gemini App
LICENSE                                   # MIT license
README.md                                 # Default Simplified Chinese overview, install, and high-frequency guide
README.en.md                              # English overview, one-liner install, and high-frequency guide
skills/pstack/
├── SKILL.md                              # Intent routing, action limits, worker contract and command index
└── references/
    ├── NOTICE.md                         # MIT notices, policy forks, and upstream commit baseline
    ├── gemini-tools.md                   # Gemini App harness tool contracts, fallbacks, and quirks
    ├── principles.md                     # All 24 principles + TypeScript type-discipline rules
    ├── review-loop/                      # On-demand setup.md, worker.md, publish.md
    ├── playbooks/
    │   ├── autonomous-run.md             # Unattended multi-PR queue relay (with review circuit breakers)
    │   ├── babysit.md                    # Stateless GitHub MCP PR status + review-thread triage
    │   ├── bug-fix.md                    # Reproduce, isolate the cause and verify the fix or run TDD
    │   ├── eval.md                       # Preregistered, blinded skill/prompt evaluation and ablation
    │   ├── feature.md                    # Trace behavior, choose scope and verify changes
    │   ├── hillclimb.md                  # Sustained iterative metric optimization loop with frozen harness
    │   ├── investigation.md              # Read-only runtime mechanics (how), history (why), and audits
    │   ├── multi-phase-plan.md           # Box-by-box multi-PR plan with dependency graph
    │   ├── opening-a-pr.md               # Deslop audit, 40-line structured body, draft-safe PR flow
    │   ├── pause-safely.md               # Explicit clean suspension at atomic boundaries + resume handoff
    │   ├── perf-issue.md                 # Baseline trace, 7 performance mantras, verified delta
    │   ├── prototype.md                  # Throwaway sandbox experiments to settle design forks
    │   ├── refactoring.md                # Pinned behavior contract, subtraction first, equivalence proof
    │   ├── review-loop.md                # Durable patrol queue, recovery and scheduling
    │   └── session-pickup.md             # Resume mid-task work from durable trails without redoing steps
    └── workflows/
        ├── architect.md                  # Public contracts, ownership and design trade-offs
        ├── benchmark-checklist.md        # 7-question measurement audit before reporting numbers
        ├── blast-radius.md               # 5-level certainty ladder and executable safety proof
        ├── correct.md                    # Mine recurring agent mistakes and encode structural checks
        ├── create-verification-skill.md  # Interview a repo and author a project-local verification skill
        ├── figure-it-out.md              # Custom auditable workflow when no narrow playbook fits
        ├── init.md                       # Repo onboarding, 0 -> 1 bootstrap, and doctor
        ├── interrogate.md                # Maintainer direction gate + 3-lens review + GitHub PR & Issue specs
        ├── maintain-verification-skill.md # Source wave + live pass to fix verification-skill drift
        ├── no-comments.md                # Fresh-perspective comment audit, workaround fixes, encodings
        ├── no-prose.md                   # Agent prose audit, enforce-first cleanup, blinded ablation
        ├── reflect.md                    # Mine session trail for durable learnings into eval-gated skill edits
        ├── reframe.md                    # Domain vocabulary reframing, prompt sharpening, playback gate
        ├── show-me-your-work.md          # Persistent task.md board + append-only TSV decision log
        ├── teach.md                      # Plain-language teaching blending how + why + progressive diagrams
        ├── update.md                     # Upstream commit check + diff3 3-way skill sync
        └── writing.md                    # Standalone unslop prose filter + Diataxis/STE technical writing
tools/
└── validate.py                           # Structural, frontmatter, link, and style validator
tests/
├── test_delivery.py                      # Delivery decisions, verification and relay recovery
├── test_portability.py                   # Reviewer configuration and portable defaults
├── test_review_loop.py                   # Patrol transitions and scheduling simulations
└── test_validate.py                      # Unit tests for the validator, bilingual docs, and packaged skill
```

### Local Development & Validation

Run the zero-dependency validator and unit test suite with Python 3.10+:

```sh
python3 tools/validate.py
python3 -m unittest discover -s tests -v
```

</details>

## License

MIT. Derived from [`cursor/plugins/pstack`](https://github.com/cursor/plugins/tree/main/pstack) (`v0.15.51`, commit `aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb`). See [`LICENSE`](LICENSE) and [`skills/pstack/references/NOTICE.md`](skills/pstack/references/NOTICE.md).

## Acknowledgments

- Thanks to [`@ABINANTHAN_CG`](https://x.com/ABINANTHAN_CG) for reporting the Gemini App VM terminal runtime deletion hazard during storage cleanup, now codified as an explicit red line in `skills/pstack/references/gemini-tools.md`.
