# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

`nataflow` is a Claude Code **plugin marketplace**, not an application. It ships seven plugins under
`src/plugins/`: `analyst`, `backend`, `frontend`, `quickdev`, `nataflow`, `product`, and `fullstack`. Each
plugin is a set of skills (`SKILL.md` prose), subagents (`agents/*.md`), hooks, and stdlib-only Python scripts
that skills call to enforce their gates mechanically. Everything under `src/plugins/<plugin>/` is copied into the user's
plugin cache, so dev-only files (tests, `__pycache__`, `src/plugins` paths in prose) must not live there.

All prose, skill text, commit messages, and issue docs are written in **Indonesian**. Keep that language
when editing them.

## Commands

pytest is not installed in the system Python here; run it through `uvx` (or `python3 -m pytest` if
available).

```sh
uvx pytest                                         # full suite (testpaths = tests)
uvx pytest tests/backend/test_12_guard.py          # one file
uvx pytest tests/backend/test_12_guard.py -k j8    # tests matching a keyword
uvx --python 3.12 pytest -q                        # check against the 3.12 minimum
python3 scripts/lint_plugins.py                    # static lint; --json, --strict, --ignore IDs, --base origin/main
claude plugin validate .                           # before a release
```

CI (`.github/workflows/ci.yml`) runs pytest on Python 3.12–3.13 (Linux) plus 3.13 on macOS, validates every
`plugin.json`/`marketplace.json`/`hooks.json` as JSON, runs shellcheck on tracked `*.sh`, and runs
`lint_plugins.py` with an empty `LINT_IGNORE` and `--base origin/<base>` on PRs.

## Hard constraints

- **Python ≥ 3.12, stdlib only** for every script and hook. No third-party imports. `tomllib` is always
  available; the `tomllib is None` fallback in `hooks/detect.py` is legacy from the old 3.9 minimum.
- **Version bump per PR.** `version` lives only in `src/plugins/<plugin>/.claude-plugin/plugin.json`,
  never in `marketplace.json`. Any change under `src/plugins/<plugin>/` requires bumping that plugin's
  version; lint M7 (`--base`) enforces it. Releases are usually a separate `chore(release)` commit.
- `description` and `author` in each `marketplace.json` entry must equal `plugin.json` (lint M4).
- A skill whose description starts with "Dipanggil …" is internal and must set `user-invocable: false`
  (lint F3). quickdev `plan` uses `disable-model-invocation: true` so only the user starts the flow; `execute`/`review`
  are model-invocable so the chain runs without pauses (step 39), gated by `plan_lock.py` instead.
- Skill/agent frontmatter may only use the fields whitelisted in `scripts/lint_plugins.py`
  (`SKILL_FIELDS`, `AGENT_FIELDS`); description length cap is 1536.
- Paths referenced in prose as `${CLAUDE_PLUGIN_ROOT}/...` or backticked relative paths are checked for
  existence by the lint (R-checks). Rename a file → update every reference.
- **Byte-identical copies across `backend` and `frontend`**: `hooks/detect.py`,
  `skills/profile/scripts/migrate_profile.py`, `skills/_common/verify_scope.py`,
  `skills/_common/run_verification.py`, `skills/_common/docs_git.py`. Tests assert equality; edit both together. (`guard_bash.py`,
  `precondition_lib.py`, and `validate_doc.py` are plugin-specific and differ on purpose, though some
  helper functions in `guard_bash.py` are asserted identical.)

## Architecture

### Skills are prose; scripts are the gates

Each skill's `SKILL.md` describes phases, but the correctness guarantees live in Python:
`skills/<skill>/scripts/check_preconditions.py` (exit 0 = PASS, 1 = FAIL, `--json` for machine output)
runs before a skill's first phase, and `skills/_common/*.py` holds the shared state machines, validators,
and verification runners. When SKILL prose and a script disagree, the script is the contract; many recent
fixes are "prosa selaras skrip" (prose aligned to script). Changing a gate means changing the script, its
tests, and the SKILL/README/`flow/*.md` text together.

Skill subdirectories follow a fixed convention: `references/` (loaded on demand), `templates/` (document
skeletons), `dispatcher/` (prompts used to dispatch subagents), `scripts/`, and for `profile`, `stacks/`
(per-stack adapters that must satisfy `stacks/_CONTRACT.md`).

### The plugins

- **analyst** — turns a stakeholder request into a non-technical `TICKET.md` (`intake` → `elicit` →
  `spec`, reviewed by `ticket-reviewer`). `elicit` reads code only through the `analyst:code-explorer` subagent
  (sonnet, read-only, adapted from `backend:code-explorer`; a test pins its read-window numbers to that source):
  `BUKTI`/`menyeluruh` gives `path:baris` evidence plus current structure for `TECH`; `KONTEKS`/`ringkas` reports
  current behavior (roles, rules, statuses, messages) that `elicit` pre-fills as `Asumsi:` for the requester to
  confirm, never as fact. Prose always uses the full agent name because backend/frontend also ship a
  `code-explorer`. Two to five requests in one message become a batch
  (`skills/intake/references/batch.md`): `ticket.py new --urutan k/N` allocates every ticketdir up front, explorers
  run in parallel, then tickets finish one at a time. `notulen` turns rough meeting notes into a gitignored
  `NOTULEN.md` (`skills/notulen/scripts/notulen.py`), may dispatch the shallow `code-scout` (sonnet, `KONTEKS` only) to sharpen
  clarifying questions (never as notulen content; `check` rejects `path:baris`), and is optionally mirrored to
  nataflow as a `notes.meeting` document. `skills/_common/ticket.py` is the state machine; a READY ticket is handed to
  `backend:tech-lead`/`frontend:lead` as `ticket_source`. Ticket digests are format-insensitive (`norm_md`, step 38):
  a markdown formatter must never turn a ticket `DRIFT`. `approved_seal` keeps the old algorithm and
  `approved_seal_norm` carries the normalized one; `ticket_seal`/`ticket_seal_norm` are copied into backend and
  frontend `precondition_lib.py` (`tests/test_a1_ticket_source.py` asserts equal output).
- **backend** — entry `backend:tech-lead` picks a lane/risk/taskdir, then `backend:analyst` orchestrates a
  document chain (TASK → optional PRD → briefs) with reviewer subagents and user approval. Step 48 removed BRD
  (skill `business-analysis`, agent `brd-reviewer`, chain `BRD_PRD_BRIEF`): an unagreed business rule is asked once
  in `analyst` Fase 1 (answers land in `TASK.md` `## Description` as `- Keputusan user: …`) or stops the chain with
  `BUTUH_TIKET_ANALYST` toward `analyst:intake`. PRD is issued only for `risk: BREAKING`, a contract delta not
  written concretely in an agreed source (`## Perubahan` of a `backend:ticket` card, or a fullstack contract copy),
  or a surface without evidence; it copies agreed sources verbatim (`prd-reviewer` focus 8) and never formulates
  business rules. Chains are `PRD_BRIEF | BRIEF`; a legacy `chain: BRD_PRD_BRIEF` is read as `PRD_BRIEF`
  (`LEGACY_CHAINS` in `precondition_lib.py`) and never written, and legacy `BRD` ledger lines, `BRD.md`, and
  `…:BRD` counter keys are ignored. The final `analyst` gate has 11 predicates (C, H, H2, J retired, letters kept).
  Then `backend:architect` runs READY briefs sequentially through `code-implementor` (commits per brief),
  closing verification, a single `code-reviewer` pass, and `report`. Artifacts live in the *user's* repo
  under `backenddev/docs/<taskdir>/`, which is gitignored and never committed (step 24). Integrity is a content
  seal on disk written by `skills/_common/doc_seal.py`: `root` (`base_commit` = HEAD), `approve` (PRD
  `approved_seal` + ledger tick `@ APPROVED <sidik12>`), `lock-briefs` (`sidik_kontrak`), `tick --hop BRIEF`,
  `cabut-halt` (`HALT.md` `status: DICABUT`), `buka-done` (the only `DONE → READY`, when no unit commit proves it). Brief DONE is proven by a code commit with the brief's
  `commit_message` in `base_commit..HEAD`; `REVIEW.md` is stale once code lands after its `range:` head.
  `backend:ticket` (step 40) is the one gate-free entry: a quick technical ticket for later, no subagent, 3 code reads,
  `skills/ticket/scripts/ticket.py` (`new`/`check`/`approve`/`reopen`/`cancel`/`state`/`sync`) writes
  `backenddev/tickets/<YYMMDDhhmm>-<slug>/TICKET.md` under a self-ignoring `*` marker (never committed), seals it with
  the analyst `ticket_seal`, and mirrors READY tickets to nataflow as `{"source":"backenddev","ticket_key":…}`. It is
  accepted as `ticket_source` (`be_ticket_verdict`: READY + seal, no `elicitation`), and `sync_payload.ticket_key`
  derives the same identity so the taskdir workdir attaches to the ticket's task. Its frontend
  counterpart is `frontend:ticket` (step 43). Step 49: both cards open with `## Ringkasan` (≤ 300 chars, checked), sent as the
  nataflow task `summary`; `description` stays the full card because `planning`/`quickdev` use it as the spec.
  `backend:discuss` (step 42) is a user-only (`disable-model-invocation: true`), gate-exempt, read-only discussion
  grounded in the profile; wide code tracing goes to `backend:discuss-explorer` (Read/Grep/Glob, inline prompt and
  return, read windows test-pinned to `code-explorer`, exempt from the 32 T1 prompt-file rule). It exits only to
  `backend:ticket` (after applying ticket's own size guard) or an in-chat conclusion. No `frontend:discuss` yet.
- **frontend** — same shape with entry `frontend:lead`: TASK → FLOW (ux-design) → UI (ui-design) →
  CONTRACT → briefs → architect → review → report, under `frontenddev/docs/<taskdir>/` (gitignored, never
  committed). Progress is an approval **ledger** managed by `_common/chain.py`, which also writes the
  numbered `## Riwayat Rantai` event log at the end of `TASK.md` (`akar`, `draft`, `approve`, `reopen`,
  `eskalasi`, `amandemen`, `abandon`, `tuntas`) that replaces doc commits: approval stamps, caps, review epochs, and lane
  replay are read from it, and a malformed log fails every gate closed. `chain.py root` locks the root
  (`base_commit` + root sidik), `draft` records presented content, `amend` re-seals a root amendment; no
  subcommand runs git commit. Reviewer rounds are tracked by `_common/review_round.py` with a "sidik"
  (content fingerprint) that the reviewer must echo. Only code commits remain
  (`feat(<slug>): implement unit NN - …`), and `REVIEW.md` carries `head:` for freshness. The chain stops at two
  context hand-off points (step 33): after CONTRACT approval and after BRIEF approval, the owning gate prints a
  `/clear`/`/compact`/"lanjut" block (single home: `lead/references/lane-routing-matrix.md` §4a), and
  `/frontend:lead lanjutkan <taskdir>` skips the sweep and routes by `taskdir_state.py --taskdir`. Decisions cross
  sessions in `{taskdir}/JOURNEY.md` (`_common/journey.py`, adapted from backend — `entries`/`teks_problem` are
  test-pinned identical), never read by any gate script; free text never goes into `## Riwayat Rantai`.
  `frontend:ticket` (step 43) is the gate-free quick ticket, adapted from `backend:ticket`: same `ticket.py` subcommands
  (plugin-neutral functions are test-pinned identical in `tests/frontend/test_43_tiket_cepat.py`), cards under
  `frontenddev/tickets/`, never committed, mirrored as `{"source":"frontenddev","ticket_key":…}`. The last section is
  `## Kebutuhan API` (`tidak ada`/`tersedia`/`menunggu backend`) instead of `## Dampak Kontrak`; `menunggu backend` makes
  `lead` Phase 7 ask whether the API is ready. Accepted as `ticket_source` through `fe_ticket_verdict`.
  `frontend:arch-review` (step 45) audits repo structure (`review` audits code): `measure_structure.py` measures the import
  graph, feature cycles, composing files, naming, and duplication as *candidates*, and the skill opens the code before
  reporting. Its standard (three scales `small`/`medium`/`large`, module boundaries, English identifiers with DTO fields, UI
  text, and local terms exempt) lives only in `contract/references/layer-patterns.md` sections 4–5, shared with `contract`;
  the repo profile always wins. Same `REVIEW_AUDIT` lane, same `frontenddev/reviews/` + `validate_audit.py`.
  Step 47 (field review 2026-12-25): a finished chain is **sealed** — `chain.py seal` writes a `tuntas` event after
  `REPORT.md` passes its validator, `sealed_event` is read before unit commits, root sidik, and review freshness
  (`taskdir_state.py`, `architect` check 4), every other mutation is refused while the seal holds, and only `reopen`
  lifts it; `seal --answer` backfills chains whose review went stale from commits outside the chain. `lead/scripts/
  archive_taskdir.py` moves user-chosen taskdirs to `frontenddev/docs/.arsip/` (dot directories are never scanned),
  `profile/scripts/prettier_ignore.py` adds `/frontenddev/docs/` to `.prettierignore`, and `git grep` stays denied for
  the reviewer (12 J1) with a deny message that names the `Grep` tool. A brief with `mechanical: true` (one
  substitution repeated across files, no behavior change) gets a 20-file quota in Check L, must carry a
  `- **Pola mekanis**:` line in section 4, and Check T bills only its `CREATE` files; `doc-reviewer` judges the claim.
  `architect/scripts/land_unit.py` lands a unit (`--check`, then scope → format → status → commit) so the main loop
  never scripts that sequence itself, one SC may carry several audit findings of one work package (the cap of 7 is on
  SC, not findings), and `validate_briefs.py`/`validate_task.py`/`validate_audit.py` print their rules with `--rules`
  from the same constants the checks use. `arch-review` gains a sixth dimension `consistency`: `measure_structure.py`
  normalizes feature names to `ENTITY`, clusters same-layer files across features (`similar_layers` with `divergent`
  members that lack majority lines, `layer_gaps`), lists `simplicity.orphans` (files nothing imports), resolves Node
  subpath `imports` from `package.json`, and `PROFIL BASI` also fires on a written feature count that differs from disk
  and on `path#symbol` evidence whose symbol is gone; the report keeps unopened candidates in `## Kandidat Belum Dibuka`,
  apart from rejected ones. `profile` Phase 7 (GENERATE/REFRESH) proposes `CLAUDE.md` edits and applies them only after
  the user agrees, as a separate commit.
  Step 46: boundary guards are read from lint config as well as `package.json`, two-file duplicates and repeated ternary
  rules are candidates, `PROFIL BASI` flags a profile that lags the code (warning, never a FAIL), and one rule sweep
  outside the script's list is mandatory.
- **quickdev** — **development stopped (2026-12-23, user decision): no new features; the standalone `skills/planning` replaces it.** Still
  shipped and tested as is. Lightweight for small, early-stage repos: three skills `plan → execute → review`,
  no taskdir, no subagents, no repo profile. `plan` absorbs code tracing and clarification (scale `kecil`/`standar`,
  fast-path skip) and writes verification commands from the manifest into the plan's Section 4 table, which the seal
  covers; `execute` always measures a fresh baseline at `Base-Commit`. One `plan/<task>.md` guarded by
  `_common/plan_lock.py` (`Hash-Scope: body`; 0.11 plans with `profile+body` still verify). Step 34. Since step 39
  the chain runs on: approval *Setujui & eksekusi* → `plan_lock.py lock` (plans are never committed: self-ignoring
  `plan/.gitignore`, Q1) → `execute` invoked directly → `COMPLETED` invokes `review` directly → review offers to
  commit the sealed result (`plan_lock.py commit`, Q2). Since Q5 (0.16) review findings — `CHANGES_REQUIRED`, or
  `REVIEWED` with MINOR — offer *Perbaiki semua temuan* first, which invokes `execute` (remediasi, cap 2 rounds) directly.
  Step 41: a nataflow task the user names (`#12`/UUID) is the plan's reference — `plan_lock.py task --ref` reads it via
  `get_task` (its description becomes the spec) and `--plan` writes `Nataflow-Task: <uuid>`; quickdev then never
  creates or edits that task. `plan` Fase 4 mirrors the DRAFT before asking approval (task stays `todo`; sync `GAGAL`
  holds the gate). After `close`, `plan_lock.py summary` writes a 1–3 sentence `Summary`, and sync adds a
  script-built `quickdev.report` document (`<task>.report.md`). quickdev builds its own `push_plan` in
  `plan_lock.py` instead of the shared `push_workdir`.
- **nataflow** — direct work against the nataflow server over MCP, no repo artifacts. `create-artifact`
  writes a self-contained HTML page, gates it with `skills/create-artifact/scripts/artifact.py check`, and
  `artifact.py publish` upserts it under the MCP key's project via the `*_artifact` tools. Model-invocable.
- **product** — initiation of a new product (empty folder, mode `NEW_PRODUCT`), a new feature, or an
  improvement (codebase, `NEW_FEATURE`/`IMPROVEMENT`) into `product/<slug>/CHARTER.md` with six pillars
  (Purpose, Actors, Business Process, Business Rules, Success Criteria, Scope). Entry `product:init` runs a
  minimum-context guard (`charter.py guard`) that rejects over-general requests before any folder exists, then
  `product:discover` (elicitation; `code-scout` maps current roles/flow/rules in codebase modes) and
  `product:spec` (card, `charter-reviewer`, approval). `skills/_common/charter.py` is the state machine; scope
  items carry stable `S<n>` IDs prepared for a future hand-off to `analyst`. The backend/frontend gate texts
  exempt `/product:*`.
- **fullstack** — read-only understanding of many repos from a non-git root that holds them (`<root>/<repo>` or
  `<root>/<proyek>/<repo>`), driven by each repo's backend/frontend profile. One skill `fullstack:explore` with three
  paths: `PETA` (`skills/_common/workspace.py peta` writes `<root>/.fullstack/PETA.md` from profiles and git only,
  no code reading), `TELUSUR` (parallel `repo-scout` subagents per repo, report under `.fullstack/explore/` built
  by `explore.py new`, FE→BE and API→API seams computed by `explore.py seam`, gated by `explore.py check`), and
  `ALUR` (how something works inside a repo: parallel `backend-explorer`/`frontend-explorer` subagents, sonnet,
  `Read`/`Grep`/`Glob` only, adapted from the backend/frontend `code-explorer`; report built by `explore.py new
  --jalur ALUR`, no seam; a test pins the read-window numbers to the source agents). Reports without a `jalur`
  frontmatter field are `TELUSUR`. Target
  repos for API→API calls are certain only via user-confirmed `.fullstack/layanan.json`; projects/repos listed
  in `.fullstack/abaikan` (gitignore-style patterns) are skipped by every script. `fullstack_lib.py` copies
  `SKIP_DIRS`/`STACKS` from backend `hooks/detect.py` (a test asserts equality), and `tests/fullstack/
  test_profile_anchor_21.py` pins the backend/frontend profile-template anchors the parser reads. No hooks.
  Step 44 adds cross-repo work (the groundwork for step 48's BRD removal): `fullstack:lead` routes from disk state, `fullstack:ticket`
  (`tiket.py`, `.fullstack/tickets/`) writes a clear FE+BE ticket, `fullstack:contract` (`contract.py`,
  `.fullstack/kontrak/`) seals a BE+FE `CONTRACT.md` after `contract-reviewer` PASS on the current sidik, and
  `fullstack:delegate` (`delegate.py check|status|close`) splits it into one ticket per repo via
  `backend:ticket`/`frontend:ticket` delegation mode (`ticket.py new --kontrak --induk-ac`, copy `CONTRACT.md` +
  `contract_seal`, AC cap 10). The contract blocks are test-pinned identical in both `ticket.py` and
  `precondition_lib.contract_copy_problem`; `kontrak_lib.py` copies `ticket_seal`/`ticket_seal_norm`. A delegated
  ticket holds PRD back for the contract's endpoints and rules (B4 extension) and skips the frontend API-readiness
  question. The contract is mirrored as the nataflow parent task (`{"source":"fullstack","contract_key":…}`); child
  tickets carry `contract_key` in metadata until nataflow has subtasks.

Repo profiles are per plugin: `.claude/profile/backenddev/` and `.claude/profile/frontenddev/`
(`index.json` + fixed set of `.md` files; see `BE_PROFILE_MD`/`FE_PROFILE_MD` in `tests/conftest.py`).
The legacy flat `.claude/profile/` location is migrated by `migrate_profile.py`.

Nataflow sync (step 29) never goes through model tool calls: every sync script takes `--push` and talks MCP
Streamable HTTP itself through `skills/_common/nataflow_client.py`, printing one segment line, so document
content never enters the model's context. `.claude/nataflow.json` (committed) carries the required `url`;
the MCP key lives in `.claude/nataflow.local.json`, which `nataflow_sync.load_key` refuses unless git ignores
it (non-git roots are allowed). `nataflow_sync.py` and `nataflow_client.py` are byte-identical in
`analyst`/`backend`/`frontend`/`quickdev`/`fullstack` `skills/_common/` and `nataflow/skills/create-artifact/scripts/`
(tests assert it); `tests/nataflow_fake.py` is the fake MCP server the push tests run against.

Taskdir docs live outside git (step 24): `skills/_common/docs_git.py` writes the self-ignoring marker
`<prefix>/docs/.gitignore` (`*`) from the entry gates (backend `tech-lead` check 3, frontend `task` check 10)
and runs the one-time `migrate` for repos that still track taskdir docs (route `MIGRASI`). Without
`.claude/nataflow.json` the `task` gate warns that taskdir docs exist only on that disk. Profiles and
repo-level docs (`backenddev/issues/`, `docs/api/`, `frontenddev/reviews/`) stay committed.

### Hooks (backend and frontend only)

- **SessionStart** → `hooks/detect.py --plugin <name>` detects stack/profile and injects a gate block
  (text from `hooks/gate_text.py`) telling the model which requests must go through the entry skill.
  Output must be empty or valid JSON. A non-git cwd with ≥ 2 direct git children is a multi-repo root:
  the block only points at the plugin's child repo(s) and `/fullstack:explore` (for all code understanding there,
  not the built-in `Explore` subagent) instead of gating. A
  user-repo `.claude/workflow` file listing plugin names opts hooks in/out. `precondition_lib.py` imports `detect.py` so hook and scripts reach the same verdict.
- **PreToolUse** (`Bash|Edit|Write`) → `hooks/guard_bash.py hook` fences the plugin's subagents by
  `agent_type`. It is **fail-closed** (internal error ⇒ deny, exit 2). The implementor may only touch
  paths in a lease file written by `architect` to `<git-dir>/nataflow/lease-<plugin>.json`; explorers may
  only write `.explore/*.md`; reviewers are read-only except their report. The frontend implementor may
  write its taskdir `report-NN.md` even though the path is gitignored. Calls without a matching
  `agent_type` pass through.

### Reference docs in this repo

- `flow/<plugin>.md` — the authoritative end-to-end map of each plugin (component table, per-skill flow,
  artifacts and status lifecycles, hooks, failure/recovery). Update it when behavior changes.
- `issues/NN-*.md` — work plans per "Langkah" (step), each with blast radius, decisions, and stages.
  Finding IDs (e.g. `12 J42`, `13 Q7`, `11 H20`) are cited in commit subjects and test names.
  `ISSUES.md` at the root is gitignored scratch.

## Tests

Tests live outside `src/` so they never ship. They invoke plugin scripts via `subprocess` with
`sys.executable` (the same way hooks/skills do) against temporary git repos built by fixtures in
`tests/conftest.py`:

- `make_repo`, `be_profile`/`fe_profile`, `run_script`, `run_hook`, `git`, `commit`.
- Chain fixtures: `chain_repo` (backend taskdir on a work branch, root sealed on disk via `base_commit`),
  `fe_chain_repo` (root locked with `chain.py root`), `fe_approved_chain`, `fe_round`, `fe_minor_chain` (built by
  `tests/frontend/fixtures/minor_chain_reviewed.sh`), and `ticket_review` for analyst. Taskdir docs are never
  committed in fixtures (the ignore marker makes `commit()` without paths skip them), and helpers `fe_lock_root`/`fe_seal_root`/`fe_draft`
  drive `chain.py`.
- product tests import `tests/product_helpers.py` (`from product_helpers import …`): fixture `ws` runs each test
  once per mode (`NEW_PRODUCT`/`NEW_FEATURE`/`IMPROVEMENT`), `empty_ws` is an empty non-git folder, and
  `Workspace.to_closed()`/`to_reviewed()`/`to_approved()` build a charter in each lifecycle state.
- fullstack tests import `tests/fullstack_helpers.py`: `repo(root, rel, be=…, fe=…)` builds a git repo with a
  realistic profile under a multi-repo root, `satu_proyek()` builds `wms/{api,frontend}`, and `run()` returns
  `(proc, json)`.
- `load_module(path, name)` imports a plugin script under a unique name and purges sibling modules,
  because backend and frontend have same-named modules (`precondition_lib`, `detect`).

pytest runs with `--import-mode=importlib` (duplicate test filenames across plugins) and
`xfail_strict = true`. Mark regression tests with `@pytest.mark.regression("<ID>")`. `tests/test_smoke.py`
runs every CLI script across four repo states (normal, no commits, detached HEAD, not a git repo) and
requires `--json` output to always be valid JSON — add new CLI scripts to its `CASES`.
`tests/test_lint_plugins.py` keeps a `deferred` set that must stay in sync with CI's `LINT_IGNORE`.
Keep shell fixtures portable to BSD/macOS (e.g. no `sed -i`).

## Commits

Conventional commits in Indonesian with the issue step and finding IDs in parentheses, e.g.
`fix(frontend): ledger berjangkar commit approve, … (12 J42–J53)` or
`chore(release): naikkan versi frontend ke 0.9.0 dan backend ke 0.10.0 (12)`.
